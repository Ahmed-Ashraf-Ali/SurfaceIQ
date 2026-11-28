import json
import re
from pathlib import Path
from PIL import Image

def load_annotation_records(annotation_path):
    with annotation_path.open(encoding="utf-8-sig") as file:
        export = json.load(file)

    return export["images"]


def polygon_to_box(polygon):
    x_values = [x for x, y in polygon]
    y_values = [y for x, y in polygon]

    return [
        min(x_values),  # left
        min(y_values),  # top
        max(x_values),  # right
        max(y_values),  # bottom
    ]

def box_from_label(label):
    polygon = label.get("polygon")

    if polygon is not None:
        return polygon_to_box(polygon)

    box = label.get("bbox")
    if box is None:
        raise ValueError("Annotation has neither a polygon nor a bounding box")

    return box

def box_fits_image(box, width, height):
    left, top, right, bottom = box

    return 0 <= left < right <= width and 0 <= top < bottom <= height

def sheet_group_id(image_path):
    stem = Path(image_path).stem
    match = re.fullmatch(r"([A-Za-z]{2})[0-9]*_.+", stem)

    if match is None:
        raise ValueError(f"Cannot identify the sheet from this filename: {image_path}")

    return match.group(1).upper()


def index_bmp_files(folder):
    if not folder.is_dir():
        raise FileNotFoundError(f"Image folder not found: {folder}")

    files_by_name = {}

    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() == ".bmp":
            key = path.name.casefold()
            files_by_name.setdefault(key, []).append(path)

    return files_by_name



def read_image_size(image_path):
    with Image.open(image_path) as image:
        image.load()
        return image.size

def build_manifest_record(record, image_path, dataset_root):
    width, height = read_image_size(image_path)
    expected_size = (record["width"], record["height"])

    if (width, height) != expected_size:
        raise ValueError(f"Actual size {(width, height)} differs from {expected_size}")

    objects = []

    for label in record["labels"]:
        class_name = label["class_name"]

        if class_name not in {"scratch", "dent"}:
            continue

        box = box_from_label(label)

        if not box_fits_image(box, width, height):
            raise ValueError(f"Invalid {class_name} box: {box}")

        objects.append({"label": class_name, "bbox_xyxy": box})

    if not objects:
        return None

    return {
        "image": image_path.relative_to(dataset_root).as_posix(),
        "width": width,
        "height": height,
        "annotation_status": record["image_status"],
        "objects": objects,
    }


def main():
    project_root = Path(__file__).resolve().parents[1]
    dataset_root = project_root / "data" / "raw"
    annotation_path = dataset_root / "scripts" / "segmentated_images.json"

    records = load_annotation_records(annotation_path)
    print("Image records:", len(records))

    image_folder = dataset_root / "images_defect_segmentation"
    files_by_name = index_bmp_files(image_folder)

    matched = 0
    missing = []
    ambiguous = []

    for record in records:
        name = record["image_name"]
        paths = files_by_name.get(name.casefold(), [])

        if len(paths) == 1:
            matched += 1
        elif not paths:
            missing.append(name)
        else:
            ambiguous.append(name)

    print("Matched records:", matched)
    print("Missing images:", len(missing), "| First five:", missing[:5])
    print("Ambiguous names:", len(ambiguous), "| First five:", ambiguous[:5])

    manifest_records = []
    skipped_without_target = 0
    invalid_records = []

    for record in records:
        name = record["image_name"]
        paths = files_by_name.get(name.casefold(), [])

        if len(paths) != 1:
            continue  # Already counted in the matching summary.

        try:
            entry = build_manifest_record(record, paths[0], dataset_root)
        except (OSError, ValueError, TypeError) as error:
            invalid_records.append((name, str(error)))
            continue

        if entry is None:
            skipped_without_target += 1
        else:
            manifest_records.append(entry)

    print("Manifest records:", len(manifest_records))
    print("Skipped without a target label:", skipped_without_target)
    print("Invalid records:", len(invalid_records))
    print("First five errors:", invalid_records[:5])

    defect_image_count = len(manifest_records)

    clean_folder = dataset_root / "clean_sheets"
    clean_files_by_name = index_bmp_files(clean_folder)
    clean_errors = []

    for paths in clean_files_by_name.values():
        for image_path in paths:
            relative_path = image_path.relative_to(dataset_root).as_posix()

            try:
                width, height = read_image_size(image_path)
            except OSError as error:
                clean_errors.append((relative_path, str(error)))
                continue

            manifest_records.append({
                "image": relative_path,
                "width": width,
                "height": height,
                "annotation_status": None,
                "objects": [],
            })

    clean_image_count = len(manifest_records) - defect_image_count

    print("Clean images added:", clean_image_count)
    print("Unreadable clean images:", len(clean_errors))
    print("Total manifest images:", len(manifest_records))

    defect_groups = set()
    clean_groups = set()

    for entry in manifest_records:
        group_id = sheet_group_id(entry["image"])
        entry["group_id"] = group_id

        if entry["objects"]:
            defect_groups.add(group_id)
        else:
            clean_groups.add(group_id)

    print("Defect groups:", len(defect_groups))
    print("Clean groups:", len(clean_groups))
    print("Groups with both clean and defect photos:", len(defect_groups & clean_groups))
    print("Total unique groups:", len(defect_groups | clean_groups))


    manifest = {
        "classes": ["scratch", "dent"],
        "images": manifest_records,
    }

    box_counts = {"scratch": 0, "dent": 0}

    for entry in manifest_records:
        for obj in entry["objects"]:
            box_counts[obj["label"]] += 1

    report = {
        "annotation_records": len(records),
        "matched_records": matched,
        "defect_images": defect_image_count,
        "clean_images": clean_image_count,
        "total_images": len(manifest_records),
        "boxes_by_class": box_counts,
        "skipped_without_target": skipped_without_target,
        "missing_images": missing,
        "ambiguous_names": ambiguous,
        "invalid_records": invalid_records,
        "clean_errors": clean_errors,
    }

    output_folder = project_root / "data" / "prepared"
    output_folder.mkdir(parents=True, exist_ok=True)

    for filename, data in (("manifest.json", manifest), ("report.json", report)):
        output_path = output_folder / filename
        

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

        print("Saved:", output_path)


if __name__ == "__main__":
    main()
