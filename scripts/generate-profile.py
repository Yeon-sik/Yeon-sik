#!/usr/bin/env python3
"""Generate the YEONSIK profile assets and README blocks from data/.

    python scripts/generate-profile.py           # write assets/*.svg and README.md blocks
    python scripts/generate-profile.py --check   # fail if any output is stale or invalid

Inputs (the only files you edit):
    data/profile.json     products, integrations, stack, copy, design tokens, motion timing
    data/pixel-font.json  LED bitmap fonts
    data/mascot.txt       Jindo mascot pixel map

The output depends only on these inputs: no network, no clock, no external fonts.
Randomness comes from a seeded generator, so the same inputs give byte-identical files.
Standard library only (Python 3.9+).
"""
from __future__ import annotations

import argparse
import json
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
MASCOT_KEYS = set(".KWSPMN")


class ProfileError(Exception):
    pass


# --------------------------------------------------------------------------- inputs

def load_inputs() -> tuple[dict, dict, list[str]]:
    profile = json.loads((DATA / "profile.json").read_text(encoding="utf-8"))
    font = json.loads((DATA / "pixel-font.json").read_text(encoding="utf-8"))
    mascot = parse_mascot((DATA / "mascot.txt").read_text(encoding="utf-8"))
    for name in ("display", "small"):
        for ch, rows in font[name]["glyphs"].items():
            if len(rows) != font[name]["height"] or len({len(r) for r in rows}) != 1:
                raise ProfileError(f"pixel-font.json: glyph {ch!r} in {name} has inconsistent size")
    return profile, font, mascot


