#!/usr/bin/env python3
"""Generate the YEONSIK profile assets and README blocks from data/.

    python scripts/generate-profile.py           # write assets/*.svg and README.md blocks
    python scripts/generate-profile.py --check   # fail if any output is stale or invalid

Inputs (the only files you edit):
    data/profile.json     products, integrations, terminal lines, design tokens, motion timing
    data/pixel-font.json  LED bitmap font for the logo

The hero's LED board is one grid of dots: the Jindo mascot on the left, the logo on the right.
The mascot's dots come from assets/mascot/led-grid-<rows>.json, which scripts/generate-mascot.py
makes from the original image; this script only reads the file named in profile.json.

The output depends only on these inputs: no network, no clock, no external fonts. The mascot's
flicker uses a seeded generator, so the same inputs give byte-identical files. Standard library
only (Python 3.9+).
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ASSETS = ROOT / "assets"
README = ROOT / "README.md"

MONO = ("ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',"
        "'DejaVu Sans Mono',monospace")
CHAR_EM = 0.6  # monospace advance; every text run is pinned to it with textLength


class ProfileError(Exception):
    pass


# --------------------------------------------------------------------------- inputs

@dataclass
class Mascot:
    rows: int
    cols: int
    level: list[list[int]]      # 0 = off
    tint: list[list[int]]
    palette: list[list[str]]    # palette[tint][level]
    panel: str
    off: str


def load_mascot(rel: str) -> Mascot:
    path = ROOT / rel
    if not path.is_file():
        raise ProfileError(f"profile.json mascot.grid {rel!r} does not exist; run scripts/generate-mascot.py")
    data = json.loads(path.read_text(encoding="utf-8"))
    rows, cols, palette = data["rows"], data["cols"], data["palette"]
    try:
        level = [[int(ch, 36) for ch in line] for line in data["levels"]]
        tint = [[int(ch) for ch in line] for line in data["tints"]]
    except ValueError as error:
        raise ProfileError(f"{rel}: bad dot value ({error})") from None
    if len(level) != rows or len(tint) != rows or any(len(line) != cols for line in level + tint):
        raise ProfileError(f"{rel}: dot rows do not match {cols} x {rows}")
    if (any(len(p) != len(palette[0]) for p in palette) or max(map(max, level)) >= len(palette[0])
            or max(map(max, tint)) >= len(palette)):
        raise ProfileError(f"{rel}: a dot has no colour in the palette")
    return Mascot(rows, cols, level, tint, palette, data["panel"], data["off"])


def load_inputs() -> tuple[dict, dict, Mascot]:
    profile = json.loads((DATA / "profile.json").read_text(encoding="utf-8"))
    font = json.loads((DATA / "pixel-font.json").read_text(encoding="utf-8"))
    for ch, rows in font["display"]["glyphs"].items():
        if len(rows) != font["display"]["height"] or len({len(r) for r in rows}) != 1:
            raise ProfileError(f"pixel-font.json: glyph {ch!r} has inconsistent size")
    return profile, font, load_mascot(profile["mascot"]["grid"])


# --------------------------------------------------------------------------- helpers

def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def num(value: float) -> str:
    """Compact, deterministic number formatting for SVG attributes and CSS."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    if text.startswith("0."):
        text = text[1:]
    elif text.startswith("-0."):
        text = "-" + text[2:]
    return "0" if text in ("", "-0") else text


def secs(value: float) -> str:
    return num(round(value, 2)) + "s"


def repo_url(repo: str) -> str:
    return f"https://github.com/{repo}"


# --------------------------------------------------------------------------- LED board

def led_text(text: str, font: dict, scale: int = 1) -> tuple[set[tuple[int, int]], int, int]:
    """Rasterise `text`; every font pixel becomes a scale x scale block of LED cells."""
    cells: set[tuple[int, int]] = set()
    x = 0
    glyphs = font["glyphs"]
    for ch in text:
        if ch == " " and " " not in glyphs:
            x += font["word_spacing"]
            continue
        if ch not in glyphs:
            raise ProfileError(f"pixel-font.json has no glyph for {ch!r} (needed by {text!r})")
        rows = glyphs[ch]
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                if value == "#":
                    cells.update(((x + c) * scale + dx, r * scale + dy) for dy in range(scale) for dx in range(scale))
        x += len(rows[0]) + font["letter_spacing"]
    return cells, (x - font["letter_spacing"]) * scale, font["height"] * scale


