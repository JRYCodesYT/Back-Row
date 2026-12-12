"""Write a self-contained HTML comparison."""

import html
from pathlib import Path

from .settings import DISPLAYS, PAGE_LIMIT

ASSETS = Path(__file__).parent / "assets"


def render_report(name, preset, reports, total):
    stylesheet = (ASSETS / "report.css").read_text(encoding="utf-8")
    script = (ASSETS / "report.js").read_text(encoding="utf-8")
    esc = html.escape
    tallies = {
        key: sum(bool(r.get("by_display", {}).get(key, {}).get("lost")) for r in reports)
        for key in DISPLAYS
    }
    cards = []
    links = "".join(
        f'<option value="slide-{r["page"]}">Slide {r["page"]}{" · check" if r.get("lost") else ""}</option>'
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
        results = []
        headings = []
        originals = []
        previews = []
        for key, view in row["by_display"].items():
            label = (
                f"OCR missed {view['lost']} {'word' if view['lost'] == 1 else 'words'}"
                if view["lost"]
                else (
                    "No baseline text recognized"
                    if not row["baseline"]
                    else "OCR found all checked words"
                )
            )
            lines = []
            for full, part, fix, locations in view["lines"]:
                label_text = part.strip() or full.strip()
                label_short = (
                    label_text if len(label_text) <= 84 else label_text[:81].rstrip() + "…"
                )
                loc = ";".join(",".join(f"{n * 1000:.2f}" for n in box) for box in locations)
                lines.append(
                    f'<li><button type="button" class="note-jump" data-boxes="{loc}" title="{esc(full)}" aria-label="Locate {esc(label_text)} on Slide {page}"><span>{esc(label_short)}</span></button><p class="suggestion">{esc(fix)}</p></li>'
                )
            evidence = (
                f'<div class="notes-label">Review notes <span>{len(lines)}</span></div><ul class="lines">{"".join(lines)}</ul>'
                if lines
                else ""
            )
            estimation = (
                '<p class="source">Wording estimated by text recognition.</p>'
                if view["lost"] and not row.get("exact")
                else ""
            )
            rects = []
            for left, top, right, bottom in view["boxes"]:
                rects.append(
                    f'<rect x="{left * 1000:.2f}" y="{top * 1000:.2f}" width="{(right - left) * 1000:.2f}" height="{(bottom - top) * 1000:.2f}"/>'
                )
            overlays = (
                '<svg aria-hidden="true" viewBox="0 0 1000 1000" preserveAspectRatio="none">'
                + "".join(rects)
                + "</svg>"
            )
            headings.append(
                f'<small data-output="{key}" data-flagged="{"yes" if view["lost"] else "no"}">{esc(label)}</small>'
            )
            if evidence:
                results.append(f'<div data-output="{key}">{estimation}{evidence}</div>')
            originals.append(f'<div data-output="{key}">{overlays}</div>')
            risk_rects = []
            for (left, top, right, bottom), ink, contrast, raster, confidence in view[
                "seat_colors"
            ]:
                x = max(0, left * 1000 - 3)
                y = max(0, top * 1000 - 2)
                risk_rects.append(
                    f'<rect class="readability" x="{x:.2f}" y="{y:.2f}" width="{min(1000 - x, (right - left) * 1000 + 6):.2f}" height="{min(1000 - y, (bottom - top) * 1000 + 4):.2f}" rx="2" data-ink="{ink:.2f}" data-contrast="{contrast:.2f}" data-raster="{int(raster)}" data-proof="{confidence:.2f}"/>'
                )
            seat_overlay = (
                '<svg aria-hidden="true" viewBox="0 0 1000 1000" preserveAspectRatio="none">'
                + "".join(risk_rects)
                + "</svg>"
            )
            previews.append(
                f'<figure class="seat-plane" data-output="{key}"><img alt="Slide {page}, {DISPLAYS[key]} preview" src="{view["preview"]}">{seat_overlay}</figure>'
            )
        cards.append(
            f'<section id="slide-{page}" data-variants data-page="{page}" class="{"flagged" if row["lost"] else ""}"><h2>Slide {page} {"".join(headings)}</h2>'
            f'<details{" open" if (row["lost"] or page == 1) else ""}><summary>Compare views</summary><div class="pair">'
            f'<div><b>Original</b><figure><img alt="Original slide {page}" src="{row["original"]}">{"".join(originals)}</figure></div>'
            f'<div><b>From your seat</b><p class="seat-hint"></p><div class="seat-preview">{"".join(previews)}</div></div></div></details>{"".join(results)}</section>'
        )
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Back Row · Slide check</title><style>"""
        + stylesheet
        + """</style><main data-display="projector">"""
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
<input id="seat-distance" name="distance" type="range" min="0" max="100" value="40" step="1">
<div class="seat-labels" aria-hidden="true"><span>Near</span><span>Far</span></div>
</div>
</div>
</aside>
<p class="scope legend" id="room-note"><span class="ocr-key">OCR missed</span><span class="green">Readable</span><span class="amber">Borderline</span><span class="red">Hard to read</span><label class="strict-label" title="Flag more text for a wider range of viewers"><input type="checkbox" id="strict-check"> Stricter check</label></p></div>
{"".join(cards)}<footer>These are approximate display profiles, not measurements of your specific screen or room. Text inside photos and screenshots is only marked when confidently detected. An unmarked label is not a readability result. Check important slides in the actual room.</footer></main>"""
        + "<script>"
        + script
        + "</script></html>"
    )