def parse_mascot(text: str) -> list[str]:
    rows = [line.rstrip() for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if not rows or len({len(r) for r in rows}) != 1:
        raise ProfileError("mascot.txt: every pixel row must have the same width")
    bad = set("".join(rows)) - MASCOT_KEYS
    if bad:
        raise ProfileError(f"mascot.txt: unknown palette keys {sorted(bad)}")
    return rows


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

def led_text(text: str, font: dict) -> tuple[set[tuple[int, int]], int, int]:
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
                    cells.add((x + c, r))
        x += len(rows[0]) + font["letter_spacing"]
    return cells, x - font["letter_spacing"], font["height"]


@dataclass
class Board:
    cols: int
    rows: int
    cells: dict[tuple[int, int], str] = field(default_factory=dict)  # (col,row) -> paint key


def compose_board(profile: dict, font: dict, mascot: list[str]) -> Board:
    spec = profile["design"]["board"]
    board = Board(spec["cols"], spec["rows"])
    mh, mw = len(mascot), len(mascot[0])
    if mh > board.rows:
        raise ProfileError("mascot is taller than the board")
    mx, my = 3, board.rows - mh  # the dog rises from the bottom edge of the display
    for r, row in enumerate(mascot):
        for c, key in enumerate(row):
            if key != ".":
                board.cells[(mx + c, my + r)] = "m:" + key

    logo, lw, lh = led_text(profile["identity"]["brand"], font["display"])
    tag, tw, th = led_text(profile["identity"]["led_tagline"], font["small"])
    gap = 5
    region_left, region_right = mx + mw + 6, board.cols - 3
    block_w = max(lw, tw)
    if block_w > region_right - region_left:
        raise ProfileError("logo or LED tagline is too wide for the board; shorten it or widen design.board.cols")
    left = region_left + (region_right - region_left - block_w) // 2
    top = (board.rows - (lh + gap + th)) // 2
    for (c, r) in logo:
        board.cells[(left + c, top + r)] = "logo"
    for (c, r) in tag:
        board.cells[(left + c, top + lh + gap + r)] = "tagline"
    return board


def paint_color(key: str, theme: dict) -> str | None:
    if key.startswith("m:"):
        return theme["mascot"][key[2:]]
    return theme[key]


@dataclass
class Motion:
    final: dict[tuple[int, int], tuple[float, int]]  # cell -> (delay, offset class)
    offsets: list[tuple[int, int]]                     # offset class -> (dx, dy) in cells
    noise: list[tuple[int, int, str, float]]           # col, row, paint key, delay


def plan_motion(profile: dict, board: Board) -> Motion:
    spec, m = profile["design"]["board"], profile["design"]["motion"]
    seed = spec["seed"]
    rng_offsets = random.Random(seed)
    offsets = []
    while len(offsets) < spec["offset_classes"]:
        dx = round(-15 + rng_offsets.random() * 19)   # mostly from the left: the sweep direction
        dy = round(-7 + rng_offsets.random() * 14)
        if (dx, dy) != (0, 0):
            offsets.append((dx, dy))

    def sweep(c: int, r: int) -> float:  # 0..1 column sweep with a slight diagonal
        return 0.82 * c / (board.cols - 1) + 0.18 * r / (board.rows - 1)

    rng_final = random.Random(seed + 1)
    final = {}
    for (c, r) in sorted(board.cells, key=lambda p: (p[1], p[0])):
        delay = m["settle_start"] + sweep(c, r) * m["settle_span"] + rng_final.random() * m["settle_jitter"]
        final[(c, r)] = (delay, int(rng_final.random() * len(offsets)))

    rng_noise = random.Random(seed + 2)
    noise = []
    for _ in range(spec["noise_cells"]):
        c = int(rng_noise.random() * board.cols)
        r = int(rng_noise.random() * board.rows)
        key = "logo" if rng_noise.random() < 0.62 else "tagline"
        delay = m["noise_start"] + sweep(c, r) * m["noise_span"] + rng_noise.random() * m["noise_jitter"]
        noise.append((c, r, key, delay))
    return Motion(final, offsets, noise)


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


def seg_row(parts: list[list[str]], start_col: int = 0) -> list[Seg]:
    segs, col = [], start_col
    for text, style in parts:
        lead = len(text) - len(text.lstrip(" "))
        body = text.strip(" ")
        if body:
            segs.append(Seg(body, style, col + lead))
        col += len(text)
    return segs


def product_rows(items: list[dict], layout: str, header: list[list[str]], connected: bool) -> list[Row]:
    rows = [Row("out", seg_row(header))]
    last = len(items) - 1
    for i, item in enumerate(items):
        t = item["term"]
        branch, stem = ("└─", "  ") if i == last else ("├─", "│ ")
        pending = item.get("membership", {}).get("status") == "pending"
        links = f"<-> {t['links']}" if connected and t.get("links") else ""
        if layout == "desktop":
            segs = [Seg(branch, "tree", 0), Seg(item["brand"], "name", 3),
                    Seg(t["desc"], "out", 11), Seg(t["platforms"], "dim", 49)]
            if links:
                segs.append(Seg(links, "link", 70))
            if pending:
                segs.append(Seg("soma rebrand in review", "pend", 70))
            rows.append(Row("out", segs))
        else:
            rows.append(Row("out", [Seg(branch, "tree", 0), Seg(item["brand"], "name", 3),
                                    Seg(t["desc_mobile"], "out", 10)]))
            second = [Seg(t["platforms_mobile"], "dim", 10)]
            col = 10 + len(t["platforms_mobile"])
            if links:
                second.append(Seg("· " + links, "link", col + 1))
            if pending:
                second.append(Seg("· rebrand in review", "pend", col + 1))
            if stem.strip():
                second.insert(0, Seg(stem.strip(), "tree", 0))
            rows.append(Row("out", second))
    return rows


def terminal_rows(profile: dict, layout: str) -> list[Row]:
    rows: list[Row] = []
    for block in profile["terminal"]["blocks"]:
        rows.append(Row("cmd", [Seg("$", "prompt", 0), Seg(block["cmd"], "cmd", 2)]))
        if "out" in block:
            for parts in block["out"][layout]:
                rows.append(Row("out", seg_row(parts)))
        elif block.get("products") == "ecosystem":
            eco = profile["ecosystem"]
            header = [[eco["name"], "name"], [" · " + eco["label"].lower(), "dim"]]
            rows += product_rows(eco["products"], layout, header, connected=False)
        elif block.get("products") == "connected":
            header = ([["independent tools · linked by data contracts", "dim"]] if layout == "desktop"
                      else [["independent · linked by contracts", "dim"]])
            rows += product_rows(profile["connected"], layout, header, connected=True)
        elif block.get("stack"):
            main, more = profile["terminal_stack"], profile["terminal_stack_more"]
            if layout == "desktop":
                rows.append(Row("out", seg_row([["  ".join(main), "out"], ["   ·  ", "tree"], ["  ".join(more), "dim"]])))
            else:
                rows.append(Row("out", seg_row([[" ".join(main), "out"]])))
                rows.append(Row("out", seg_row([[" ".join(more), "dim"]])))
    max_cols = profile["design"]["layouts"][layout]["max_cols"]
    for row in rows:
        end = max(s.col + len(s.text) for s in row.segs)
        if end > max_cols:
            text = " ".join(s.text for s in row.segs)
            raise ProfileError(f"{layout} terminal line is {end} columns (max {max_cols}): {text!r}")
    return rows


def terminal_timeline(profile: dict, rows: list[Row]) -> tuple[list[list[tuple[float, float]]], float]:
    """Return per-segment (delay, duration) and the time the final prompt appears.

    Lines print top to bottom with a fixed stagger. If the natural length would run past
    the budget, the stagger is compressed so the whole profile settles in about 3.8 s.
    """
    m = profile["design"]["motion"]
    budget_end = 3.8

    def run(scale: float):
        t = m["first_line_at"]
        plan = []
        for row in rows:
            if row.kind == "cmd":
                cmd = row.segs[1].text
                dur = min(m["type_max"], m["type_char"] * len(cmd) + 0.04) * scale
                plan.append([(t, 0.06), (t + 0.04 * scale, dur)])
                t += 0.04 * scale + dur + 0.05 * scale
            else:
                plan.append([(t + i * m["segment_step"] * scale, 0.1) for i in range(len(row.segs))])
                t += m["line_step"] * scale
        return plan, t

    plan, end = run(1.0)
    if end > budget_end:
        scale = (budget_end - m["first_line_at"]) / (end - m["first_line_at"])
        plan, end = run(scale)
    return plan, end


# --------------------------------------------------------------------------- hero SVG

STYLE_COLORS = {"prompt": "accent_text", "cmd": "text", "out": "text", "dim": "muted", "name": "accent_text",
                "tree": "tree", "link": "accent_text", "pend": "muted", "accent": "accent_text"}


def hero_svg(profile: dict, board: Board, motion: Motion, theme_name: str, layout_name: str,
             animated: bool) -> str:
    theme = profile["design"]["themes"][theme_name]
    lay = profile["design"]["layouts"][layout_name]
    m = profile["design"]["motion"]
    W, pad, ipad, pitch, cell = lay["width"], lay["pad"], lay["inner_pad"], lay["pitch"], lay["cell"]
    fs, lh = lay["font_size"], lay["line_height"]
    charw = fs * CHAR_EM

    board_w, board_h = board.cols * pitch - (pitch - cell), board.rows * pitch - (pitch - cell)
    panel_w = W - 2 * pad
    bx = pad + (panel_w - board_w) / 2
    by = pad + ipad
    panel_h = board_h + 2 * ipad

    rows = terminal_rows(profile, layout_name)
    plan, end_t = terminal_timeline(profile, rows)
    term_y = pad + panel_h + (18 if layout_name == "desktop" else 12)
    title_h = 34 if layout_name == "desktop" else 36
    text_x = pad + (26 if layout_name == "desktop" else 20)
    first_base = term_y + title_h + 16 + fs
    term_h = title_h + 16 + (len(rows) + 1) * lh + 10
    H = int(term_y + term_h + pad)

    out = []
    a = out.append
    brand = profile["identity"]["brand"]
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'role="img" aria-labelledby="title desc" xml:space="preserve">')
    a(f'<title id="title">{esc(brand)}</title>')
    names = ", ".join(p["brand"] for p in profile["ecosystem"]["products"])
    tools = ", ".join(p["brand"] for p in profile["connected"])
    a(f'<desc id="desc">{esc(brand)} LED dot-matrix logo with a white Jindo dog mascot, followed by a '
      f'terminal boot log: who I am, focus, the {esc(profile["ecosystem"]["name"])} ecosystem ({esc(names)}), '
      f'connected tools ({esc(tools)}), stack and engineering principles.</desc>')

    if animated:
        a("<style>")
        a(css(profile, board, motion, theme, lay, plan, rows, end_t, board_h))
        a("</style>")

    a("<defs>")
    a(f'<pattern id="led" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse" '
      f'x="{num(bx)}" y="{num(by)}"><rect width="{cell}" height="{cell}" fill="{theme["led_off"]}"/></pattern>')
    a("</defs>")

    # display panel
    a(f'<g class="frame"><rect x="{pad + .5}" y="{pad + .5}" width="{panel_w - 1}" height="{panel_h - 1}" '
      f'rx="8" fill="{theme["panel"]}" stroke="{theme["border"]}"/></g>')
    a(f'<rect class="grid" x="{num(bx)}" y="{num(by)}" width="{board_w}" height="{board_h}" fill="url(#led)"/>')

    def cell_rect(c: int, r: int, cls: str = "") -> str:
        x, y = bx + c * pitch, by + r * pitch
        klass = f' class="{cls}"' if cls else ""
        return f'<rect x="{num(x)}" y="{num(y)}" width="{cell}" height="{cell}"{klass}/>'

    if animated:
        a(f'<rect class="scan" x="{num(bx)}" y="{num(by - 2)}" width="{board_w}" height="2" fill="{theme["primary"]}"/>')
        a('<g class="noise">')
        for key in ("logo", "tagline"):
            a(f'<g fill="{theme[key]}">')
            for (c, r, k, delay) in motion.noise:
                if k == key:
                    a(cell_rect(c, r, f"n d{round(delay * 100)}"))
            a("</g>")
        a("</g>")

    # lit cells grouped by color (draw order is fixed by sorting)
    groups: dict[str, list[tuple[int, int]]] = {}
    for (c, r) in sorted(board.cells, key=lambda p: (p[1], p[0])):
        color = paint_color(board.cells[(c, r)], theme)
        if color:
            groups.setdefault(color, []).append((c, r))
    a('<g class="lit">')
    for color in sorted(groups):
        a(f'<g fill="{color}">')
        for (c, r) in groups[color]:
            if animated:
                delay, oc = motion.final[(c, r)]
                a(cell_rect(c, r, f"f o{oc} d{round(delay * 100)}"))
            else:
                a(cell_rect(c, r))
        a("</g>")
    a("</g>")

    # terminal window
    tx, tw = pad, panel_w
    a(f'<g class="term"><rect x="{tx + .5}" y="{term_y + .5}" width="{tw - 1}" height="{term_h - 1}" rx="8" '
      f'fill="{theme["surface"]}" stroke="{theme["border"]}"/>')
    a(f'<path d="M{tx + 1} {term_y + title_h}.5H{tx + tw - 1}" stroke="{theme["border"]}"/>')
    for i in range(3):
        a(f'<rect x="{tx + 16 + i * 16}" y="{term_y + title_h / 2 - 4}" width="8" height="8" rx="1" '
          f'fill="none" stroke="{theme["tree"]}"/>')
    title = profile["terminal"]["title"]
    tfs = 14 if layout_name == "desktop" else 16
    a(f'<text x="{num(tx + tw / 2)}" y="{num(term_y + title_h / 2 + tfs * .35)}" text-anchor="middle" '
      f'font-family="{MONO}" font-size="{tfs}" fill="{theme["muted"]}">{esc(title)}</text></g>')

    a(f'<g font-family="{MONO}" font-size="{fs}">')
    for i, row in enumerate(rows):
        y = first_base + i * lh
        for j, seg in enumerate(row.segs):
            delay, dur = plan[i][j]
            color = theme[STYLE_COLORS[seg.style]]
            weight = ' font-weight="700"' if seg.style == "name" else ""
            attrs = ""
            if animated:
                if row.kind == "cmd" and j == 1:
                    attrs = f' id="c{i}"'
                else:
                    attrs = f' class="p d{round(delay * 100)}"'
            x = text_x + seg.col * charw
            a(f'<text x="{num(x)}" y="{y}" fill="{color}"{weight} textLength="{num(len(seg.text) * charw)}" '
              f'lengthAdjust="spacing"{attrs}>{esc(seg.text)}</text>')
    # final prompt and cursor
    y = first_base + len(rows) * lh
    cur_attr = ' class="p d{}"'.format(round(end_t * 100)) if animated else ""
    a(f'<text x="{num(text_x)}" y="{y}" fill="{theme["accent_text"]}" textLength="{num(charw)}" '
      f'lengthAdjust="spacing"{cur_attr}>$</text>')
    a(f'<rect id="cur" x="{num(text_x + 2 * charw)}" y="{num(y - fs * .82)}" width="{num(charw)}" '
      f'height="{num(fs * 1.0)}" fill="{theme["primary"]}"/>')
    a("</g>")
    a("</svg>")
    return "\n".join(out) + "\n"


