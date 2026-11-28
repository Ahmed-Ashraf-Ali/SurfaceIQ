import json
import random
from pathlib import Path

def summarize_split(images):
    stats = {
        "total_images": len(images),
        "clean_images": 0,
        "scratch_images": 0,
        "dent_images": 0,
        "scratch_boxes": 0,
        "dent_boxes": 0,
    }

    for entry in images:
        objects = entry["objects"]

        if not objects:
            stats["clean_images"] += 1

        labels = {obj["label"] for obj in objects}

        for label in labels:
            stats[f"{label}_images"] += 1

        for obj in objects:
            stats[f"{obj['label']}_boxes"] += 1

    return stats


def main():
    output_folder = Path(__file__).resolve().parents[1] / "data" / "prepared"
    manifest_path = output_folder / "manifest.json"

    with manifest_path.open(encoding="utf-8") as file:
        manifest = json.load(file)

    images = manifest["images"]

    groups = sorted({entry["group_id"] for entry in images})

    print("Total images:", len(images))
    print("Total groups:", len(groups))


    random.Random(42).shuffle(groups)

    train_size = int(len(groups) * 0.70)
    val_size = int(len(groups) * 0.15)

    train_groups = set(groups[:train_size])

    val_groups = set(
        groups[train_size:train_size + val_size]
    )

    test_groups = set(
        groups[train_size + val_size:]
    )


    train_images = []
    val_images = []
    test_images = []

    for entry in images:
        group_id = entry["group_id"]

        if group_id in train_groups:
            train_images.append(entry)

        elif group_id in val_groups:
            val_images.append(entry)

        else:
            test_images.append(entry)

    assert train_groups.isdisjoint(val_groups)
    assert train_groups.isdisjoint(test_groups)
    assert val_groups.isdisjoint(test_groups)

    assert len(train_images) + len(val_images) + len(test_images) == len(images)

    print("Training:", len(train_groups), "groups,", len(train_images), "images")
    print("Validation:", len(val_groups), "groups,", len(val_images), "images")
    print("Testing:", len(test_groups), "groups,", len(test_images), "images")

    print("Group overlap: None")

    splits = {
        "Training": train_images,
        "Validation": val_images,
        "Testing": test_images,
    }

    for split_name, split_images in splits.items():
        print(f"\n--- {split_name} ---")

        stats = summarize_split(split_images)

        for key, value in stats.items():
            print(f"{key}: {value}")

    split_files = {
        "train.json": train_images,
        "val.json": val_images,
        "test.json": test_images,
    }

    for filename, split_images in split_files.items():

        split_data = {
            "classes": manifest["classes"],
            "images": split_images,
        }

        output_path = output_folder / filename

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(split_data, file, indent=2)

        print(f"Saved {filename}: {len(split_images)} images")


if __name__ == "__main__":
    main()