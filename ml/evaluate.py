import torch
import argparse
from pathlib import Path
from torch.utils.data import DataLoader
from torchmetrics.detection.mean_ap import MeanAveragePrecision
from torchvision.ops import box_iou
from ml.metal_dataset import MetalDefectDataset
from ml.data_loader import collate_fn
from ml.model import build_model
from PIL import ImageDraw
from torchvision.transforms.functional import to_pil_image
def evaluate_model(model, data_loader, device):

    model.eval()

    metric = MeanAveragePrecision(
        box_format="xyxy",
        iou_type="bbox",
        class_metrics=True
    )

    with torch.inference_mode():

        for images, targets in data_loader:

            images = [image.to(device) for image in images]

            predictions = model(images)

            predictions = [
                {key: value.cpu() for key, value in prediction.items()}
                for prediction in predictions
            ]

            metric.update(predictions, targets)
    return metric.compute()



@torch.inference_mode()
def inspect_dent_matches(model, data_loader, device):
    model.eval()

    total_targets = 0
    dent_matches = 0
    scratch_only_matches = 0

    image_index = -1
    for images, targets in data_loader:
        for image, target in zip(images, targets):
            image_index += 1
            image_path = data_loader.dataset.images[image_index]["image"]
            dent_boxes = target["boxes"][target["labels"] == 2]
            if len(dent_boxes) == 0:
                continue

            total_targets += len(dent_boxes)
            prediction = model([image.to(device)])[0]
            predicted_boxes = prediction["boxes"].cpu()
            predicted_labels = prediction["labels"].cpu()

            overlaps = box_iou(dent_boxes, predicted_boxes) >= 0.50
            has_dent = (overlaps & (predicted_labels == 2)).any(dim=1)
            has_scratch = (overlaps & (predicted_labels == 1)).any(dim=1)

            missed_boxes = dent_boxes[~(has_dent | has_scratch)]

            for box in missed_boxes:
                ious = box_iou(box.unsqueeze(0), predicted_boxes)[0]
                best_iou = ious.max().item() if ious.numel() else 0.0
                print(f"Missed dent | {image_path} | box={box.tolist()} | best IoU={best_iou:.3f}")

                if Path(image_path).name == "BY_2.bmp" and ious.numel() > 0:
                    best_index = ious.argmax().item()
                    predicted_box = predicted_boxes[best_index]
                    label_id = predicted_labels[best_index].item()
                    label = {1: "scratch", 2: "dent"}[label_id]
                    score = prediction["scores"][best_index].item()

                    preview = to_pil_image(image.cpu())
                    draw = ImageDraw.Draw(preview)
                    draw.rectangle(box.tolist(), outline="lime", width=6)
                    draw.rectangle(predicted_box.tolist(), outline="orange", width=4)

                    output_path = Path(__file__).with_name("BY_2_diagnostic.png")
                    preview.save(output_path)
                    print(f"Best overlap: {label} | score={score:.3f} | IoU={best_iou:.3f}")
                    print(f"Saved preview: {output_path}")
            dent_matches += has_dent.sum().item()
            scratch_only_matches += (~has_dent & has_scratch).sum().item()

    print("\n--- Dent Box Diagnostic ---")
    print("Annotated dents:", total_targets)
    print("Overlapped by a predicted dent:", dent_matches)
    print("Overlapped by a scratch only:", scratch_only_matches)
    print("No overlap at IoU >= 0.50:", total_targets - dent_matches - scratch_only_matches)

