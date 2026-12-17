import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.app.main import explain_inspection
from backend.app.schemas.explanation import ExplainRequest
from backend.app.services.auth import AuthenticatedUser
from backend.app.services.sop_explainer import (
    SopUnavailableError,
    generate_sop_explanation,
)
from backend.app.services.sop_rag import load_sop_chunks, retrieve_sop_passages


class TestSopRagAndExplainer(unittest.TestCase):

    def test_load_bilingual_sample_sops(self):
        chunks = load_sop_chunks()
        en_chunks = [c for c in chunks if c.language == "en"]
        ar_chunks = [c for c in chunks if c.language == "ar"]

        self.assertGreaterEqual(len(en_chunks), 4)
        self.assertGreaterEqual(len(ar_chunks), 4)

    def test_lexical_retrieval_matches_en_and_ar(self):
        en_hits = retrieve_sop_passages(
            "DEFECT FOUND scratch",
            language="en",
            api_key="",
        )
        ar_hits = retrieve_sop_passages(
            "DEFECT FOUND dent انبعاج",
            language="ar",
            api_key="",
        )

        self.assertTrue(any(chunk.sop_id == "SOP-01" for chunk, _ in en_hits))
        self.assertTrue(any(chunk.sop_id == "SOP-02" for chunk, _ in ar_hits))

    def test_missing_api_key_raises_unavailable(self):
        with self.assertRaises(SopUnavailableError):
            generate_sop_explanation(
                verdict="DEFECT FOUND",
                detections=[],
                language="en",
                api_key="",
            )

    def test_no_relevant_sop_returns_ungrounded_without_llm_call(self):
        with patch("backend.app.services.sop_explainer.retrieve_sop_passages", return_value=[]), patch(
            "backend.app.services.sop_explainer._call_openai_model"
        ) as llm_mock:
            result = generate_sop_explanation(
                verdict="DEFECT FOUND",
                detections=[SimpleNamespace(label="scratch", score=0.9)],
                language="en",
                api_key="test-key",
            )

        self.assertFalse(result.grounded)
        self.assertEqual(result.sources, [])
        llm_mock.assert_not_called()

    def test_explain_endpoint_returns_grounded_response(self):
        record = SimpleNamespace(
            id=12,
            user_id=1,
            verdict="DEFECT FOUND",
            detections=[
                SimpleNamespace(
                    label="scratch",
                    score=0.92,
                    x1=10.0,
                    y1=20.0,
                    x2=90.0,
                    y2=40.0,
                )
            ],
        )
        user = AuthenticatedUser(id=1, username="inspector1", role="inspector")
        session = MagicMock()

        with patch("backend.app.main.SessionLocal") as session_factory, patch(
            "backend.app.main.get_inspection",
            return_value=record,
        ), patch(
            "backend.app.services.sop_explainer._call_openai_model",
            return_value="- Hold for rework per SOP-01.",
        ):
            session_factory.return_value.__enter__.return_value = session
            response = explain_inspection(
                inspection_id=12,
                payload=ExplainRequest(language="en"),
                current_user=user,
            )

        self.assertEqual(response.inspection_id, 12)
        self.assertTrue(response.grounded)
        self.assertIn("SOP-01", response.explanation)
        self.assertGreaterEqual(len(response.sources), 1)

    def test_explain_endpoint_forbids_other_inspector(self):
        record = SimpleNamespace(
            id=12,
            user_id=1,
            verdict="PASS",
            detections=[],
        )
        other = AuthenticatedUser(id=2, username="inspector2", role="inspector")
        session = MagicMock()

        with patch("backend.app.main.SessionLocal") as session_factory, patch(
            "backend.app.main.get_inspection",
            return_value=record,
        ):
            session_factory.return_value.__enter__.return_value = session
            with self.assertRaises(HTTPException) as ctx:
                explain_inspection(
                    inspection_id=12,
                    payload=ExplainRequest(language="en"),
                    current_user=other,
                )
        self.assertEqual(ctx.exception.status_code, 403)
