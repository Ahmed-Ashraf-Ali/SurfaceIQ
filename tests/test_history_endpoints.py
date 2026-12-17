import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.app.main import (
    get_inspection_detail,
    get_inspection_image,
    list_inspections,
)
from backend.app.services.auth import AuthenticatedUser
from backend.app.services.image_storage import resolve_inspection_image


class TestHistoryEndpoints(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.root = Path(self.temp_directory.name)
        self.inspection_dir = self.root / "inspections"
        self.inspection_dir.mkdir(parents=True, exist_ok=True)

        self.inspector = AuthenticatedUser(
            id=1,
            username="inspector1",
            role="inspector",
        )
        self.other_inspector = AuthenticatedUser(
            id=2,
            username="inspector2",
            role="inspector",
        )
        self.supervisor = AuthenticatedUser(
            id=3,
            username="supervisor1",
            role="supervisor",
        )

        self.session = MagicMock()
        self.session_factory = self.start_patch("backend.app.main.SessionLocal")
        self.session_factory.return_value.__enter__.return_value = self.session

    def start_patch(self, target, *args, **kwargs):
        patcher = patch(target, *args, **kwargs)
        mock = patcher.start()
        self.addCleanup(patcher.stop)
        return mock

    def _fake_record(
        self,
        inspection_id=7,
        image_path="inspections/2026/12/a.png",
        user_id=1,
    ):
        detection = SimpleNamespace(
            label="dent",
            score=0.75,
            x1=10.0,
            y1=20.0,
            x2=80.0,
            y2=90.0,
        )
        return SimpleNamespace(
            id=inspection_id,
            created_at=datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc),
            width=640,
            height=480,
            image_path=image_path,
            verdict="DEFECT FOUND",
            model_version="epoch26_edge_weight_3",
            user_id=user_id,
            user=SimpleNamespace(username="inspector1"),
            detections=[detection],
        )

    def test_list_inspections_scopes_inspector(self):
        record = self._fake_record()
        list_mock = self.start_patch(
            "backend.app.main.get_inspections",
            return_value=[record],
        )
        count_mock = self.start_patch(
            "backend.app.main.count_inspections",
            return_value=1,
        )

        response = list_inspections(
            skip=0,
            limit=20,
            current_user=self.inspector,
        )

        self.assertEqual(response.total, 1)
        self.assertEqual(len(response.items), 1)
        self.assertEqual(response.items[0].inspection_id, 7)
        self.assertEqual(response.items[0].owner_username, "inspector1")
        list_mock.assert_called_once_with(
            self.session,
            skip=0,
            limit=20,
            user_id=1,
        )
        count_mock.assert_called_once_with(self.session, user_id=1)

    def test_list_inspections_allows_supervisor_all(self):
        record = self._fake_record()
        list_mock = self.start_patch(
            "backend.app.main.get_inspections",
            return_value=[record],
        )
        count_mock = self.start_patch(
            "backend.app.main.count_inspections",
            return_value=1,
        )

        list_inspections(skip=0, limit=20, current_user=self.supervisor)

        list_mock.assert_called_once_with(
            self.session,
            skip=0,
            limit=20,
            user_id=None,
        )
        count_mock.assert_called_once_with(self.session, user_id=None)

    def test_get_inspection_detail_returns_detections(self):
        record = self._fake_record()
        self.start_patch("backend.app.main.get_inspection", return_value=record)

        detail = get_inspection_detail(7, current_user=self.inspector)

        self.assertEqual(detail.inspection_id, 7)
        self.assertEqual(len(detail.detections), 1)
        self.assertEqual(detail.detections[0].label, "dent")

    def test_get_inspection_detail_forbids_other_inspector(self):
        record = self._fake_record(user_id=1)
        self.start_patch("backend.app.main.get_inspection", return_value=record)

        with self.assertRaises(HTTPException) as ctx:
            get_inspection_detail(7, current_user=self.other_inspector)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_get_inspection_detail_allows_supervisor(self):
        record = self._fake_record(user_id=1)
        self.start_patch("backend.app.main.get_inspection", return_value=record)

        detail = get_inspection_detail(7, current_user=self.supervisor)
        self.assertEqual(detail.inspection_id, 7)

    def test_get_inspection_detail_not_found(self):
        self.start_patch("backend.app.main.get_inspection", return_value=None)

        with self.assertRaises(HTTPException) as ctx:
            get_inspection_detail(999, current_user=self.inspector)
        self.assertEqual(ctx.exception.status_code, 404)

    def test_get_inspection_image_serves_file(self):
        image_dir = self.inspection_dir / "2026" / "12"
        image_dir.mkdir(parents=True, exist_ok=True)
        image_file = image_dir / "sample.png"
        image_file.write_bytes(b"fake-png-bytes")

        record = self._fake_record(image_path="inspections/2026/12/sample.png")
        self.start_patch("backend.app.main.get_inspection", return_value=record)
        self.start_patch("backend.app.services.image_storage.STORAGE_ROOT", self.root)
        self.start_patch(
            "backend.app.services.image_storage.INSPECTION_STORAGE_DIR",
            self.inspection_dir,
        )

        response = get_inspection_image(7, current_user=self.inspector)

        self.assertEqual(Path(response.path), image_file.resolve())
        self.assertEqual(response.media_type, "image/png")

    def test_get_inspection_image_forbids_other_inspector(self):
        record = self._fake_record(user_id=1)
        self.start_patch("backend.app.main.get_inspection", return_value=record)

        with self.assertRaises(HTTPException) as ctx:
            get_inspection_image(7, current_user=self.other_inspector)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_resolve_inspection_image_rejects_traversal(self):
        with self.assertRaises(ValueError):
            resolve_inspection_image("../secret.png")
