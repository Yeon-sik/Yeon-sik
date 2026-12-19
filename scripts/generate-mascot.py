#!/usr/bin/env python3
"""Turn the original YEONSIK Jindo artwork into LED dot-matrix SVGs.

    python scripts/generate-mascot.py              # write assets/mascot/*.svg and led-grid-*.json
    python scripts/generate-mascot.py --previews   # also write previews/*.png and .gif
    python scripts/generate-mascot.py --check      # fail if any output is stale; write nothing

The led-grid-<rows>.json files hold the selected variant's dot matrix (brightness and tint per dot,
plus the colour of every brightness step). scripts/generate-profile.py reads one of them to put the
mascot on the same LED board as the YEONSIK logo, without needing Pillow or NumPy.

Source: assets/mascot/original.png, the YEONSIK app icon published in the public
Yeon-sik/COTEK repository (app-icon.png, commit d315f7e, 1024 x 1024). The same artwork is the
GitHub avatar of Yeon-sik (460 x 460); the 1024 px file is the largest copy.

Pipeline, all driven by the source pixels (nothing is redrawn by hand):
    load -> crop to the dog (aspect kept) -> separate the magenta background -> luminance
    -> tone curve -> resample to the LED grid -> quantize brightness -> LED cells -> SVG

Every lit dot is its own square sub-path with its own brightness. In the animated SVG the dots
are split into groups, each with its own start time, start brightness and final brightness.
Randomness is seeded, so the same inputs always give the same bytes.
Requires Pillow and NumPy (scripts/requirements-mascot.txt).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "assets" / "mascot" / "original.png"
OUT = ROOT / "assets" / "mascot"
VARIANTS_DIR = OUT / "variants"
PREVIEWS = ROOT / "previews"

CONFIG = {
    "seed": 20261216,
    "resolutions": [64, 96, 128],          # rows; columns follow the crop's aspect ratio
    "levels": 24,                          # brightness steps including "off"
    "selected": {"variant": "hybrid", "rows": 128},
    "crop_margin": 0.03,                   # around the dog, as a share of its bounding box
    "tone": {"low_pct": 1.0, "high_pct": 99.6, "gamma": 1.8, "sharpen": 0.6, "floor": 0.035},
    "svg": {"pitch": 8, "dot": 7, "pad_cells": 2, "panel": "#050608", "off": "#15181E", "radius": 10},
    "colors": {"white": "#FFFFFF", "magenta": "#FF00FF"},
    "hybrid": {"sat_from": 0.30, "sat_to": 0.85, "tints": 3},
    "motion": {
        "noise_from": 0.20, "noise_to": 1.30, "noise_cells": 0.32, "noise_groups": 48, "noise_dur": 0.22,
        "wave_from": 0.60, "wave_span": 0.42, "wave_jitter": 0.14, "on_dur": 0.08,
        "settle_from": 1.20, "settle_to": 1.80, "step": 0.02, "start_levels": [1.0, 1.0, 0.75, 0.5, 0.3],
    },
}


class MascotError(Exception):
    pass


# --------------------------------------------------------------------------- image analysis

def flood(passable: np.ndarray, seeds) -> np.ndarray:
    """4-connected flood fill over `passable` from the given (y, x) seeds."""
    h, w = passable.shape
    seen = np.zeros_like(passable, dtype=bool)
    queue = deque()
    for y, x in seeds:
        if passable[y, x] and not seen[y, x]:
            seen[y, x] = True
            queue.append((y, x))
    while queue:
        y, x = queue.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h and 0 <= nx < w and passable[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                queue.append((ny, nx))
    return seen


@dataclass
class Source:
    rgb: np.ndarray      # float 0..1, cropped
    mask: np.ndarray     # bool, dog pixels
    box: tuple[int, int, int, int]


def load_source() -> Source:
    if not SOURCE.exists():
        raise MascotError(f"missing {SOURCE.relative_to(ROOT)}")
    rgb8 = np.asarray(Image.open(SOURCE).convert("RGB")).astype(np.int16)
    r, g, b = rgb8[..., 0], rgb8[..., 1], rgb8[..., 2]
    # Background: the magenta sky, pink clouds and sparkles all have red well above green and
    # red at least as strong as blue. The dog's fur is white or lavender (blue >= red) and its
    # outline is dark, so a flood from the image border stops at the dog's edge.
    background_like = (r - g > 45) & (r >= b - 12)
    h, w = background_like.shape
    border = ([(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)]
              + [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)])
    background = flood(background_like, border)
    # Keep the single connected region that contains the forehead; isolated sparkles drop out.
    mask = flood(~background, [(330, 600)])
    if mask.mean() < 0.2:
        raise MascotError("background separation failed: the dog region is too small")

    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    m = CONFIG["crop_margin"]
    mx, my = round((x1 - x0) * m), round((y1 - y0) * m)
    box = (max(0, x0 - mx), max(0, y0 - my), min(w, x1 + mx), min(h, y1 + my))
    l, t, rr, bb = box
    return Source(rgb8[t:bb, l:rr].astype(np.float64) / 255.0, mask[t:bb, l:rr], box)


def tone(values: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Stretch the dog's own range, then a gamma > 1 to open up the bright fur tones."""
    cfg = CONFIG["tone"]
    inside = values[mask]
    lo, hi = np.percentile(inside, cfg["low_pct"]), np.percentile(inside, cfg["high_pct"])
    out = np.clip((values - lo) / max(hi - lo, 1e-6), 0.0, 1.0) ** cfg["gamma"]
    return np.where(mask, out, 0.0)


