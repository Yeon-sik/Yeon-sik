#!/usr/bin/env python3
"""Generate the YEONSIK profile assets and README blocks from data/.

    python scripts/generate-profile.py           # write assets/*.svg and README.md blocks
    python scripts/generate-profile.py --check   # fail if any output is stale or invalid

Inputs (the only files you edit):
    registry/products.json  SOMA ecosystem: products, tiers, visibility, status, showcase, relations
    data/profile.json       terminal lines, design tokens, motion timing
    data/pixel-font.json    LED bitmap font for the logo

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
REGISTRY = ROOT / "registry" / "products.json"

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


# --------------------------------------------------------------------------- ecosystem registry

TIERS = ("hub", "integration", "domain", "utility")      # top to bottom on the diagram
VISIBILITY = ("public", "private")
STATUSES = ("active", "in_development", "planned")
STATUS_TEXT = {"active": "active", "in_development": "in development", "planned": "PLANNED"}
RELATION_KINDS = ("data", "derived")
DIRECTIONS = ("forward", "both")
RELATION_STATUSES = ("implemented", "planned")
GITHUB_URL = re.compile(r"https://github\.com/(Yeon-sik/[\w.-]+)(?:[/#].*)?")


def load_registry() -> dict:
    """Read registry/products.json and refuse anything that could leak a private repository."""
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    problems: list[str] = []
    products = reg["products"]
    public_repos = {p.get("repo") for p in products if p.get("visibility") == "public"}

    def public_link(url: str) -> bool:
        match = GITHUB_URL.fullmatch(url)
        return bool(match) and match.group(1) in public_repos

    seen: set[str] = set()
    for p in products:
        where = f"registry/products.json product {p.get('id')!r}"
        if p.get("id") in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(p.get("id"))
        missing = [k for k in ("id", "name", "tier", "role", "status", "showcase", "visibility") if k not in p]
        if missing:
            problems.append(f"{where}: missing {', '.join(missing)}")
            continue
        if p["tier"] not in TIERS:
            problems.append(f"{where}: tier must be one of {', '.join(TIERS)}")
        if p["status"] not in STATUSES:
            problems.append(f"{where}: status must be one of {', '.join(STATUSES)}")
        if not isinstance(p["showcase"], bool):
            problems.append(f"{where}: showcase must be true or false")
        vis = p["visibility"]
        allowed = VISIBILITY + ((None,) if p["status"] == "planned" else ())
        if vis not in allowed:
            problems.append(f"{where}: visibility must be public or private (null only while planned)")
        if p["status"] == "planned" and "repo" in p:
            problems.append(f"{where}: a planned product has no repository yet; remove repo")
        if vis == "public" and p["status"] != "planned":
            if not re.fullmatch(r"Yeon-sik/[\w.-]+", p.get("repo", "")):
                problems.append(f"{where}: a public product needs repo \"Yeon-sik/<name>\"")
        elif vis != "public":
            # This repository is public: a private entry may show its name and role, nothing more.
            for key in ("repo", "evidence", "platforms"):
                if key in p:
                    problems.append(f"{where}: {key} is not allowed on a non-public entry")
        if "evidence" in p and not public_link(p["evidence"]):
            problems.append(f"{where}: evidence must be a link into a public repository listed here")

    shown = {p["id"]: p for p in products if p.get("showcase") is True}
    for tier, limit in (("hub", 1), ("integration", 1)):
        count = sum(1 for p in shown.values() if p.get("tier") == tier)
        if count > limit or (tier == "hub" and count == 0):
            problems.append(f"registry/products.json: the diagram needs exactly one {tier} product (found {count})"
                            if tier == "hub" else f"registry/products.json: at most one {tier} product (found {count})")
    if "integrations" in reg:
        problems.append("registry/products.json: integrations is now relations (kind, direction, status)")
    pairs: set[frozenset] = set()
    for r in reg.get("relations", []):
        where = f"registry/products.json relation {r.get('from')}->{r.get('to')}"
        ends_ok = True
        for end in ("from", "to"):
            if r.get(end) not in shown:
                problems.append(f"{where}: {end} is not a showcased product")
                ends_ok = False
            elif shown[r[end]]["tier"] == "hub":
                problems.append(f"{where}: {r[end]} is the shared standard, not a relation end")
                ends_ok = False
        if r.get("from") == r.get("to"):
            problems.append(f"{where}: a product cannot relate to itself")
        pair = frozenset((r.get("from"), r.get("to")))
        if pair in pairs:
            problems.append(f"{where}: one relation per pair of products (use direction both)")
        pairs.add(pair)
        kind = r.get("kind")
        if kind not in RELATION_KINDS:
            problems.append(f"{where}: kind must be one of {', '.join(RELATION_KINDS)}")
        direction = r.get("direction", "forward")
        if direction not in DIRECTIONS:
            problems.append(f"{where}: direction must be one of {', '.join(DIRECTIONS)}")
        if kind == "derived" and direction != "forward":
            problems.append(f"{where}: a derived app comes from one app; direction must be forward")
        if r.get("status") not in RELATION_STATUSES:
            problems.append(f"{where}: status must be one of {', '.join(RELATION_STATUSES)}")
        elif ends_ok and r["status"] == "implemented" and any(shown[r[e]]["status"] == "planned" for e in ("from", "to")):
            problems.append(f"{where}: a planned product has nothing implemented yet; mark the relation planned")
        if kind == "data" and not r.get("label"):
            problems.append(f"{where}: a data flow needs a label")
        if "planned_label" in r and (kind != "data" or r.get("status") != "implemented" or not r["planned_label"]):
            problems.append(f"{where}: planned_label marks the planned part of an implemented data flow only")
        if "evidence" in r and not public_link(r["evidence"]):
            problems.append(f"{where}: evidence must be a link into a public repository listed here")
    if problems:
        raise ProfileError("\n  ".join(problems))
    return reg


def showcased(reg: dict) -> list[dict]:
    return [p for p in reg["products"] if p["showcase"]]


def visibility_text(p: dict) -> str:
    return {"public": "public repository", "private": "private repository"}.get(p["visibility"], "no repository yet")


def relation_text(r: dict) -> tuple[str, str]:
    """(implemented part, planned part) of a relation's label; either may be empty."""
    if r["status"] == "planned":
        return "", (r.get("label", "") + " PLANNED").strip()
    extra = f' · {r["planned_label"]} PLANNED' if r.get("planned_label") else ""
    return r.get("label", ""), extra


