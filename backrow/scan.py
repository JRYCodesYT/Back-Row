"""Locate slide text and estimate its readability in simulated views."""

import base64
import io
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from PIL import Image, ImageFilter, ImageStat

from .settings import DEFAULT_DISTANCE, DISPLAYS, DISTANCE_STEP, PAGE_LIMIT, PRESETS, SEAT_LIMITS

RESAMPLE = Image.Resampling.LANCZOS


@dataclass(frozen=True)
class Word:
    text: str
    key: str
    box: tuple
    line: tuple
    font_pt: float = 0
    weight: int = 0
    rgb: tuple = ()


def engine_path():
    program = shutil.which("tesseract")
    if not program and os.name == "nt":
        trial = (
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Tesseract-OCR/tesseract.exe"
        )
        program = str(trial) if trial.is_file() else None
    if not program:
        raise ValueError(
            "Install Tesseract OCR with English language data. See README.md for setup."
        )
    return program


def normalize(text):
    return "".join(re.findall(r"[^\W_]+", text.casefold(), re.UNICODE))


def read_words(raw, width, height, threshold):
    words = []
    # Tesseract TSV is not quoted CSV. An OCR quote is a literal character;
    # it must never make the parser consume coordinates from following rows.
    for record in raw.splitlines():
        cells = record.split("\t")
        if len(cells) != 12 or cells[0] != "5":
            continue
        try:
            conf = float(cells[10])
            if not threshold <= conf <= 100:
                continue
            x, y, w, h = (int(v) for v in cells[6:10])
            if not (
                w > 0 and h > 0 and x >= 0 and y >= 0 and x + w <= width + 1 and y + h <= height + 1
            ):
                continue
        except (TypeError, ValueError):
            continue
        txt = cells[11].strip()
        key = normalize(txt)
        if not key or len(txt) > 150:
            continue
        line = tuple(cells[2:5])
        words.append(
            Word(txt, key, (x / width, y / height, (x + w) / width, (y + h) / height), line)
        )
    return words


