#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

__author__ = "Rohan Gadakh"


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


CACHE_DIR = _xdg_dir("XDG_CACHE_HOME", Path.home() / ".cache") / "slab-light"
UPDATES_CACHE = CACHE_DIR / "updates.json"
CACHE_TTL_SEC = 3600
ERROR_CACHE_TTL_SEC = 120


def _c_env() -> dict[str, str]:
    env = os.environ.copy()
    env["LC_ALL"] = "C.UTF-8"
    env["LANG"] = "C"
    return env


def _read_cache() -> dict[str, Any]:
    if UPDATES_CACHE.is_file():
        try:
            data = json.loads(UPDATES_CACHE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"state": "idle", "count": 0, "packages": [], "checked_at": 0}


def _write_cache(payload: dict[str, Any]) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(CACHE_DIR), prefix=f".{UPDATES_CACHE.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, UPDATES_CACHE)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def _first_subcommand(rest: list[str], value_flags: set[str]) -> str:
    idx = 0
    while idx < len(rest):
        tok = rest[idx]
        if tok == "--":
            return rest[idx + 1] if idx + 1 < len(rest) else ""
        if tok.startswith("-"):
            if "=" not in tok and tok in value_flags:
                idx += 2
                continue
            idx += 1
            continue
        return tok
    return ""


def _pacman_is_upgrade(rest: list[str]) -> bool:
    has_sync = False
    has_upgrade = False
    other_op = False
    is_search = False
    for tok in rest:
        if tok == "--":
            break
        if tok == "--sync":
            has_sync = True
        elif tok == "--sysupgrade":
            has_upgrade = True
        elif tok == "--search":
            is_search = True
        elif tok in ("--query", "--remove", "--deptest", "--files", "--database", "--upgrade", "--version"):
            other_op = True
        elif tok.startswith("-") and not tok.startswith("--"):
            flags = tok[1:]
            if "S" in flags:
                has_sync = True
            if any(op in flags for op in "QRDFTU"):
                other_op = True
            if "V" in flags:
                other_op = True
            if "s" in flags:
                is_search = True
            if "u" in flags:
                has_upgrade = True
    return has_sync and has_upgrade and not other_op and not is_search


def _upgrade_process_running() -> bool:
    dnf_value_flags = {
        "-c",
        "--config",
        "--installroot",
        "--releasever",
        "--enablerepo",
        "--disablerepo",
        "--repo",
        "--repofrompath",
        "--setopt",
        "-x",
        "--exclude",
        "--color",
        "--debuglevel",
        "-d",
    }
    zypper_value_flags = {"-r", "--root", "--reposd-dir", "--cache-dir", "--raw-cache-dir", "--pkg-cache-dir", "--config"}
    apt_value_flags = {"-o", "-c", "-t", "--target-release", "--option", "--config-file"}
    proc_root = Path("/proc")
    my_pid = str(os.getpid())
    for entry in proc_root.iterdir():
        if not entry.name.isdigit() or entry.name == my_pid:
            continue
        try:
            raw = (entry / "cmdline").read_bytes()
            if not raw:
                continue
            args = [part.decode("utf-8", errors="ignore").lower() for part in raw.split(b"\x00") if part]
            if not args:
                continue
            exe = Path(args[0]).name
            rest = args[1:]
            if exe in ("dnf", "dnf5"):
                subcmd = _first_subcommand(rest, dnf_value_flags)
                if subcmd in ("upgrade", "update", "distro-sync", "offline-upgrade"):
                    return True
            elif exe == "pkcon":
                if _first_subcommand(rest, set()) == "update":
                    return True
            elif exe == "pacman":
                if _pacman_is_upgrade(rest):
                    return True
            elif exe == "zypper":
                if _first_subcommand(rest, zypper_value_flags) in ("update", "up", "dup", "patch"):
                    return True
            elif exe in ("apt", "apt-get"):
                if _first_subcommand(rest, apt_value_flags) in ("upgrade", "dist-upgrade", "full-upgrade"):
                    return True
        except OSError:
            continue
    return False


def _parse_dnf_lines(raw: str) -> list[str]:
    pkgs: list[str] = []
    pkg_re = re.compile(r"^([A-Za-z0-9_.+-]+)\.[A-Za-z0-9_]+\s+\S+\s+\S+")
    for line in raw.splitlines():
        st = line.strip()
        if not st or st.lower().startswith("upgrades") or st.lower().startswith("obsoleting"):
            continue
        m = pkg_re.match(st)
        if m:
            pkgs.append(m.group(1))
    return pkgs


def _query_dnf(binary: str) -> tuple[bool, list[str]]:
    cmd = [binary, "check-upgrade", "-q", "--cacheonly"] if binary == "dnf5" else [binary, "-q", "check-update", "--cacheonly"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=12.0, check=False, env=_c_env())
        if proc.returncode not in (0, 100):
            return False, []
        return True, _parse_dnf_lines(proc.stdout)
    except Exception:
        return False, []


def _query_checkupdates() -> tuple[bool, list[str]]:
    try:
        proc = subprocess.run(["checkupdates"], capture_output=True, text=True, timeout=20.0, check=False, env=_c_env())
        if proc.returncode not in (0, 2):
            return False, []
        pkgs = [line.split()[0] for line in proc.stdout.splitlines() if line.strip()]
        return True, pkgs
    except Exception:
        return False, []