def relation_label(r: dict) -> str:
    return "".join(relation_text(r))


def relation_phrase(r: dict, names: dict[str, str]) -> str:
    a, b = names[r["from"]], names[r["to"]]
    planned = " (planned)" if r["status"] == "planned" else ""
    if r["kind"] == "derived":
        return f"{b} is derived from {a}{planned}"
    later = f' ({r["planned_label"]} planned)' if r.get("planned_label") else ""
    if r.get("direction", "forward") == "both":
        return f"{a} and {b} share {r['label']}{planned}{later}"
    return f"{a} sends {r['label']} to {b}{planned}{later}"


# --------------------------------------------------------------------------- ecosystem diagram

@dataclass
class Card:
    p: dict
    x: float
    y: float
    w: float
    h: float
    slots: dict   # text line -> y offset

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def right(self) -> float:
        return self.x + self.w


def text_w(text: str, size: float) -> float:
    return len(text) * size * CHAR_EM


FS = {"name": 22, "aka": 13, "role": 15, "platforms": 13, "footer": 13, "edge": 14, "small": 13}
ARROW_GAP = 34    # the shortest gap that still shows a line and its arrowhead between two cards
ARC_STEP = 30     # height between nested arcs above the domain row
ARC_BASE = 18     # the lowest arc's height above the cards


def row_slots(products: list[dict]) -> tuple[dict, float]:
    """Line positions shared by every card in a row, so the rows line up; returns (slots, height)."""
    y = 30
    slots = {"name": y}
    if any(p.get("aka") for p in products):
        y += 19
        slots["aka"] = y
    y += 24
    slots["role"] = y
    if any(p.get("platforms") for p in products):
        y += 21
        slots["platforms"] = y
    height = y + 36
    slots["footer"] = height - 14
    return slots, height


def check_fit(c: Card) -> None:
    p = c.p
    icon = 22 if p["status"] != "planned" else 0   # lock or link icon in the top-right corner
    lines = [("name", p["name"], icon), ("aka", p.get("aka", ""), 0), ("role", p["role"], 0),
             ("platforms", " · ".join(p.get("platforms", [])), 0), ("footer", STATUS_TEXT[p["status"]], 14)]
    for key, text, extra in lines:
        if text and text_w(text, FS[key]) + 28 + extra > c.w:
            raise ProfileError(f"registry/products.json {p['id']}: {key} {text!r} is too wide for its "
                               f"{c.w:.0f}px card; shorten it")


@dataclass
class Edge:
    r: dict
    points: list[tuple[float, float]]
    label: tuple[float, float, str] | None   # x, y, text-anchor; None = placed later (vertical routes)
    span: tuple[float, float] = (0, 0)       # vertical routes: the stretch a label may sit beside


def relation_between(reg: dict, a: str, b: str) -> dict | None:
    return next((r for r in reg.get("relations", []) if {r["from"], r["to"]} == {a, b}), None)


def pair_gap(reg: dict, a: str, b: str, base: float) -> float:
    """Gap between two neighbours in a row: wide enough for the line and label between them."""
    r = relation_between(reg, a, b)
    if r is None:
        return base
    label = relation_label(r)
    return max(base, ARROW_GAP, text_w(label, FS["edge"]) + 16 if label else 0)


