from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import tensorflow as tf

from utils.helper import load_class_labels
from utils.preprocessing import preprocess_image


PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_ROOT / "model" / "waste_classifier.keras"

# These thresholds prevent the closed-set model from forcing every image into
# one of the six supported classes. Tune these values if testing shows the app
# is too strict or too permissive.
MIN_CONFIDENCE = 0.70
MIN_TOP2_MARGIN = 0.15
MAX_NORMALIZED_ENTROPY = 0.72
UNSUPPORTED_MESSAGE = (
    "The uploaded image could not be confidently identified as one of the "
    "supported waste categories. Please upload a clear image of supported waste."
)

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


def calculate_normalized_entropy(probabilities: np.ndarray) -> float:
    probabilities = np.asarray(probabilities, dtype=np.float64)
    probabilities = np.clip(probabilities, 1e-12, 1.0)
    entropy = -np.sum(probabilities * np.log(probabilities))
    max_entropy = np.log(len(probabilities))
    return float(entropy / max_entropy)


def validate_prediction(probabilities: np.ndarray) -> dict[str, object]:
    sorted_probabilities = np.sort(probabilities)[::-1]
    top_confidence = float(sorted_probabilities[0])
    second_confidence = float(sorted_probabilities[1]) if len(sorted_probabilities) > 1 else 0.0
    top2_margin = top_confidence - second_confidence
    normalized_entropy = calculate_normalized_entropy(probabilities)

    reasons = []
    if top_confidence < MIN_CONFIDENCE:
        reasons.append("low_confidence")
    if top2_margin < MIN_TOP2_MARGIN:
        reasons.append("small_top2_margin")
    if normalized_entropy > MAX_NORMALIZED_ENTROPY:
        reasons.append("high_uncertainty")

    return {
        "is_valid_waste": not reasons,
        "reasons": reasons,
        "top2_margin": top2_margin,
        "normalized_entropy": normalized_entropy,
        "thresholds": {
            "min_confidence": MIN_CONFIDENCE,
            "min_top2_margin": MIN_TOP2_MARGIN,
            "max_normalized_entropy": MAX_NORMALIZED_ENTROPY,
        },
    }


def predict_image(image_path: str | Path) -> dict[str, object]:
    model = get_model()
    class_names = get_class_names()
    image_batch = preprocess_image(image_path)

    probabilities = model.predict(image_batch, verbose=0)[0]
    prediction_index = int(np.argmax(probabilities))
    class_name = class_names[prediction_index]
    labels = load_class_labels()
    confidence = float(probabilities[prediction_index])
    validation = validate_prediction(probabilities)
    probabilities_by_display_name = {
        labels[name]["display_name"]: round(float(probability) * 100, 2)
        for name, probability in zip(class_names, probabilities)
    }

    if not validation["is_valid_waste"]:
        return {
            "success": False,
            "is_valid_waste": False,
            "message": UNSUPPORTED_MESSAGE,
            "class_name": class_name,
            "display_name": labels[class_name]["display_name"],
            "confidence": confidence,
            "confidence_percent": round(confidence * 100, 2),
            "probabilities": probabilities_by_display_name,
            "validation": validation,
        }

    return {
        "success": True,
        "is_valid_waste": True,
        "class_name": class_name,
        "display_name": labels[class_name]["display_name"],
        "confidence": confidence,
        "confidence_percent": round(confidence * 100, 2),
        "probabilities": probabilities_by_display_name,
        "validation": validation,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict garbage class from an image.")
    parser.add_argument("image", help="Path to the image file")
    args = parser.parse_args()

    result = predict_image(args.image)
    if not result["is_valid_waste"]:
        print("Prediction: Unsupported or uncertain image")
        print(result["message"])
        print(f"Closest class: {result['display_name']} ({result['confidence_percent']}%)")
        return

    print(f"Prediction: {result['display_name']}")
    print(f"Confidence: {result['confidence_percent']}%")


if __name__ == "__main__":
    main()
