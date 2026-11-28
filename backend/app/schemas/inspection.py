from typing import Literal

from pydantic import BaseModel, Field


class Detection(BaseModel):
    label: Literal["scratch", "dent"]
    score: float = Field(ge=0, le=1)
    bbox_xyxy: tuple[float, float, float, float] = Field(
        description="Left, top, right, bottom in original image pixels."
    )

class InspectionResponse(BaseModel):
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    detections: list[Detection]