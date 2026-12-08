import base64
import io
import os
from flask import Flask, jsonify, render_template, request
import numpy as np
from PIL import Image

from pbr_engine import (
    generate_ao_map,
    generate_height_map,
    generate_normal_map,
    generate_roughness_map,
    make_seamless,
    pack_orm_map,
)

# dirrect Flask to the templates folder 
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)


# Cache the uploaded image in memory for live slider updates
STATE = {"source_image": None}


def array_to_base64(arr: np.ndarray) -> str:
    clipped = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    img = Image.fromarray(clipped)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("image")
    if not file:
        return jsonify({"error": "No file uploaded"}), 400

    img = Image.open(file.stream).convert("RGB")
    # Cap preview resolution at 512x512 so live sliders stay fast and responsive
    img.thumbnail((512, 512), Image.Resampling.LANCZOS)
    STATE["source_image"] = np.asarray(img, dtype=np.float32) / 255.0
    return jsonify({"status": "ok"})


@app.route("/process", methods=["POST"])
def process():
    if STATE["source_image"] is None:
        default_path = os.path.join(BASE_DIR, "samples", "input_texture.png")
        if os.path.exists(default_path):
            img = Image.open(default_path).convert("RGB")
            img.thumbnail((512, 512), Image.Resampling.LANCZOS)
            STATE["source_image"] = np.asarray(img, dtype=np.float32) / 255.0
        else:
            return jsonify({"error": "Upload an image first"}), 400

    params = request.json or {}
    seamless_ratio = float(params.get("seamless", 0.25))
    height_contrast = float(params.get("contrast", 1.3))
    blur_radius = int(params.get("blur", 2))
    normal_strength = float(params.get("normal_strength", 3.0))
    invert_rough = bool(params.get("invert_rough", True))
    ao_radius = int(params.get("ao_radius", 20))
    ao_strength = float(params.get("ao_strength", 1.8))

    albedo = STATE["source_image"]
    if seamless_ratio > 0.01:
        albedo = make_seamless(albedo, overlap_ratio=seamless_ratio)

    height = generate_height_map(albedo, contrast=height_contrast, blur_radius=blur_radius)
    normal = generate_normal_map(height, strength=normal_strength)
    roughness = generate_roughness_map(height, invert=invert_rough)
    ao = generate_ao_map(height, radius=ao_radius, strength=ao_strength)
    orm = pack_orm_map(ao, roughness, metallic_val=0.0)

    return jsonify(
        {
            "albedo": array_to_base64(albedo),
            "height": array_to_base64(height),
            "normal": array_to_base64(normal),
            "roughness": array_to_base64(roughness),
            "ao": array_to_base64(ao),
            "orm": array_to_base64(orm),
        }
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
