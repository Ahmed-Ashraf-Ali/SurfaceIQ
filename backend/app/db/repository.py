
from sqlalchemy.orm import Session

from backend.app.db.models import Inspection, Detection


def create_inspection(
    session: Session,
    width: int,
    height: int,
    detections: list[dict],
    image_path: str,
    verdict: str,
    model_version: str,
) -> Inspection:
    inspection = Inspection(
        width=width,
        height=height,
        image_path=image_path,
        verdict=verdict,
        model_version=model_version,
        detections=[
            Detection(
                label=item["label"],
                score=item["score"],
                x1=item["bbox_xyxy"][0],
                y1=item["bbox_xyxy"][1],
                x2=item["bbox_xyxy"][2],
                y2=item["bbox_xyxy"][3],
            )
            for item in detections
        ],
    )

    session.add(inspection)
    session.flush()

    return inspection


def get_inspection(
    session: Session,
    inspection_id: int,
) -> Inspection | None:
    return session.get(Inspection, inspection_id)


def get_inspections(
    session: Session,
    skip: int = 0,
    limit: int = 20,
) -> list[Inspection]:
    return (
        session.query(Inspection)
        .order_by(Inspection.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
