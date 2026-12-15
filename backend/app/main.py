from contextlib import asynccontextmanager
import torch

from fastapi import FastAPI, Request, UploadFile

from ml.inference import load_detector, predict_image
from backend.app.schemas.inspection import (
    InspectionResponse,
    SavedInspectionResponse,
)

from backend.app.db.repository import create_inspection
from backend.app.db.session import SessionLocal
from backend.app.services.image_validation import validate_image_upload
from backend.app.services.verdict import determine_verdict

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

    with SessionLocal() as session:
        inspection = create_inspection(
            session=session,
            width=result.width,
            height=result.height,
            detections=[
                item.model_dump()
                for item in result.detections
            ],
        )

        inspection_id = inspection.id

    return SavedInspectionResponse(
        inspection_id=inspection_id,
        width=result.width,
        height=result.height,
        detections=result.detections,
        verdict=decision.verdict,
        defect_count=decision.defect_count,
    )