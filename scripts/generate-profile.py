#!/usr/bin/env python3
"""Generate the YEONSIK profile assets and README blocks from data/.

    python scripts/generate-profile.py           # write assets/*.svg and README.md blocks
    python scripts/generate-profile.py --check   # fail if any output is stale or invalid

Inputs (the only files you edit):
    data/profile.json     products, integrations, terminal lines, design tokens, motion timing
    data/pixel-font.json  LED bitmap font for the logo
    data/mascot.txt       Jindo mascot pixel map

The output depends only on these inputs: no network, no clock, no randomness, no external fonts,
so the same inputs give byte-identical files. Standard library only (Python 3.9+).
"""
from __future__ import annotations

import argparse
import json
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
    for ch, rows in font["display"]["glyphs"].items():
        if len(rows) != font["display"]["height"] or len({len(r) for r in rows}) != 1:
            raise ProfileError(f"pixel-font.json: glyph {ch!r} has inconsistent size")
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
    region_left, region_right = mx + mw + 6, board.cols - 3
    if lw > region_right - region_left:
        raise ProfileError("logo is too wide for the board; shorten it or widen design.board.cols")
    left = region_left + (region_right - region_left - lw) // 2
    top = (board.rows - lh) // 2
    for (c, r) in logo:
        board.cells[(left + c, top + r)] = "logo"
    return board


def paint_color(key: str, theme: dict) -> str | None:
    if key.startswith("m:"):
        return theme["mascot"][key[2:]]
    return theme[key]


def sweep_delays(profile: dict, board: Board) -> dict[tuple[int, int], float]:
    """One left-to-right pass: every lit cell turns on when the sweep reaches its column."""
    m = profile["design"]["motion"]
    return {(c, r): m["sweep_start"] + m["sweep_span"] * c / (board.cols - 1) for (c, r) in board.cells}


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


def hero_svg(profile: dict, board: Board, delays: dict, theme_name: str, layout_name: str,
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

    text_x = pad + ipad + 8
    rows = terminal_rows(profile, int((W - 2 * text_x) / charw), layout_name)
    plan, end_t = terminal_timeline(profile, rows)
    term_y = pad + panel_h + ipad
    top = ipad + 4
    first_base = term_y + top + lh * 0.5 + fs * 0.35
    term_h = 2 * top + (len(rows) + 1) * lh
    H = int(term_y + term_h + pad)

    out = []
    a = out.append
    brand = profile["identity"]["brand"]
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'role="img" aria-labelledby="title desc" xml:space="preserve">')
    a(f'<title id="title">{esc(brand)}</title>')
    a(f'<desc id="desc">{esc(brand)} LED dot-matrix logo with a white Jindo dog mascot, followed by a short '
      f'terminal log: {esc(terminal_summary(profile))}.</desc>')

    if animated:
        a("<style>")
        a(css(profile, delays, plan, rows, end_t))
        a("</style>")

    a("<defs>")
    a(f'<pattern id="led" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse" '
      f'x="{num(bx)}" y="{num(by)}"><rect width="{cell}" height="{cell}" fill="{theme["led_off"]}"/></pattern>')
    a("</defs>")

    # display panel
    a(f'<rect class="frame" x="{pad + .5}" y="{pad + .5}" width="{panel_w - 1}" height="{panel_h - 1}" '
      f'rx="8" fill="{theme["panel"]}" stroke="{theme["border"]}"/>')
    a(f'<rect class="grid" x="{num(bx)}" y="{num(by)}" width="{board_w}" height="{board_h}" fill="url(#led)"/>')

    # lit cells grouped by color (draw order is fixed by sorting)
    groups: dict[str, list[tuple[int, int]]] = {}
    for (c, r) in sorted(board.cells, key=lambda p: (p[1], p[0])):
        color = paint_color(board.cells[(c, r)], theme)
        if color:
            groups.setdefault(color, []).append((c, r))
    for color in sorted(groups):
        a(f'<g fill="{color}">')
        for (c, r) in groups[color]:
            klass = f' class="f d{round(delays[(c, r)] * 100)}"' if animated else ""
            a(f'<rect x="{num(bx + c * pitch)}" y="{num(by + r * pitch)}" width="{cell}" height="{cell}"{klass}/>')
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


def css(profile: dict, delays: dict, plan, rows: list[Row], end_t: float) -> str:
    m = profile["design"]["motion"]
    rules = [
        "@keyframes in{0%{opacity:0}100%{opacity:1}}",
        "@keyframes ty{0%{opacity:0;clip-path:inset(0 100% 0 0)}1%{opacity:1}100%{opacity:1;clip-path:inset(0 0 0 0)}}",
        "@keyframes blink{0%,55%{opacity:1}56%,100%{opacity:0}}",
        ".frame{animation:in .25s ease-out both}",
        f".grid{{animation:in {secs(m['power_on'])} ease-out both}}",
        f".f{{animation:in {secs(m['cell_fade'])} linear both}}",
        f".term{{animation:in .25s ease-out {secs(m['terminal_at'])} both}}",
        ".p{animation:in .08s steps(2,start) both}",
    ]
    for i, row in enumerate(rows):
        if row.kind == "cmd":
            delay, dur = plan[i][1]
            n = len(row.segs[1].text)
            rules.append(f"#c{i}{{animation:ty {secs(max(dur, .05))} steps({n},start) {secs(delay)} both}}")
    rules.append(f"#cur{{animation:in .01s linear {secs(end_t)} both,blink 1.1s steps(1,end) {secs(end_t + .5)} infinite}}")
    used = {round(d * 100) for d in delays.values()}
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
    hero_alt = (f'{idt["brand"]}: LED dot-matrix logo with a white Jindo dog mascot, followed by a short '
                f'terminal log: {terminal_summary(profile)}')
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
    delays = sweep_delays(profile, board)
    outputs = {}
    for layout, prefix in (("desktop", "hero"), ("mobile", "hero-mobile")):
        for theme in ("dark", "light"):
            outputs[ASSETS / f"{prefix}-{theme}.svg"] = hero_svg(profile, board, delays, theme, layout, True)
    outputs[ASSETS / "hero-static.svg"] = hero_svg(profile, board, delays, "dark", "desktop", False)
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
