from typing import Literal

from pydantic import BaseModel, Field


class ExplainRequest(BaseModel):
    language: Literal["en", "ar"] = "en"


class SopSource(BaseModel):
    sop_id: str
    title: str
    excerpt: str
    score: float = Field(ge=0.0, le=1.0)


class ExplanationResponse(BaseModel):
    inspection_id: int = Field(gt=0)
    language: Literal["en", "ar"]
    model: str
    explanation: str
    sources: list[SopSource]
    grounded: bool
