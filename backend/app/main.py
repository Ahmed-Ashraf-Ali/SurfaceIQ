import logging

from contextlib import asynccontextmanager
import torch

from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse


from ml.inference import load_detector, predict_image
from backend.app.schemas.inspection import (
    Detection,
    InspectionDetailResponse,
    InspectionListResponse,
    InspectionResponse,
    InspectionSummaryItem,
    SavedInspectionResponse,
)

from backend.app.db.repository import (
    count_inspections,
    create_inspection,
    get_inspection,
    get_inspections,
)
from backend.app.db.session import SessionLocal
from backend.app.services.image_validation import validate_image_upload
from backend.app.services.verdict import determine_verdict
from backend.app.config import CORS_ORIGINS, MODEL_VERSION

from backend.app.services.image_storage import (
    save_inspection_image,
    delete_inspection_image,
    resolve_inspection_image,
)

IMAGE_MEDIA_TYPES = {
    ".bmp": "image/bmp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    app.state.detector = load_detector(device)
    print(f"Detector loaded on {device}", flush=True)

    try:
        yield
    finally:
        del app.state.detector

app = FastAPI(title="Sheet Metal Inspection", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health(request: Request):
    return {
        "status": "ok",
        "model_loaded": getattr(request.app.state, "detector", None) is not None,
        "model_version": MODEL_VERSION,
    }


@app.post("/inspect", response_model=SavedInspectionResponse)
def inspect(request: Request, file: UploadFile):
    with validate_image_upload(file) as image:
        width, height = image.size

        detections = predict_image(
            request.app.state.detector,
            image,
        )

    result = InspectionResponse(
        width=width,
        height=height,
        detections=detections,
    )

    decision = determine_verdict(result.detections)

    try:
        image_path = save_inspection_image(file)

    except OSError as error:
        logger.exception("Failed to store inspection image.")

        raise HTTPException(
            status_code=500,
            detail="Unable to save the inspection image.",
        ) from error

    commit_started = False

    try:
        with SessionLocal() as session:
            with session.begin():

                inspection = create_inspection(
                    session=session,
                    width=result.width,
                    height=result.height,
                    detections=[
                        item.model_dump()
                        for item in result.detections
                    ],
                    image_path=image_path,
                    verdict=decision.verdict,
                    model_version=MODEL_VERSION,
                )

                response = SavedInspectionResponse(
                    inspection_id=inspection.id,
                    width=result.width,
                    height=result.height,
                    detections=result.detections,
                    verdict=decision.verdict,
                    defect_count=decision.defect_count,
                )

                commit_started = True

    except Exception as error:
        logger.exception(
            "Inspection persistence failed for image %s",
            image_path,
        )

        if not commit_started:
            try:
                delete_inspection_image(image_path)

            except Exception:
                logger.exception(
                    "Failed to remove orphaned image %s",
                    image_path,
                )

            raise HTTPException(
                status_code=500,
                detail="Unable to save the inspection result.",
            ) from error

        logger.warning(
            "Image preserved because the database commit "
            "outcome requires verification: %s",
            image_path,
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Inspection save status is uncertain. "
                "Please verify before retrying."
            ),
        ) from error

    return response


def _serialize_detections(inspection) -> list[Detection]:
    return [
        Detection(
            label=item.label,
            score=item.score,
            bbox_xyxy=(item.x1, item.y1, item.x2, item.y2),
        )
        for item in inspection.detections
    ]


def _summary_fields(inspection, detections: list[Detection]) -> dict:
    defect_count = len(detections)
    verdict = inspection.verdict or determine_verdict(detections).verdict
    image_url = (
        f"/inspections/{inspection.id}/image"
        if inspection.image_path
        else None
    )
    return {
        "inspection_id": inspection.id,
        "created_at": inspection.created_at,
        "width": inspection.width,
        "height": inspection.height,
        "verdict": verdict,
        "defect_count": defect_count,
        "model_version": inspection.model_version,
        "image_url": image_url,
    }


@app.get("/inspections", response_model=InspectionListResponse)
def list_inspections(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
):
    with SessionLocal() as session:
        records = get_inspections(session, skip=skip, limit=limit)
        total = count_inspections(session)
        items = [
            InspectionSummaryItem(
                **_summary_fields(record, _serialize_detections(record))
            )
            for record in records
        ]

    return InspectionListResponse(items=items, total=total)


@app.get("/inspections/{inspection_id}", response_model=InspectionDetailResponse)
def get_inspection_detail(inspection_id: int):
    if inspection_id <= 0:
        raise HTTPException(status_code=404, detail="Inspection not found.")

    with SessionLocal() as session:
        record = get_inspection(session, inspection_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Inspection not found.")

        detections = _serialize_detections(record)
        return InspectionDetailResponse(
            **_summary_fields(record, detections),
            detections=detections,
        )


@app.get("/inspections/{inspection_id}/image")
def get_inspection_image(inspection_id: int):
    if inspection_id <= 0:
        raise HTTPException(status_code=404, detail="Inspection image not found.")

    with SessionLocal() as session:
        record = get_inspection(session, inspection_id)
        if record is None or not record.image_path:
            raise HTTPException(status_code=404, detail="Inspection image not found.")
        relative_path = record.image_path

    try:
        file_path = resolve_inspection_image(relative_path)
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail="Inspection image not found.",
        ) from error

    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Inspection image not found.")

    media_type = IMAGE_MEDIA_TYPES.get(
        file_path.suffix.lower(),
        "application/octet-stream",
    )
    return FileResponse(path=file_path, media_type=media_type)