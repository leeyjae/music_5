import unittest

from streamlit_app import (
    FIXED_REST_BEAT,
    FIXED_REST_COLUMN,
    REST_NOTE,
    _normalize_score,
    _validated_score,
)


class FixedRestTest(unittest.TestCase):
    def test_rest_is_forced_to_left_bottom(self) -> None:
        score = [["" for _ in range(6)] for _ in range(2)]
        score[0][5] = REST_NOTE

        normalized = _normalize_score(score)

        self.assertEqual(normalized[FIXED_REST_COLUMN][FIXED_REST_BEAT], REST_NOTE)
        self.assertEqual(normalized[0][5], "")
        self.assertIsNotNone(_validated_score(normalized))

    def test_rest_is_rejected_outside_fixed_cell(self) -> None:
        score = [["" for _ in range(6)] for _ in range(2)]
        score[FIXED_REST_COLUMN][FIXED_REST_BEAT] = REST_NOTE
        score[0][0] = REST_NOTE

        self.assertIsNone(_validated_score(score))

    def test_rest_is_not_editable_in_component_palette(self) -> None:
        from pathlib import Path

        html = (Path(__file__).parents[1] / "components/danso_score/index.html").read_text(
            encoding="utf-8"
        )

        palette = html.split("const PALETTE_NOTES = [", 1)[1].split("];", 1)[0]
        self.assertNotIn("쉼표", palette)
        self.assertIn("const FIXED_REST_CELL = [1, 5]", html)

