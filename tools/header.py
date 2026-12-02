"""Generate the profile header as two SVGs (light + dark).

Edit the CONFIG block, then run:  python tools/header.py
Output: assets/header-light.svg, assets/header-dark.svg
"""
import math
import random
from xml.sax.saxutils import escape
from pathlib import Path

CONFIG = {
    "name": "Magdi Waleed",
    "role": "AI / ML Engineer · Speech & Voice AI · Riyadh",
    # Words under the waveform, like an ASR alignment. Mix Arabic and English
    # on purpose: code-switching is the hard part of the job.
    "tokens": ["مرحبا", "I'd", "like", "to", "book", "موعد", "بكرة", "لو", "سمحت"],
    "seed": 7,
}

THEMES = {
    "light": {"bg": "#FFFFFF", "ink": "#0B1F1C", "muted": "#5B6B68",
              "rule": "#E3E8E7", "wave": "#C9D6D3", "accent": "#0E7A6B"},
    "dark":  {"bg": "#0D1117", "ink": "#E8EEED", "muted": "#8C9A98",
              "rule": "#21262D", "wave": "#2A3533", "accent": "#3CCFB5"},
}

W, H = 900, 240
# Recognition sweep: playhead speed (px/s), how far behind the playhead the
# colour takes to fade back to grey (px), and the pause before it repeats (s).
SPEED, TRAIL, PAUSE_S = 165, 300, 0.6
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def waveform(n_bars, x0, x1, n_segments, rng):
    """Bar heights shaped like speech: syllable bursts with short pauses."""
    seg_w = (x1 - x0) / n_segments
    bars = []
    step = (x1 - x0) / n_bars
    for i in range(n_bars):
        x = x0 + i * step
        seg = min(int((x - x0) / seg_w), n_segments - 1)
        local = ((x - x0) - seg * seg_w) / seg_w  # 0..1 inside the word
        envelope = math.sin(math.pi * local) ** 0.8
        h = 4 + envelope * (10 + rng.random() * 34)
        bars.append((x, h, seg))
    return bars, seg_w, step