@dataclass
class Board:
    """One grid of LED cells: the mascot on the left, the logo on the right."""
    cols: int
    rows: int
    mascot: Mascot
    mx: int                                         # board cell of the mascot grid's top-left dot
    my: int
    logo: set[tuple[int, int]] = field(default_factory=set)   # (col, row) on the board
    logo_x: int = 0
    logo_w: int = 0


def compose_board(profile: dict, font: dict, mascot: Mascot) -> Board:
    spec = profile["design"]["board"]
    margin, gap = spec["margin"], spec["gap"]
    logo, lw, lh = led_text(profile["identity"]["brand"], font["display"], spec["logo_scale"])
    if lh > mascot.rows:
        raise ProfileError("the logo is taller than the mascot; lower design.board.logo_scale")
    # The mascot's crop leaves a few dark columns left of the dog. Mirror them right of the logo so
    # the dog and the logo sit equally far from the board's left and right edges.
    lit_cols = [c for c in range(mascot.cols) if any(mascot.level[r][c] for r in range(mascot.rows))]
    slack = lit_cols[0] if lit_cols else 0
    rows = mascot.rows + 2 * margin
    logo_x = margin + mascot.cols + gap
    top = (rows - lh) // 2
    return Board(logo_x + lw + margin + slack, rows, mascot, margin, margin,
                 {(logo_x + c, top + r) for (c, r) in logo}, logo_x, lw)


@dataclass
class LitGroup:
    level: int
    tint: int
    start: int            # brightness shown from switch-on until the settle phase
    on_at: float
    cells: list[tuple[int, int]]


@dataclass
class NoiseGroup:
    level: int
    tint: int
    at: float
    cells: list[tuple[int, int]]


