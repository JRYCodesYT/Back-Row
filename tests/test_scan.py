import base64
import hashlib
import html
import re
import unittest

from PIL import Image, ImageDraw, ImageFilter

from back_row import estimate_progress
from backrow.report import render_report
from backrow.scan import (
    Word,
    counter_candidates,
    display_effect,
    center_seat_flag,
    seat_metrics,
    text_runs,
    visible_words,
    missing_words,
    raster_words,
    read_words,
    simulate,
)


class ScanTests(unittest.TestCase):
    def test_ocr_quote_does_not_consume_next_tsv_row(self):
        data = '5\t1\t1\t1\t1\t1\t2\t2\t5\t5\t85\t"quoted\n5\t1\t1\t1\t1\t2\t9\t2\t5\t5\t85\t5'
        self.assertEqual([w.text for w in read_words(data, 30, 30, 60)], ['"quoted', "5"])

    def test_repeated_word_matches_by_location(self):
        first = Word("Total", "total", (0.1, 0.2, 0.2, 0.25), ("pdf", 1))
        second = Word("Total", "total", (0.6, 0.5, 0.7, 0.55), ("pdf", 2))
        self.assertEqual(missing_words([first, second], [first]), [second])

    def test_counter_must_be_at_the_footer(self):
        def counter(x, y):
            return [
                Word("04", "04", (x, y, x + 0.014, y + 0.017), ("pdf", 3)),
                Word("10", "10", (x + 0.025, y, x + 0.04, y + 0.017), ("pdf", 3)),
            ]

        self.assertTrue(list(counter_candidates(counter(0.87, 0.91), 4, 10)))
        self.assertFalse(list(counter_candidates(counter(0.12, 0.2), 4, 10)))
        self.assertFalse(list(counter_candidates(counter(0.87, 0.91), 3, 10)))

    def test_raster_candidate_needs_two_reads(self):
        original = Image.new("RGB", (200, 160), "white")
        ImageDraw.Draw(original).rectangle((22, 42, 75, 50), fill="black")
        word = Word("Rack", "rack", (0.1, 0.25, 0.4, 0.338), ("1", "1", "1"))
        self.assertEqual(raster_words([word], [], original), [])
        self.assertEqual(raster_words([word], [word], original), [word])

    def test_equal_font_uses_equal_size_estimates_despite_descenders(self):
        original = Image.new("RGB", (1600, 900), "white")
        bikes = Word("bikes", "bikes", (0.16, 0.20, 0.21, 0.218), ("pdf", 1), 18, 400, (0, 0, 0))
        compete = Word("compete", "compete", (0.22, 0.20, 0.30, 0.223), ("pdf", 1), 18, 400, (0, 0, 0))
        small = Word("tiny", "tiny", (0.31, 0.21, 0.34, 0.22), ("pdf", 1), 9, 400, (0, 0, 0))
        gray = Word("gray", "gray", (0.35, 0.20, 0.40, 0.22), ("pdf", 1), 18, 400, (196, 196, 196))
        metrics = seat_metrics(
            text_runs([bikes, compete, small, gray]),
            original, simulate(original, "back"), "back", "projector",
        )
        b, c, tiny, dim = metrics
        self.assertEqual(b[3:], c[3:])
        self.assertEqual(center_seat_flag([b]), center_seat_flag([c]))
        self.assertLess(tiny[3], b[3])
        self.assertGreater(tiny[4], dim[4])
        self.assertEqual(dim[5], "darker")
        self.assertTrue(center_seat_flag([tiny]))
        self.assertTrue(center_seat_flag([dim]))

    def test_preview_detail_can_flag_high_contrast_text(self):
        original = Image.new("RGB", (720, 480), "white")
        draw = ImageDraw.Draw(original)
        for x in range(81, 175, 9):
            draw.rectangle((x, 100, x + 3, 122), fill="black")
        word = Word("read", "read", (0.11, 0.20, 0.25, 0.26), ("pdf", 1), 20, 400, (0, 0, 0))
        crisp = seat_metrics([[word]], original, original, "back", "monitor")[0]
        blurred = seat_metrics([[word]], original, original.filter(ImageFilter.GaussianBlur(8)), "back", "monitor")[0]
        self.assertEqual(crisp[3:6], blurred[3:6])
        self.assertGreater(crisp[6], blurred[6])
        self.assertFalse(center_seat_flag([crisp]))
        self.assertTrue(center_seat_flag([blurred]))

    def test_blank_pdf_text_is_not_scored(self):
        image = Image.new("RGB", (100, 100), "white")
        word = Word("hidden", "hidden", (0.1, 0.1, 0.5, 0.25), ("pdf", 1))
        self.assertEqual(visible_words([word], image), [])
        ImageDraw.Draw(image).rectangle((15, 13, 44, 20), fill="black")
        self.assertEqual(visible_words([word], image), [word])

    def test_metric_text_is_escaped(self):
        view = {"flagged": False, "preview": "", "words": [
            (0, 'a"<b>', (0.1, 0.1, 0.2, 0.2), 10, 8, "darker", 4.1),
        ]}
        markup = render_report("Test", "back", [{
            "page": 1, "flagged": False, "original": "", "by_display": {"projector": view},
        }], 1)
        self.assertIn('data-word="a&quot;&lt;b&gt;"', markup)
        self.assertNotIn("OCR missed", markup)
        self.assertIn('id="word-tip" class="word-tip" role="tooltip" hidden', markup)
        self.assertIn('class="readability" role="button" tabindex="-1"', markup)
        self.assertIn("Hover or tap a word", markup)

    def test_monitor_uses_more_detail_than_projector(self):
        monitor_width, _, _ = display_effect("back", "monitor")
        projector_width, _, _ = display_effect("back", "projector")
        self.assertGreater(monitor_width, projector_width)
        original = Image.new("RGB", (960, 540), "white")
        self.assertEqual(simulate(original, "back").size, original.size)

    def test_status_estimate_waits_for_completed_slide(self):
        self.assertIn("Estimating", estimate_progress(1, 10, 0))
        self.assertIn("About 30 sec left", estimate_progress(2, 10, 3))
        self.assertIn("Under 5 sec left", estimate_progress(10, 10, 27))

    def test_report_disallows_external_loads_and_allows_only_its_own_script(self):
        markup = render_report("Test", "back", [], 0)
        csp = html.unescape(re.search(
            r'http-equiv="Content-Security-Policy" content="([^"]+)"', markup
        ).group(1))
        script = markup.split("<script>", 1)[1].split("</script>", 1)[0]
        expected = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode("ascii")
        self.assertIn("default-src 'none'", csp)
        self.assertIn("form-action 'none'", csp)
        self.assertIn("img-src data:", csp)
        self.assertIn("script-src 'sha256-" + expected + "'", csp)

    def test_report_escapes_filename_and_embeds_its_assets(self):
        markup = render_report("Slides <Draft>.pdf", "back", [], 0)
        self.assertIn("Slides &lt;Draft&gt;.pdf", markup)
        self.assertIn("function highlightSeat", markup)
        self.assertIn(".note-jump", markup)
