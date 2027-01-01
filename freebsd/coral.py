#!/usr/bin/env python3
"""Slab Coral, the Coral Reef variant generated from the installed Slab Light.
  build            create/refresh the variant's theme files
  widgets on|off   recolour the panel widgets (their colours are in the code)"""
import re, shutil, subprocess, sys
from pathlib import Path

HOME = Path.home()
SHARE = HOME / ".local/share"
STAGE = Path(__file__).resolve().parent / "coral-sddm"
MAP = {  # Slab Light -> Coral Reef; ink stays. Must be one-to-one (it is reversed).
    "FFE066": "FF7B6B", "FFEB99": "FF9C90", "FFF3BF": "FFD5CF", "FBF7F0": "FFF5F0",
    "F2ECE1": "FCEAE3", "EAE2D3": "F5DDD4", "EFE8DC": "FAE4DC", "F5F0E6": "FEEFE9",
    "DDD4C5": "EFD3CA", "B8AE9E": "C9AEA6", "C9C0B3": "D8C0B8", "8B6914": "A8382A",
    "8DB4FF": "8E9AFF", "B8D2FF": "BAC2FF", "DCEAFF": "DEE2FF",
    "63E6BE": "2EC4B6", "9EF0D6": "7ADBD1", "D0F9EB": "C9F2EE",
    "FBF6F0": "FFF4EF", "CFA8F5": "FFD23F", "DFC4FA": "FFE07F", "EFE2FD": "FFF0BF",
}
TEXT = {".qml", ".svg", ".xml", ".colors", ".colorscheme", ".kvconfig", ".conf",
        ".desktop", ".json", ".theme", ".js", ""}
rgb = lambda h: ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def recolour(text, table):
    hexes = "|".join(table)
    text = re.sub(rf"(?i)#([0-9a-f]{{2}})?({hexes})(?![0-9a-f])",
                  lambda m: "#" + (m[1] or "") + table[m[2].upper()], text)
    decimals = {rgb(a): rgb(b) for a, b in table.items()}
    return re.sub(r"(?<![\d,])(" + "|".join(decimals) + r")(?![\d,])", lambda m: decimals[m[1]], text)


# the pager's fallback thumbnail
PATHS = ("/wallpapers/SlabLight/slab-light-editorial-4k.png", "/wallpapers/SlabCoral/contents/images/1920x1080.png")


def rewrite(root, table, rename=False, paths=None):
    changed = 0
    for f in [root] if root.is_file() else sorted(root.rglob("*")):
        if f.is_symlink() or not f.is_file() or f.suffix not in TEXT:
            continue
        try:
            old = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        new = recolour(old, table)
        if paths:
            new = new.replace(*paths)
        if rename:
            new = (new.replace("SlabLight", "SlabCoral").replace("slab-light", "slab-coral")
                   .replace("slab-icons-light", "slab-icons-coral").replace("Slab Light", "Slab Coral"))
        if new != old:
            f.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def clone(src, dst):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True, ignore=shutil.ignore_patterns("*.orig"))
    rewrite(dst, MAP, rename=True)


def stickers(folder):
    """Wallpaper 1 of coral-walls.py, for 16:10 and 16:9 screens."""
    svg = folder / "walls.svg"
    subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("coral-walls.py")), "one", "1", str(svg)], check=True)
    wide = svg.read_text().replace('width="1920" height="1200">', 'width="1920" height="1080" viewBox="0 60 1920 1080">', 1)
    for name, w, h in (("1920x1200", 1920, 1200), ("3840x2400", 3840, 2400), ("1920x1080", 1920, 1080), ("3840x2160", 3840, 2160)):
        if h * 16 == w * 9:
            svg.write_text(wide)
        subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), str(svg), "-o", str(folder / f"{name}.png")], check=True)
    walls = str(Path(__file__).with_name("coral-walls.py"))
    svg.unlink()


def light_lock():
    """The lock and logout screens use the Complementary colours: give Coral the window colours there."""
    for f in (SHARE / "color-schemes/SlabCoral.colors", SHARE / "plasma/desktoptheme/slab-coral/colors"):
        text = f.read_text()
        body = lambda name: re.search(rf"(?ms)^\[Colors:{name}\]\n(.*?)(?=^\[|\Z)", text)
        comp, window = body("Complementary"), body("Window")
        f.write_text(text[:comp.start(1)] + window[1].rstrip("\n") + "\n\n" + text[comp.end(1):])
    svg = SHARE / "wallpapers/SlabCoral/walls.svg"
    subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("coral-walls.py")), "lock-light", str(svg)], check=True)
    subprocess.run(["rsvg-convert", str(svg), "-o", str(SHARE / "wallpapers/SlabCoral/lock.png")], check=True)
    svg.unlink()