def arc_levels(reg: dict, row: list[str]) -> dict[int, int]:
    """Relations between non-neighbours in the domain row run over the top as nested arcs.

    Returns relation index -> nesting level (1 = lowest). Arcs that partly overlap would cross.
    """
    pos = {pid: i for i, pid in enumerate(row)}
    arcs = []
    for i, r in enumerate(reg.get("relations", [])):
        if r["from"] in pos and r["to"] in pos and abs(pos[r["from"]] - pos[r["to"]]) > 1:
            arcs.append((i, tuple(sorted((pos[r["from"]], pos[r["to"]])))))
    arcs.sort(key=lambda arc: arc[1][1] - arc[1][0])
    level: dict[int, int] = {}
    for i, (a, b) in arcs:
        inner = []
        for j, (c, d) in arcs:
            if j not in level:
                continue
            if c < a < d < b or a < c < b < d:
                rs = reg["relations"]
                raise ProfileError(f"relations {rs[i]['from']}->{rs[i]['to']} and {rs[j]['from']}->{rs[j]['to']} "
                                   f"would cross over the domain row; reorder the domain products")
            if a <= c and d <= b:
                inner.append(level[j])
        level[i] = 1 + max(inner, default=0)
    return level


def diagram_layout(profile: dict, reg: dict):
    """Cards by tier, top to bottom, inside the SOMA frame.

    The domain row keeps registry order: neighbours that share a relation get a gap wide enough for
    its line and label, other relations in the row become arcs over it. The utility rows follow
    design.diagram.utility_rows, where each card spans from one point to another of the cards above
    (a card and a fraction of its width), so its lines can run straight up.
    """
    d = profile["design"]["diagram"]
    W, gap = d["width"], d["gap"]
    left, right = d["pad"] + 16, d["width"] - d["pad"] - 16
    by_tier = {t: [p for p in showcased(reg) if p["tier"] == t] for t in TIERS}
    cards: dict[str, Card] = {}

    # hub: straddles the top edge of the ecosystem frame
    hub = by_tier["hub"][0]
    slots, h = row_slots([hub])
    cards[hub["id"]] = Card(hub, (W - d["wide_width"]) / 2, 50, d["wide_width"], h, slots)
    frame_top = 50 + h / 2
    y = cards[hub["id"]].bottom + 26
    l1 = None
    if by_tier["integration"]:
        p = by_tier["integration"][0]
        slots, h = row_slots([p])
        y += 20 if p.get("note") else 0
        l1 = cards[p["id"]] = Card(p, (W - d["wide_width"]) / 2, y, d["wide_width"], h, slots)
        y = l1.bottom + d["stem"]
    layer_top = y
    domain = by_tier["domain"]
    levels = arc_levels(reg, [p["id"] for p in domain])
    domain_row: list[Card] = []
    if domain:
        y += max(30, ARC_BASE + ARC_STEP * max(levels.values(), default=0))
        gaps = [pair_gap(reg, a["id"], b["id"], gap) for a, b in zip(domain, domain[1:])]
        slots, h = row_slots(domain)
        cw = (right - left - sum(gaps)) / len(domain)
        x = left
        for i, p in enumerate(domain):
            x += gaps[i - 1] if i else 0
            domain_row.append(Card(p, x, y, cw, h, slots))
            cards[p["id"]] = domain_row[-1]
            x += cw
        y = domain_row[0].bottom + 16
    layer_bottom = y

    utility_rows: list[list[Card]] = []
    placed = {p["id"] for p in by_tier["utility"]}
    listed: list[str] = []
    for spec in d.get("utility_rows", []):
        items = [i for i in spec if i["id"] in placed]
        if not items:
            continue
        y += d["channel"]
        slots, h = row_slots([cards_p for cards_p in by_tier["utility"] if cards_p["id"] in {i["id"] for i in items}])
        row = []
        for item in items:
            ends = []
            for key in ("from", "to"):
                ref, frac = item[key]
                if ref not in cards:
                    raise ProfileError(f"design.diagram.utility_rows {item['id']}: {key} refers to {ref!r}, "
                                       f"which is not placed above it")
                ends.append(cards[ref].x + frac * cards[ref].w)
            p = next(q for q in by_tier["utility"] if q["id"] == item["id"])
            row.append(Card(p, ends[0], y, ends[1] - ends[0], h, slots))
            cards[p["id"]] = row[-1]
            listed.append(p["id"])
        for c1, c2 in zip(sorted(row, key=lambda c: c.x), sorted(row, key=lambda c: c.x)[1:]):
            if c2.x < c1.right + gap:
                raise ProfileError(f"design.diagram.utility_rows: {c1.p['id']} and {c2.p['id']} overlap; move them apart")
        utility_rows.append(row)
        y += h
    missing = placed - set(listed)
    if missing:
        raise ProfileError(f"add {', '.join(sorted(missing))} to design.diagram.utility_rows in data/profile.json")
    frame_bottom = y + 24
    for c in cards.values():
        check_fit(c)
        if c.x < left - .01 or c.right > right + .01:
            raise ProfileError(f"{c.p['id']} does not fit inside the diagram; check design.diagram.utility_rows")
    edges = route_relations(reg, cards, levels)
    return cards, edges, {"W": W, "left": left, "right": right, "frame_top": frame_top,
                          "frame_bottom": frame_bottom, "l1": l1, "domain": domain_row,
                          "utility": utility_rows, "layer": (layer_top, layer_bottom), "bottom": frame_bottom}