def mascot_plan(profile: dict, board: Board) -> tuple[list[LitGroup], list[NoiseGroup]]:
    """Random flicker, a tilted left-to-right wave with jitter, then every dot eases to its own value.

    The flicker stays inside the mascot's part of the board, so the logo side is dark until the
    logo sweep. Seeded, so the plan is the same on every run.
    """
    m = profile["design"]["motion"]["mascot"]
    ms = board.mascot
    k = len(ms.palette[0]) - 1
    rng = random.Random(m["seed"])
    lit_rc = [(r, c) for r in range(ms.rows) for c in range(ms.cols) if ms.level[r][c] > 0]

    def front(r: int, c: int) -> float:
        return 0.78 * c / max(ms.cols - 1, 1) + 0.22 * r / max(ms.rows - 1, 1)

    lo = min(front(r, c) for r, c in lit_rc)
    hi = max(front(r, c) for r, c in lit_rc)
    buckets: dict[tuple[int, int, int], list[tuple[int, int]]] = {}
    for r, c in lit_rc:
        wave = (front(r, c) - lo) / max(hi - lo, 1e-6)
        t = m["wave_from"] + m["wave_span"] * wave + m["wave_jitter"] * rng.random()
        t = min(t, m["settle_from"] - m["on_dur"])
        bucket = round((t - m["wave_from"]) / m["step"])
        buckets.setdefault((ms.level[r][c], ms.tint[r][c], bucket), []).append((board.mx + c, board.my + r))
    lit = []
    for (level, tint, bucket), cells in sorted(buckets.items()):
        start = max(1, round(k * rng.choice(m["start_levels"])))
        lit.append(LitGroup(level, tint, start, round(m["wave_from"] + bucket * m["step"], 2), cells))

    noise = []
    per_group = max(1, int(ms.rows * ms.cols * m["noise_cells"]) // m["noise_groups"])
    for _ in range(m["noise_groups"]):
        # Density rises toward the wave, then the panel clears as the image settles.
        at = round(m["noise_from"] + (m["noise_to"] - m["noise_from"] - m["noise_dur"]) * rng.random() ** 0.7, 2)
        cells = sorted({(board.mx + int(rng.random() * ms.cols), board.my + int(rng.random() * ms.rows))
                        for _ in range(per_group)})
        level = max(1, round(k * (0.35 + 0.65 * rng.random())))
        tint = len(ms.palette) - 1 if rng.random() < 0.3 else 0
        noise.append(NoiseGroup(level, tint, at, cells))
    noise.sort(key=lambda g: (g.at, g.level, g.tint))
    return lit, noise


def logo_delays(profile: dict, board: Board) -> dict[tuple[int, int], float]:
    """One left-to-right pass over the logo, after the mascot has appeared."""
    m = profile["design"]["motion"]
    span = max(board.logo_w - 1, 1)
    return {(c, r): m["logo_sweep_start"] + m["logo_sweep_span"] * (c - board.logo_x) / span for (c, r) in board.logo}


def dots_path(cells, pitch: int, dot: int, ox: int, oy: int) -> str:
    """One square sub-path per dot, in reading order, with relative moves to keep files small."""
    parts, prev = [], None
    for c, r in sorted(cells, key=lambda p: (p[1], p[0])):
        x, y = ox + c * pitch, oy + r * pitch
        parts.append(f"M{x} {y}" if prev is None else f"m{x - prev[0]} {y - prev[1]}")
        parts.append(f"h{dot}v{dot}h-{dot}z")
        prev = (x, y)
    return "".join(parts)


# --------------------------------------------------------------------------- terminal

@dataclass
class Seg:
    text: str
    style: str
    col: int


@dataclass
class Row:
    kind: str  # "cmd" or "out"
    segs: list[Seg]


def seg_row(parts: list[list[str]]) -> list[Seg]:
    segs, col = [], 0
    for text, style in parts:
        lead = len(text) - len(text.lstrip(" "))
        body = text.strip(" ")
        if body:
            segs.append(Seg(body, style, col + lead))
        col += len(text)
    return segs


def terminal_rows(profile: dict, max_cols: int, layout: str) -> list[Row]:
    rows: list[Row] = []
    for block in profile["terminal"]["blocks"]:
        rows.append(Row("cmd", [Seg("$", "prompt", 0), Seg(block["cmd"], "cmd", 2)]))
        for parts in block.get("out", []):
            rows.append(Row("out", seg_row(parts)))
    for row in rows:
        end = max(s.col + len(s.text) for s in row.segs)
        if end > max_cols:
            text = " ".join(s.text for s in row.segs)
            raise ProfileError(f"{layout} terminal line is {end} columns (max {max_cols}): {text!r}")
    return rows


def terminal_timeline(profile: dict, rows: list[Row]) -> tuple[list[list[tuple[float, float]]], float]:
    """Return per-segment (delay, duration) and the time the final prompt appears.

    A command shows its prompt, then types; an output line prints in one step.
    """
    m = profile["design"]["motion"]
    t = m["first_line_at"]
    plan = []
    for row in rows:
        if row.kind == "cmd":
            dur = min(m["type_max"], m["type_char"] * len(row.segs[1].text))
            plan.append([(t, 0.08), (t + 0.04, dur)])
            t += 0.04 + dur + 0.08
        else:
            plan.append([(t, 0.08)] * len(row.segs))
            t += m["line_step"]
    return plan, t


# --------------------------------------------------------------------------- hero SVG

STYLE_COLORS = {"prompt": "accent_text", "cmd": "text", "out": "text", "dim": "muted", "name": "accent_text",
                "accent": "accent_text"}


def terminal_summary(profile: dict) -> str:
    lines = []
    for block in profile["terminal"]["blocks"]:
        for parts in block.get("out", []):
            lines.append("".join(text for text, _style in parts).strip())
    return "; ".join(lines)


def hero_summary(profile: dict) -> str:
    brand = profile["identity"]["brand"]
    return (f"the white Jindo mascot and the {brand} logo lighting up on one LED dot-matrix board, "
            f"followed by a short terminal log: {terminal_summary(profile)}")


def scale_text(value: float) -> str:
    return f"{value:.5f}".rstrip("0").rstrip(".")


def board_svg(profile: dict, board: Board, animated: bool, lit, noise, logo_at) -> tuple[list[str], int, int]:
    """The LED board in its own units (cell pitch and dot size from design.board).

    Returns the elements and the panel's width and height; hero_svg() scales them to the layout.
    The board is dark in both colour schemes: the mascot is a white dog.
    """
    spec = profile["design"]["board"]
    ms = board.mascot
    pitch, dot, pp = spec["pitch"], spec["dot"], spec["panel_pad"]
    grid_w, grid_h = board.cols * pitch - (pitch - dot), board.rows * pitch - (pitch - dot)
    panel_w, panel_h = grid_w + 2 * pp, grid_h + 2 * pp
    out = []
    a = out.append
    a(f'<defs><pattern id="led" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse" x="{pp}" y="{pp}">'
      f'<rect width="{dot}" height="{dot}" fill="{ms.off}"/></pattern></defs>')
    a(f'<rect class="frame" width="{panel_w}" height="{panel_h}" rx="{spec["radius"]}" fill="{ms.panel}"/>')
    a(f'<rect class="grid" x="{pp}" y="{pp}" width="{grid_w}" height="{grid_h}" fill="url(#led)"/>')

    def path(cells, color: str, attrs: str = "") -> None:
        a(f'<path{attrs} fill="{color}" d="{dots_path(cells, pitch, dot, pp, pp)}"/>')

    if animated:
        # Flicker first, so a dot that lights for real covers a flicker at the same position.
        for g in noise:
            path(g.cells, ms.palette[g.tint][g.level], f' class="n e{round(g.at * 100)}" opacity="0"')
        for g in lit:
            path(g.cells, ms.palette[g.tint][g.level], f' class="l k{g.level}_{g.start}_{g.tint} t{round(g.on_at * 100)}"')
        by_delay: dict[int, list[tuple[int, int]]] = {}
        for cell, at in logo_at.items():
            by_delay.setdefault(round(at * 100), []).append(cell)
        for d in sorted(by_delay):
            path(by_delay[d], spec["logo"], f' class="f d{d}"')
    else:
        by_color: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for r in range(ms.rows):
            for c in range(ms.cols):
                if ms.level[r][c]:
                    by_color.setdefault((ms.level[r][c], ms.tint[r][c]), []).append((board.mx + c, board.my + r))
        for (level, tint), cells in sorted(by_color.items()):
            path(cells, ms.palette[tint][level])
        path(board.logo, spec["logo"])
    return out, panel_w, panel_h


def hero_svg(profile: dict, board: Board, theme_name: str, layout_name: str, animated: bool) -> str:
    theme = profile["design"]["themes"][theme_name]
    lay = profile["design"]["layouts"][layout_name]
    W, pad, ipad = lay["width"], lay["pad"], lay["inner_pad"]
    fs, lh = lay["font_size"], lay["line_height"]
    charw = fs * CHAR_EM

    lit, noise = mascot_plan(profile, board) if animated else ([], [])
    logo_at = logo_delays(profile, board)
    board_parts, bw, bh = board_svg(profile, board, animated, lit, noise, logo_at)
    panel_w = W - 2 * pad
    scale = panel_w / bw
    panel_h = bh * scale

    text_x = pad + ipad + 8
    rows = terminal_rows(profile, int((W - 2 * text_x) / charw), layout_name)
    plan, end_t = terminal_timeline(profile, rows)
    term_y = pad + panel_h + ipad
    top = ipad + 4
    first_base = term_y + top + lh * 0.5 + fs * 0.35
    term_h = 2 * top + (len(rows) + 1) * lh
    H = math.ceil(term_y + term_h + pad)

    out = []
    a = out.append
    brand = profile["identity"]["brand"]
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'role="img" aria-labelledby="title desc" xml:space="preserve">')
    a(f'<title id="title">{esc(brand)}</title>')
    a(f'<desc id="desc">{esc(brand)}: {esc(hero_summary(profile))}.</desc>')

    if animated:
        a("<style>")
        a(css(profile, board, lit, noise, logo_at, plan, rows, end_t))
        a("</style>")

    # LED board, drawn in its own units and scaled to the layout width
    a(f'<g transform="translate({pad} {pad}) scale({scale_text(scale)})">')
    out.extend(board_parts)
    a("</g>")

    # terminal
    a(f'<rect class="term" x="{pad + .5}" y="{term_y + .5}" width="{panel_w - 1}" height="{term_h - 1}" rx="8" '
      f'fill="{theme["surface"]}" stroke="{theme["border"]}"/>')
    a(f'<g font-family="{MONO}" font-size="{fs}">')
    for i, row in enumerate(rows):
        y = num(first_base + i * lh)
        for j, seg in enumerate(row.segs):
            delay, _dur = plan[i][j]
            color = theme[STYLE_COLORS[seg.style]]
            weight = ' font-weight="700"' if seg.style == "name" else ""
            attrs = ""
            if animated:
                attrs = f' id="c{i}"' if row.kind == "cmd" and j == 1 else f' class="p d{round(delay * 100)}"'
            x = text_x + seg.col * charw
            a(f'<text x="{num(x)}" y="{y}" fill="{color}"{weight} textLength="{num(len(seg.text) * charw)}" '
              f'lengthAdjust="spacing"{attrs}>{esc(seg.text)}</text>')
    # final prompt and cursor
    y = first_base + len(rows) * lh
    cur_attr = f' class="p d{round(end_t * 100)}"' if animated else ""
    a(f'<text x="{num(text_x)}" y="{num(y)}" fill="{theme["accent_text"]}" textLength="{num(charw)}" '
      f'lengthAdjust="spacing"{cur_attr}>$</text>')
    a(f'<rect id="cur" x="{num(text_x + 2 * charw)}" y="{num(y - fs * .82)}" width="{num(charw)}" '
      f'height="{num(fs * 1.0)}" fill="{theme["primary"]}"/>')
    a("</g>")
    a("</svg>")
    return "\n".join(out) + "\n"