@torch.inference_mode()
def inspect_class_confidence(model, data_loader, device, class_id, class_name, thresholds=None):
    model.eval()
    scored_predictions = []
    total_targets = 0
    found_by_location = {"edge": 0, "interior": 0}
    image_index = -1
    for images, targets in data_loader:
        predictions = model([image.to(device) for image in images])

        for image, prediction, target in zip(images, predictions, targets):
            image_index += 1
            height, width = image.shape[-2:]
            true_boxes = target["boxes"][target["labels"] == class_id]
            class_mask = prediction["labels"] == class_id
            pred_boxes = prediction["boxes"][class_mask].cpu()
            scores = prediction["scores"][class_mask].cpu()
            total_targets += len(true_boxes)

            overlaps = box_iou(pred_boxes, true_boxes)

            matched = torch.zeros(len(true_boxes), dtype=torch.bool)

            for index in scores.argsort(descending=True).tolist():
                is_match = False

                if len(true_boxes) > 0:
                    available = overlaps[index].masked_fill(matched, -1.0)
                    best_iou, best_index = available.max(dim=0)

                    if best_iou.item() >= 0.50:
                        matched[best_index] = True
                        is_match = True
                        if class_id == 2 and scores[index].item() >= 0.24:
                            x1, y1, x2, y2 = true_boxes[best_index].tolist()
                            touches_edge = x1 == 0 or y1 == 0 or x2 == width or y2 == height
                            location = "edge" if touches_edge else "interior"
                            found_by_location[location] += 1
                            if touches_edge:
                                image_path = data_loader.dataset.images[image_index]["image"]
                                print(
                                    f"Matched edge dent | {image_path} | "
                                    f"box={true_boxes[best_index].tolist()} | "
                                    f"score={scores[index].item():.3f}"
                                )

                scored_predictions.append((scores[index].item(), is_match))
    if class_id == 2:
        print("Dent matches at score >= 0.24:", found_by_location)
    print(f"\n{class_name} precision and recall at IoU 0.50")
    print("Score threshold | TP | FP | FN | Precision | Recall")

    if thresholds is None:
        thresholds = [step / 100 for step in range(5, 100)]

    for threshold in thresholds:
        kept = [
            is_match
            for score, is_match in scored_predictions
            if score >= threshold
        ]
        tp = sum(kept)
        fp = len(kept) - tp
        fn = total_targets - tp
        precision = f"{tp / len(kept):.1%}" if kept else "N/A"
        recall = f"{tp / total_targets:.1%}" if total_targets else "N/A"

        print(f"{threshold:15.2f} | {tp:2} | {fp:2} | {fn:2} | {precision:>9} | {recall}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="best_improved.pth")
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--min-size", type=int, default=800)
    parser.add_argument("--max-size", type=int, default=1333)
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args()

    
    project_root = Path(__file__).resolve().parents[1]

    dataset = MetalDefectDataset(
        project_root / "data" / "raw",
        project_root / "data" / "prepared" / f"{args.split}.json"
    )

    loader = DataLoader(
        dataset,
        batch_size=1,
        shuffle=False,
        num_workers=0,
        collate_fn=collate_fn
    )

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    model = build_model(
        pretrained=False,
        min_size=args.min_size,
        max_size=args.max_size,
    ).to(device)
    checkpoint_path = Path(args.checkpoint)
    if not checkpoint_path.is_file():
        checkpoint_path = project_root / "artifacts" / "detector" / args.checkpoint

    print("Loading checkpoint:", checkpoint_path.resolve())

    model.load_state_dict(
        torch.load(
            checkpoint_path,
            map_location=device,
            weights_only=True
        )
    )

    model.roi_heads.score_thresh = 0.0

    print("Device:", device)
    print(f"{args.split} images:", len(dataset))
    print("Checkpoint loaded successfully.")


    model.eval()

    sample_image, _ = dataset[0]
    with torch.inference_mode():
        prepared_images, _ = model.transform([sample_image.to(device)], None)

    actual_size = prepared_images.image_sizes[0]
    print("Detector input before evaluation (H, W):", actual_size)
    assert min(actual_size) == args.min_size, f"Expected a {args.min_size}-pixel short side, got {actual_size}"    
    
    results = evaluate_model(
        model,
        loader,
        device
    )

    print(f"\n--- {args.split} results ---")

    print(f"mAP@50:95: {results['map'].item():.4f}")
    print(f"mAP@50:    {results['map_50'].item():.4f}")
    print(f"mAP@75:    {results['map_75'].item():.4f}")
    print(f"mAR@100:   {results['mar_100'].item():.4f}")

    class_names = {
        1: "Scratch",
        2: "Dent"
    }

    print("\n--- Per-Class Results ---")

    for class_id, ap, recall in zip(
        results["classes"].tolist(),
        results["map_per_class"].tolist(),
        results["mar_100_per_class"].tolist()
    ):
        print(
            f"{class_names[class_id]} | "
            f"AP: {ap:.4f} | "
            f"AR: {recall:.4f}"
        )
    if args.diagnostics:
        inspect_dent_matches(model, loader, device)
    inspect_class_confidence(model, loader, device, 1, "Scratch", [0.88])
    inspect_class_confidence(model, loader, device, 2, "Dent", [0.24])
