"""Write a self-contained HTML comparison."""

import base64
import hashlib
import html
import json
from pathlib import Path

from .settings import DEFAULT_DISTANCE, DISPLAYS, DISTANCE_STEP, PAGE_LIMIT, SEAT_LIMITS

ASSETS = Path(__file__).parent / "assets"


def render_report(name, preset, reports, total):
    stylesheet = (ASSETS / "report.css").read_text(encoding="utf-8")
    script = (ASSETS / "report.js").read_text(encoding="utf-8")
    # Permit exactly the embedded script and local data-URI slide images.
    script_hash = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode("ascii")
    csp = (
        "default-src 'none'; base-uri 'none'; form-action 'none'; "
        "img-src data:; style-src 'unsafe-inline'; "
        f"script-src 'sha256-{script_hash}'"
    )
    esc = html.escape
    limits = esc(json.dumps(SEAT_LIMITS), quote=True)
    tallies = {
        key: sum(bool(r.get("by_display", {}).get(key, {}).get("flagged")) for r in reports)
        for key in DISPLAYS
    }
    cards = []
    links = "".join(
        f'<option value="slide-{r["page"]}">Slide {r["page"]}{" · check" if r.get("flagged") else ""}</option>'
        for r in reports
    )
    summary = "".join(
        f'<strong data-output="{key}">{count} of {len(reports)} slides to check</strong>'
        for key, count in tallies.items()
    )
    for row in reports:
        page = row["page"]
        if row.get("error"):
            cards.append(
                f'<section id="slide-{page}"><h2>Slide {page}</h2><p>{esc(row["error"])}</p></section>'
            )
            continue
        headings = []
        previews = []
        for key, view in row["by_display"].items():
            flagged = "yes" if view["flagged"] else "no"
            headings.append(f'<small data-output="{key}" data-flagged="{flagged}"></small>')
            marks = []
            for run, word, (l, t, r, b), ink, contrast, direction, detail in view["words"]:
                box = ",".join(f"{n * 1000:.2f}" for n in (l, t, r, b))
                marks.append(
                    f'<rect class="readability" role="button" tabindex="-1" x="{l * 1000:.2f}" y="{t * 1000:.2f}" '
                    f'width="{(r - l) * 1000:.2f}" height="{(b - t) * 1000:.2f}" rx="2" '
                    f'data-box="{box}" data-run="{run}" data-word="{esc(word)}" '
                    f'data-ink="{ink:.4f}" data-contrast="{contrast:.4f}" '
                    f'data-tone="{direction}" data-detail="{detail:.4f}"/>'
                )
            overlay = (
                '<svg role="group" aria-label="Word scores; use the arrow keys to move" viewBox="0 0 1000 1000" preserveAspectRatio="none">'
                + "".join(marks)
                + "</svg>"
            )
            previews.append(
                f'<figure class="seat-plane" data-output="{key}"><img alt="Slide {page}, '
                f'{DISPLAYS[key]} preview" src="{view["preview"]}">{overlay}</figure>'
            )
        cards.append(
            f'<section id="slide-{page}" data-variants data-page="{page}" class="{"flagged" if row["flagged"] else ""}"><h2>Slide {page} {"".join(headings)}</h2>'
            f'<details{" open" if (row["flagged"] or page == 1) else ""}><summary>Compare views</summary><div class="pair">'
            f'<div><b>Original</b><figure><img alt="Original slide {page}" src="{row["original"]}"></figure></div>'
            f'<div><b>From your seat</b><p class="seat-hint"></p><div class="seat-preview">{"".join(previews)}</div></div></div></details><div class="live-notes" hidden><div class="notes-label">Suggested fixes <span></span></div><ul class="lines"></ul></div></section>'
        )
    return (
        f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{esc(csp, quote=True)}"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Back Row · Slide check</title><style>"""
        + stylesheet
        + f"""</style><main data-display="projector" data-limits="{limits}" data-default-distance="{DEFAULT_DISTANCE}" data-distance-step="{DISTANCE_STEP}">"""
        + f"""<header><div><h1>Back Row</h1>
<p class="deck">{esc(name)}</p></div><div class="header-meta">

<p class="summary" aria-live="polite">{summary}</p></div>
{("<p>Only the first " + str(PAGE_LIMIT) + " of " + str(total) + " pages were scanned.</p>") if total > len(reports) else ""}</header>
<div class="review-tools" id="review-tools">
<div class="controls" aria-label="Slide review controls">
<div class="display-control"><label for="display-type">Display</label>
<select id="display-type"><option value="projector">Projector</option><option value="tv">TV</option><option value="monitor">Monitor</option></select></div>
<label class="control-foot"><input type="checkbox" id="show-highlights" checked> Show highlights</label>
<div class="jump display-control"><label for="jump-slide">Go to</label><select id="jump-slide"><option value="">Choose slide</option>{links}</select></div>
</div>
<aside class="room-panel" aria-label="Seat diagram">
<h2>Seat diagram</h2>
<canvas id="room-scene" class="room-scene" width="560" height="328" role="img" aria-label="Diagram of a head facing a flat screen. The sliders move the viewer sideways and closer to or farther from the display."></canvas>
<div class="room-toolbar"><span id="room-position">Center seat</span><button type="button" id="seat-reset">Reset seat</button></div>
<div class="seat-control">
<div class="seat-axis">
<label for="seat-slider">Angle</label>
<input id="seat-slider" name="seat" type="range" min="-100" max="100" value="0" step="1" aria-valuetext="Center seat">
<div class="seat-labels" aria-hidden="true"><span>Left</span><span>Center</span><span>Right</span></div>
</div>
<div class="seat-axis">
<label for="seat-distance">Distance</label>
<input id="seat-distance" name="distance" type="range" min="0" max="100" value="{DEFAULT_DISTANCE}" step="1">
<div class="seat-labels" aria-hidden="true"><span>Near</span><span>Far</span></div>
</div>
</div>
</aside>
<p class="scope legend" id="room-note"><span class="score-key" title="0-3: hard to read; 4-7: check; 8-10: likely readable">Readability <span>0</span><i aria-hidden="true"></i><span>10</span></span><span class="word-hint">Hover or tap a word for its score and fix</span><label class="strict-label" title="Flag more text for a wider range of viewers"><input type="checkbox" id="strict-check"> Stricter check</label></p></div>
{"".join(cards)}<footer>These are approximate display profiles, not measurements of your specific screen or room. The colors estimate text size, contrast, and detail in the rendered preview, not whether OCR can spell the word. Unmarked text was not reliably recognized or scored. Check important slides in the actual room.</footer></main>"""
        + """<aside id="word-tip" class="word-tip" role="tooltip" hidden>
<div><strong></strong><b></b></div><p class="tip-reason"></p><p class="tip-fix"></p></aside>"""
        + "<script>"
        + script
        + "</script></html>"
    )