def css(profile: dict, board: Board, lit: list[LitGroup], noise: list[NoiseGroup], logo_at: dict, plan,
        rows: list[Row], end_t: float) -> str:
    m = profile["design"]["motion"]
    mm = m["mascot"]
    palette = board.mascot.palette
    rules = [
        "@keyframes in{0%{opacity:0}100%{opacity:1}}",
        "@keyframes nz{0%{opacity:0}20%{opacity:1}55%{opacity:1}100%{opacity:0}}",
        "@keyframes ty{0%{opacity:0;clip-path:inset(0 100% 0 0)}1%{opacity:1}100%{opacity:1;clip-path:inset(0 0 0 0)}}",
        "@keyframes blink{0%,55%{opacity:1}56%,100%{opacity:0}}",
        f".frame,.grid{{animation:in {secs(m['power_on'])} ease-out both}}",
        f".n{{animation:nz {secs(mm['noise_dur'])} linear both}}",
        f".l{{animation-duration:{secs(mm['on_dur'])},{secs(mm['settle_to'] - mm['settle_from'])};"
        "animation-timing-function:linear;animation-fill-mode:both}",
        f".f{{animation:in {secs(m['cell_fade'])} linear both}}",
        f".term{{animation:in .25s ease-out {secs(m['terminal_at'])} both}}",
        ".p{animation:in .08s steps(2,start) both}",
    ]
    # Mascot: each group switches on at its start brightness, then eases to its final colour.
    for level, start, tint in sorted({(g.level, g.start, g.tint) for g in lit}):
        name = f"k{level}_{start}_{tint}"
        rules.append(f"@keyframes {name}{{0%{{fill:{palette[tint][start]}}}100%{{fill:{palette[tint][level]}}}}}")
        rules.append(f".{name}{{animation-name:in,{name}}}")
    for at in sorted({g.on_at for g in lit}):
        rules.append(f".t{round(at * 100)}{{animation-delay:{secs(at)},{secs(mm['settle_from'])}}}")
    for at in sorted({g.at for g in noise}):
        rules.append(f".e{round(at * 100)}{{animation-delay:{secs(at)}}}")
    for i, row in enumerate(rows):
        if row.kind == "cmd":
            delay, dur = plan[i][1]
            n = len(row.segs[1].text)
            rules.append(f"#c{i}{{animation:ty {secs(max(dur, .05))} steps({n},start) {secs(delay)} both}}")
    rules.append(f"#cur{{animation:in .01s linear {secs(end_t)} both,blink 1.1s steps(1,end) {secs(end_t + .5)} infinite}}")
    used = {round(d * 100) for d in logo_at.values()}
    for i, row in enumerate(rows):
        for j, (delay, _dur) in enumerate(plan[i]):
            if not (row.kind == "cmd" and j == 1):
                used.add(round(delay * 100))
    used.add(round(end_t * 100))
    rules += [f".d{d}{{animation-delay:{secs(d / 100)}}}" for d in sorted(used)]
    rules.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return "\n".join(rules)