def free_x(lo: float, hi: float, blocked: list[tuple[float, float]]) -> float | None:
    """Middle of the widest stretch of [lo, hi] that no blocked interval covers."""
    pieces = [(lo, hi)]
    for b0, b1 in blocked:
        pieces = [q for a0, a1 in pieces for q in ((a0, min(a1, b0)), (max(a0, b1), a1)) if q[1] - q[0] >= 0]
    pieces = [q for q in pieces if q[1] >= q[0]]
    if not pieces:
        return None
    a0, a1 = max(pieces, key=lambda q: q[1] - q[0])
    return (a0 + a1) / 2


def route_relations(reg: dict, cards: dict[str, Card], levels: dict[int, int]) -> list[Edge]:
    """Orthogonal routes from the card boxes, points running from `from` to `to`.

    Same row: neighbours straight across the gap, others over the top as nested arcs. Rows apart:
    straight up through the stretch where the two cards overlap and no card lies in between, else
    along a lane in the channel above the lower card.
    """
    rels = reg.get("relations", [])
    # arc anchors on the card tops: arcs leaving to the right use the right half, the outer arc
    # nearest the middle; arcs arriving from the left use the left half, the outer arc nearest the middle
    tops: dict[str, dict[str, list]] = {}
    for i, lv in levels.items():
        a, b = cards[rels[i]["from"]], cards[rels[i]["to"]]
        l, rr = (a, b) if a.x < b.x else (b, a)
        tops.setdefault(l.p["id"], {"R": [], "L": []})["R"].append((lv, i))
        tops.setdefault(rr.p["id"], {"R": [], "L": []})["L"].append((lv, i))
    anchor: dict[tuple[str, int], float] = {}
    for pid, sides in tops.items():
        c = cards[pid]
        for side, items in sides.items():
            items.sort(reverse=side == "R")
            for k, (_, i) in enumerate(items):
                off = c.w / 2 * (k + 1) / (len(items) + 1)
                anchor[(pid, i)] = (c.cx + off) if side == "R" else (c.x + off)

    edges, deferred = [], []
    for i, r in enumerate(rels):
        a, b = cards[r["from"]], cards[r["to"]]
        text = relation_label(r)
        if i in levels:
            ytop = a.y - ARC_BASE - ARC_STEP * (levels[i] - 1)
            xa, xb = anchor[(r["from"], i)], anchor[(r["to"], i)]
            pts = [(xa, a.y), (xa, ytop), (xb, ytop), (xb, b.y)]
            if text and text_w(text, FS["edge"]) + 16 > abs(xb - xa) + .01:
                raise ProfileError(f"relation label {text!r} does not fit its arc; shorten it or widen the diagram")
            edges.append(Edge(r, pts, ((xa + xb) / 2, ytop - 7, "middle") if text else None))
        elif abs(a.y - b.y) < 1:
            l, rr = (a, b) if a.x < b.x else (b, a)
            between = [c for c in cards.values() if abs(c.y - a.y) < 1 and l.x < c.x < rr.x]
            if between:
                raise ProfileError(f"relation {r['from']}->{r['to']}: put the two products next to each other "
                                   f"(now {between[0].p['id']} is between them)")
            pts = [(l.right, l.cy), (rr.x, rr.cy)]
            if text and text_w(text, FS["edge"]) + 16 > rr.x - l.right + .01:
                raise ProfileError(f"relation label {text!r} does not fit between its cards")
            if l is not a:
                pts.reverse()
            edges.append(Edge(r, pts, ((l.right + rr.x) / 2, l.cy - 8, "middle") if text else None))
        else:
            up, low = (a, b) if a.y < b.y else (b, a)
            blocked = [(c.x - 12, c.right + 12) for c in cards.values()
                       if c is not up and c is not low and c.y < low.y and c.bottom > up.bottom]
            x = free_x(max(up.x, low.x) + 12, min(up.right, low.right) - 12, blocked)
            if x is None:
                deferred.append((r, up, low))
                continue
            pts = [(x, low.y), (x, up.bottom)]
            if low is not a:
                pts.reverse()
            edges.append(Edge(r, pts, None, (up.bottom, low.y)))
    edges += lane_routes(deferred, edges)
    return edges


LANE_FIRST = 22   # the lowest lane's height above the card the lines leave from
LANE_STEP = 28    # height between lanes; room for a label between two lanes


