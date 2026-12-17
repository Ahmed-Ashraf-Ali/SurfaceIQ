import logging

from contextlib import asynccontextmanager
import torch

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware


from ml.inference import load_detector, predict_image
from backend.app.schemas.inspection import (
    InspectionResponse,
    SavedInspectionResponse,
)

from backend.app.db.repository import create_inspection
from backend.app.db.session import SessionLocal
from backend.app.services.image_validation import validate_image_upload
from backend.app.services.verdict import determine_verdict
from backend.app.config import CORS_ORIGINS, MODEL_VERSION

from backend.app.services.image_storage import (
    save_inspection_image,
    delete_inspection_image,
)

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