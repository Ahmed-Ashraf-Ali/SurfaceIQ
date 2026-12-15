from dataclasses import dataclass
from typing import Literal

from backend.app.schemas.inspection import Detection


Verdict = Literal["PASS", "DEFECT FOUND"]


@dataclass(frozen=True)
class InspectionDecision:
    verdict: Verdict
    defect_count: int


def determine_verdict(
    detections: list[Detection],
) -> InspectionDecision:
    """Determine the verdict from validated, filtered detections."""

    defect_count = len(detections)

    verdict: Verdict = (
        "DEFECT FOUND"
        if defect_count > 0
        else "PASS"
    )

    return InspectionDecision(
        verdict=verdict,
        defect_count=defect_count,
    )