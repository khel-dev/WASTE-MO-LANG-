from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, render_template, request

from predict import predict_image
from utils.helper import allowed_file, save_uploaded_image


PROJECT_ROOT = Path(__file__).resolve().parent
UPLOAD_FOLDER = PROJECT_ROOT / "static" / "uploads"

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():
    uploaded_file = request.files.get("file")

    if uploaded_file is None or uploaded_file.filename == "":
        return jsonify({"error": "Please upload an image file."}), 400

    if not allowed_file(uploaded_file.filename):
        return jsonify({"error": "Unsupported file type."}), 400

    image_path = save_uploaded_image(uploaded_file, app.config["UPLOAD_FOLDER"])
    prediction = predict_image(image_path)

    return jsonify(
        {
            "success": prediction["success"],
            "is_valid_waste": prediction["is_valid_waste"],
            "message": prediction.get("message", ""),
            "prediction": prediction["class_name"],
            "display_name": prediction["display_name"],
            "confidence": prediction["confidence"],
            "confidence_percent": prediction["confidence_percent"],
            "image_url": f"/static/uploads/{image_path.name}",
            "probabilities": prediction["probabilities"],
            "validation": prediction["validation"],
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