def png(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def read_image(image, tesseract, threshold, psm="11"):
    try:
        result = subprocess.run(
            [tesseract, "stdin", "stdout", "-l", "eng", "--oem", "1", "--psm", psm, "tsv"],
            input=png(image),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        raise ValueError("Text recognition timed out. Try a shorter PDF.") from None
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace")
        raise ValueError(
            "Couldn’t read slide text. Check that Tesseract’s English model is installed. "
            + (message.splitlines()[0][:180] if message else "")
        )
    return read_words(result.stdout.decode("utf-8", errors="replace"), *image.size, threshold)


def pdf_words(page):
    """Use indexed glyphs so the PDF's wording, not a guessed transcription, is shown."""
    import ctypes
    import pypdfium2.raw as raw
    from pypdfium2 import PdfiumError

    if page.get_rotation() != 0:
        return []
    left, bottom, right, top = page.get_bbox()
    width, height = right - left, top - bottom
    if width <= 0 or height <= 0:
        return []
    text = page.get_textpage()
    out = []
    current = []
    line = 0
    previous = None

    def emit():
        if not current:
            return
        label = "".join(ch for ch, _, _ in current)
        key = normalize(label)
        if not key:
            current.clear()
            return
        boxes = [v for _, v, _ in current]
        x1 = min(b[0] for b in boxes)
        y1 = min(b[1] for b in boxes)
        x2 = max(b[2] for b in boxes)
        y2 = max(b[3] for b in boxes)
        idx = current[0][2]
        pts = (
            median([float(raw.FPDFText_GetFontSize(text, i)) for _, _, i in current]) * 540 / height
        )
        weight = int(raw.FPDFText_GetFontWeight(text, idx))
        color = [ctypes.c_uint() for _ in range(4)]
        ok = raw.FPDFText_GetFillColor(text, idx, *(ctypes.byref(v) for v in color))
        if ok and color[3].value == 0:
            current.clear()
            return
        rgb = tuple(c.value for c in color[:3]) if ok else ()
        box = ((x1 - left) / width, (top - y2) / height, (x2 - left) / width, (top - y1) / height)
        out.append(Word(label, key, box, ("pdf", line), pts, weight, rgb))
        current.clear()

    try:
        if not 0 < text.count_chars() <= 12000:
            return []
        for i in range(text.count_chars()):
            cp = raw.FPDFText_GetUnicode(text, i)
            ch = chr(cp) if 0 < cp <= 0x10FFFF else " "
            if ch.isspace():
                emit()
                if ch in "\r\n":
                    line += 1
                    previous = None
                continue
            try:
                box = text.get_charbox(i)
            except (ValueError, PdfiumError):
                emit()
                continue
            x1, y1, x2, y2 = box
            if (
                x2 <= x1
                or y2 <= y1
                or x1 < left - 0.5
                or x2 > right + 0.5
                or y1 < bottom - 0.5
                or y2 > top + 0.5
            ):
                emit()
                continue
            if previous:
                px1, py1, px2, py2 = previous
                h = max(y2 - y1, py2 - py1)
                if abs((y1 + y2) - (py1 + py2)) / 2 > h * 0.72 or x2 < px1 - h * 0.5:
                    emit()
                    line += 1
                elif x1 - px2 > h * 0.9:
                    emit()
            current.append((ch, box, i))
            previous = box
        emit()
        return out
    except (ValueError, PdfiumError):
        return []
    finally:
        text.close()


def overlap(a, b):
    l, t, r, q = a
    L, T, R, Q = b
    area = max(1e-9, min((r - l) * (q - t), (R - L) * (Q - T)))
    return max(0, min(r, R) - max(l, L)) * max(0, min(q, Q) - max(t, T)) / area


def pixel_rect(word, image):
    l, t, r, b = word.box
    return (
        max(0, round(l * image.width)),
        max(0, round(t * image.height)),
        min(image.width, round(r * image.width)),
        min(image.height, round(b * image.height)),
    )


def raster_contrast(word, gray):
    rect = pixel_rect(word, gray)
    if rect[2] - rect[0] < 2 or rect[3] - rect[1] < 2:
        return 1
    hist = gray.crop(rect).histogram()
    size = sum(hist)

    def quantile(q):
        accum = 0
        for value, n in enumerate(hist):
            accum += n
            if accum >= size * q:
                return value / 255
        return 1

    def light(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return (light(quantile(0.88)) + 0.05) / (light(quantile(0.11)) + 0.05)


def raster_words(primary, second, original):
    gray = original.convert("L")
    trusted = []
    for w in primary:
        if len(w.key) < 2 or missing_words([w], second):
            continue
        l, t, r, b = pixel_rect(w, gray)
        if b - t < 7 or r - l < 5 or raster_contrast(w, gray) < 1.57:
            continue
        h = b - t
        margins = [
            gray.crop((l, max(0, t - h // 2), r, max(0, t - 1))),
            gray.crop((l, min(gray.height, b + 1), r, min(gray.height, b + h // 2 + 1))),
        ]
        noise = [ImageStat.Stat(m).stddev[0] for m in margins if m.width and m.height]
        if not noise or min(noise) > 25 or sum(noise) / len(noise) > 39:
            continue
        trusted.append(w)
    return trusted


def baseline_words(pdf_text, ocr_text):
    if not pdf_text:
        return ocr_text
    # Preserve embedded wording where the text layer and scan cover the same place.
    extras = [w for w in ocr_text if not any(overlap(w.box, p.box) > 0.30 for p in pdf_text)]
    return pdf_text + extras


def display_effect(preset, display):
    _, width, glare, blur = PRESETS[preset]
    if display == "monitor":
        return round(width * 1.65), (0.10 if preset == "bright" else 0.025), 0.15
    if display == "tv":
        return round(width * 1.30), (0.17 if preset == "bright" else 0.07), 0.24
    return width, glare, blur


def simulate(image, preset, display="projector"):
    width, glare, blur = display_effect(preset, display)
    height = max(1, round(image.height * width / image.width))
    small = image.resize((width, height), RESAMPLE).filter(ImageFilter.GaussianBlur(blur))
    washed = Image.blend(small, Image.new("RGB", small.size, (246, 244, 234)), glare)
    return washed.resize(image.size, Image.Resampling.BICUBIC)


def center(word):
    a, b, c, d = word.box
    return ((a + c) / 2, (b + d) / 2)


def missing_words(original, projected):
    by_word = {}
    for q in projected:
        by_word.setdefault(q.key, []).append(q)
    missed = []
    for word in original:
        x, y = center(word)
        opts = by_word.get(word.key, [])
        possible = []
        for j, candidate in enumerate(opts):
            px, py = center(candidate)
            if abs(x - px) <= max(0.012, min(0.034, (word.box[2] - word.box[0]) * 0.25)) and abs(
                y - py
            ) <= max(0.010, min(0.025, (word.box[3] - word.box[1]) * 0.8)):
                possible.append((abs(x - px) + abs(y - py), j))
        if possible:
            opts.pop(min(possible)[1])
        else:
            missed.append(word)
    return missed


def approximate_contrast(word, image, preset, display):
    if not word.rgb:
        return None
    l, t, r, b = word.box
    x1, y1, x2, y2 = (round(v * n) for v, n in zip((l, t, r, b), (image.width, image.height) * 2))
    # Samples above and below the word, away from its ink. Ignore busy backgrounds.
    pad = max(2, round((y2 - y1) * 0.19))
    upper = image.crop((max(0, x1), max(0, y1 - 2 * pad), min(image.width, x2), max(0, y1 - pad)))
    lower = image.crop(
        (
            max(0, x1),
            min(image.height, y2 + pad),
            min(image.width, x2),
            min(image.height, y2 + 2 * pad),
        )
    )
    patches = [ImageStat.Stat(i) for i in (upper, lower) if i.width and i.height]
    if not patches or any(max(st.stddev) > 42 for st in patches):
        return None
    bg = tuple(median(st.median[i] for st in patches) for i in range(3))
    _, glare, _ = display_effect(preset, display)

    def light(rgb):
        vals = [(v * (1 - glare) + glare * w) / 255 for v, w in zip(rgb, (246, 244, 234))]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
        return sum(v * k for v, k in zip(linear, (0.2126, 0.7152, 0.0722)))

    lo, hi = sorted((light(word.rgb), light(bg)))
    direction = "darker" if light(word.rgb) < light(bg) else "lighter"
    return (hi + 0.05) / (lo + 0.05), direction


def center_seat_flag(metrics):
    _, clear, _, marginal = SEAT_LIMITS["normal"]
    scale = 1 - DEFAULT_DISTANCE * DISTANCE_STEP
    return any(
        h * scale < clear or 0 < c < marginal or (p > 0 and 1 + (p - 1) * scale < 3.0)
        for _, _, _, h, c, _, p in metrics
    )


def visible_words(words, original):
    """Do not score PDF text that has no visible ink at its indexed location."""
    gray = original.convert("L")
    return [word for word in words if raster_contrast(word, gray) >= 1.12]


def seat_metrics(runs, original, projected, preset, display):
    width, _, _ = display_effect(preset, display)
    height = width * original.height / original.width
    # Sample the raster at the same dimensions as the exported seat preview.
    preview = projected.convert("L")
    preview.thumbnail((720, 480), RESAMPLE)
    gray = preview
    result = []
    for index, run in enumerate(runs):
        # Match like-sized words using a common glyph height: a descender in
        # "bikes" or "compete" should not independently alter the verdict.
        for w in run:
            peers = [
                other for other in run
                if ((w.font_pt and other.font_pt and abs(w.font_pt - other.font_pt) <= 0.5)
                    or (not w.font_pt and not other.font_pt
                        and abs(w.box[3] - other.box[3])
                        <= 0.24 * max(w.box[3] - w.box[1], other.box[3] - other.box[1])))
            ]
            ink = median(q.box[3] - q.box[1] for q in peers or [w]) * height
            estimated = approximate_contrast(w, original, preset, display)
            measured = raster_contrast(w, gray)
            if estimated is None:
                # On a flat background a ratio around 1 is a real weak mark;
                # on a textured background it is not a reliable text estimate.
                rect = pixel_rect(w, gray)
                _, top, _, bottom = rect
                pad = max(2, (bottom - top) // 3)
                left, _, right, _ = rect
                samples = [
                    gray.crop((left, max(0, top - pad - 1), right, max(0, top - 1))),
                    gray.crop((left, min(gray.height, bottom + 1), right,
                               min(gray.height, bottom + pad + 1))),
                ]
                stats = [ImageStat.Stat(p) for p in samples if p.width and p.height]
                trustworthy = stats and max(st.stddev[0] for st in stats) < 17
                estimated = (measured if trustworthy else 0, "")
            contrast, direction = estimated
            # Do not treat arbitrary photo texture as reliable glyph contrast.
            detail = measured if w.rgb or contrast > 0 else 0
            result.append((index, w.text, w.box, ink, contrast, direction, detail))
    return result


def counter_candidates(words, index, count):
    # Only consider isolated, compact page/total counters in the footer.
    lane = [
        w for w in words if w.box[0] >= 0.76 and w.box[1] >= 0.88 and w.box[3] - w.box[1] <= 0.045
    ]
    for first in lane:
        x, y = center(first)
        group = sorted((w for w in lane if abs(center(w)[1] - y) < 0.013), key=lambda w: w.box[0])
        if not group or first != group[0]:
            continue
        left, top = group[0].box[:2]
        right = max(w.box[2] for w in group)
        if right - left > 0.13 or any(
            w.box[0] < left and left - w.box[2] < 0.06 and abs(center(w)[1] - y) < 0.013
            for w in words
        ):
            continue
        label = " ".join(w.text for w in group).strip()
        match = re.fullmatch(r"([0-9]{1,3})(?:\s*/\s*|\s+)([0-9]{1,3})", label)
        if match and (int(match[1]), int(match[2])) == (index, count):
            yield (left, top, right, max(w.box[3] for w in group))


def same_counter_spot(a, b):
    return abs(a[1] - b[1]) <= 0.018 and abs(a[2] - b[2]) <= 0.025 and abs(a[0] - b[0]) <= 0.04


def find_counters(doc, limit, count):
    found = {}
    for idx in range(limit):
        page = doc[idx]
        try:
            candidates = list(counter_candidates(pdf_words(page), idx + 1, count))
        finally:
            page.close()
        if candidates:
            found[idx + 1] = candidates
    threshold = max(3, (limit * 3 + 4) // 5)
    return {
        idx: box
        for idx, candidates in found.items()
        for box in candidates
        if sum(any(same_counter_spot(box, q) for q in other) for other in found.values())
        >= threshold
    }


def without_counter(words, box):
    if box is None:
        return words
    l, t, r, b = box
    # Keep unrelated nearby content, but remove an OCR token that spans the slash.
    return [
        w
        for w in words
        if not (
            l - 0.008 <= center(w)[0] <= r + 0.008
            and t - 0.009 <= center(w)[1] <= b + 0.009
            and w.box[0] >= l - 0.014
            and w.box[2] <= r + 0.014
        )
    ]


def text_runs(words):
    lines = {}
    for word in words:
        lines.setdefault(word.line, []).append(word)
    runs = []
    for line in lines.values():
        current = []
        for w in sorted(line, key=lambda q: q.box[0]):
            if current and w.box[0] - current[-1].box[2] > 0.075:
                runs.append(current)
                current = []
            current.append(w)
        if current:
            runs.append(current)
    return runs


def draw_image(img):
    img = img.copy()
    img.thumbnail((720, 480), RESAMPLE)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=83)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def check(pdf, preset, out, progress=lambda *_: None, display_name=None):
    import pypdfium2 as pdfium

    from .report import render_report

    source = Path(pdf).expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".pdf":
        raise ValueError("Choose a PDF exported from your slide deck.")
    if source.stat().st_size > 80 * 1024 * 1024:
        raise ValueError("PDF is larger than 80 MB. Export a smaller copy.")
    target = Path(out).expanduser().resolve()
    if target.exists():
        raise ValueError("Choose a new report name. Existing files won’t be overwritten.")
    tesseract = engine_path()
    try:
        doc = pdfium.PdfDocument(source)
    except pdfium.PdfiumError:
        raise ValueError(
            "Could not open this PDF. If it’s password-protected, export an unlocked copy."
        ) from None
    reports = []
    try:
        count = len(doc)
        if not count:
            raise ValueError("This PDF has no pages.")
        limit = min(count, PAGE_LIMIT)
        counters = find_counters(doc, limit, count)
        for idx in range(limit):
            progress(idx + 1, limit)
            page = doc[idx]
            try:
                w, h = page.get_size()
                if w < 1 or h < 1 or max(w / h, h / w) > 5:
                    reports.append(
                        {
                            "page": idx + 1,
                            "error": "Unusual page shape; couldn’t simulate this slide.",
                        }
                    )
                    continue
                exact = pdf_words(page)
                bitmap = page.render(scale=min(1600 / w, 1100 / h))
                try:
                    original = bitmap.to_pil().convert("RGB")
                finally:
                    bitmap.close()
            finally:
                page.close()
            exact = visible_words(exact, original)
            clear_words = read_image(original, tesseract, 65)
            extras = baseline_words(exact, clear_words)[len(exact) :]
            if extras:
                second = read_image(original, tesseract, 62, "3")
                extras = raster_words(extras, second, original)
            baseline = without_counter(exact + extras, counters.get(idx + 1))
            by_display = {}
            runs = text_runs(baseline)
            for display in DISPLAYS:
                projected = simulate(original, preset, display)
                metrics = seat_metrics(runs, original, projected, preset, display)
                by_display[display] = {
                    "flagged": center_seat_flag(metrics),
                    "preview": draw_image(projected),
                    "words": metrics,
                }
            reports.append(
                {
                    "page": idx + 1,
                    "flagged": by_display["projector"]["flagged"],
                    "original": draw_image(original),
                    "by_display": by_display,
                }
            )
    except pdfium.PdfiumError as error:
        raise ValueError(
            "Couldn't read a slide in this PDF. Try exporting a fresh copy."
        ) from error
    finally:
        doc.close()
    with target.open("x", encoding="utf-8") as f:
        f.write(render_report(display_name or source.name, preset, reports, count))
    return target, reports
