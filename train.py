from __future__ import annotations

import json
import os
import random
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers


PROJECT_ROOT = Path(__file__).resolve().parent
DATASET_DIR = PROJECT_ROOT / "dataset"
TRAIN_DIR = DATASET_DIR / "train"
VALIDATION_DIR = DATASET_DIR / "validation"
TEST_DIR = DATASET_DIR / "test"
MODEL_DIR = PROJECT_ROOT / "model"
RESULTS_DIR = PROJECT_ROOT / "results"
PLOTS_DIR = RESULTS_DIR / "plots"
LOGS_DIR = RESULTS_DIR / "logs"

MODEL_PATH = MODEL_DIR / "waste_classifier.keras"
TRAINING_HISTORY_PATH = LOGS_DIR / "training_history.json"
EVALUATION_PATH = LOGS_DIR / "evaluation_results.json"

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32
SEED = 42
INITIAL_EPOCHS = 20
FINE_TUNE_EPOCHS = 0
LEARNING_RATE = 1e-3
FINE_TUNE_LEARNING_RATE = 1e-5


def set_reproducibility() -> None:
    os.environ["PYTHONHASHSEED"] = str(SEED)
    random.seed(SEED)
    np.random.seed(SEED)
    tf.random.set_seed(SEED)


def load_datasets() -> tuple[tf.data.Dataset, tf.data.Dataset, tf.data.Dataset, list[str]]:
    train_dataset = tf.keras.utils.image_dataset_from_directory(
        TRAIN_DIR,
        labels="inferred",
        label_mode="categorical",
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        shuffle=True,
        seed=SEED,
    )
    validation_dataset = tf.keras.utils.image_dataset_from_directory(
        VALIDATION_DIR,
        labels="inferred",
        label_mode="categorical",
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        shuffle=False,
    )
    test_dataset = tf.keras.utils.image_dataset_from_directory(
        TEST_DIR,
        labels="inferred",
        label_mode="categorical",
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        shuffle=False,
    )

    class_names = train_dataset.class_names
    autotune = tf.data.AUTOTUNE

    train_dataset = train_dataset.prefetch(autotune)
    validation_dataset = validation_dataset.prefetch(autotune)
    test_dataset = test_dataset.prefetch(autotune)

    return train_dataset, validation_dataset, test_dataset, class_names


def build_model(number_of_classes: int) -> tuple[tf.keras.Model, tf.keras.Model]:
    data_augmentation = tf.keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.08),
            layers.RandomZoom(0.12),
            layers.RandomContrast(0.12),
        ],
        name="data_augmentation",
    )

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(*IMAGE_SIZE, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = layers.Input(shape=(*IMAGE_SIZE, 3))
    x = data_augmentation(inputs)
    x = tf.keras.applications.mobilenet_v2.preprocess_input(x)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.35)(x)
    outputs = layers.Dense(number_of_classes, activation="softmax")(x)

    model = tf.keras.Model(inputs, outputs, name="waste_classifier")
    return model, base_model


def compile_model(model: tf.keras.Model, learning_rate: float) -> None:
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )


def make_callbacks() -> list[tf.keras.callbacks.Callback]:
    checkpoint_path = MODEL_DIR / "best_waste_classifier.keras"
    return [
        tf.keras.callbacks.ModelCheckpoint(
            checkpoint_path,
            monitor="val_accuracy",
            mode="max",
            save_best_only=True,
            verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_accuracy",
            mode="max",
            patience=3,
            restore_best_weights=True,
            verbose=1,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.3,
            patience=2,
            min_lr=1e-7,
            verbose=1,
        ),
    ]


def plot_metric(history: dict[str, list[float]], metric: str, output_file: Path) -> None:
    plt.figure(figsize=(8, 5))
    plt.plot(history.get(metric, []), label=f"Training {metric}")
    plt.plot(history.get(f"val_{metric}", []), label=f"Validation {metric}")
    plt.title(f"Model {metric.title()}")
    plt.xlabel("Epoch")
    plt.ylabel(metric.title())
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_file)
    plt.close()


def save_training_outputs(
    history: dict[str, list[float]],
    class_names: list[str],
    evaluation: dict[str, float],
) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    TRAINING_HISTORY_PATH.write_text(
        json.dumps(history, indent=2),
        encoding="utf-8",
    )
    EVALUATION_PATH.write_text(
        json.dumps(
            {
                "class_names": class_names,
                "test_loss": evaluation["loss"],
                "test_accuracy": evaluation["accuracy"],
                "target_accuracy": 0.80,
                "passed_target": evaluation["accuracy"] >= 0.80,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    plot_metric(history, "accuracy", PLOTS_DIR / "training_accuracy.png")
    plot_metric(history, "loss", PLOTS_DIR / "training_loss.png")


def merge_histories(*histories: tf.keras.callbacks.History) -> dict[str, list[float]]:
    merged: dict[str, list[float]] = {}
    for history in histories:
        for key, values in history.history.items():
            merged.setdefault(key, []).extend(float(value) for value in values)
    return merged


def fine_tune_model(base_model: tf.keras.Model) -> None:
    base_model.trainable = True

    for layer in base_model.layers[:-35]:
        layer.trainable = False


def main() -> None:
    set_reproducibility()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    train_dataset, validation_dataset, test_dataset, class_names = load_datasets()
    print(f"Classes: {class_names}")

    model, base_model = build_model(len(class_names))
    compile_model(model, LEARNING_RATE)
    model.summary()

    print("\nStarting initial training...")
    initial_history = model.fit(
        train_dataset,
        validation_data=validation_dataset,
        epochs=INITIAL_EPOCHS,
        callbacks=make_callbacks(),
    )

    fine_tune_history = None
    if FINE_TUNE_EPOCHS > 0:
        print("\nStarting fine-tuning...")
        fine_tune_model(base_model)
        compile_model(model, FINE_TUNE_LEARNING_RATE)
        fine_tune_history = model.fit(
            train_dataset,
            validation_data=validation_dataset,
            epochs=FINE_TUNE_EPOCHS,
            callbacks=make_callbacks(),
        )

    print("\nEvaluating on test dataset...")
    test_loss, test_accuracy = model.evaluate(test_dataset)

    model.save(MODEL_PATH)
    histories = [initial_history]
    if fine_tune_history is not None:
        histories.append(fine_tune_history)
    history = merge_histories(*histories)
    save_training_outputs(
        history=history,
        class_names=class_names,
        evaluation={"loss": float(test_loss), "accuracy": float(test_accuracy)},
    )

    print(f"\nSaved model: {MODEL_PATH}")
    print(f"Test accuracy: {test_accuracy:.4f}")
    print(f"Test loss: {test_loss:.4f}")
    if test_accuracy >= 0.80:
        print("Accuracy target reached.")
    else:
        print("Accuracy target not reached yet. Try more epochs or deeper fine-tuning.")


if __name__ == "__main__":
    main()
