import tempfile
import unittest

from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from fastapi import UploadFile
from PIL import Image

from backend.app.services.image_storage import (
    save_inspection_image,
    delete_inspection_image,
)


def make_image():
    buffer = BytesIO()

    with Image.new("RGB", (100, 100), "white") as image:
        image.save(buffer, format="PNG")

    return buffer.getvalue()


class TestImageStorage(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_directory.cleanup)

        self.storage_root = Path(self.temp_directory.name)

        self.inspection_dir = (
            self.storage_root / "inspections"
        )

        root_patch = patch(
            "backend.app.services.image_storage.STORAGE_ROOT",
            self.storage_root,
        )

        directory_patch = patch(
            "backend.app.services.image_storage.INSPECTION_STORAGE_DIR",
            self.inspection_dir,
        )

        root_patch.start()
        directory_patch.start()

        self.addCleanup(root_patch.stop)
        self.addCleanup(directory_patch.stop)

        self.image_data = make_image()

    def create_upload(self, filename="sample.png"):
        upload = UploadFile(
            filename=filename,
            file=BytesIO(self.image_data),
        )

        self.addCleanup(upload.file.close)

        return upload

    def test_save_image(self):
        upload = self.create_upload()

        relative_path = save_inspection_image(upload)

        destination = self.storage_root / relative_path

        self.assertTrue(destination.is_file())

    def test_original_bytes_preserved(self):
        upload = self.create_upload()

        relative_path = save_inspection_image(upload)

        destination = self.storage_root / relative_path

        self.assertEqual(
            destination.read_bytes(),
            self.image_data,
        )

    def test_unique_filenames(self):
        first = save_inspection_image(
            self.create_upload()
        )

        second = save_inspection_image(
            self.create_upload()
        )

        self.assertNotEqual(first, second)

    def test_relative_path(self):
        relative_path = save_inspection_image(
            self.create_upload()
        )

        path = Path(relative_path)

        self.assertFalse(path.is_absolute())
        self.assertEqual(path.parts[0], "inspections")
        self.assertEqual(len(path.parts), 4)
        self.assertEqual(len(path.parts[1]), 4)
        self.assertIn(int(path.parts[2]), range(1, 13))
        self.assertEqual(path.suffix, ".png")
        self.assertEqual(UUID(path.stem).version, 4)

    def test_stream_rewind(self):
        upload = self.create_upload()

        upload.file.seek(0, 2)

        relative_path = save_inspection_image(upload)

        destination = self.storage_root / relative_path

        self.assertEqual(
            destination.read_bytes(),
            self.image_data,
        )

    def test_uppercase_extension(self):
        upload = self.create_upload("sample.PNG")

        relative_path = save_inspection_image(upload)

        self.assertTrue(relative_path.endswith(".png"))

    def test_unsupported_extension(self):
        upload = self.create_upload("sample.pdf")

        with self.assertRaises(ValueError):
            save_inspection_image(upload)

    def test_delete_image(self):
        relative_path = save_inspection_image(
            self.create_upload()
        )

        destination = self.storage_root / relative_path

        delete_inspection_image(relative_path)

        self.assertFalse(destination.exists())

    def test_delete_missing_image(self):
        delete_inspection_image(
            "inspections/2026/12/missing.png"
        )

    def test_reject_invalid_path(self):
        with self.assertRaises(ValueError):
            delete_inspection_image("../outside.png")

    def test_cleanup_after_write_failure(self):
        upload = self.create_upload()

        def simulate_failure(source, destination, length):
            destination.write(b"incomplete data")
            raise OSError("Simulated write failure")

        with patch(
            "backend.app.services.image_storage.shutil.copyfileobj",
            side_effect=simulate_failure,
        ):
            with self.assertRaises(OSError):
                save_inspection_image(upload)

        remaining_files = [
            path
            for path in self.inspection_dir.rglob("*")
            if path.is_file()
        ]

        self.assertEqual(remaining_files, [])


if __name__ == "__main__":
    unittest.main()