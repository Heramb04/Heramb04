"""Build assets/hero.svg: 3D ASCII thug-life glasses, swaying in a
three-quarter view, beside a
neofetch-style card, with an equalizer bouncing underneath.

Usage:
    python scripts/build_hero.py

Edit INFO below to change the card. Needs numpy.
"""
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

import glasses3d
from theme import DUNE, DUSK, GLINT, NEON, RULE, ROSE, SAND, window

ROOT = Path(__file__).resolve().parent.parent

# The neofetch card. Keep values under ~52 characters so they fit.
USER, HOST = "heramb", "dubai"
INFO = [
    ("Name", "Heramb Joshi"),
    ("Role", "AI-native engineer"),
    ("Based", "Dubai, UAE"),
    ("Does", "Ships AI products and the infra they run on"),
    ("Building", "Korve, a visual builder for AWS (beta)"),
    ("Serving", "Local LLMs with vLLM, self-hosted"),
    ("Infra", "Docker, Coolify, Cloudflare Tunnel, Tor"),
    ("Tools", "Claude Code, GitHub Actions, Linux"),
    ("Education", "Pursuing master's in CS (MCA)"),
    ("", "B.Sc. Cloud Computing (Hons.)"),
]

W, H = 1000, 500
PANEL_X0, PANEL_X1 = 26, 428          # left panel, the glasses live here
CARD_X, CARD_Y, CARD_FS, CARD_LH = 466, 80, 15, 26
LH_EM = 1.05                          # ASCII line height in em
# Pose: three-quarter view facing right (arms trailing off to the left), with a
# slow sway around it so the 3D shape reads.
POSE, SWAY = -0.62, 0.13              # radians
FRAMES, SPIN_SECONDS = 32, 4.0        # one sway cycle


def glasses_frames() -> tuple[list[list[str]], list[np.ndarray]]:
    cell_aspect = 0.6 / LH_EM
    frames, glints = [], []
    for k in range(FRAMES):
        a = POSE + SWAY * np.sin(2 * np.pi * k / FRAMES)
        lines, glint = glasses3d.render(80, 44, a, cell_aspect)
        frames.append(lines)
        glints.append(glint)
    # Crop every frame to the same box so the glasses spin in place.
    rows = [i for f in frames for i, l in enumerate(f) if l.strip()]
    cols = [j for f in frames for l in f for j, c in enumerate(l) if c != " "]
    r0, r1, c0, c1 = min(rows), max(rows) + 1, min(cols), max(cols) + 1
    return ([[l[c0:c1] for l in f[r0:r1]] for f in frames],
            [g[r0:r1, c0:c1] for g in glints])


def colored_row(text: str, glint) -> str:
    """Split a row into runs styled as glint (white), lit frame (sand) or shadow (dune)."""
    def tone(k: int, ch: str) -> str:
        if ch == " ":
            return ""
        if glint[k]:
            return "h"   # the lens glints
        i = glasses3d.RAMP.index(ch)
        return "d" if i <= 8 else "s"

    out, run, run_tone = [], "", None
    for k, ch in enumerate(text):
        t = tone(k, ch) or run_tone  # spaces join the current run
        if run and t != run_tone:
            out.append((run, run_tone))
            run = ""
        run += ch
        run_tone = t
    if run:
        out.append((run, run_tone))
    return "".join(
        f'<tspan class="{t}">{escape(r)}</tspan>' if t else escape(r) for r, t in out
    )


