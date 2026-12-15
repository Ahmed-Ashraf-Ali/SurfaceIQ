import unittest

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException, UploadFile
from PIL import Image

from backend.app.main import inspect


def make_image(image_format):
    buffer = BytesIO()

    with Image.new("RGB", (100, 100), "white") as image:
        image.save(buffer, format=image_format)

    return buffer.getvalue()


class TestImageValidation(unittest.TestCase):

    def setUp(self):
        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    detector=object()
                )
            )
        )

    def check_rejected_upload(
        self,
        filename,
        data,
        expected_status,
    ):
        upload = UploadFile(
            filename=filename,
            file=BytesIO(data),
        )

        try:
            with (
                patch("backend.app.main.predict_image") as predict,
                patch("backend.app.main.SessionLocal") as session,
                patch("backend.app.main.create_inspection") as save,
            ):
                with self.assertRaises(HTTPException) as error:
                    inspect(self.request, upload)

                self.assertEqual(
                    error.exception.status_code,
                    expected_status,
                )

                predict.assert_not_called()
                session.assert_not_called()
                save.assert_not_called()

        finally:
            upload.file.close()

    def test_empty_image(self):
        self.check_rejected_upload(
            "empty.jpg",
            b"",
            400,
        )

    def test_corrupted_image(self):
        self.check_rejected_upload(
            "broken.png",
            b"invalid image",
            400,
        )

    def test_unsupported_extension(self):
        self.check_rejected_upload(
            "document.pdf",
            b"sample document",
            415,
        )

    def test_oversized_image(self):
        self.check_rejected_upload(
            "large.bmp",
            b"x" * 10_000_001,
            413,
        )

    def test_extension_mismatch(self):
        self.check_rejected_upload(
            "fake.jpg",
            make_image("PNG"),
            415,
        )

    def test_unsupported_gif(self):
        self.check_rejected_upload(
            "sample.gif",
            make_image("GIF"),
            415,
        )


if __name__ == "__main__":
    unittest.main()