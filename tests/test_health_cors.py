import unittest
from types import SimpleNamespace

from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import MODEL_VERSION
from backend.app.main import app, health


class TestHealthAndCors(unittest.TestCase):

    def test_health_reports_loaded_model(self):
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(detector=object())
            )
        )
        payload = health(request)

        self.assertEqual(payload["status"], "ok")
        self.assertTrue(payload["model_loaded"])
        self.assertEqual(payload["model_version"], MODEL_VERSION)

    def test_health_reports_unloaded_model(self):
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace()
            )
        )
        payload = health(request)

        self.assertEqual(payload["status"], "ok")
        self.assertFalse(payload["model_loaded"])

    def test_cors_middleware_registered(self):
        middleware_classes = [entry.cls for entry in app.user_middleware]
        self.assertIn(CORSMiddleware, middleware_classes)
