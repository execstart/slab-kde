from __future__ import annotations

import argparse
import html
import json
import math
import re
from pathlib import Path
from typing import Any

__author__ = "Rohan Gadakh"

FONT_STACK = (
    "'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', "
    "'Liberation Sans', sans-serif"
)
CHAR_WIDTH = 7.8
SIDE_PADDING = 12
HEIGHT = 26
FONT_SIZE = 11
TEXT_BASELINE_Y = 17


def _even_ceil(value: float) -> int:
    n = int(math.ceil(value))
    return n if n % 2 == 0 else n + 1


def _segment_width(label: str) -> int:
    return _even_ceil(len(label) * CHAR_WIDTH + SIDE_PADDING * 2)


def _validate_svg(filename: str, svg: str, ver: str) -> None:
    lower = svg.lower()
    for forbidden in ("<lineargradient", "<radialgradient", "<filter", "<fegaussianblur"):
        if forbidden in lower:
            raise ValueError(f"{filename} contains forbidden SVG tag: {forbidden}")
    vb_match = re.search(r'viewBox="([^"]+)"', svg)
    if not vb_match:
        raise ValueError(f"{filename} missing viewBox")
    parts = vb_match.group(1).split()
    if len(parts) != 4 or not all(re.fullmatch(r"\d+", p) for p in parts):
        raise ValueError(f"{filename} has non-integer viewBox: {vb_match.group(1)!r}")
    for attr in ("width", "height"):
        m = re.search(rf'\b{attr}="([^"]+)"', svg)
        if not m or not re.fullmatch(r"\d+", m.group(1)):
            raise ValueError(f"{filename} has non-integer {attr}")
    for match in re.finditer(r"(?<![\d.])v?(\d+\.\d+\.\d+)(?![\d])", svg):
        found_ver = match.group(1)
        if found_ver != ver and not found_ver.startswith("0."):
            raise ValueError(f"{filename} contains unexpected version {found_ver}")
    if "\r\n" in svg:
        raise ValueError(f"{filename} contains CRLF line endings")
    if "\u2014" in svg:
        raise ValueError(f"{filename} contains forbidden em dash")


