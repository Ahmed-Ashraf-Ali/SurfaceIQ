"""Fine-tune the Faster R-CNN defect detector with augmentation, AMP, and val tracking."""

import argparse
import json
import time
from pathlib import Path

import torch
from torch.utils.data import DataLoader, WeightedRandomSampler

from ml.data_loader import collate_fn
from ml.evaluate import evaluate_model
from ml.metal_dataset import MetalDefectDataset
from ml.model import build_model
from ml.train_edge import has_edge_dent


def compute_sample_weights(images):
    """Balance rare dents, edge dents, and clean sheets against scratch-heavy samples."""

    weights = []
    for entry in images:
        objects = entry["objects"]
        if not objects:
            weights.append(2.0)
        elif has_edge_dent(entry):
            weights.append(3.0)
        elif any(obj["label"] == "dent" for obj in objects):
            weights.append(2.5)
        else:
            weights.append(1.0)
    return weights


def train_one_epoch(model, loader, optimizer, device, use_bf16):
    model.train()
    running_loss = 0.0

    for batch_idx, (images, targets) in enumerate(loader):
        images = [image.to(device, non_blocking=True) for image in images]
        targets = [
            {k: v.to(device, non_blocking=True) for k, v in tgt.items()}
            for tgt in targets
        ]

        optimizer.zero_grad(set_to_none=True)

        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
            loss_dict = model(images, targets)
            total_loss = sum(loss_dict.values())

        if not torch.isfinite(total_loss):
            raise RuntimeError(f"Non-finite loss at batch {batch_idx}: {loss_dict}")

        total_loss.backward()
        torch.nn.utils.clip_grad_norm_(
            model.parameters(),
            max_norm=2.0,
            error_if_nonfinite=True,
        )
        optimizer.step()

        running_loss += total_loss.item()

    return running_loss / max(1, len(loader))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--lr", type=float, default=0.00025)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--min-size", type=int, default=800)
    parser.add_argument("--max-size", type=int, default=1333)
    parser.add_argument("--init-checkpoint", default="best_long_run.pth")
    parser.add_argument("--output-name", default="best_improved.pth")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    data_raw = project_root / "data" / "raw"
    data_prep = project_root / "data" / "prepared"
    training_dir = project_root / "artifacts" / "training"
    training_dir.mkdir(parents=True, exist_ok=True)

    torch.manual_seed(42)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(42)

    train_dataset = MetalDefectDataset(
        data_raw,
        data_prep / "train.json",
        augment=True,
    )
    val_dataset = MetalDefectDataset(
        data_raw,
        data_prep / "val.json",
        augment=False,
    )

    sampler = WeightedRandomSampler(
        weights=compute_sample_weights(train_dataset.images),
        num_samples=len(train_dataset),
        replacement=True,
        generator=torch.Generator().manual_seed(42),
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        sampler=sampler,
        num_workers=args.workers,
        persistent_workers=args.workers > 0,
        pin_memory=device.type == "cuda",
        collate_fn=collate_fn,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=1,
        shuffle=False,
        num_workers=args.workers,
        persistent_workers=args.workers > 0,
        pin_memory=device.type == "cuda",
        collate_fn=collate_fn,
    )

    use_bf16 = False

    model = build_model(
        pretrained=False,
        min_size=args.min_size,
        max_size=args.max_size,
    ).to(device)
    init_path = training_dir / args.init_checkpoint
    model.load_state_dict(
        torch.load(init_path, map_location=device, weights_only=True)
    )
    model.roi_heads.score_thresh = 0.0

    optimizer = torch.optim.SGD(
        (p for p in model.parameters() if p.requires_grad),
        lr=args.lr,
        momentum=0.9,
        weight_decay=0.0005,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer,
        T_max=args.epochs,
        eta_min=1e-5,
    )

    best_score = -1.0
    best_epoch = 0
    history = []
    best_path = training_dir / args.output_name

    # Baseline evaluation (epoch 0) before any fine-tuning
    base_res = evaluate_model(model, val_loader, device)
    base_map = float(base_res["map"].item())
    base_map50 = float(base_res["map_50"].item())
    base_cls = [float(x) for x in base_res["map_per_class"].tolist()]
    base_scratch = base_cls[0] if len(base_cls) > 0 else 0.0
    base_dent = base_cls[1] if len(base_cls) > 1 else 0.0
    best_score = 0.5 * base_map + 0.5 * base_dent
    torch.save(model.state_dict(), best_path)
    print(
        f"Epoch 00/{args.epochs} (baseline) | mAP50:95={base_map:.4f} "
        f"mAP50={base_map50:.4f} | Scratch={base_scratch:.4f} Dent={base_dent:.4f}",
        flush=True,
    )

    print(
        f"Fine-tuning on {device} (fp32) from {init_path.name} "
        f"for {args.epochs} epochs (batch_size={args.batch_size}, lr={args.lr})"
    )

    for epoch in range(1, args.epochs + 1):
        t0 = time.perf_counter()
        train_loss = train_one_epoch(
            model,
            train_loader,
            optimizer,
            device,
            use_bf16,
        )
        scheduler.step()

        val_results = evaluate_model(model, val_loader, device)
        val_map = float(val_results["map"].item())
        val_map50 = float(val_results["map_50"].item())
        cls_map = [float(x) for x in val_results["map_per_class"].tolist()]
        scratch_ap = cls_map[0] if len(cls_map) > 0 else 0.0
        dent_ap = cls_map[1] if len(cls_map) > 1 else 0.0

        # Composite selection score rewards both overall mAP and weak Dent class AP
        selection_score = 0.5 * val_map + 0.5 * dent_ap
        elapsed = time.perf_counter() - t0

        record = {
            "epoch": epoch,
            "lr": round(optimizer.param_groups[0]["lr"], 6),
            "train_loss": round(train_loss, 4),
            "val_map": round(val_map, 4),
            "val_map50": round(val_map50, 4),
            "scratch_ap": round(scratch_ap, 4),
            "dent_ap": round(dent_ap, 4),
            "selection_score": round(selection_score, 4),
            "seconds": round(elapsed, 1),
        }
        history.append(record)

        is_best = selection_score > best_score
        if is_best:
            best_score = selection_score
            best_epoch = epoch
            torch.save(model.state_dict(), best_path)

        mark = " *BEST*" if is_best else ""
        print(
            f"Epoch {epoch:02d}/{args.epochs} | loss={train_loss:.4f} | "
            f"mAP50:95={val_map:.4f} mAP50={val_map50:.4f} | "
            f"Scratch={scratch_ap:.4f} Dent={dent_ap:.4f} | "
            f"{elapsed:.1f}s{mark}",
            flush=True,
        )

    if torch.cuda.is_available():
        peak_mb = torch.cuda.max_memory_allocated() / (1024 ** 2)
        print(f"Peak CUDA memory allocated: {peak_mb:.1f} MB")

    metrics_path = training_dir / "training_metrics.json"
    metrics_path.write_text(
        json.dumps(
            {
                "best_epoch": best_epoch,
                "best_score": round(best_score, 4),
                "checkpoint": str(best_path),
                "history": history,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved best checkpoint (epoch {best_epoch}) to {best_path}")


if __name__ == "__main__":
    main()
