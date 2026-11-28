import torch
import argparse
from pathlib import Path
from torch.utils.data import DataLoader
from ml.metal_dataset import MetalDefectDataset
from ml.data_loader import collate_fn
from ml.model import build_model

def train_one_epoch(model, train_loader, optimizer, device):

    model.train()

    running_loss = 0.0

    for batch_idx, (images, targets) in enumerate(train_loader):

        images = [image.to(device) for image in images]

        targets = [
            {key: value.to(device) for key, value in target.items()}
            for target in targets
        ]

        optimizer.zero_grad()

        loss_dict = model(images, targets)

        total_loss = sum(loss_dict.values())

        if not torch.isfinite(total_loss):

            print("\nInvalid loss detected!")
            print("Batch index:", batch_idx)

            print("\nLoss components:")

            for name, loss in loss_dict.items():
                print(name, loss.item())

            print("\nBounding boxes:")
            print(targets[0]["boxes"])

            print("\nLabels:")
            print(targets[0]["labels"])

            raise RuntimeError("Training stopped due to invalid loss")

        total_loss.backward()

        grad_norm = torch.nn.utils.clip_grad_norm_(
            model.parameters(),
            max_norm=1.0,
            error_if_nonfinite=True
        )

        optimizer.step()


        running_loss += total_loss.item()

        if (batch_idx + 1) % 10 == 0:
            print(
                f"Batch [{batch_idx + 1}/{len(train_loader)}] "
                f"Loss: {total_loss.item():.4f} | "
                f"Grad norm: {grad_norm.item():.4f}"
            )
    average_loss = running_loss / len(train_loader)

    return average_loss


def has_edge_dent(entry):
    for obj in entry["objects"]:
        if obj["label"] != "dent":
            continue

        x1, y1, x2, y2 = obj["bbox_xyxy"]
        if x1 == 0 or y1 == 0 or x2 == entry["width"] or y2 == entry["height"]:
            return True

    return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--edge-weight", type=int, choices=[2, 3], required=True)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]

    train_dataset = MetalDefectDataset(
        project_root / "data" / "raw",
        project_root / "data" / "prepared" / "train.json"
    )
    sample_weights = []

    for entry in train_dataset.images:
        if has_edge_dent(entry):
            weight = args.edge_weight
        elif any(obj["label"] == "dent" for obj in entry["objects"]):
            weight = 2
        else:
            weight = 1

        sample_weights.append(weight)

    sampler = torch.utils.data.WeightedRandomSampler(
        weights=sample_weights,
        num_samples=len(train_dataset),
        replacement=True,
        generator=torch.Generator().manual_seed(42),
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=1,
        sampler=sampler,
        num_workers=0,
        collate_fn=collate_fn,
    )

    
    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    torch.manual_seed(42)
    model = build_model().to(device)

    checkpoint_dir = project_root / "artifacts" / "training"

    model.load_state_dict(
        torch.load(
            checkpoint_dir / "best_long_run.pth",
            map_location=device,
            weights_only=True
        )
    )

    model.roi_heads.score_thresh = 0.0

    print(f"Starting from epoch 25 | edge weight = {args.edge_weight}")

    optimizer = torch.optim.SGD(
        (p for p in model.parameters() if p.requires_grad),
        lr=0.0003,
        momentum=0.9,
        weight_decay=0.0005
    )
    train_loss = train_one_epoch(model, train_loader, optimizer, device)

    trial_path = checkpoint_dir / f"epoch26_edge_weight_{args.edge_weight}.pth"
    torch.save(model.state_dict(), trial_path)

    print(f"Average training loss: {train_loss:.4f}")
    print(f"Saved trial weights: {trial_path}")