import json
import random
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision.transforms import ToTensor


class MetalDefectDataset(Dataset):
    def __init__(self, dataset_root, split_path, augment=False):
        self.dataset_root = Path(dataset_root)
        self.augment = augment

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
            pil_image = source.convert("RGB")
            width, height = pil_image.size

            boxes = [list(obj["bbox_xyxy"]) for obj in entry["objects"]]
            labels = [self.class_to_id[obj["label"]] for obj in entry["objects"]]

            if self.augment:
                if random.random() < 0.5:
                    pil_image = pil_image.transpose(Image.FLIP_LEFT_RIGHT)
                    boxes = [
                        [width - x2, y1, width - x1, y2]
                        for x1, y1, x2, y2 in boxes
                    ]

                if random.random() < 0.5:
                    pil_image = pil_image.transpose(Image.FLIP_TOP_BOTTOM)
                    boxes = [
                        [x1, height - y2, x2, height - y1]
                        for x1, y1, x2, y2 in boxes
                    ]

            image = self.transform(pil_image)

        target = {
            "boxes": torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
            "labels": torch.tensor(labels, dtype=torch.int64),
        }

        return image, target