def lane_routes(deferred: list, straight: list[Edge]) -> list[Edge]:
    """Relations between rows with no straight path: up from the lower card, along a lane, up into the target.

    The lines leave the lower card's top in the order of their targets. On each side the farthest
    target takes the lowest lane, so no lane crosses another line. A line lands on the far side of
    its target unless that lane would cross a straight line through the channel.
    """
    verticals = [(e.points[0][0], min(y for _, y in e.points), max(y for _, y in e.points))
                 for e in straight if len(e.points) == 2 and e.points[0][0] == e.points[1][0]]
    groups: dict[int, list] = {}
    for r, up, low in deferred:
        groups.setdefault(id(low), []).append((r, up, low))
    out = []
    for items in groups.values():
        low = items[0][2]
        items.sort(key=lambda it: it[1].cx)
        routes, taken = [], []
        for k, (r, up, _) in enumerate(items):
            ax = low.x + low.w * (k + 1) / (len(items) + 1)
            xs = [up.x + 24 + 8 * i for i in range(int((up.w - 48) / 8) + 1)]
            if up.cx > ax:
                xs.reverse()   # far side first
            land = None
            for c in xs:
                lo, hi = sorted((ax, c))
                if any(lo - 10 < vx < hi + 10 and y0 <= up.bottom + 1 and y1 >= low.y - 1 for vx, y0, y1 in verticals):
                    continue
                if any(abs(c - t) < 28 for t in taken):
                    continue
                if any(abs(c - vx) < 28 and abs(y0 - up.bottom) < 1 for vx, y0, _ in verticals):
                    continue   # keep arrowheads on the same card apart
                land = c
                break
            if land is None:
                raise ProfileError(f"relation {r['from']}->{r['to']} has no clear path; adjust design.diagram.utility_rows")
            taken.append(land)
            routes.append((r, up, ax, land))
        for side in (-1, 1):
            mine = [rt for rt in routes if (rt[3] - rt[2]) * side > 0]
            mine.sort(key=lambda rt: -abs(rt[3] - rt[2]))   # farthest first: lowest lane
            for level, (r, up, ax, land) in enumerate(mine):
                y = low.y - LANE_FIRST - LANE_STEP * level
                if y < up.bottom + 24:
                    raise ProfileError("not enough room for the lanes; raise design.diagram.channel")
                pts = [(ax, low.y), (ax, y), (land, y), (land, up.bottom)]
                if cards_from_is_up(r, up):
                    pts.reverse()
                text = relation_label(r)
                if text and text_w(text, FS["edge"]) + 16 > abs(land - ax) + .01:
                    raise ProfileError(f"relation label {text!r} does not fit its lane; move the cards apart")
                out.append(Edge(r, pts, ((ax + land) / 2, y - 7, "middle") if text else None))
    return out


def cards_from_is_up(r: dict, up: Card) -> bool:
    return r["from"] == up.p["id"]


def label_box(text: str, x: float, y: float, anchor: str, size: float) -> tuple[float, float, float, float]:
    w = text_w(text, size)
    x0 = {"start": x, "middle": x - w / 2, "end": x - w}[anchor]
    return x0, y - size * .8, x0 + w, y + size * .2


def boxes_overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def segments(points) -> list[tuple[float, float, float, float]]:
    return [(x1, y1, x2, y2) for (x1, y1), (x2, y2) in zip(points, points[1:])]


def seg_hits_box(s, box, pad: float = 2, pad_y: float = 2) -> bool:
    x0, y0, x1, y1 = min(s[0], s[2]), min(s[1], s[3]), max(s[0], s[2]), max(s[1], s[3])
    return x0 < box[2] + pad and box[0] - pad < x1 and y0 < box[3] + pad_y and box[1] - pad_y < y1


def check_crossings(lines: list[tuple[str, list]]) -> None:
    """No two lines may cross: a horizontal piece of one meeting a vertical piece of another inside both."""
    segs = [(name, s) for name, pts in lines for s in segments(pts)]
    for i, (n1, s1) in enumerate(segs):
        for n2, s2 in segs[i + 1:]:
            if n1 == n2:
                continue
            for h, v in ((s1, s2), (s2, s1)):
                if h[1] != h[3] or v[0] != v[2]:
                    continue
                hx1, hx2 = sorted((h[0], h[2]))
                vy1, vy2 = sorted((v[1], v[3]))
                if hx1 + .5 < v[0] < hx2 - .5 and vy1 + .5 < h[1] < vy2 - .5:
                    raise ProfileError(f"lines {n1} and {n2} cross; reorder the products in registry/products.json")


def lock_icon(x: float, y: float, color: str) -> str:
    return (f'<path d="M{num(x + 3)} {num(y + 6)}v-2.5a3 3 0 0 1 6 0v2.5" fill="none" stroke="{color}" '
            f'stroke-width="1.6"/><rect x="{num(x + 1)}" y="{num(y + 6)}" width="10" height="8" rx="1.5" fill="{color}"/>')


def link_icon(x: float, y: float, color: str) -> str:
    return (f'<path d="M{num(x + 2)} {num(y + 12)}L{num(x + 11)} {num(y + 3)}M{num(x + 5)} {num(y + 3)}H{num(x + 11)}'
            f'V{num(y + 9)}" fill="none" stroke="{color}" stroke-width="1.6"/>')


