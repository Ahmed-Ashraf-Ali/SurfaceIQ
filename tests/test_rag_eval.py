import unittest

from backend.app.services.sop_eval import SopEvalCase, evaluate_retrieval


class TestRagEvaluation(unittest.TestCase):

    def test_en_retrieval_mrr_and_coverage(self):
        cases = [
            SopEvalCase(
                question="DEFECT FOUND scratch",
                language="en",
                keywords=["SOP-01", "rework", "15 mm"],
            ),
            SopEvalCase(
                question="DEFECT FOUND dent",
                language="en",
                keywords=["SOP-02", "quarantine", "5 mm"],
            ),
            SopEvalCase(
                question="DEFECT FOUND scratch dent multiple combined defects",
                language="en",
                keywords=["SOP-03", "quarantined"],
            ),
            SopEvalCase(
                question="PASS clean panel release verification",
                language="en",
                keywords=["SOP-04", "PASS", "release"],
            ),
        ]

        for case in cases:
            metrics = evaluate_retrieval(case, k=4, api_key="")
            self.assertGreater(metrics.mrr, 0.4, f"Low MRR for {case.question}")
            self.assertGreater(metrics.ndcg, 0.4, f"Low nDCG for {case.question}")
            self.assertEqual(
                metrics.keyword_coverage,
                100.0,
                f"Missing keywords for {case.question}",
            )

    def test_ar_retrieval_mrr_and_coverage(self):
        cases = [
            SopEvalCase(
                question="DEFECT FOUND scratch خدش",
                language="ar",
                keywords=["SOP-01", "خدش"],
            ),
            SopEvalCase(
                question="DEFECT FOUND dent انبعاج",
                language="ar",
                keywords=["SOP-02", "انبعاج"],
            ),
            SopEvalCase(
                question="اجتاز الفحص صفيحة سليمة",
                language="ar",
                keywords=["SOP-04", "PASS"],
            ),
        ]

        for case in cases:
            metrics = evaluate_retrieval(case, k=4, api_key="")
            self.assertGreater(metrics.mrr, 0.4, f"Low MRR for {case.question}")
            self.assertEqual(
                metrics.keyword_coverage,
                100.0,
                f"Missing keywords for {case.question}",
            )
