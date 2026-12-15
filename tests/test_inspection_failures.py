import tempfile
import unittest

from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException, UploadFile
from PIL import Image

from backend.app.main import inspect


class TestInspectionFailures(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.root = Path(self.temp_directory.name)
        self.inspection_dir = self.root / "inspections"

        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    detector=object()
                )
            )
        )

        self.session = MagicMock()

        def simulate_flush():
            record = self.session.add.call_args.args[0]
            record.id = 101

        self.session.flush.side_effect = simulate_flush

        self.start_patch(
            "backend.app.services.image_storage.STORAGE_ROOT",
            self.root,
        )

        self.start_patch(
            "backend.app.services.image_storage.INSPECTION_STORAGE_DIR",
            self.inspection_dir,
        )

        self.predict = self.start_patch(
            "backend.app.main.predict_image"
        )

        self.predict.return_value = []

        self.session_factory = self.start_patch(
            "backend.app.main.SessionLocal"
        )

        self.session_factory.return_value.__enter__.return_value = (
            self.session
        )

        self.logger = self.start_patch(
            "backend.app.main.logger"
        )

    def start_patch(self, target, *args):
        patcher = patch(target, *args)

        result = patcher.start()

        self.addCleanup(patcher.stop)

        return result

    def create_upload(self):
        buffer = BytesIO()

        with Image.new("RGB", (640, 480), "white") as image:
            image.save(buffer, format="PNG")

        buffer.seek(0)

        upload = UploadFile(
            filename="sample.png",
            file=buffer,
        )

        self.addCleanup(upload.file.close)

        return upload

    def saved_files(self):
        return [
            path
            for path in self.inspection_dir.rglob("*")
            if path.is_file()
        ]

    def test_success_preserves_image(self):
        result = inspect(
            self.request,
            self.create_upload(),
        )

        self.assertEqual(result.inspection_id, 101)
        self.assertEqual(result.verdict, "PASS")
        self.assertEqual(len(self.saved_files()), 1)

    def test_storage_failure_prevents_database_access(self):
        with patch(
            "backend.app.main.save_inspection_image",
            side_effect=OSError("Simulated disk failure"),
        ):
            with self.assertRaises(HTTPException) as error:
                inspect(
                    self.request,
                    self.create_upload(),
                )

        self.assertEqual(error.exception.status_code, 500)
        self.session_factory.assert_not_called()
        self.assertEqual(self.saved_files(), [])

    def test_session_failure_removes_image(self):
        self.session_factory.side_effect = RuntimeError(
            "Simulated session failure"
        )

        with self.assertRaises(HTTPException) as error:
            inspect(
                self.request,
                self.create_upload(),
            )

        self.assertEqual(error.exception.status_code, 500)
        self.assertEqual(self.saved_files(), [])

    def test_database_flush_failure_removes_image(self):
        self.session.flush.side_effect = RuntimeError(
            "Simulated database insert failure"
        )

        with self.assertRaises(HTTPException) as error:
            inspect(
                self.request,
                self.create_upload(),
            )

        self.assertEqual(error.exception.status_code, 500)
        self.assertEqual(self.saved_files(), [])

    def test_response_failure_removes_image(self):
        with patch(
            "backend.app.main.SavedInspectionResponse",
            side_effect=ValueError("Invalid response"),
        ):
            with self.assertRaises(HTTPException) as error:
                inspect(
                    self.request,
                    self.create_upload(),
                )

        self.assertEqual(error.exception.status_code, 500)
        self.assertEqual(self.saved_files(), [])

    def test_uncertain_commit_preserves_image(self):
        transaction = self.session.begin.return_value

        transaction.__exit__.side_effect = RuntimeError(
            "Simulated commit connection failure"
        )

        with self.assertRaises(HTTPException) as error:
            inspect(
                self.request,
                self.create_upload(),
            )

        self.assertEqual(error.exception.status_code, 500)

        self.assertIn(
            "uncertain",
            error.exception.detail,
        )

        self.assertEqual(len(self.saved_files()), 1)
        self.logger.warning.assert_called_once()

    def test_cleanup_failure_preserves_original_error(self):
        original_error = RuntimeError(
            "Original database failure"
        )

        self.session.flush.side_effect = original_error

        with patch(
            "backend.app.main.delete_inspection_image",
            side_effect=OSError("Cleanup failure"),
        ):
            with self.assertRaises(HTTPException) as error:
                inspect(
                    self.request,
                    self.create_upload(),
                )

        self.assertEqual(error.exception.status_code, 500)

        self.assertIs(
            error.exception.__cause__,
            original_error,
        )

        self.assertGreaterEqual(
            self.logger.exception.call_count,
            2,
        )

    def test_inference_failure_prevents_storage(self):
        self.predict.side_effect = RuntimeError(
            "Simulated inference failure"
        )

        with self.assertRaises(RuntimeError):
            inspect(
                self.request,
                self.create_upload(),
            )

        self.session_factory.assert_not_called()
        self.assertEqual(self.saved_files(), [])


if __name__ == "__main__":
    unittest.main()