def css(profile, board, motion, theme, lay, plan, rows, end_t, board_h) -> str:
    m = profile["design"]["motion"]
    pitch = lay["pitch"]
    rules = [
        "@keyframes in{0%{opacity:0}100%{opacity:1}}",
        "@keyframes pw{0%{opacity:0}30%{opacity:.85}45%{opacity:.2}100%{opacity:1}}",
        f"@keyframes scan{{0%{{opacity:0;transform:translateY(0)}}12%{{opacity:.75}}"
        f"100%{{opacity:0;transform:translateY({board_h + 4}px)}}}}",
        "@keyframes nz{0%,100%{opacity:0}20%,65%{opacity:1}}",
        "@keyframes lock{0%,100%{opacity:1}45%{opacity:.42}}",
        "@keyframes ty{0%{opacity:0;clip-path:inset(0 100% 0 0)}1%{opacity:1}100%{opacity:1;clip-path:inset(0 0 0 0)}}",
        "@keyframes blink{0%,55%{opacity:1}56%,100%{opacity:0}}",
    ]
    for k, (dx, dy) in enumerate(motion.offsets):
        rules.append(f"@keyframes o{k}{{0%{{opacity:0;fill:{theme['hot']};transform:translate({dx * pitch}px,{dy * pitch}px)}}"
                     f"22%{{opacity:1}}60%{{fill:{theme['hot']}}}100%{{opacity:1;transform:translate(0,0)}}}}")
    rules += [
        ".frame{animation:in .25s ease-out both}",
        f".grid{{animation:pw {secs(m['power_on'])} linear both}}",
        ".scan{opacity:0;animation:scan .5s cubic-bezier(.4,0,.6,1) .05s both}",
        f".n{{opacity:0;animation:nz {secs(m['noise_duration'])} linear both}}",
        f".f{{animation-duration:{secs(m['settle_duration'])};animation-timing-function:cubic-bezier(.16,.84,.3,1);"
        "animation-fill-mode:both}",
    ]
    rules += [f".o{k}{{animation-name:o{k}}}" for k in range(len(motion.offsets))]
    rules += [
        f".lit{{animation:lock {secs(m['lock_duration'])} linear {secs(m['lock_at'])} both}}",
        f".term{{animation:in .25s ease-out {secs(m['terminal_at'])} both}}",
        ".p{animation:in .08s steps(2,start) both}",
    ]
    for i, row in enumerate(rows):
        if row.kind == "cmd":
            delay, dur = plan[i][1]
            n = len(row.segs[1].text)
            rules.append(f"#c{i}{{animation:ty {secs(max(dur, .05))} steps({n},start) {secs(delay)} both}}")
    rules.append(f"#cur{{animation:in .01s linear {secs(end_t)} both,blink 1.1s steps(1,end) {secs(end_t + .5)} infinite}}")
    delays = set()
    for (delay, _oc) in motion.final.values():
        delays.add(round(delay * 100))
    for (_c, _r, _k, delay) in motion.noise:
        delays.add(round(delay * 100))
    for i, row in enumerate(rows):
        for j, (delay, _dur) in enumerate(plan[i]):
            if not (row.kind == "cmd" and j == 1):
                delays.add(round(delay * 100))
    delays.add(round(end_t * 100))
    rules += [f".d{d}{{animation-delay:{secs(d / 100)}}}" for d in sorted(delays)]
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