def box_resample(values: np.ndarray, cols: int, rows: int) -> np.ndarray:
    image = Image.fromarray(values.astype(np.float32))
    return np.asarray(image.resize((cols, rows), Image.BOX), dtype=np.float64)


def sharpen(grid: np.ndarray, amount: float) -> np.ndarray:
    if amount <= 0:
        return grid
    padded = np.pad(grid, 1, mode="edge")
    blur = sum(padded[1 + dy:1 + dy + grid.shape[0], 1 + dx:1 + dx + grid.shape[1]]
               for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    return np.clip(grid + amount * (grid - blur), 0.0, 1.0)


@dataclass
class Grid:
    rows: int
    cols: int
    level: np.ndarray    # int, 0 = off
    tint: np.ndarray     # int, 0 = white ... tints-1 = magenta (hybrid only)


def build_grid(src: Source, rows: int, variant: str) -> Grid:
    h, w = src.mask.shape
    cols = max(1, round(rows * w / h))
    cfg = CONFIG["tone"]
    mask_f = src.mask.astype(np.float64)
    luma = src.rgb @ np.array([0.2126, 0.7152, 0.0722])
    toned_luma = tone(luma, src.mask)
    value = box_resample(toned_luma, cols, rows)     # background counts as dark: soft, true edges
    coverage = box_resample(mask_f, cols, rows)

    tint = np.zeros((rows, cols), dtype=int)
    if variant == "hybrid":
        hc = CONFIG["hybrid"]
        sums = [box_resample(src.rgb[..., i] * mask_f, cols, rows) for i in range(3)]
        safe = np.maximum(coverage, 1e-6)
        r, g, b = (s / safe for s in sums)
        vmax = np.maximum(np.maximum(r, g), b)
        sat = (vmax - np.minimum(np.minimum(r, g), b)) / np.maximum(vmax, 1e-6)
        magenta_hue = (r >= b - 0.05) & (r - g > 0.18)
        strength = np.clip((sat - hc["sat_from"]) / (hc["sat_to"] - hc["sat_from"]), 0, 1) * magenta_hue
        tint = np.rint(strength * (hc["tints"] - 1)).astype(int) * (coverage > 0.5)
        # Saturated pixels read by their own value, not by luma: a magenta eye glows instead of
        # turning grey.
        toned_v = tone(np.max(src.rgb, axis=2), src.mask)
        v_grid = box_resample(toned_v, cols, rows)
        share = tint / max(hc["tints"] - 1, 1)
        value = (1 - share) * value + share * v_grid

    value = sharpen(value, cfg["sharpen"])
    value = np.where(value < cfg["floor"], 0.0, value)
    k = CONFIG["levels"] - 1
    level = np.rint(value * k).astype(int)
    tint = np.where(level > 0, tint, 0)
    return Grid(rows, cols, level, tint)


# --------------------------------------------------------------------------- colors

def hex_rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def rgb_hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def mix(a, b, t: float):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def led_color(variant: str, level: int, tint: int) -> str:
    """Brightness `level` of the variant's LED colour, blended up from the unlit dot."""
    off = hex_rgb(CONFIG["svg"]["off"])
    white, magenta = hex_rgb(CONFIG["colors"]["white"]), hex_rgb(CONFIG["colors"]["magenta"])
    if variant == "magenta":
        on = magenta
    elif variant == "white":
        on = white
    else:
        on = mix(white, magenta, tint / max(CONFIG["hybrid"]["tints"] - 1, 1))
    return rgb_hex(mix(off, on, level / (CONFIG["levels"] - 1)))


# --------------------------------------------------------------------------- SVG

def num(value: float) -> str:
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def dots_path(cells: list[tuple[int, int]], ox: int, oy: int) -> str:
    """One square sub-path per dot, written with relative moves to keep files small."""
    pitch, dot = CONFIG["svg"]["pitch"], CONFIG["svg"]["dot"]
    parts, prev = [], None
    for r, c in cells:
        x, y = ox + c * pitch, oy + r * pitch
        parts.append(f"M{x} {y}" if prev is None else f"m{x - prev[0]} {y - prev[1]}")
        parts.append(f"h{dot}v{dot}h-{dot}z")
        prev = (x, y)
    return "".join(parts)


@dataclass
class Frame:
    width: int
    height: int
    ox: int
    oy: int


def frame_for(grid: Grid) -> Frame:
    s = CONFIG["svg"]
    pad = s["pad_cells"] * s["pitch"]
    inner_w = grid.cols * s["pitch"] - (s["pitch"] - s["dot"])
    inner_h = grid.rows * s["pitch"] - (s["pitch"] - s["dot"])
    return Frame(inner_w + 2 * pad, inner_h + 2 * pad, pad, pad)


def svg_open(grid: Grid, variant: str, fr: Frame, animated: bool) -> list[str]:
    s = CONFIG["svg"]
    kind = "animated " if animated else ""
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fr.width} {fr.height}" width="{fr.width}" '
        f'height="{fr.height}" role="img" aria-labelledby="title desc">',
        '<title id="title">YEONSIK Jindo mascot</title>',
        f'<desc id="desc">The white Jindo dog from the YEONSIK app icon as a {kind}{grid.cols} x {grid.rows} '
        f'LED dot matrix ({variant}, {CONFIG["levels"] - 1} brightness levels).</desc>',
        f'<defs><pattern id="off" width="{s["pitch"]}" height="{s["pitch"]}" patternUnits="userSpaceOnUse" '
        f'x="{fr.ox}" y="{fr.oy}"><rect width="{s["dot"]}" height="{s["dot"]}" fill="{s["off"]}"/></pattern></defs>',
        f'<rect width="{fr.width}" height="{fr.height}" rx="{s["radius"]}" fill="{s["panel"]}"/>',
        f'<rect x="{fr.ox}" y="{fr.oy}" width="{fr.width - 2 * fr.ox}" height="{fr.height - 2 * fr.oy}" fill="url(#off)"/>',
    ]