def build():
    for base in ("plasma/desktoptheme", "plasma/look-and-feel", "aurorae/themes", "icons"):
        old = {"plasma/look-and-feel": "org.kde.slab-light", "icons": "slab-icons-light"}.get(base, "slab-light")
        clone(SHARE / base / old, SHARE / base / old.replace("light", "coral"))
    a = SHARE / "aurorae/themes/slab-coral"
    (a / "slab-lightrc").rename(a / "slab-coralrc")
    clone(HOME / ".config/Kvantum/SlabLight", HOME / ".config/Kvantum/SlabCoral")
    k = HOME / ".config/Kvantum/SlabCoral"
    for f in list(k.iterdir()):
        f.rename(k / f.name.replace("SlabLight", "SlabCoral"))
    for rel in ("color-schemes/SlabLight.colors", "konsole/SlabLight.colorscheme"):
        dst = SHARE / rel.replace("SlabLight", "SlabCoral")
        shutil.copy(SHARE / rel, dst)
        rewrite(dst, MAP, rename=True)
    w = SHARE / "wallpapers/SlabCoral"
    (w / "contents/images").mkdir(parents=True, exist_ok=True)
    stickers(w / "contents/images")
    light_lock()
    meta = (SHARE / "wallpapers/SlabLight/metadata.json").read_text()
    (w / "metadata.json").write_text(meta.replace("SlabLight", "SlabCoral").replace("Slab Light", "Slab Coral"))
    clone(Path("/usr/local/share/sddm/themes/slab-light"), STAGE)
    for target in (STAGE / "background.png",
                   SHARE / "plasma/look-and-feel/org.kde.slab-coral/contents/images/wallpaper.png"):
        shutil.copy(w / "contents/images/1920x1200.png", target)


def build_dark():
    """Coral Dark: Slab Dark's surfaces with the Coral Reef accents."""
    table = dict(MAP, **{"4A3D18": "4A231F", "C9AE4A": "C4574C"})
    def names(s):
        return (s.replace("SlabDark", "SlabCoralDark").replace("slab-icons-dark", "slab-icons-coral-dark")
                .replace("slab-dark", "slab-coral-dark").replace("Slab Dark", "Slab Coral Dark"))
    def copy(src, dst):
        if dst.is_dir():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, symlinks=True, ignore=shutil.ignore_patterns("*.orig"))
        else:
            shutil.copy(src, dst)
        for f in [dst] if dst.is_file() else list(dst.rglob("*")):
            if f.is_file() and not f.is_symlink() and f.suffix in TEXT:
                try:
                    old = f.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                f.write_text(names(recolour(old, table)), encoding="utf-8")
        if dst.is_dir():
            for f in sorted(dst.rglob("*"), reverse=True):
                if names(f.name) != f.name:
                    f.rename(f.with_name(names(f.name)))
    for rel in ("plasma/desktoptheme/slab-dark", "plasma/look-and-feel/org.kde.slab-dark", "aurorae/themes/slab-dark",
                "icons/slab-icons-dark", "color-schemes/SlabDark.colors", "konsole/SlabDark.colorscheme"):
        copy(SHARE / rel, SHARE / names(rel))
    copy(HOME / ".config/Kvantum/SlabDark", HOME / ".config/Kvantum/SlabCoralDark")
    w = SHARE / "wallpapers/SlabCoralDark"
    images = w / "contents/images"
    images.mkdir(parents=True, exist_ok=True)
    svg = w / "walls.svg"
    subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("coral-walls.py")), "lock", str(svg)], check=True)
    full = svg.read_text()
    for size in ("1920x1200", "3840x2400", "1920x1080", "3840x2160"):
        width, height = map(int, size.split("x"))
        if height * 16 == width * 9:
            svg.write_text(full.replace('width="1920" height="1200"', 'width="1920" height="1080" viewBox="0 60 1920 1080"', 1))
        subprocess.run(["rsvg-convert", "-w", str(width), "-h", str(height), str(svg), "-o", str(images / f"{size}.png")], check=True)
    svg.unlink()
    shutil.copy(images / "1920x1200.png", w / "lock.png")
    meta = (SHARE / "wallpapers/SlabCoral/metadata.json").read_text()
    (w / "metadata.json").write_text(meta.replace("SlabCoral", "SlabCoralDark").replace("Slab Coral", "Slab Coral Dark"))
    stage = STAGE.with_name("coral-dark-sddm")
    copy(Path("/usr/local/share/sddm/themes/slab-dark"), stage)
    for target in (stage / "background.png", SHARE / "plasma/look-and-feel/org.kde.slab-coral-dark/contents/images/wallpaper.png"):
        shutil.copy(images / "1920x1200.png", target)
    ghost = HOME / ".config/ghostty/themes/slab-coral-dark"
    colours = "24221F FF7B6B 7ADBD1 FFD23F 8E9AFF FF9C90 2EC4B6 F4EFE6 6E675C FF9C90 9FE8DF FFE07F BAC2FF FFD5CF 7ADBD1 FFF5F0".split()
    ghost.write_text("# Slab Coral Dark\nbackground = #181715\nforeground = #F4EFE6\ncursor-color = #FF7B6B\n"
                     "cursor-text = #181715\nselection-background = #5A2E28\nselection-foreground = #F4EFE6\n"
                     "split-divider-color = #FF7B6B\n" + "".join(f"palette = {i}=#{v}\n" for i, v in enumerate(colours)))


def widgets(on):
    table = MAP if on else {v: k for k, v in MAP.items()}
    print(sum(rewrite(d, table, paths=PATHS if on else PATHS[::-1]) for d in (SHARE / "plasma/plasmoids").glob("org.kde.slab.*")))


if sys.argv[1] == "build":
    build()
elif sys.argv[1] == "light-lock":
    light_lock()
elif sys.argv[1] == "build-dark":
    build_dark()
else:
    widgets(sys.argv[2] == "on")