# --------------------------------------------------------------------------- ecosystem diagram

def ecosystem_svg(profile: dict, theme_name: str) -> str:
    t = profile["design"]["themes"][theme_name]
    eco = profile["ecosystem"]
    products = {p["id"]: p for p in eco["products"]}
    tools = {p["id"]: p for p in profile["connected"]}
    every = {**products, **tools}
    slots = profile["design"]["diagram"]["slots"]
    W, H = 760, 500
    cw, ch = 220, 112
    col_x = {0: 32, 1: 508}
    row_y = {0: 88, 1: 330}
    frame = (16, 44, W - 32, 196)

    def box(pid):
        c, r = slots[pid]
        return col_x[c], row_y[r], cw, ch

    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
      f'aria-labelledby="title desc">')
    a(f'<title id="title">{esc(eco["name"])} ecosystem map</title>')
    rel = "; ".join(f'{i["from"]} to {i["to"]}: {i["label"]}' for i in profile["integrations"])
    a(f'<desc id="desc">{esc(eco["name"])} {esc(eco["label"])} contains {esc(", ".join(products))}. '
      f'Independent connected tools: {esc(", ".join(tools))}. Data contracts: {esc(rel)}.</desc>')
    a("<defs>")
    a(f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
      f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{t["accent_text"]}"/></marker>')
    a("</defs>")
    a(f'<g font-family="{MONO}">')
    # SOMA membership frame
    fx, fy, fw, fh = frame
    a(f'<rect x="{fx + .5}" y="{fy + .5}" width="{fw - 1}" height="{fh - 1}" rx="10" fill="{t["surface"]}" '
      f'stroke="{t["primary"]}" stroke-width="1.5"/>')
    a(f'<text x="{fx}" y="{fy - 14}" font-size="22" font-weight="700" fill="{t["accent_text"]}">{esc(eco["name"])}'
      f'<tspan font-weight="400" fill="{t["muted"]}"> · {esc(eco["label"])}</tspan></text>')
    a(f'<text x="{col_x[0]}" y="{row_y[1] - 12}" font-size="15" fill="{t["muted"]}">independent tools</text>')

    # edges (drawn before cards)
    routes = profile["design"]["diagram"]["routes"]
    for edge in profile["integrations"]:
        key = f'{edge["from"]}->{edge["to"]}'
        route = routes[key]
        pts = route["points"]
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        a(f'<path d="{d}" fill="none" stroke="{t["accent_text"]}" stroke-width="2" stroke-dasharray="7 6" '
          f'marker-end="url(#arrow)"/>')
        lx, ly, anchor = route["label"]
        a(f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="16" fill="{t["text"]}">{esc(edge["label"])}</text>')

    for pid, item in every.items():
        x, y, w, h = box(pid)
        pending = item.get("membership", {}).get("status") == "pending"
        dash = ' stroke-dasharray="6 5"' if pending else ""
        a(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="6" fill="{t["bg"]}" '
          f'stroke="{t["border"] if pid in tools else t["text"]}" stroke-width="1.5"{dash}/>')
        a(f'<text x="{x + 18}" y="{y + 40}" font-size="28" font-weight="700" fill="{t["text"]}">{esc(item["brand"])}</text>')
        a(f'<text x="{x + 18}" y="{y + 68}" font-size="17" fill="{t["muted"]}">{esc(item["category"])}</text>')
        a(f'<text x="{x + 18}" y="{y + 94}" font-size="17" fill="{t["text"]}">{esc(" · ".join(item["platforms"]))}</text>')
        if pending:
            a(f'<text x="{x + w}" y="{y - 10}" text-anchor="end" font-size="14" fill="{t["accent_text"]}">'
              f'rebrand in review</text>')

    # legend
    ly = H - 22
    a(f'<rect x="32" y="{ly - 12}" width="26" height="14" rx="3" fill="none" stroke="{t["text"]}" stroke-width="1.5"/>')
    a(f'<text x="66" y="{ly}" font-size="15" fill="{t["muted"]}">SOMA product</text>')
    a(f'<rect x="218" y="{ly - 12}" width="26" height="14" rx="3" fill="none" stroke="{t["text"]}" '
      f'stroke-width="1.5" stroke-dasharray="4 3"/>')
    a(f'<text x="252" y="{ly}" font-size="15" fill="{t["muted"]}">membership in review</text>')
    a(f'<path d="M478 {ly - 5}H516" stroke="{t["accent_text"]}" stroke-width="2" stroke-dasharray="7 6" '
      f'marker-end="url(#arrow)"/>')
    a(f'<text x="528" y="{ly}" font-size="15" fill="{t["muted"]}">data contract</text>')
    a("</g></svg>")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- README blocks

def readme_blocks(profile: dict) -> dict[str, str]:
    idt, eco = profile["identity"], profile["ecosystem"]
    hero_alt = f'{idt["brand"]}: {hero_summary(profile)}'
    eco_alt = (f'{eco["name"]} ecosystem map: {", ".join(p["brand"] for p in eco["products"])} inside '
               f'{eco["name"]}; {", ".join(p["brand"] for p in profile["connected"])} connect through data contracts')
    links = " · ".join(f'<a href="{repo_url(p["repo"])}">{esc(p["brand"])}</a>'
                       for p in eco["products"] + profile["connected"])
    return {
        "hero": "\n".join([
            "<picture>",
            '  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="./assets/hero-mobile-dark.svg">',
            '  <source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="./assets/hero-mobile-light.svg">',
            '  <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg">',
            '  <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg">',
            f'  <img src="./assets/hero-static.svg" width="100%" alt="{esc(hero_alt)}">',
            "</picture>",
        ]),
        "ecosystem": "\n".join([
            "<picture>",
            '  <source media="(prefers-color-scheme: dark)" srcset="./assets/ecosystem-dark.svg">',
            '  <source media="(prefers-color-scheme: light)" srcset="./assets/ecosystem-light.svg">',
            f'  <img src="./assets/ecosystem-dark.svg" width="100%" alt="{esc(eco_alt)}">',
            "</picture>",
            "",
            f'<p align="center"><sub>{links}</sub></p>',
        ]),
    }


def fill_readme(text: str, blocks: dict[str, str]) -> str:
    stale = sorted(set(re.findall(r"<!-- profile:([\w-]+):start -->", text)) - set(blocks))
    if stale:
        raise ProfileError(f"README.md has profile markers this script no longer fills: {', '.join(stale)}")
    for name, body in blocks.items():
        pattern = re.compile(rf"(<!-- profile:{name}:start -->\n)(.*?)(<!-- profile:{name}:end -->)", re.S)
        if not pattern.search(text):
            raise ProfileError(f"README.md is missing the profile:{name} markers")
        text = pattern.sub(lambda mt: mt.group(1) + body + "\n" + mt.group(3), text)
    return text


# --------------------------------------------------------------------------- main

def build() -> dict[Path, str]:
    profile, font, mascot = load_inputs()
    board = compose_board(profile, font, mascot)
    outputs = {}
    for layout, prefix in (("desktop", "hero"), ("mobile", "hero-mobile")):
        for theme in ("dark", "light"):
            outputs[ASSETS / f"{prefix}-{theme}.svg"] = hero_svg(profile, board, theme, layout, True)
    outputs[ASSETS / "hero-static.svg"] = hero_svg(profile, board, "dark", "desktop", False)
    for theme in ("dark", "light"):
        outputs[ASSETS / f"ecosystem-{theme}.svg"] = ecosystem_svg(profile, theme)
    readme = README.read_text(encoding="utf-8").replace("\r\n", "\n")
    outputs[README] = fill_readme(readme, readme_blocks(profile))
    return outputs


def validate(outputs: dict[Path, str]) -> list[str]:
    problems = []
    for path, text in outputs.items():
        if path.suffix == ".svg":
            try:
                ElementTree.fromstring(text.encode("utf-8"))
            except ElementTree.ParseError as error:
                problems.append(f"{path.relative_to(ROOT)}: invalid XML ({error})")
            for banned in ("<script", "foreignObject", "href=\"http", "@import", "url(http"):
                if banned in text:
                    problems.append(f"{path.relative_to(ROOT)}: contains {banned!r}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="verify outputs are current; write nothing")
    args = parser.parse_args()
    try:
        outputs = build()
    except ProfileError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    problems = validate(outputs)
    if args.check:
        for path, text in outputs.items():
            current = path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.exists() else None
            if current != text:
                problems.append(f"{path.relative_to(ROOT)} is out of date; run scripts/generate-profile.py")
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        if not problems:
            print(f"ok: {len(outputs)} outputs are current and valid")
        return 1 if problems else 0
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 1
    ASSETS.mkdir(exist_ok=True)
    for path, text in outputs.items():
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"wrote {path.relative_to(ROOT)} ({len(text.encode('utf-8')) / 1024:.1f} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
