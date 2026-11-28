import json
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision.transforms import ToTensor


class MetalDefectDataset(Dataset):
    def __init__(self, dataset_root, split_path):
        self.dataset_root = Path(dataset_root)

        with Path(split_path).open(encoding="utf-8") as file:
            split = json.load(file)

        self.images = split["images"]
        self.class_to_id = {"scratch": 1, "dent": 2}
        self.transform = ToTensor()

    def __len__(self):
        return len(self.images)

    def __getitem__(self, idx):
        entry = self.images[idx]
        image_path = self.dataset_root / entry["image"]

        with Image.open(image_path) as source:
            image = self.transform(source.convert("RGB"))

        boxes = []
        labels = []

        for obj in entry["objects"]:
            boxes.append(obj["bbox_xyxy"])
            labels.append(self.class_to_id[obj["label"]])

        target = {
            "boxes": torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
            "labels": torch.tensor(labels, dtype=torch.int64),
        }

        return image, target