def _render_badge(
    title: str,
    left_text: str,
    right_text: str,
    chip_color: str,
    tokens: dict[str, Any],
) -> str:
    colors = tokens["colors"]
    dark = tokens["dark"]
    geom = tokens["geometry"]

    ink = colors["ink"]
    light_bg = colors["canvas"]
    dark_bg = dark["surface_card"]
    dark_fg = dark["ink_primary"]
    dark_border = dark["border_primary"]
    dark_shadow = dark["shadow_hard"]

    border = int(geom["border_sm"])
    shadow_dx = int(geom["shadow_sm"]["dx"])
    shadow_dy = int(geom["shadow_sm"]["dy"])
    rx = int(geom["radius"])
    inner_rx = max(0, rx - border)
    inner_h = HEIGHT - 2 * border

    left_w = _segment_width(left_text)
    right_w = _segment_width(right_text)
    pill_w = 3 * border + left_w + right_w
    svg_w = pill_w + shadow_dx
    svg_h = HEIGHT + shadow_dy

    divider_x = border + left_w
    right_x = divider_x + border
    left_cx = border + left_w // 2
    right_cx = right_x + right_w // 2

    safe_title = html.escape(title)
    safe_left = html.escape(left_text)
    safe_right = html.escape(right_text)

    style = (
        f".shadow{{fill:{ink}}}"
        f".frame{{fill:{ink}}}"
        f".label-bg{{fill:{light_bg}}}"
        f".label-fg{{fill:{ink}}}"
        f".chip-bg{{fill:{chip_color}}}"
        f".chip-fg{{fill:{ink}}}"
        f"text{{font-family:{FONT_STACK};font-size:{FONT_SIZE}px;font-weight:700;"
        f"text-anchor:middle}}"
        f"@media (prefers-color-scheme: dark){{"
        f".shadow{{fill:{dark_shadow}}}"
        f".frame{{fill:{dark_border}}}"
        f".label-bg{{fill:{dark_bg}}}"
        f".label-fg{{fill:{dark_fg}}}"
        f"}}"
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
        f'viewBox="0 0 {svg_w} {svg_h}" role="img" aria-label="{safe_title}">',
        f"<title>{safe_title}</title>",
        f"<style>{style}</style>",
        f'<rect class="shadow" x="{shadow_dx}" y="{shadow_dy}" width="{pill_w}" '
        f'height="{HEIGHT}" rx="{rx}" ry="{rx}"/>',
        f'<rect class="frame" x="0" y="0" width="{pill_w}" height="{HEIGHT}" '
        f'rx="{rx}" ry="{rx}"/>',
        f'<rect class="label-bg" x="{border}" y="{border}" width="{left_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<rect class="label-bg" x="{border + left_w - inner_rx}" y="{border}" '
        f'width="{inner_rx}" height="{inner_h}"/>',
        f'<rect class="chip-bg" x="{right_x}" y="{border}" width="{right_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<rect class="chip-bg" x="{right_x}" y="{border}" width="{inner_rx}" '
        f'height="{inner_h}"/>',
        f'<rect class="frame" x="{divider_x}" y="{border}" width="{border}" '
        f'height="{inner_h}"/>',
        f'<text class="label-fg" x="{left_cx}" y="{TEXT_BASELINE_Y}">{safe_left}</text>',
        f'<text class="chip-fg" x="{right_cx}" y="{TEXT_BASELINE_Y}">{safe_right}</text>',
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


SECTION_HEIGHT = 32
SECTION_FONT_SIZE = 12
SECTION_BASELINE_Y = 20
SECTION_CHAR_WIDTH = 8.8
SECTION_SIDE_PADDING = 16


def _render_section_pill(
    title: str,
    text: str,
    chip_color: str,
    tokens: dict[str, Any],
) -> str:
    colors = tokens["colors"]
    dark = tokens["dark"]
    geom = tokens["geometry"]

    ink = colors["ink"]
    dark_border = dark["border_primary"]
    dark_shadow = dark["shadow_hard"]

    border = int(geom["border_sm"])
    shadow_dx = int(geom["shadow_sm"]["dx"])
    shadow_dy = int(geom["shadow_sm"]["dy"])
    rx = int(geom["radius"])
    inner_rx = max(0, rx - border)
    inner_h = SECTION_HEIGHT - 2 * border

    chip_w = _even_ceil(len(text) * SECTION_CHAR_WIDTH + SECTION_SIDE_PADDING * 2)
    pill_w = 2 * border + chip_w
    svg_w = pill_w + shadow_dx
    svg_h = SECTION_HEIGHT + shadow_dy
    cx = border + chip_w // 2

    safe_title = html.escape(title)
    safe_text = html.escape(text)

    style = (
        f".shadow{{fill:{ink}}}"
        f".frame{{fill:{ink}}}"
        f".chip-bg{{fill:{chip_color}}}"
        f".chip-fg{{fill:{ink}}}"
        f"text{{font-family:{FONT_STACK};font-size:{SECTION_FONT_SIZE}px;font-weight:700;"
        f"text-anchor:middle}}"
        f"@media (prefers-color-scheme: dark){{"
        f".shadow{{fill:{dark_shadow}}}"
        f".frame{{fill:{dark_border}}}"
        f"}}"
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
        f'viewBox="0 0 {svg_w} {svg_h}" role="img" aria-label="{safe_title}">',
        f"<title>{safe_title}</title>",
        f"<style>{style}</style>",
        f'<rect class="shadow" x="{shadow_dx}" y="{shadow_dy}" width="{pill_w}" '
        f'height="{SECTION_HEIGHT}" rx="{rx}" ry="{rx}"/>',
        f'<rect class="frame" x="0" y="0" width="{pill_w}" height="{SECTION_HEIGHT}" '
        f'rx="{rx}" ry="{rx}"/>',
        f'<rect class="chip-bg" x="{border}" y="{border}" width="{chip_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<text class="chip-fg" x="{cx}" y="{SECTION_BASELINE_Y}">{safe_text}</text>',
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def format_star_count(count: int) -> str:
    n = max(0, int(count))
    if n >= 1_000_000:
        val = n / 1_000_000.0
        return f"{val:.1f}".rstrip("0").rstrip(".") + "M"
    if n >= 1_000:
        val = n / 1_000.0
        return f"{val:.1f}".rstrip("0").rstrip(".") + "K"
    return str(n)


def _rounded_star_path(
    cx: float,
    cy: float,
    r_out: float,
    inner_ratio: float = 0.46,
    round_out: float = 0.24,
    round_in: float = 0.22,
) -> str:
    r_in = r_out * inner_ratio
    pts: list[tuple[float, float]] = []
    for k in range(10):
        ang = math.radians(-90.0 + k * 36.0)
        r = r_out if k % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))

    def _lerp(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    cmds: list[str] = []
    for i in range(10):
        prev_p = pts[(i - 1) % 10]
        curr_p = pts[i]
        next_p = pts[(i + 1) % 10]
        t = round_out if i % 2 == 0 else round_in
        p_start = _lerp(curr_p, prev_p, t)
        p_end = _lerp(curr_p, next_p, t)
        op = "M" if i == 0 else "L"
        cmds.append(f"{op}{p_start[0]:.2f},{p_start[1]:.2f}")
        cmds.append(f"Q{curr_p[0]:.2f},{curr_p[1]:.2f} {p_end[0]:.2f},{p_end[1]:.2f}")
    cmds.append("Z")
    return " ".join(cmds)


def render_stars_badge(count: int, tokens: dict[str, Any]) -> str:
    formatted = format_star_count(count)
    colors = tokens["colors"]
    dark = tokens["dark"]
    geom = tokens["geometry"]

    ink = colors["ink"]
    dark_border = dark["border_primary"]
    dark_shadow = dark["shadow_hard"]
    chip_color = colors["pastel_mint"]
    star_color = colors["accent_primary"]

    border = int(geom["border_sm"])
    shadow_dx = int(geom["shadow_sm"]["dx"])
    shadow_dy = int(geom["shadow_sm"]["dy"])
    rx = int(geom["radius"])
    inner_rx = max(0, rx - border)
    inner_h = HEIGHT - 2 * border

    left_text = "STARS"
    right_text = formatted
    title = f"GitHub stars: {formatted}"
    star_r_out = 4.9
    star_vis_w = 8.5
    star_gap = 5.0
    left_w = 72
    right_w = _segment_width(right_text)
    pill_w = 3 * border + left_w + right_w
    svg_w = pill_w + shadow_dx
    svg_h = HEIGHT + shadow_dy

    divider_x = border + left_w
    right_x = divider_x + border
    star_cx = border + SIDE_PADDING + star_vis_w / 2.0
    star_cy = 13.25
    star_path = _rounded_star_path(star_cx, star_cy, star_r_out)
    text_left = border + SIDE_PADDING + star_vis_w + star_gap
    text_right = divider_x - SIDE_PADDING
    left_cx = (text_left + text_right) / 2.0
    right_cx = right_x + right_w // 2

    safe_title = html.escape(title)
    safe_left = html.escape(left_text)
    safe_right = html.escape(right_text)

    style = (
        f".shadow{{fill:{ink}}}"
        f".frame{{fill:{ink}}}"
        f".label-bg{{fill:{ink}}}"
        f".label-fg{{fill:{dark['ink_primary']}}}"
        f".star{{fill:{star_color}}}"
        f".chip-bg{{fill:{chip_color}}}"
        f".chip-fg{{fill:{ink}}}"
        f"text{{font-family:{FONT_STACK};font-size:{FONT_SIZE}px;font-weight:700;"
        f"text-anchor:middle}}"
        f"@media (prefers-color-scheme: dark){{"
        f".shadow{{fill:{dark_shadow}}}"
        f".frame{{fill:{dark_border}}}"
        f".label-bg{{fill:{ink}}}"
        f".label-fg{{fill:{dark['ink_primary']}}}"
        f"}}"
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
        f'viewBox="0 0 {svg_w} {svg_h}" role="img" aria-label="{safe_title}">',
        f"<title>{safe_title}</title>",
        f"<style>{style}</style>",
        f'<rect class="shadow" x="{shadow_dx}" y="{shadow_dy}" width="{pill_w}" '
        f'height="{HEIGHT}" rx="{rx}" ry="{rx}"/>',
        f'<rect class="frame" x="0" y="0" width="{pill_w}" height="{HEIGHT}" '
        f'rx="{rx}" ry="{rx}"/>',
        f'<rect class="label-bg" x="{border}" y="{border}" width="{left_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<rect class="label-bg" x="{border + left_w - inner_rx}" y="{border}" '
        f'width="{inner_rx}" height="{inner_h}"/>',
        f'<rect class="chip-bg" x="{right_x}" y="{border}" width="{right_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<rect class="chip-bg" x="{right_x}" y="{border}" width="{inner_rx}" '
        f'height="{inner_h}"/>',
        f'<rect class="frame" x="{divider_x}" y="{border}" width="{border}" '
        f'height="{inner_h}"/>',
        f'<path class="star" d="{star_path}"/>',
        f'<text class="label-fg" x="{left_cx:.2f}" y="{TEXT_BASELINE_Y}">{safe_left}</text>',
        f'<text class="chip-fg" x="{right_cx}" y="{TEXT_BASELINE_Y}">{safe_right}</text>',
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def build_all_badges(tokens: dict[str, Any], root_dir: Path) -> list[Path]:
    ver = str(tokens["meta"]["version"])
    colors = tokens["colors"]

    specs = (
        ("release.svg", f"Release: v{ver}", "RELEASE", f"v{ver}", colors["accent_primary"]),
        ("plasma.svg", "Plasma: 6.2+ Wayland", "PLASMA", "6.2+ WAYLAND", colors["accent_periwinkle"]),
        ("themes.svg", "Themes: Light + Dark", "THEMES", "LIGHT + DARK", colors["accent_primary"]),
        ("kde-store.svg", "KDE Store: Global Theme", "KDE STORE", "GLOBAL THEME", colors["pastel_mint"]),
        ("license.svg", "License: GPL-3.0 / CC-BY-SA", "LICENSE", "GPL-3.0 / CC-BY-SA", colors["pastel_coral"]),
        ("footer-code.svg", "Code: GPL-3.0", "CODE", "GPL-3.0", colors["pastel_coral"]),
        ("footer-wallpapers.svg", "Wallpapers: CC-BY-SA-4.0", "WALLPAPERS", "CC-BY-SA-4.0", colors["pastel_mint"]),
        ("footer-assets.svg", "Icons & Fonts: MIT / OFL-1.1", "ICONS & FONTS", "MIT / OFL-1.1", colors["accent_periwinkle"]),
    )

    section_specs = (
        ("section-quick-start.svg", "Quick Start", "QUICK START", colors["accent_primary"]),
    )

    out_dir = root_dir / "docs" / "badges"
    out_dir.mkdir(parents=True, exist_ok=True)
    stale_verify = out_dir / "verify.svg"
    if stale_verify.exists():
        stale_verify.unlink()
    written: list[Path] = []

    for filename, title, left_text, right_text, chip_color in specs:
        svg = _render_badge(title, left_text, right_text, chip_color, tokens)
        _validate_svg(filename, svg, ver)
        target = out_dir / filename
        target.write_bytes(svg.encode("utf-8"))
        written.append(target)

    for filename, title, text, chip_color in section_specs:
        svg = _render_section_pill(title, text, chip_color, tokens)
        _validate_svg(filename, svg, ver)
        target = out_dir / filename
        target.write_bytes(svg.encode("utf-8"))
        written.append(target)

    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Slab SVG badges.")
    parser.add_argument("--stars", type=int, default=None, help="Render standalone stars.svg with this count.")
    parser.add_argument("--out", type=Path, default=None, help="Output SVG path when using --stars.")
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent.parent
    tokens = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    ver = str(tokens["meta"]["version"])

    if args.stars is not None:
        if args.out is None:
            raise SystemExit("ERROR: --out is required when using --stars")
        svg = render_stars_badge(args.stars, tokens)
        _validate_svg(args.out.name, svg, ver)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(svg.encode("utf-8"))
        print(f"Wrote {args.out} ({format_star_count(args.stars)} stars)")
        return

    written = build_all_badges(tokens, root_dir)
    print(f"Built {len(written)} Slab badges in docs/badges/.")


if __name__ == "__main__":
    main()