def card_svg(t: dict, c: Card) -> list[str]:
    p = c.p
    planned = p["status"] == "planned"
    private = p["visibility"] == "private"
    stroke = t["muted"] if planned else t["text"]
    dash = ' stroke-dasharray="3 5"' if planned else (' stroke-dasharray="7 4"' if private else "")
    out = [f'<g{" opacity=" + chr(34) + ".6" + chr(34) if planned else ""}>',
           f'<title>{esc(p["name"])} · {esc(p["role"])} · {visibility_text(p)} · {STATUS_TEXT[p["status"]].lower()}</title>',
           f'<rect x="{num(c.x + .75)}" y="{num(c.y + .75)}" width="{num(c.w - 1.5)}" height="{num(c.h - 1.5)}" rx="6" '
           f'fill="{t["bg"]}" stroke="{stroke}" stroke-width="1.5"{dash}/>']
    x, s = c.x + 14, c.slots
    out.append(f'<text x="{num(x)}" y="{num(c.y + s["name"])}" font-size="{FS["name"]}" font-weight="700" '
               f'fill="{t["text"]}">{esc(p["name"])}</text>')
    if private:
        out.append(lock_icon(c.right - 26, c.y + 12, t["muted"]))
    elif p["visibility"] == "public" and not planned:
        out.append(link_icon(c.right - 27, c.y + 12, t["muted"]))
    if p.get("aka"):
        out.append(f'<text x="{num(x)}" y="{num(c.y + s["aka"])}" font-size="{FS["aka"]}" fill="{t["muted"]}">'
                   f'{esc(p["aka"])}</text>')
    out.append(f'<text x="{num(x)}" y="{num(c.y + s["role"])}" font-size="{FS["role"]}" fill="{t["text"]}">'
               f'{esc(p["role"])}</text>')
    if p.get("platforms"):
        out.append(f'<text x="{num(x)}" y="{num(c.y + s["platforms"])}" font-size="{FS["platforms"]}" '
                   f'fill="{t["muted"]}">{esc(" · ".join(p["platforms"]))}</text>')
    fy = c.y + s["footer"]
    dot = {"active": f'fill="{t["primary"]}"',
           "in_development": f'fill="none" stroke="{t["primary"]}" stroke-width="1.6"',
           "planned": f'fill="none" stroke="{t["muted"]}" stroke-width="1.6" stroke-dasharray="2 2"'}[p["status"]]
    out.append(f'<circle cx="{num(x + 4)}" cy="{num(fy - 4.5)}" r="4" {dot}/>')
    weight = ' font-weight="700"' if planned else ""
    out.append(f'<text x="{num(x + 15)}" y="{num(fy)}" font-size="{FS["footer"]}"{weight} '
               f'fill="{t["muted"] if planned else t["text"]}">{STATUS_TEXT[p["status"]]}</text>')
    out.append("</g>")
    if p.get("note"):
        out.append(f'<text x="{num(c.right)}" y="{num(c.y - 10)}" text-anchor="end" font-size="{FS["small"]}" '
                   f'fill="{t["accent_text"]}">{esc(p["note"])}</text>')
    return out


def line_style(t: dict, r: dict) -> str:
    """How a relation is drawn; the legend draws its samples with the same strings."""
    if r["kind"] == "derived":
        return f'stroke="{t["muted"]}" stroke-width="1.5" marker-end="url(#derive)"'
    both = ' marker-start="url(#arrow)"' if r.get("direction", "forward") == "both" else ""
    return f'stroke="{t["accent_text"]}" stroke-width="2" stroke-dasharray="7 6" marker-end="url(#arrow)"{both}'


MEMBER_STYLE = 'stroke-width="1.5" stroke-dasharray="2 4"'
MEMBER_LABEL = "COTEK layer · apps run on their own"


def ecosystem_summary(reg: dict) -> str:
    eco = reg["ecosystem"]
    names = {p["id"]: p["name"] for p in showcased(reg)}
    parts = []
    for tier, head in (("hub", "hub"), ("integration", "integration layer"), ("domain", "domain apps"),
                       ("utility", "utilities")):
        items = [f'{p["name"]} ({p["role"]}; {visibility_text(p)}; {STATUS_TEXT[p["status"]].lower()})'
                 for p in showcased(reg) if p["tier"] == tier]
        if items:
            parts.append(f"{head}: {', '.join(items)}")
    rel = "; ".join(relation_phrase(r, names) for r in reg.get("relations", []))
    return (f'{eco["name"]} {eco["label"]} map. {". ".join(parts)}. The domain apps belong to the COTEK '
            f'integration layer, but each runs on its own. Relations: {rel}.')