def lit_cells(grid: Grid) -> dict[tuple[int, int], list[tuple[int, int]]]:
    groups: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for r in range(grid.rows):
        for c in range(grid.cols):
            if grid.level[r, c] > 0:
                groups.setdefault((int(grid.level[r, c]), int(grid.tint[r, c])), []).append((r, c))
    return groups


def static_svg(grid: Grid, variant: str) -> str:
    fr = frame_for(grid)
    out = svg_open(grid, variant, fr, animated=False)
    for (level, tint), cells in sorted(lit_cells(grid).items()):
        out.append(f'<path fill="{led_color(variant, level, tint)}" d="{dots_path(cells, fr.ox, fr.oy)}"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def grid_json(grid: Grid, variant: str) -> str:
    """The dot matrix as data, for the profile generator's combined LED board.

    levels: one base-36 digit per dot (0 = off). tints: one digit per dot. palette[tint][level] is
    the dot's colour, so the reader needs no colour maths of its own.
    """
    tints = CONFIG["hybrid"]["tints"] if variant == "hybrid" else 1
    data = {
        "$comment": "Generated by scripts/generate-mascot.py from assets/mascot/original.png; do not edit.",
        "variant": variant,
        "rows": grid.rows,
        "cols": grid.cols,
        "panel": CONFIG["svg"]["panel"],
        "off": CONFIG["svg"]["off"],
        "palette": [[led_color(variant, level, tint) for level in range(CONFIG["levels"])] for tint in range(tints)],
        "levels": ["".join(np.base_repr(int(v), 36).lower() for v in row) for row in grid.level],
        "tints": ["".join(str(int(v)) for v in row) for row in grid.tint],
    }
    lines = ["{"]
    items = list(data.items())
    for i, (key, value) in enumerate(items):
        comma = "," if i < len(items) - 1 else ""
        if isinstance(value, list):
            body = ",\n".join("    " + json.dumps(v) for v in value)
            lines.append(f'  "{key}": [\n{body}\n  ]{comma}')
        else:
            lines.append(f'  "{key}": {json.dumps(value)}{comma}')
    lines.append("}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- animation plan

@dataclass
class LitGroup:
    level: int
    tint: int
    start_level: int      # brightness shown from switch-on until the settle phase
    on_at: float
    cells: list[tuple[int, int]]


@dataclass
class NoiseGroup:
    level: int
    tint: int
    at: float
    cells: list[tuple[int, int]]


def plan_animation(grid: Grid) -> tuple[list[LitGroup], list[NoiseGroup]]:
    m = CONFIG["motion"]
    k = CONFIG["levels"] - 1
    rng = random.Random(CONFIG["seed"])
    step = m["step"]
    buckets: dict[tuple[int, int, int], list[tuple[int, int]]] = {}
    lit_rc = [(r, c) for r in range(grid.rows) for c in range(grid.cols) if grid.level[r, c] > 0]

    def front(r: int, c: int) -> float:  # left-to-right sweep, slightly tilted downward
        return 0.78 * c / max(grid.cols - 1, 1) + 0.22 * r / max(grid.rows - 1, 1)

    lo = min(front(r, c) for r, c in lit_rc)
    hi = max(front(r, c) for r, c in lit_rc)
    for r, c in lit_rc:
        level = int(grid.level[r, c])
        wave = (front(r, c) - lo) / max(hi - lo, 1e-6)   # 0..1 across the dog itself
        t = m["wave_from"] + m["wave_span"] * wave + m["wave_jitter"] * rng.random()
        t = min(t, m["settle_from"] - m["on_dur"])
        bucket = round((t - m["wave_from"]) / step)
        buckets.setdefault((level, int(grid.tint[r, c]), bucket), []).append((r, c))
    lit = []
    for (level, tint, bucket), cells in sorted(buckets.items()):
        start = max(1, round(k * rng.choice(m["start_levels"])))
        lit.append(LitGroup(level, tint, start, round(m["wave_from"] + bucket * step, 2), cells))

    noise = []
    total = int(grid.rows * grid.cols * m["noise_cells"])
    tints = CONFIG["hybrid"]["tints"]
    per_group = max(1, total // m["noise_groups"])
    for i in range(m["noise_groups"]):
        # Density rises toward the wave, then the board clears as the image settles.
        u = rng.random() ** 0.7
        at = round(m["noise_from"] + (m["noise_to"] - m["noise_from"] - m["noise_dur"]) * u, 2)
        cells = sorted({(int(rng.random() * grid.rows), int(rng.random() * grid.cols)) for _ in range(per_group)})
        level = max(1, round(k * (0.35 + 0.65 * rng.random())))
        tint = tints - 1 if rng.random() < 0.3 else 0
        noise.append(NoiseGroup(level, tint, at, cells))
    noise.sort(key=lambda g: (g.at, g.level, g.tint))
    return lit, noise


def animated_svg(grid: Grid, variant: str) -> str:
    m = CONFIG["motion"]
    fr = frame_for(grid)
    lit, noise = plan_animation(grid)
    out = svg_open(grid, variant, fr, animated=True)

    settle = m["settle_to"] - m["settle_from"]
    pairs = sorted({(g.level, g.start_level, g.tint) for g in lit})
    css = [
        "@keyframes on{0%{opacity:0}100%{opacity:1}}",
        "@keyframes nz{0%{opacity:0}20%{opacity:1}55%{opacity:1}100%{opacity:0}}",
        f".l{{animation-duration:{num(m['on_dur'])}s,{num(settle)}s;animation-timing-function:linear;"
        "animation-fill-mode:both}",
        f".n{{animation:nz {num(m['noise_dur'])}s linear both}}",
    ]
    for level, start, tint in pairs:
        name = f"c{level}_{start}_{tint}"
        css.append(f"@keyframes {name}{{0%{{fill:{led_color(variant, start, tint)}}}"
                   f"100%{{fill:{led_color(variant, level, tint)}}}}}")
        css.append(f".{name}{{animation-name:on,{name}}}")
    for at in sorted({g.on_at for g in lit}):
        css.append(f".t{round(at * 100)}{{animation-delay:{num(at)}s,{num(m['settle_from'])}s}}")
    for at in sorted({g.at for g in noise}):
        css.append(f".e{round(at * 100)}{{animation-delay:{num(at)}s}}")
    css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    out.insert(3, "<style>\n" + "\n".join(css) + "\n</style>")

    # Noise first, so a dot that lights for real covers a flicker at the same position.
    for g in noise:
        out.append(f'<path class="n e{round(g.at * 100)}" opacity="0" fill="{led_color(variant, g.level, g.tint)}" '
                   f'd="{dots_path(g.cells, fr.ox, fr.oy)}"/>')
    for g in lit:
        out.append(f'<path class="l c{g.level}_{g.start_level}_{g.tint} t{round(g.on_at * 100)}" '
                   f'fill="{led_color(variant, g.level, g.tint)}" d="{dots_path(g.cells, fr.ox, fr.oy)}"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- previews (raster)

def raster(grid: Grid, variant: str, scale: int, colors=None, panel=None) -> Image.Image:
    """Draw the dot matrix exactly as the SVG lays it out, `scale` pixels per SVG unit."""
    s = CONFIG["svg"]
    fr = frame_for(grid)
    img = Image.new("RGB", (fr.width * scale, fr.height * scale), panel or s["panel"])
    d = ImageDraw.Draw(img)
    for r in range(grid.rows):
        for c in range(grid.cols):
            color = colors[r][c] if colors else (
                led_color(variant, int(grid.level[r, c]), int(grid.tint[r, c])) if grid.level[r, c] else s["off"])
            x, y = (fr.ox + c * s["pitch"]) * scale, (fr.oy + r * s["pitch"]) * scale
            d.rectangle([x, y, x + s["dot"] * scale - 1, y + s["dot"] * scale - 1], fill=color)
    return img


def fit(img: Image.Image, height: int) -> Image.Image:
    return img.resize((round(img.width * height / img.height), height), Image.LANCZOS)


def label_font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def comparison(src: Source, grids: dict[tuple[str, int], Grid]) -> Image.Image:
    tile_h, gap, head = 360, 24, 44
    font, small = label_font(22), label_font(17)
    original = Image.open(SOURCE).convert("RGB").crop(src.box)
    tiles = {key: fit(raster(g, key[0], 4), tile_h) for key, g in grids.items()}
    variants = ["magenta", "white", "hybrid"]
    res = CONFIG["resolutions"]
    col_w = max(t.width for t in tiles.values())
    orig_tile = fit(original, tile_h)
    width = gap + orig_tile.width + gap + len(res) * (col_w + gap)
    height = gap + len(variants) * (head + tile_h + gap)
    sheet = Image.new("RGB", (width, height), "#0D1117")
    d = ImageDraw.Draw(sheet)
    sel = CONFIG["selected"]
    # Left column: the source and the two intermediate stages every variant is built from.
    separated = (src.rgb * src.mask[..., None] * 255).astype(np.uint8)
    luma = tone(src.rgb @ np.array([0.2126, 0.7152, 0.0722]), src.mask)
    stages = [("original", orig_tile),
              ("background removed", fit(Image.fromarray(separated), tile_h)),
              ("luminance + tone curve", fit(Image.fromarray((luma * 255).astype(np.uint8)).convert("RGB"), tile_h))]
    for i, variant in enumerate(variants):
        y = gap + i * (head + tile_h + gap)
        d.text((gap, y + 10), stages[i][0], fill="#8B949E", font=small)
        sheet.paste(stages[i][1], (gap, y + head))
        for j, rows in enumerate(res):
            g = grids[(variant, rows)]
            x = gap + orig_tile.width + gap + j * (col_w + gap)
            chosen = variant == sel["variant"] and rows == sel["rows"]
            text = f"{variant} · {g.cols} x {g.rows}" + ("  · selected" if chosen else "")
            d.text((x, y + 8), text, fill="#FF00FF" if chosen else "#E6EDF3", font=font)
            sheet.paste(tiles[(variant, rows)], (x, y + head))
    return sheet


def backgrounds(grid: Grid) -> Image.Image:
    """The selected matrix with a pure black panel and with GitHub's dark page colour."""
    variant = CONFIG["selected"]["variant"]
    gap, head, height = 24, 40, 520
    font = label_font(20)
    tiles = [(name, fit(raster(grid, variant, 4, panel=color), height))
             for name, color in (("panel #000000", "#000000"), ("panel #0D1117 (GitHub dark)", "#0D1117"),
                                 (f"panel {CONFIG['svg']['panel']} (used)", CONFIG["svg"]["panel"]))]
    sheet = Image.new("RGB", (gap + sum(t.width + gap for _, t in tiles), gap + head + height + gap), "#0D1117")
    d = ImageDraw.Draw(sheet)
    x = gap
    for name, tile in tiles:
        d.text((x, gap + 6), name, fill="#E6EDF3", font=font)
        sheet.paste(tile, (x, gap + head))
        x += tile.width + gap
    return sheet


def frame_colors(grid: Grid, variant: str, lit, noise, t: float):
    """Colour of every dot at time t, following the CSS timeline in animated_svg()."""
    m = CONFIG["motion"]
    off = hex_rgb(CONFIG["svg"]["off"])
    colors = [[off] * grid.cols for _ in range(grid.rows)]
    for g in noise:
        u = (t - g.at) / m["noise_dur"]
        if 0 <= u <= 1:
            a = u / 0.2 if u < 0.2 else (1.0 if u < 0.55 else (1 - u) / 0.45)
            col = hex_rgb(led_color(variant, g.level, g.tint))
            for r, c in g.cells:
                colors[r][c] = mix(off, col, a)
    for g in lit:
        if t < g.on_at:
            continue
        a = min(1.0, (t - g.on_at) / m["on_dur"])
        s = min(1.0, max(0.0, (t - m["settle_from"]) / (m["settle_to"] - m["settle_from"])))
        col = mix(hex_rgb(led_color(variant, g.start_level, g.tint)), hex_rgb(led_color(variant, g.level, g.tint)), s)
        for r, c in g.cells:
            colors[r][c] = mix(colors[r][c], col, a)
    return [[rgb_hex(c) for c in row] for row in colors]


def animation_gif(grid: Grid, variant: str, path: Path) -> None:
    lit, noise = plan_animation(grid)
    fps, end, hold = 20, 2.0, 1.5
    frames = []
    for i in range(int(end * fps) + 1):
        img = raster(grid, variant, 1, colors=frame_colors(grid, variant, lit, noise, i / fps))
        # An exact 2:1 box reduction keeps every dot identical (pitch 4 px) in the preview.
        frames.append(img.reduce(2))
    durations = [1000 // fps] * (len(frames) - 1) + [int(hold * 1000)]
    # One shared palette, taken from the brightest frames, keeps the GIF small and stable.
    probe = Image.new("RGB", (frames[-1].width * 2, frames[-1].height))
    probe.paste(frames[-1], (0, 0))
    probe.paste(frames[int(1.0 * fps)], (frames[-1].width, 0))
    palette = probe.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    pal = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=durations, loop=0, optimize=True)


# --------------------------------------------------------------------------- main

def build(src: Source) -> tuple[dict[Path, str], dict[tuple[str, int], Grid]]:
    grids: dict[tuple[str, int], Grid] = {}
    outputs: dict[Path, str] = {}
    for variant in ("magenta", "white", "hybrid"):
        for rows in CONFIG["resolutions"]:
            g = build_grid(src, rows, variant)
            grids[(variant, rows)] = g
            outputs[VARIANTS_DIR / f"dot-matrix-{variant}-{rows}.svg"] = static_svg(g, variant)
    sel = CONFIG["selected"]
    for variant in ("magenta", "white", "hybrid"):
        outputs[OUT / f"dot-matrix-{variant}.svg"] = outputs[VARIANTS_DIR / f"dot-matrix-{variant}-{sel['rows']}.svg"]
    chosen = grids[(sel["variant"], sel["rows"])]
    outputs[OUT / "dot-matrix-static.svg"] = static_svg(chosen, sel["variant"])
    outputs[OUT / "dot-matrix-animated.svg"] = animated_svg(chosen, sel["variant"])
    for rows in CONFIG["resolutions"]:
        outputs[OUT / f"led-grid-{rows}.json"] = grid_json(grids[(sel["variant"], rows)], sel["variant"])
    return outputs, grids


def validate(outputs: dict[Path, str]) -> list[str]:
    problems = []
    for path, text in outputs.items():
        if path.suffix == ".json":
            try:
                json.loads(text)
            except json.JSONDecodeError as error:
                problems.append(f"{path.relative_to(ROOT)}: invalid JSON ({error})")
            continue
        try:
            ElementTree.fromstring(text.encode("utf-8"))
        except ElementTree.ParseError as error:
            problems.append(f"{path.relative_to(ROOT)}: invalid XML ({error})")
        for banned in ("<script", "foreignObject", "href=\"http", "@import", "url(http", "<image"):
            if banned in text:
                problems.append(f"{path.relative_to(ROOT)}: contains {banned!r}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="verify the SVGs are current; write nothing")
    parser.add_argument("--previews", action="store_true", help="also write previews/ comparison PNG and GIF")
    args = parser.parse_args()
    try:
        src = load_source()
        outputs, grids = build(src)
    except MascotError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    problems = validate(outputs)
    if args.check:
        for path, text in outputs.items():
            current = path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.exists() else None
            if current != text:
                problems.append(f"{path.relative_to(ROOT)} is out of date; run scripts/generate-mascot.py")
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        if not problems:
            print(f"ok: {len(outputs)} mascot outputs are current and valid")
        return 1 if problems else 0
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 1
    VARIANTS_DIR.mkdir(parents=True, exist_ok=True)
    for path, text in outputs.items():
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"wrote {path.relative_to(ROOT)} ({len(text.encode('utf-8')) / 1024:.1f} KiB)")
    if args.previews:
        PREVIEWS.mkdir(exist_ok=True)
        comparison(src, grids).save(PREVIEWS / "mascot-comparison.png", optimize=True)
        backgrounds(grids[(CONFIG["selected"]["variant"], CONFIG["selected"]["rows"])]).save(
            PREVIEWS / "mascot-backgrounds.png", optimize=True)
        sel = CONFIG["selected"]
        animation_gif(grids[(sel["variant"], sel["rows"])], sel["variant"], PREVIEWS / "animation-preview.gif")
        for name in ("mascot-comparison.png", "mascot-backgrounds.png", "animation-preview.gif"):
            p = PREVIEWS / name
            print(f"wrote {p.relative_to(ROOT)} ({p.stat().st_size / 1024:.1f} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