def render(theme):
    cfg = {k: escape(v) if isinstance(v, str) else [escape(x) for x in v]
           for k, v in CONFIG.items() if k != "seed"}
    t = THEMES[theme]
    rng = random.Random(CONFIG["seed"])
    tokens = cfg["tokens"]
    x0, x1, mid = 40, 860, 150
    bars, seg_w, step = waveform(150, x0, x1, len(tokens), rng)
    span = x1 - x0

    # Recognition sweep, looping: a playhead crosses the waveform left to
    # right. Bars light up as it reaches them and slowly fade back to grey
    # behind it (a moving gradient mask over the lit layer); each word lights
    # as the playhead reaches its centre and fades on the same trail. SMIL so
    # it animates inside GitHub's <img> rendering of the SVG.
    travel = span + TRAIL                 # mask moves until its tail clears x1
    sweep_s = travel / SPEED
    cycle = sweep_s + PAUSE_S
    loop = f'dur="{cycle:.2f}s" repeatCount="indefinite"'

    def k(px):
        """keyTime when the playhead is px past x0."""
        return px / SPEED / cycle

    k_sweep = k(travel)                   # mask tail has cleared the wave
    k_head = k(span)                      # playhead reaches the right edge

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}" role="img" aria-label="{cfg["name"]}">',
           '<defs>',
           # Black (hidden) at the tail, white (lit) at the playhead.
           '<linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">'
           '<stop offset="0" stop-color="#000"/>'
           '<stop offset="0.55" stop-color="#666"/>'
           '<stop offset="0.92" stop-color="#fff"/>'
           '<stop offset="1" stop-color="#fff"/>'
           '</linearGradient>',
           f'<mask id="lit" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
           f'<g><animateTransform attributeName="transform" type="translate" '
           f'values="0 0;{travel} 0;{travel} 0" keyTimes="0;{k_sweep:.4f};1" {loop}/>'
           f'<rect x="{x0 - TRAIL}" y="0" width="{TRAIL}" height="{H}" fill="url(#fade)"/>'
           '</g></mask>',
           f'<linearGradient id="trail" x1="0" x2="1" y1="0" y2="0">'
           f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="0"/>'
           f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0.18"/>'
           '</linearGradient>',
           '</defs>',
           f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>',
           f'<text x="{x0}" y="62" font-family="{SANS}" font-size="40" '
           f'font-weight="650" fill="{t["ink"]}" letter-spacing="-0.5">{cfg["name"]}</text>',
           f'<text x="{x0 + 2}" y="92" font-family="{MONO}" font-size="16" '
           f'fill="{t["muted"]}">{cfg["role"]}</text>']

    bw = step * 0.55
    bar_svg = [f'<rect x="{x:.1f}" y="{mid - h / 2:.1f}" width="{bw:.1f}" '
               f'height="{h:.1f}" rx="{bw / 2:.1f}"/>' for x, h, _ in bars]

    # Unrecognised layer, then the lit copy shown through the moving mask.
    out.append(f'<g fill="{t["wave"]}">' + "".join(bar_svg) + "</g>")
    out.append(f'<g fill="{t["accent"]}" mask="url(#lit)">' + "".join(bar_svg) + "</g>")

    # Playhead with a soft glow behind it; hidden once it reaches the edge.
    top, bot = mid - 48, mid + 48
    out.append(f'<g opacity="0"><animate attributeName="opacity" '
               f'values="1;1;0;0" keyTimes="0;{k_head - 0.01:.4f};{k_head:.4f};1" {loop}/>'
               f'<animateTransform attributeName="transform" type="translate" '
               f'values="0 0;{span} 0;{span} 0" keyTimes="0;{k_head:.4f};1" {loop}/>'
               f'<rect x="{x0 - 60}" y="{top}" width="60" height="{bot - top}" fill="url(#trail)"/>'
               f'<rect x="{x0 - 1}" y="{top}" width="2" height="{bot - top}" rx="1" '
               f'fill="{t["accent"]}"/></g>')

    out.append(f'<line x1="{x0}" y1="186" x2="{x1}" y2="186" stroke="{t["rule"]}"/>')
    n = len(tokens)
    for i, tok in enumerate(tokens):
        cx = x0 + seg_w * (i + 0.5)
        out.append(f'<line x1="{x0 + seg_w * i:.1f}" y1="180" x2="{x0 + seg_w * i:.1f}" '
                   f'y2="192" stroke="{t["rule"]}"/>')
        text = (f'x="{cx:.1f}" y="212" text-anchor="middle" font-family="{SANS}" '
                f'font-size="17"')
        out.append(f'<text {text} fill="{t["muted"]}">{tok}</text>')
        # Word lights as the playhead reaches its centre, then fades back on
        # the same trail as the bars beneath it.
        d = cx - x0
        k_on, k_full = k(d), k(d + 0.08 * TRAIL)
        k_mid, k_off = k(d + 0.45 * TRAIL), k(d + TRAIL)
        out.append(f'<text {text} fill="{t["accent"]}" opacity="0">{tok}'
                   f'<animate attributeName="opacity" values="0;0;1;0.4;0;0" '
                   f'keyTimes="0;{k_on:.4f};{k_full:.4f};{k_mid:.4f};{k_off:.4f};1" '
                   f'{loop}/></text>')
    out.append(f'<line x1="{x1}" y1="180" x2="{x1}" y2="192" stroke="{t["rule"]}"/>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    assets = Path(__file__).resolve().parent.parent / "assets"
    assets.mkdir(exist_ok=True)
    for theme in THEMES:
        (assets / f"header-{theme}.svg").write_text(render(theme), encoding="utf-8")
        print(f"wrote assets/header-{theme}.svg")