def ecosystem_svg(profile: dict, reg: dict, theme_name: str) -> str:
    t = profile["design"]["themes"][theme_name]
    eco = reg["ecosystem"]
    cards, edges, g = diagram_layout(profile, reg)
    W, left, right = g["W"], g["left"], g["right"]
    legend_y = g["bottom"] + 40
    H = math.ceil(legend_y + 34)
    l1, domain = g["l1"], g["domain"]
    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
      f'aria-labelledby="title desc">')
    a(f'<title id="title">{esc(eco["name"])} ecosystem map</title>')
    a(f'<desc id="desc">{esc(ecosystem_summary(reg))}</desc>')
    a("<defs>")
    a(f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
      f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{t["accent_text"]}"/></marker>')
    a(f'<marker id="derive" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" '
      f'markerUnits="userSpaceOnUse" orient="auto"><path d="M1.5 1.5L11 6L1.5 10.5z" fill="{t["surface"]}" '
      f'stroke="{t["muted"]}" stroke-width="1.5" stroke-linejoin="round"/></marker>')
    a("</defs>")
    a(f'<g font-family="{MONO}">')

    # SOMA frame: everything inside follows the SOMA standards
    hub = next(c for c in cards.values() if c.p["tier"] == "hub")
    ft, fb = g["frame_top"], g["frame_bottom"]
    a(f'<rect x="16.75" y="{num(ft + .75)}" width="{num(W - 33.5)}" height="{num(fb - ft - 1.5)}" rx="10" '
      f'fill="{t["surface"]}" stroke="{t["primary"]}" stroke-width="1.5"/>')
    title_w = text_w(eco["name"], 24) + text_w(f' · {eco["label"]}', 16)
    if 16 + title_w > hub.x - 8:
        raise ProfileError("the diagram title runs into the SOMA card; shorten ecosystem.label")
    a(f'<text x="16" y="{num(hub.y + 26)}" font-size="24" font-weight="700" fill="{t["accent_text"]}">'
      f'{esc(eco["name"])}<tspan font-size="16" font-weight="400" fill="{t["muted"]}"> · {esc(eco["label"])}'
      f'</tspan></text>')

    texts: list[tuple[str, tuple]] = []   # every free label, checked against cards, lines and each other
    lines: list[tuple[str, list]] = []
    for e in edges:
        lines.append((f'{e.r["from"]}->{e.r["to"]}', e.points))

    def put(text: str, x: float, y: float, anchor: str, size: float, fill: str, body: str | None = None) -> None:
        texts.append((text, label_box(text, x, y, anchor, size)))
        a(f'<text x="{num(x)}" y="{num(y)}" text-anchor="{anchor}" font-size="{size}" fill="{fill}">'
          f'{body if body is not None else esc(text)}</text>')

    caption = "shared architecture · design · data standards"
    if left + text_w(caption, FS["small"]) > hub.x - 8:
        caption = "shared standards"
    put(caption, left, ft + 26, "start", FS["small"], t["muted"])
    if l1:
        put("L1 · integration", right, l1.y + 22, "end", FS["small"], t["muted"])

    # membership: the domain apps sit in the COTEK layer; no arrowheads, nothing depends on it
    border: list = []
    if l1 and domain:
        top, bottom = g["layer"]
        a(f'<path d="M{num(l1.cx)} {num(l1.bottom)}V{num(top)}" fill="none" stroke="{t["muted"]}" {MEMBER_STYLE}/>')
        a(f'<rect x="{num(left - 8)}" y="{num(top)}" width="{num(right - left + 16)}" height="{num(bottom - top)}" '
          f'rx="8" fill="none" stroke="{t["muted"]}" {MEMBER_STYLE}/>')
        put("COTEK layer", left, top + 18, "start", FS["small"], t["muted"])
        x0, x1 = left - 8, right + 8   # labels keep off the box edges too (they are not checked for crossings)
        border = [(x0, top), (x1, top), (x1, bottom), (x0, bottom), (x0, top)]
        put("L2 · domain apps", right, top + 18, "end", FS["small"], t["muted"])
    if g["utility"]:
        row = g["utility"][-1]
        put("utilities · outside the COTEK layer", left, row[0].cy + 5, "start", FS["small"], t["muted"])

    # relations, drawn before the cards
    def relation_body(e: Edge) -> str:
        done, later = relation_text(e.r)
        body = esc(done)
        if later:
            body += f'<tspan fill="{t["muted"]}" font-weight="700">{esc(later)}</tspan>'
        return body

    boxes = [(c.p["id"], (c.x, c.y, c.right, c.bottom)) for c in cards.values()]

    def clear(text: str, box, own: str) -> bool:
        if box[0] < 18 or box[2] > W - 18:
            return False
        if any(boxes_overlap(box, b) for _, b in boxes) or any(boxes_overlap(box, b) for _, b in texts):
            return False
        if border and any(seg_hits_box(s, box, 4) for s in segments(border)):
            return False
        return not any(seg_hits_box(s, box, 10) for name, pts in lines if name != own for s in segments(pts))

    for e in edges:
        a(f'<path d="{"M" + " L".join(f"{num(x)} {num(y)}" for x, y in e.points)}" fill="none" '
          f'{line_style(t, e.r)}{" opacity=" + chr(34) + ".6" + chr(34) if e.r["status"] == "planned" else ""}/>')
    for e in edges:
        text = relation_label(e.r)
        if not text:
            continue
        own = f'{e.r["from"]}->{e.r["to"]}'
        if e.label is None:   # vertical route: beside the line, outer side first, nudged until clear
            x = e.points[0][0]
            up = min(e.points, key=lambda p: p[1])
            upper = next(c for c in cards.values() if abs(c.bottom - up[1]) < .01 and c.x <= x <= c.right)
            sides = (-1, 1) if x <= upper.cx + .01 else (1, -1)
            spot = None
            # from the upper end down: a label reads with the card its line arrives at
            for k in range(int((e.span[1] - e.span[0]) / 18) + 1):
                for side in sides:
                    cand = (x + 8 * side, e.span[0] + 22 + 18 * k, "end" if side < 0 else "start")
                    box = label_box(text, *cand, FS["edge"])
                    if box[1] > e.span[0] + 2 and box[3] < e.span[1] - 2 and clear(text, box, own):
                        spot = cand
                        break
                if spot:
                    break
            if spot is None:
                raise ProfileError(f"no room for the label {text!r}; raise design.diagram.channel")
            e.label = spot
        lx, ly, anchor = e.label
        box = label_box(text, lx, ly, anchor, FS["edge"])
        if not clear(text, box, own):
            raise ProfileError(f"diagram label {text!r} overlaps a card, a line or another label")
        put(text, lx, ly, anchor, FS["edge"], t["muted"] if e.r["status"] == "planned" else t["text"],
            relation_body(e))
    check_crossings(lines)

    for c in cards.values():
        out.extend(card_svg(t, c))
    for i, (text, box) in enumerate(texts):
        for name, other in boxes + texts[i + 1:]:
            if boxes_overlap(box, other):
                raise ProfileError(f"diagram label {text!r} overlaps {name!r}")

    # legend
    planned_rel = any(r["status"] == "planned" or r.get("planned_label") for r in reg.get("relations", []))
    legend = [[("public", "public · GitHub link"), ("private", "private · no link"),
               ("planned", "PLANNED · not started")],
              [("member", MEMBER_LABEL), ("derived", "derived app"), ("data", "data flow")]]
    if planned_rel:
        legend[1].append(("planned_rel", "PLANNED link"))
    for row, items in enumerate(legend):
        y = legend_y + row * 28
        x = left
        for kind, text in items:
            if kind in ("public", "private", "planned", "member"):
                dash = {"public": "", "private": ' stroke-dasharray="4 3"', "planned": ' stroke-dasharray="2 3"',
                        "member": ' stroke-dasharray="2 4"'}[kind]
                color = t["text"] if kind in ("public", "private") else t["muted"]
                op = ' opacity=".6"' if kind == "planned" else ""
                a(f'<rect x="{num(x)}" y="{num(y - 12)}" width="26" height="15" rx="3" fill="none" stroke="{color}" '
                  f'stroke-width="1.5"{dash}{op}/>')
                if kind == "private":
                    a(lock_icon(x + 7, y - 12.5, t["muted"]))
                x += 34
            else:
                sample = {"kind": "derived" if kind == "derived" else "data", "status": "implemented"}
                op = ' opacity=".6"' if kind == "planned_rel" else ""
                a(f'<path d="M{num(x)} {num(y - 5)}H{num(x + 32)}" fill="none" {line_style(t, sample)}{op}/>')
                x += 44
            a(f'<text x="{num(x)}" y="{num(y)}" font-size="{FS["small"]}" fill="{t["muted"]}">{text}</text>')
            x += text_w(text, FS["small"]) + 32
        if x > right + 32:
            raise ProfileError("the diagram legend is wider than the diagram")
    a("</g></svg>")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- README blocks

def readme_blocks(profile: dict, reg: dict) -> dict[str, str]:
    idt, eco = profile["identity"], reg["ecosystem"]
    hero_alt = f'{idt["brand"]}: {hero_summary(profile)}'
    shown = showcased(reg)

    def names(cond) -> str:
        return ", ".join(p["name"] for p in shown if cond(p)) or "none"

    eco_alt = (f'{eco["name"]} {eco["label"]} map: hub {names(lambda p: p["tier"] == "hub")}; integration '
               f'{names(lambda p: p["tier"] == "integration")}; domain apps {names(lambda p: p["tier"] == "domain")}; '
               f'utilities {names(lambda p: p["tier"] == "utility")}. Public: '
               f'{names(lambda p: p["visibility"] == "public")}. Private: {names(lambda p: p["visibility"] == "private")}. '
               f'Planned: {names(lambda p: p["status"] == "planned")}. The domain apps belong to the COTEK layer '
               f'but each runs on its own. ' + "; ".join(relation_phrase(r, {p["id"]: p["name"] for p in shown})
                                                         for r in reg.get("relations", [])))
    # Only public repositories get a link; private and planned entries stay plain text in the image.
    links = " · ".join(f'<a href="{repo_url(p["repo"])}">{esc(p["name"])}</a>'
                       for p in shown if p["visibility"] == "public" and p["status"] != "planned")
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
    reg = load_registry()
    for theme in ("dark", "light"):
        outputs[ASSETS / f"ecosystem-{theme}.svg"] = ecosystem_svg(profile, reg, theme)
    readme = README.read_text(encoding="utf-8").replace("\r\n", "\n")
    outputs[README] = fill_readme(readme, readme_blocks(profile, reg))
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