# --------------------------------------------------------------------------- mascot SVG

def mascot_svg(profile: dict, mascot: list[str]) -> str:
    theme = profile["design"]["themes"]["light"]["mascot"]
    s = 8
    h, w = len(mascot), len(mascot[0])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w * s} {h * s}" width="{w * s}" height="{h * s}" '
           f'role="img" aria-labelledby="title" shape-rendering="crispEdges">',
           '<title id="title">YEONSIK mascot: white Jindo dog in pixel art</title>']
    by_color: dict[str, list[str]] = {}
    for r, row in enumerate(mascot):
        c = 0
        while c < w:
            key = row[c]
            run = c
            while run < w and row[run] == key:
                run += 1
            if key != "." and theme[key]:
                by_color.setdefault(theme[key], []).append(f"M{c * s} {r * s}h{(run - c) * s}v{s}h-{(run - c) * s}z")
            c = run
    for color in sorted(by_color):
        out.append(f'<path fill="{color}" d="{"".join(by_color[color])}"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- README blocks

def md_link(label: str, url: str | None) -> str:
    return f"[{label}]({url})" if url else label


def repo_links(repos: list[str]) -> str:
    return ", ".join(f"[{r}]({repo_url('Yeon-sik/' + r)})" for r in repos)


def readme_blocks(profile: dict) -> dict[str, str]:
    idt, eco = profile["identity"], profile["ecosystem"]
    blocks = {}
    alt = (f'{idt["brand"]}: LED dot-matrix logo with a white Jindo dog mascot, followed by a terminal boot log '
           f'summarizing the {eco["name"]} ecosystem and connected tools')
    blocks["hero"] = "\n".join([
        "<picture>",
        '  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="./assets/hero-mobile-dark.svg">',
        '  <source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="./assets/hero-mobile-light.svg">',
        '  <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg">',
        '  <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg">',
        f'  <img src="./assets/hero-static.svg" width="100%" alt="{esc(alt)}">',
        "</picture>",
        "",
        f'<p align="center"><strong>{esc(idt["headline"])}</strong><br>',
        f'<sub>{" · ".join(f["keyword"] for f in profile["focus"][:5])}</sub></p>',
    ])

    lines = []
    for paragraph in idt["about"]:
        lines += [paragraph, ""]
    lines.append("| Focus | Where it shows up |")
    lines.append("| --- | --- |")
    for f in profile["focus"]:
        lines.append(f'| **{f["keyword"]}** | {f["evidence"]} <sub>{repo_links(f["repos"])}</sub> |')
    lines += ["", f'> {idt["ai_statement"]}', "", "**Currently learning**", ""]
    lines += [f"- {item}" for item in idt["learning"]]
    blocks["about"] = "\n".join(lines)

    def product_block(p: dict, connected: bool) -> list[str]:
        out = [f'### [{p["brand"]}]({repo_url(p["repo"])}) · {p["spoken"]} — {p["category"]}', ""]
        out.append(f'<sub>{" · ".join(p["platforms"])} · formerly {p["formerly"]} · '
                   f'<a href="{repo_url(p["repo"])}">{p["repo"]}</a></sub>')
        out.append("")
        out.append(f'**Problem** — {p["problem"]}  ')
        out.append(f'**Role** — {p["role"]}  ')
        out.append(f'**Platforms** — {p["platform_detail"]}  ')
        if connected:
            out.append(f'**Relation** — {p["relation"]} {md_link("Source", p["relation_evidence"])}  ')
        else:
            mem = p["membership"]
            label = "SOMA product." if mem["status"] == "confirmed" else "SOMA membership in review."
            out.append(f'**Membership** — {label} {mem["note"]} {md_link("Source", mem["evidence"])}  ')
        if p.get("site"):
            out.append(f'**Live** — {p["site"]}  ')
        out.append(f'**Status** — {p["status"]} {md_link("Evidence", p["evidence"])}')
        out.append("")
        return out

    lines = [eco["summary"], "", "<picture>",
             '  <source media="(prefers-color-scheme: dark)" srcset="./assets/ecosystem-dark.svg">',
             '  <source media="(prefers-color-scheme: light)" srcset="./assets/ecosystem-light.svg">',
             f'  <img src="./assets/ecosystem-dark.svg" width="760" alt="{esc(eco["name"])} ecosystem map: '
             f'{esc(", ".join(p["brand"] for p in eco["products"]))} inside {esc(eco["name"])}; '
             f'{esc(", ".join(p["brand"] for p in profile["connected"]))} connect through data contracts">',
             "</picture>", ""]
    for p in eco["products"]:
        lines += product_block(p, connected=False)
    blocks["ecosystem"] = "\n".join(lines).rstrip()

    lines = ["Independent, general-purpose products. They stand on their own and exchange data with SOMA "
             "products through named contracts.", ""]
    for p in profile["connected"]:
        lines += product_block(p, connected=True)
    lines += ["**Data contracts in public source**", "",
              "| From | To | Contract | What moves | Verified state |", "| --- | --- | --- | --- | --- |"]
    for e in profile["integrations"]:
        lines.append(f'| {e["from"]} | {e["to"]} | `{e["label"]}` | {e["detail"]} | {e["status"]} '
                     f'{md_link("Source", e["evidence"])} |')
    blocks["connected"] = "\n".join(lines)

    lines = ["Grouped by area. Each entry links to the public repositories where it is used.", "",
             "| Area | Technologies |", "| --- | --- |"]
    for group in profile["stack"]:
        items = " · ".join(f'{i["name"]} <sub>{repo_links(i["repos"])}</sub>' for i in group["items"])
        lines.append(f'| **{group["area"]}** | {items} |')
    blocks["stack"] = "\n".join(lines)

    pr = profile["principles"]
    lines = ["```text", " → ".join(pr["pipeline"]), "```", "", f'> **{pr["statement"]}**', ""]
    for item in pr["items"]:
        lines.append(f'- **{item["title"]}.** {item["text"]} <sub>{repo_links(item["repos"])}</sub>')
    blocks["principles"] = "\n".join(lines)

    lines = ["| Project | What it is | Stack | Status |", "| --- | --- | --- | --- |"]
    for p in profile["projects"]:
        status = md_link(p["status"], p["link"])
        lines.append(f'| [{p["name"]}]({repo_url(p["repo"])}) | {p["what"]} | {p["stack"]} | {status} |')
    blocks["projects"] = "\n".join(lines)

    audit = profile["audit"]
    blocks["footer"] = "\n".join([
        '<p align="center">',
        '  <img src="./assets/mascot.svg" width="48" alt="YEONSIK Jindo mascot"><br>',
        f'  <sub>Facts audited {audit["date"]} against public default branches. Assets are generated from '
        '<a href="./data/profile.json"><code>data/profile.json</code></a> by '
        '<a href="./scripts/generate-profile.py"><code>scripts/generate-profile.py</code></a>, '
        'with no external services. Design notes: <a href="./docs/DESIGN.md">docs/DESIGN.md</a>.</sub>',
        "</p>",
    ])
    return blocks


def fill_readme(text: str, blocks: dict[str, str]) -> str:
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
    motion = plan_motion(profile, board)
    outputs = {}
    for layout, prefix in (("desktop", "hero"), ("mobile", "hero-mobile")):
        for theme in ("dark", "light"):
            outputs[ASSETS / f"{prefix}-{theme}.svg"] = hero_svg(profile, board, motion, theme, layout, True)
    outputs[ASSETS / "hero-static.svg"] = hero_svg(profile, board, motion, "dark", "desktop", False)
    for theme in ("dark", "light"):
        outputs[ASSETS / f"ecosystem-{theme}.svg"] = ecosystem_svg(profile, theme)
    outputs[ASSETS / "mascot.svg"] = mascot_svg(profile, mascot)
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
