from __future__ import annotations

import json
import random
import shutil
import time
from pathlib import Path

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "dataset" / "1024+"
SOURCE_SPLITS = ["entrainement", "test"]
OUTPUT_ROOT = PROJECT_ROOT / "dataset"
OUTPUT_SPLITS = {
    "train": 0.80,
    "validation": 0.10,
    "test": 0.10,
}
SEED = 42
IMAGE_SIZE = (224, 224)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp"}

CLASS_NAME_MAP = {
    "Bouteille_plastique": "plastic_bottle",
    "Brique_en_carton": "carton_brick",
    "Emballage_metallique": "metal_packaging",
    "Ordure_mn++nagn++re": "household_waste",
    "Papier_Carton": "paper_cardboard",
    "Verre": "glass",
}

DISPLAY_NAME_MAP = {
    "plastic_bottle": "Plastic Bottle",
    "carton_brick": "Carton Brick",
    "metal_packaging": "Metal Packaging",
    "household_waste": "Household Waste",
    "paper_cardboard": "Paper/Cardboard",
    "glass": "Glass",
}


def collect_images() -> dict[str, list[Path]]:
    images_by_class: dict[str, list[Path]] = {name: [] for name in CLASS_NAME_MAP.values()}

    for split in SOURCE_SPLITS:
        split_dir = SOURCE_ROOT / split
        if not split_dir.exists():
            raise FileNotFoundError(f"Missing source folder: {split_dir}")

        for original_name, clean_name in CLASS_NAME_MAP.items():
            class_dir = split_dir / original_name
            if not class_dir.exists():
                raise FileNotFoundError(f"Missing class folder: {class_dir}")

            for file_path in class_dir.rglob("*"):
                if file_path.is_file() and file_path.suffix.lower() in IMAGE_EXTENSIONS:
                    images_by_class[clean_name].append(file_path)

    return images_by_class


def reset_output_dirs() -> None:
    for split in OUTPUT_SPLITS:
        split_dir = OUTPUT_ROOT / split
        if split_dir.exists():
            for attempt in range(5):
                try:
                    shutil.rmtree(split_dir)
                    break
                except OSError:
                    if attempt == 4:
                        raise
                    time.sleep(1)
        split_dir.mkdir(parents=True, exist_ok=True)


def save_rgb_image(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(source) as image:
        image = image.convert("RGB")
        image = image.resize(IMAGE_SIZE)
        image.save(destination, format="JPEG", quality=92)


def split_class_images(images: list[Path], samples_per_class: int) -> dict[str, list[Path]]:
    selected_images = images[:samples_per_class]
    train_count = int(samples_per_class * OUTPUT_SPLITS["train"])
    validation_count = int(samples_per_class * OUTPUT_SPLITS["validation"])

    train_end = train_count
    validation_end = train_end + validation_count

    return {
        "train": selected_images[:train_end],
        "validation": selected_images[train_end:validation_end],
        "test": selected_images[validation_end:],
    }


def write_metadata(summary: dict) -> None:
    class_labels = {
        class_name: {
            "index": index,
            "display_name": DISPLAY_NAME_MAP[class_name],
        }
        for index, class_name in enumerate(sorted(DISPLAY_NAME_MAP))
    }

    (OUTPUT_ROOT / "class_labels.json").write_text(
        json.dumps(class_labels, indent=2),
        encoding="utf-8",
    )
    (OUTPUT_ROOT / "dataset_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    log_dir = PROJECT_ROOT / "results" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    lines = ["Balanced dataset preparation summary", ""]
    lines.append(f"Source: {SOURCE_ROOT}")
    lines.append(f"Image size: {IMAGE_SIZE[0]}x{IMAGE_SIZE[1]}")
    lines.append(f"Seed: {SEED}")
    lines.append("")
    for split, classes in summary["splits"].items():
        lines.append(split.upper())
        for class_name, count in classes.items():
            lines.append(f"  {class_name}: {count}")
        lines.append(f"  total: {sum(classes.values())}")
        lines.append("")

    (log_dir / "dataset_preparation_summary.txt").write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def main() -> None:
    random.seed(SEED)
    images_by_class = collect_images()

    for images in images_by_class.values():
        random.shuffle(images)

    source_counts = {class_name: len(images) for class_name, images in images_by_class.items()}
    samples_per_class = min(source_counts.values())
    reset_output_dirs()

    summary = {
        "source_root": str(SOURCE_ROOT),
        "seed": SEED,
        "image_size": IMAGE_SIZE,
        "source_counts": source_counts,
        "balanced_samples_per_class": samples_per_class,
        "splits": {split: {} for split in OUTPUT_SPLITS},
    }

    for class_name, images in sorted(images_by_class.items()):
        split_images = split_class_images(images, samples_per_class)

        for split, files in split_images.items():
            summary["splits"][split][class_name] = len(files)
            for index, source in enumerate(files, start=1):
                destination = OUTPUT_ROOT / split / class_name / f"{class_name}_{index:04d}.jpg"
                save_rgb_image(source, destination)

    write_metadata(summary)

    print("Balanced dataset is ready.")
    print(f"Samples per class: {samples_per_class}")
    for split, classes in summary["splits"].items():
        total = sum(classes.values())
        print(f"{split}: {total} images")


if __name__ == "__main__":
    main()
