"""Both directions. A gate only tested on its refusal path is half tested.

The half usually skipped is ACCEPTANCE, and it is the half that fires on every good card. A
verifier that reports problems on correct output gets switched off within a week, and then it
catches nothing at all - so every refusal test here has an acceptance test beside it.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import verbatim  # noqa: E402

SPEC = {
    "eyebrow": "measured",
    "headline": ["Two gigabytes decided", "the whole *night.*"],
    "note": "the render needed 20 GB free, not 20 GB installed",
}


class Accepts(unittest.TestCase):
    def test_correct_card_has_no_problems(self):
        _img, manifest = verbatim.render(SPEC, 1080, 1080)
        self.assertEqual(verbatim.compare(SPEC, manifest), [])

    def test_accent_marker_is_not_treated_as_a_missing_word(self):
        spec = {"headline": ["Nothing *billed.*"]}
        _img, manifest = verbatim.render(spec, 800, 800)
        self.assertEqual(verbatim.compare(spec, manifest), [])

    def test_a_wrap_is_not_a_rewrite(self):
        """A note wrapped across lines still says the same thing."""
        spec = {"headline": ["Short"],
                "note": "a deliberately long note that will certainly wrap onto several lines "
                        "because it keeps going well past any sensible column width"}
        _img, manifest = verbatim.render(spec, 900, 900)
        self.assertEqual(verbatim.compare(spec, manifest), [])

    def test_small_frame_still_renders(self):
        spec = {"headline": ["Ship it."], "note": "small frame"}
        _img, manifest = verbatim.render(spec, 400, 400)
        self.assertEqual(verbatim.compare(spec, manifest), [])


class Refuses(unittest.TestCase):
    def _manifest(self):
        _img, manifest = verbatim.render(SPEC, 1080, 1080)
        return manifest

    def test_dropped_word_is_caught(self):
        manifest = self._manifest()
        for box in manifest:
            if box["text"] == "Two gigabytes decided":
                box["text"] = "Two gigabytes"
        problems = verbatim.compare(SPEC, manifest)
        self.assertTrue(any("decided" in p for p in problems), problems)

    def test_altered_digit_is_called_out_as_a_digit(self):
        manifest = [dict(b, text=b["text"].replace("20 GB", "120 GB")) for b in self._manifest()]
        problems = verbatim.compare(SPEC, manifest)
        self.assertTrue(any("DIGIT" in p for p in problems), problems)

    def test_invented_text_is_caught(self):
        manifest = self._manifest()
        manifest.append({"text": "Insights from us", "field": "note",
                         "x": 96, "y": 5000, "w": 10, "h": 10})
        problems = verbatim.compare(SPEC, manifest)
        self.assertTrue(any("added" in p for p in problems), problems)

    def test_copy_that_cannot_fit_raises_rather_than_clipping(self):
        with self.assertRaises(verbatim.Overflow):
            verbatim.render(
                {"headline": ["Supercalifragilisticexpialidocious "
                              "antidisestablishmentarianism"]}, 400, 400)

    def test_assert_verbatim_raises_with_every_problem_listed(self):
        manifest = [dict(b, text=b["text"].replace("20 GB", "120 GB")) for b in self._manifest()]
        with self.assertRaises(AssertionError) as ctx:
            verbatim.assert_verbatim(SPEC, manifest)
        self.assertIn("DIGIT", str(ctx.exception))


class Robustness(unittest.TestCase):
    def test_missing_font_files_never_stop_a_card(self):
        t = verbatim.Theme(base_font="/no/such.ttf", accent_font="/no/such2.ttf",
                           note_font="/no/such3.ttf")
        spec = {"headline": ["Still *drawn.*"], "note": "with no font files at all"}
        _img, manifest = verbatim.render(spec, 800, 800, theme=t)
        self.assertEqual(verbatim.compare(spec, manifest), [])

    def test_two_accent_words_on_one_line_is_a_clear_error(self):
        with self.assertRaises(verbatim.SpecError):
            verbatim.render({"headline": ["*one* and *two*"]}, 800, 800)

    def test_a_line_wholly_in_the_italic_accent_is_accepted(self):
        spec = {"headline": ["Thanks to", "*your name here.*"]}
        _img, manifest = verbatim.render(spec, 1080, 1080)
        self.assertEqual(verbatim.compare(spec, manifest), [])


class Geometry(unittest.TestCase):
    def test_nothing_is_drawn_below_the_safe_area(self):
        """The reason `safe` exists: vertical video covers the bottom of the frame."""
        theme = verbatim.Theme(safe=0.30)
        _img, manifest = verbatim.render(SPEC, 1080, 1920, theme=theme)
        limit = 1920 * 0.70
        for box in manifest:
            self.assertLessEqual(box["y"] + box["h"], limit + 1,
                                 "%r crosses the safe line" % box["text"])

    def test_type_scales_with_width_not_height(self):
        """A taller frame at the same width must not grow the type and clip the column."""
        square = verbatim.render(SPEC, 1080, 1080)[1]
        tall = verbatim.render(SPEC, 1080, 1920)[1]

        def widest(manifest):
            return max(b["w"] for b in manifest if b["field"] == "headline")

        self.assertAlmostEqual(widest(square), widest(tall), delta=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
