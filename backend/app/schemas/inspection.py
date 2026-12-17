from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator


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

class SavedInspectionResponse(InspectionResponse):
    inspection_id: int = Field(gt=0)

    verdict: Literal["PASS", "DEFECT FOUND"]

    defect_count: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_inspection_result(self) -> Self:
        if self.defect_count != len(self.detections):
            raise ValueError(
                "Defect count must match the number of detections."
            )

        if self.verdict == "PASS" and self.defect_count > 0:
            raise ValueError(
                "A PASS inspection cannot contain defects."
            )

        if self.verdict == "DEFECT FOUND" and self.defect_count == 0:
            raise ValueError(
                "A DEFECT FOUND inspection must contain defects."
            )

        return self


class InspectionSummaryItem(BaseModel):
    inspection_id: int = Field(gt=0)
    created_at: datetime
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    verdict: Literal["PASS", "DEFECT FOUND"]
    defect_count: int = Field(ge=0)
    model_version: str | None = None
    image_url: str | None = None
    owner_username: str | None = None


class InspectionListResponse(BaseModel):
    items: list[InspectionSummaryItem]
    total: int = Field(ge=0)


class InspectionDetailResponse(InspectionSummaryItem):
    detections: list[Detection]