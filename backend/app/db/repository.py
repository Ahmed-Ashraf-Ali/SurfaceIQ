
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from backend.app.db.models import Detection, Inspection, User


def create_inspection(
    session: Session,
    width: int,
    height: int,
    detections: list[dict],
    image_path: str,
    verdict: str,
    model_version: str,
    user_id: int | None = None,
) -> Inspection:
    inspection = Inspection(
        width=width,
        height=height,
        image_path=image_path,
        verdict=verdict,
        model_version=model_version,
        user_id=user_id,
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
    return (
        session.query(Inspection)
        .options(
            selectinload(Inspection.detections),
            selectinload(Inspection.user),
        )
        .filter(Inspection.id == inspection_id)
        .first()
    )


def get_inspections(
    session: Session,
    skip: int = 0,
    limit: int = 20,
    user_id: int | None = None,
) -> list[Inspection]:
    query = session.query(Inspection).options(
        selectinload(Inspection.detections),
        selectinload(Inspection.user),
    )
    if user_id is not None:
        query = query.filter(Inspection.user_id == user_id)

    return (
        query.order_by(Inspection.created_at.desc(), Inspection.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def count_inspections(
    session: Session,
    user_id: int | None = None,
) -> int:
    query = session.query(func.count(Inspection.id))
    if user_id is not None:
        query = query.filter(Inspection.user_id == user_id)
    return int(query.scalar() or 0)


def get_user_by_username(
    session: Session,
    username: str,
) -> User | None:
    return (
        session.query(User)
        .filter(User.username == username)
        .first()
    )


def create_user(
    session: Session,
    username: str,
    password_hash: str,
    role: str,
) -> User:
    user = User(
        username=username,
        password_hash=password_hash,
        role=role,
    )
    session.add(user)
    session.flush()
    return user


def count_users(session: Session) -> int:
    return int(session.query(func.count(User.id)).scalar() or 0)
