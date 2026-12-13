from contextlib import asynccontextmanager
import torch

from fastapi import FastAPI, HTTPException, Request, UploadFile
from PIL import Image, UnidentifiedImageError

from ml.inference import load_detector, predict_image
from backend.app.schemas.inspection import InspectionResponse

from backend.app.db.repository import create_inspection
from backend.app.db.session import SessionLocal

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


@app.post("/inspect", response_model= InspectionResponse)
def inspect(request: Request, file: UploadFile):
    try:
        with Image.open(file.file) as source:
            image = source.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise HTTPException(
            status_code=400,
            detail="Upload a readable image.",
        ) from error

    with image:
        width, height = image.size
        detections = predict_image(request.app.state.detector, image)

    result = InspectionResponse(
        width=width,
        height=height,
        detections=detections,
    )

    with SessionLocal() as session:
        create_inspection(
            session=session,
            width=result.width,
            height=result.height,
            detections=[item.model_dump() for item in result.detections],
        )

    return result