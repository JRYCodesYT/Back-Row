import unittest

from PIL import Image, ImageDraw

from back_row import estimate_progress
from backrow.report import render_report
from backrow.scan import (
    Word,
    counter_candidates,
    display_effect,
    line_groups,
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
        self.assertEqual(line_groups([first, second], [second])[0][3], [second.box])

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

    def test_report_escapes_filename_and_embeds_its_assets(self):
        markup = render_report("Slides <Draft>.pdf", "back", [], 0)
        self.assertIn("Slides &lt;Draft&gt;.pdf", markup)
        self.assertIn("function highlightSeat", markup)
        self.assertIn(".note-jump", markup)
