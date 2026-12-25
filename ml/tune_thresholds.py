"""Validation-only confidence threshold tuning for Scratch, Dent, and clean-sheet FPs."""

import argparse
from pathlib import Path

import torch
from torchvision.ops import box_iou

from ml.metal_dataset import MetalDefectDataset
from ml.model import build_model


@torch.inference_mode()
def collect_validation_predictions(model, dataset, device):
    model.eval()
    records = []
    for image, target in dataset:
        pred = model([image.to(device)])[0]
        records.append(
            (
                {k: v.cpu() for k, v in pred.items()},
                target,
            )
        )
    return records


def score_class_at_threshold(records, class_id, threshold):
    tp = 0
    fp = 0
    fn = 0

    for pred, target in records:
        gt_boxes = target["boxes"][target["labels"] == class_id]
        mask = (pred["labels"] == class_id) & (pred["scores"] >= threshold)
        pred_boxes = pred["boxes"][mask]
        pred_scores = pred["scores"][mask]

        if len(gt_boxes) == 0:
            fp += len(pred_boxes)
            continue

        if len(pred_boxes) == 0:
            fn += len(gt_boxes)
            continue

        overlaps = box_iou(pred_boxes, gt_boxes)
        matched = torch.zeros(len(gt_boxes), dtype=torch.bool)

        for idx in pred_scores.argsort(descending=True).tolist():
            available = overlaps[idx].masked_fill(matched, -1.0)
            best_iou, best_gt = available.max(dim=0)
            if best_iou.item() >= 0.50:
                matched[best_gt] = True
                tp += 1
            else:
                fp += 1

        fn += int((~matched).sum().item())

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )
    return {
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def count_clean_fp(records, scratch_thresh, dent_thresh):
    clean_total = 0
    clean_fp = 0
    for pred, target in records:
        if len(target["boxes"]) > 0:
            continue
        clean_total += 1
        triggered = False
        for label, score in zip(pred["labels"].tolist(), pred["scores"].tolist()):
            thresh = scratch_thresh if label == 1 else dent_thresh
            if score >= thresh:
                triggered = True
                break
        if triggered:
            clean_fp += 1
    return clean_fp, clean_total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="artifacts/training/best_improved.pth")
    parser.add_argument("--split", default="val", choices=("val", "test"))
    parser.add_argument("--min-size", type=int, default=800)
    parser.add_argument("--max-size", type=int, default=1333)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    ckpt_path = project_root / args.checkpoint
    dataset = MetalDefectDataset(
        project_root / "data" / "raw",
        project_root / "data" / "prepared" / f"{args.split}.json",
        augment=False,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_model(
        pretrained=False,
        min_size=args.min_size,
        max_size=args.max_size,
    ).to(device)
    model.load_state_dict(
        torch.load(ckpt_path, map_location=device, weights_only=True)
    )
    model.roi_heads.score_thresh = 0.0

    records = collect_validation_predictions(model, dataset, device)

    candidates = [round(x * 0.02, 2) for x in range(10, 48)]
    scratch_stats = [
        score_class_at_threshold(records, 1, t) for t in candidates
    ]
    dent_stats = [
        score_class_at_threshold(records, 2, t) for t in candidates
    ]

    best_scratch = max(scratch_stats, key=lambda s: (s["f1"], s["precision"]))
    best_dent = max(dent_stats, key=lambda s: (s["f1"], s["precision"]))

    # Also find best pair with minimal clean-sheet false positives
    best_pair = None
    best_pair_score = -1.0
    for s in scratch_stats:
        if s["f1"] < 0.65:
            continue
        for d in dent_stats:
            if d["f1"] < 0.40:
                continue
            cfp, ctot = count_clean_fp(records, s["threshold"], d["threshold"])
            joint = (s["f1"] + d["f1"]) / 2.0 - 0.12 * (cfp / max(1, ctot))
            if joint > best_pair_score:
                best_pair_score = joint
                best_pair = (s, d, cfp, ctot)

    print(f"Checkpoint: {ckpt_path.name} | Split: {args.split} ({len(dataset)} images)")
    print(
        f"Best single Scratch thresh={best_scratch['threshold']:.2f} | "
        f"P={best_scratch['precision']:.1%} R={best_scratch['recall']:.1%} F1={best_scratch['f1']:.3f} "
        f"(TP={best_scratch['tp']} FP={best_scratch['fp']} FN={best_scratch['fn']})"
    )
    print(
        f"Best single Dent    thresh={best_dent['threshold']:.2f} | "
        f"P={best_dent['precision']:.1%} R={best_dent['recall']:.1%} F1={best_dent['f1']:.3f} "
        f"(TP={best_dent['tp']} FP={best_dent['fp']} FN={best_dent['fn']})"
    )

    if best_pair is not None:
        s, d, cfp, ctot = best_pair
        print(
            f"\nRecommended joint thresholds (clean-FP penalized): "
            f"scratch={s['threshold']:.2f} (P={s['precision']:.1%}, R={s['recall']:.1%}, F1={s['f1']:.3f}) | "
            f"dent={d['threshold']:.2f} (P={d['precision']:.1%}, R={d['recall']:.1%}, F1={d['f1']:.3f}) | "
            f"clean_FP={cfp}/{ctot}"
        )


if __name__ == "__main__":
    main()