def build() -> str:
    frames, glints = glasses_frames()
    n_rows, n_cols = len(frames[0]), max(len(l) for f in frames for l in f)
    panel_w = PANEL_X1 - PANEL_X0
    char_w = panel_w / n_cols
    fs = char_w / 0.6
    lh = fs * LH_EM
    art_h = n_rows * lh
    eq_top = 420
    art_y0 = 46 + (eq_top - 46 - art_h) / 2   # centre between title bar and equalizer
    step = SPIN_SECONDS / FRAMES

    groups = []
    for k, frame in enumerate(frames):
        rows = []
        for i, line in enumerate(frame):
            if not line.strip():
                continue
            # The embedded font keeps the grid exact, so no textLength is needed.
            rows.append(f'<text x="{PANEL_X0}" y="{art_y0 + (i + 1) * lh:.1f}">{colored_row(line, glints[k][i])}</text>')
        groups.append(f'<g class="f" style="animation-delay:{k * step:.3f}s">{"".join(rows)}</g>')
    art = f'<g class="bob">{"".join(groups)}</g>'

    # Equalizer bars under the glasses.
    bars = []
    n_bars, bar_w, gap = 32, 7, 5.7
    total = n_bars * bar_w + (n_bars - 1) * gap
    bx0 = PANEL_X0 + (panel_w - total) / 2
    rng = np.random.default_rng(7)
    for b in range(n_bars):
        dur = rng.uniform(0.55, 1.25)
        delay = -rng.uniform(0, 1.2)
        h = 34 * (0.55 + 0.45 * np.sin(np.pi * (b + 0.5) / n_bars))  # taller in the middle
        bars.append(
            f'<rect class="eq" x="{bx0 + b * (bar_w + gap):.1f}" y="{eq_top + 40 - h:.1f}" '
            f'width="{bar_w}" height="{h:.1f}" rx="1.5" fill="url(#eqfill)" '
            f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
        )

    # --- card ---------------------------------------------------------------
    t0 = 0.5
    cmd = "neofetch"
    type_dur = 0.08 * len(cmd)
    t_out = t0 + type_dur + 0.25
    line_gap = 0.07

    def line(n: float, inner: str, delay: float) -> str:
        y = CARD_Y + n * CARD_LH
        return (f'<text class="o" x="{CARD_X}" y="{y}" font-size="{CARD_FS}" '
                f'style="animation-delay:{delay:.2f}s">{inner}</text>')

    def ts(text: str, color: str, bold: bool = False) -> str:
        weight = ' font-weight="700"' if bold else ""
        return f'<tspan fill="{color}"{weight}>{escape(text)}</tspan>'

    card = []
    prompt = ts("~ ", DUSK) + ts("$ ", NEON)
    card.append(f'<text x="{CARD_X}" y="{CARD_Y}" font-size="{CARD_FS}">{prompt}</text>')
    cmd_x = CARD_X + 4 * CARD_FS * 0.6
    card.append(
        f'<text x="{cmd_x:.1f}" y="{CARD_Y}" font-size="{CARD_FS}" fill="{SAND}" class="type" '
        f'style="animation-delay:{t0:.2f}s;animation-duration:{type_dur:.2f}s;'
        f'animation-timing-function:steps({len(cmd)})">{cmd}</text>'
    )
    n = 1.0
    host = ts(USER, NEON, True) + ts("@", ROSE, True) + ts(HOST, SAND, True)
    card.append(line(n, host, t_out)); n += 1
    card.append(line(n, ts("─" * (len(USER) + 1 + len(HOST)), RULE), t_out + line_gap)); n += 1
    key_w = max(len(k) for k, _ in INFO) + 2
    for j, (k, v) in enumerate(INFO):
        card.append(line(n, ts(k.ljust(key_w), NEON) + ts(v, SAND), t_out + (j + 2) * line_gap))
        n += 1
    n += 0.4
    swatch_delay = t_out + (len(INFO) + 2) * line_gap
    sw_y = CARD_Y + n * CARD_LH
    swatches = "".join(
        f'<rect x="{CARD_X + i * 30}" y="{sw_y - 13}" width="26" height="14" rx="2" fill="{c}"/>'
        for i, c in enumerate(("#0F1528", "#2A3456", DUSK, DUNE, SAND, NEON, ROSE, "#F4EEE3"))
    )
    card.append(f'<g class="o" style="animation-delay:{swatch_delay:.2f}s">{swatches}</g>')
    n += 1.4
    end_y = CARD_Y + n * CARD_LH
    end_delay = swatch_delay + 0.25
    card.append(f'<text x="{CARD_X}" y="{end_y}" font-size="{CARD_FS}" class="o" '
                f'style="animation-delay:{end_delay:.2f}s">{prompt}</text>')
    card.append(f'<rect class="cursor" x="{cmd_x:.1f}" y="{end_y - 13}" width="9" height="16" '
                f'fill="{ROSE}" style="animation-delay:{end_delay:.2f}s,{end_delay:.2f}s"/>')

    pct = 100 / FRAMES
    css = f"""
.f text{{font-size:{fs:.2f}px;}}
.h{{fill:{GLINT}}}.s{{fill:{SAND}}}.d{{fill:{DUNE}}}
.f{{visibility:hidden;animation:spin {SPIN_SECONDS}s step-end infinite;}}
.bob .f:first-child{{visibility:visible;}}
@keyframes spin{{0%{{visibility:visible}}{pct:.3f}%,100%{{visibility:hidden}}}}
.bob{{animation:bob 3.2s ease-in-out infinite;}}
@keyframes bob{{0%,100%{{transform:translateY(-5px)}}50%{{transform:translateY(5px)}}}}
.eq{{transform-box:fill-box;transform-origin:50% 100%;animation:eq 1s ease-in-out infinite alternate;}}
@keyframes eq{{0%{{transform:scaleY(.18)}}100%{{transform:scaleY(1)}}}}
.o{{animation:fade .2s ease-out both;}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
.type{{animation-name:reveal;animation-fill-mode:both;}}
@keyframes reveal{{from{{clip-path:inset(0 100% 0 0)}}to{{clip-path:inset(0 0 0 0)}}}}
.cursor{{animation:fade .01s both, blink 1.1s steps(1) infinite;}}
@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}.f{{visibility:hidden}}.bob .f:first-child{{visibility:visible}}}}
"""
    defs = (
        f'<linearGradient id="eqfill" x1="0" y1="1" x2="0" y2="0">'
        f'<stop offset="0" stop-color="{DUNE}"/><stop offset="0.6" stop-color="{SAND}"/>'
        f'<stop offset="1" stop-color="{NEON}"/></linearGradient>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{NEON}" stop-opacity="0.09"/>'
        f'<stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
    )
    glow = (f'<ellipse cx="{PANEL_X0 + panel_w / 2:.0f}" cy="{art_y0 + art_h / 2:.0f}" '
            f'rx="{panel_w * 0.62:.0f}" ry="{art_h * 0.7:.0f}" fill="url(#glow)"/>')
    divider = (f'<line x1="{CARD_X - 30}" y1="58" x2="{CARD_X - 30}" y2="{H - 24}" '
               f'stroke="{RULE}" stroke-dasharray="2 5"/>')
    body = glow + divider + art + "".join(bars) + "".join(card)
    return window(W, H, f"{USER}@{HOST}: ~", body, css=css, defs=defs,
                  label="Heramb Joshi: 3D ASCII thug-life glasses next to a neofetch-style profile card")


if __name__ == "__main__":
    out = ROOT / "assets" / "hero.svg"
    out.write_text(build(), encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size // 1024} KB)")
