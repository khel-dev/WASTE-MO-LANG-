from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import tensorflow as tf

from utils.helper import load_class_labels
from utils.preprocessing import preprocess_image


PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_ROOT / "model" / "waste_classifier.keras"

_model: tf.keras.Model | None = None


def get_model() -> tf.keras.Model:
    global _model
    if _model is None:
        if not MODEL_PATH.exists() or MODEL_PATH.stat().st_size == 0:
            raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")
        _model = tf.keras.models.load_model(MODEL_PATH)
    return _model


def get_class_names() -> list[str]:
    labels = load_class_labels()
    return [
        class_name
        for class_name, _metadata in sorted(
            labels.items(),
            key=lambda item: int(item[1]["index"]),
        )
    ]


def predict_image(image_path: str | Path) -> dict[str, object]:
    model = get_model()
    class_names = get_class_names()
    image_batch = preprocess_image(image_path)

    probabilities = model.predict(image_batch, verbose=0)[0]
    prediction_index = int(np.argmax(probabilities))
    class_name = class_names[prediction_index]
    labels = load_class_labels()
    confidence = float(probabilities[prediction_index])

    return {
        "class_name": class_name,
        "display_name": labels[class_name]["display_name"],
        "confidence": confidence,
        "confidence_percent": round(confidence * 100, 2),
        "probabilities": {
            labels[name]["display_name"]: round(float(probability) * 100, 2)
            for name, probability in zip(class_names, probabilities)
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict garbage class from an image.")
    parser.add_argument("image", help="Path to the image file")
    args = parser.parse_args()

    result = predict_image(args.image)
    print(f"Prediction: {result['display_name']}")
    print(f"Confidence: {result['confidence_percent']}%")


if __name__ == "__main__":
    main()