def _query_pacman() -> tuple[bool, list[str]]:
    try:
        proc = subprocess.run(["pacman", "-Qu"], capture_output=True, text=True, timeout=12.0, check=False, env=_c_env())
        if proc.returncode not in (0, 1):
            return False, []
        pkgs = [line.split()[0] for line in proc.stdout.splitlines() if line.strip()]
        return True, pkgs
    except Exception:
        return False, []


def _parse_zypper_updates(text: str) -> list[str]:
    name_idx: int | None = None
    header_has_status = False
    pkgs: list[str] = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split("|")]
        lowered = [p.casefold() for p in parts]
        if "name" in lowered and ("repository" in lowered or "current version" in lowered or "available version" in lowered):
            name_idx = lowered.index("name")
            header_has_status = bool(lowered) and lowered[0] in ("s", "status")
            continue
        if parts and all(part and set(part) <= {"-", " "} for part in parts):
            continue
        if len(parts) >= 2 and (parts[0] == "v" or name_idx is not None):
            idx = name_idx
            if idx is not None and parts[0] == "v" and not header_has_status:
                idx += 1
            if idx is None or idx >= len(parts) or not parts[idx]:
                idx = 2 if len(parts) >= 6 else 1
            if idx < len(parts) and parts[idx]:
                pkgs.append(parts[idx])
    return pkgs


def _query_zypper() -> tuple[bool, list[str]]:
    try:
        proc = subprocess.run(
            ["zypper", "--non-interactive", "--quiet", "list-updates"],
            capture_output=True,
            text=True,
            timeout=20.0,
            check=False,
            env=_c_env(),
        )
        if proc.returncode != 0:
            return False, []
        return True, _parse_zypper_updates(proc.stdout)
    except Exception:
        return False, []


def _query_apt() -> tuple[bool, list[str]]:
    binary = shutil.which("apt-get") or shutil.which("apt") or "apt-get"
    try:
        proc = subprocess.run([binary, "-s", "-q", "upgrade"], capture_output=True, text=True, timeout=20.0, check=False, env=_c_env())
        if proc.returncode != 0:
            return False, []
        pkgs = [line.split()[1] for line in proc.stdout.splitlines() if line.startswith("Inst ") and len(line.split()) >= 2]
        return True, pkgs
    except Exception:
        return False, []


def _query_pkcon() -> tuple[bool, list[str]]:
    try:
        proc = subprocess.run(
            ["pkcon", "get-updates", "--plain"],
            capture_output=True,
            text=True,
            timeout=12.0,
            check=False,
            env=_c_env(),
        )
        if proc.returncode not in (0, 5):
            return False, []
        pkgs: list[str] = []
        for line in proc.stdout.splitlines():
            st = line.strip()
            if st.startswith("Enhancement") or st.startswith("Bug fix") or st.startswith("Security") or st.startswith("Normal") or st.startswith("Available"):
                parts = st.split()
                if len(parts) >= 2:
                    pkgs.append(parts[1])
        return True, pkgs
    except Exception:
        return False, []


def _query_updates() -> tuple[bool, list[str]]:
    if shutil.which("dnf5"):
        return _query_dnf("dnf5")
    if shutil.which("dnf"):
        return _query_dnf("dnf")
    if shutil.which("checkupdates"):
        return _query_checkupdates()
    if shutil.which("pacman"):
        return _query_pacman()
    if shutil.which("zypper"):
        return _query_zypper()
    if shutil.which("apt-get") or shutil.which("apt"):
        return _query_apt()
    if shutil.which("pkcon"):
        return _query_pkcon()
    return False, []


def _has_supported_manager() -> bool:
    return any(shutil.which(name) for name in ("dnf5", "dnf", "checkupdates", "pacman", "zypper", "apt-get", "apt", "pkcon"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    prev = _read_cache()
    now = int(time.time())

    if _upgrade_process_running():
        payload = {
            "state": "updating",
            "count": int(prev.get("count", 0) or 0),
            "packages": list(prev.get("packages", []))[:40],
            "checked_at": now,
        }
        _write_cache(payload)
        print(json.dumps(payload))
        return 0

    prev_checked = int(prev.get("checked_at", 0) or 0)
    ttl = ERROR_CACHE_TTL_SEC if prev.get("state") == "error" else CACHE_TTL_SEC
    if not args.force and prev_checked > 0 and (now - prev_checked) < ttl and prev.get("state") != "updating":
        print(json.dumps(prev))
        return 0

    if not _has_supported_manager():
        payload = {"state": "unsupported", "count": 0, "packages": [], "checked_at": now}
        _write_cache(payload)
        print(json.dumps(payload))
        return 0

    ok, pkgs = _query_updates()

    if ok:
        if prev.get("state") == "updating" and len(pkgs) == 0:
            state = "done"
        elif len(pkgs) > 0:
            state = "available"
        else:
            state = "idle"
        payload = {
            "state": state,
            "count": len(pkgs),
            "packages": pkgs[:40],
            "checked_at": now,
        }
    else:
        payload = {
            "state": "error",
            "count": 0,
            "packages": [],
            "checked_at": now,
        }

    _write_cache(payload)
    print(json.dumps(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
