from pathlib import Path

import torch
from PIL import Image, ImageDraw
from torchvision.transforms.functional import to_tensor

from .model import build_model


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHECKPOINT = PROJECT_ROOT / "artifacts" / "detector" / "epoch26_edge_weight_3.pth"

CLASS_NAMES = {1: "scratch", 2: "dent"}
SCORE_THRESHOLDS = {1: 0.88, 2: 0.24}


def load_detector(device):
    model = build_model(pretrained=False).to(device)
    weights = torch.load(CHECKPOINT, map_location=device, weights_only=True)
    model.load_state_dict(weights, strict=True)
    model.roi_heads.score_thresh = 0.0
    model.eval()
    return model


@torch.inference_mode()
def predict_image(model, image: Image.Image) -> list[dict]:
    device = next(model.parameters()).device
    image_tensor = to_tensor(image.convert("RGB")).to(device)
    prediction = model([image_tensor])[0]

    labels = prediction["labels"].cpu().tolist()
    scores = prediction["scores"].cpu().tolist()
    boxes = prediction["boxes"].cpu().tolist()

    detections = []
    for label_id, score, box in zip(labels, scores, boxes):
        if score >= SCORE_THRESHOLDS[label_id]:
            detections.append({
                "label": CLASS_NAMES[label_id],
                "score": score,
                "bbox_xyxy": box,
            })

    return detections


def draw_detections(image: Image.Image, detections: list[dict]) -> Image.Image:
    preview = image.convert("RGB")
    draw = ImageDraw.Draw(preview)

    for detection in detections:
        left, top, right, bottom = detection["bbox_xyxy"]
        draw.rectangle((left, top, right, bottom), outline="orange", width=4)

        caption = f"{detection['label']} {detection['score']:.3f}"
        draw.text(
            (right, max(0, top - 18)),
            caption,
            anchor="rt",
            fill="white",
            stroke_width=1,
            stroke_fill="black",
        )

    return preview