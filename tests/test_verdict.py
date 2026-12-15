import unittest

from backend.app.schemas.inspection import Detection
from backend.app.services.verdict import determine_verdict


class TestVerdict(unittest.TestCase):

    def setUp(self):
        self.scratch = Detection(
            label="scratch",
            score=0.95,
            bbox_xyxy=(10, 20, 100, 150),
        )

        self.dent = Detection(
            label="dent",
            score=0.80,
            bbox_xyxy=(200, 250, 350, 400),
        )

    def test_clean_image(self):
        result = determine_verdict([])

        self.assertEqual(result.verdict, "PASS")
        self.assertEqual(result.defect_count, 0)

    def test_single_scratch(self):
        result = determine_verdict([self.scratch])

        self.assertEqual(result.verdict, "DEFECT FOUND")
        self.assertEqual(result.defect_count, 1)

    def test_single_dent(self):
        result = determine_verdict([self.dent])

        self.assertEqual(result.verdict, "DEFECT FOUND")
        self.assertEqual(result.defect_count, 1)

    def test_mixed_defects(self):
        result = determine_verdict([
            self.scratch,
            self.dent,
        ])

        self.assertEqual(result.verdict, "DEFECT FOUND")
        self.assertEqual(result.defect_count, 2)

    def test_multiple_defects(self):
        result = determine_verdict([
            self.scratch,
            self.scratch,
            self.dent,
            self.dent,
            self.dent,
        ])

        self.assertEqual(result.verdict, "DEFECT FOUND")
        self.assertEqual(result.defect_count, 5)

    def test_reference_image_prediction(self):
        detection = Detection(
            label="dent",
            score=0.26243963837623596,
            bbox_xyxy=(
                2470.8583984375,
                734.1617431640625,
                2557.052734375,
                1051.9686279296875,
            ),
        )

        result = determine_verdict([detection])

        self.assertEqual(result.verdict, "DEFECT FOUND")
        self.assertEqual(result.defect_count, 1)

    def test_missing_inference_result(self):
        with self.assertRaises(TypeError):
            determine_verdict(None)


if __name__ == "__main__":
    unittest.main()