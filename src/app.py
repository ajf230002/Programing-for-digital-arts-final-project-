import base64
import io
import os
import zipfile
from flask import Flask, jsonify, render_template, request, send_file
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

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

# Cache a 512px preview for real-time sliders and the full-res source for export
STATE = {"preview_image": None, "full_image": None, "filename": "Material"}


def load_into_state(pil_img: Image.Image, name: str = "Material") -> None:
    rgb = pil_img.convert("RGB")
    STATE["full_image"] = np.asarray(rgb, dtype=np.float32) / 255.0
    preview = rgb.copy()
    preview.thumbnail((512, 512), Image.Resampling.LANCZOS)
    STATE["preview_image"] = np.asarray(preview, dtype=np.float32) / 255.0
    STATE["filename"] = os.path.splitext(name)[0] or "Material"


def array_to_base64(arr: np.ndarray) -> str:
    clipped = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(clipped).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


def array_to_png_bytes(arr: np.ndarray) -> bytes:
    clipped = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(clipped).save(buf, format="PNG")
    return buf.getvalue()


def run_pipeline(source: np.ndarray, params: dict) -> dict:
    seamless_ratio = float(params.get("seamless", 0.25))
    height_contrast = float(params.get("contrast", 1.3))
    blur_radius = int(params.get("blur", 2))
    normal_strength = float(params.get("normal_strength", 3.0))
    invert_rough = bool(params.get("invert_rough", True))
    ao_radius = int(params.get("ao_radius", 20))
    ao_strength = float(params.get("ao_strength", 1.8))

    albedo = make_seamless(source, overlap_ratio=seamless_ratio) if seamless_ratio > 0.01 else source
    height = generate_height_map(albedo, contrast=height_contrast, blur_radius=blur_radius)
    normal = generate_normal_map(height, strength=normal_strength)
    roughness = generate_roughness_map(height, invert=invert_rough)
    ao = generate_ao_map(height, radius=ao_radius, strength=ao_strength)
    orm = pack_orm_map(ao, roughness, metallic_val=0.0)

    return {
        "albedo": albedo,
        "height": height,
        "normal": normal,
        "roughness": roughness,
        "ao": ao,
        "orm": orm,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("image")
    if not file:
        return jsonify({"error": "No file uploaded"}), 400
    load_into_state(Image.open(file.stream), file.filename)
    return jsonify({"status": "ok"})


@app.route("/process", methods=["POST"])
def process():
    if STATE["preview_image"] is None:
        default_path = os.path.join(BASE_DIR, "samples", "input_texture.png")
        if os.path.exists(default_path):
            load_into_state(Image.open(default_path), "SampleTexture")
        else:
            return jsonify({"error": "Upload an image first"}), 400

    maps = run_pipeline(STATE["preview_image"], request.json or {})
    return jsonify({k: array_to_base64(v) for k, v in maps.items()})


@app.route("/export", methods=["POST"])
def export_unreal():
    if STATE["full_image"] is None:
        return jsonify({"error": "No texture loaded"}), 400

    maps = run_pipeline(STATE["full_image"], request.json or {})
    name = STATE["filename"]

    # Flip Green (Y) channel for Unreal Engine DirectX tangent-space normals
    dx_normal = maps["normal"].copy()
    dx_normal[:, :, 1] = 1.0 - dx_normal[:, :, 1]

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"T_{name}_BC.png", array_to_png_bytes(maps["albedo"]))
        zf.writestr(f"T_{name}_N.png", array_to_png_bytes(dx_normal))
        zf.writestr(f"T_{name}_H.png", array_to_png_bytes(maps["height"]))
        zf.writestr(f"T_{name}_ORM.png", array_to_png_bytes(maps["orm"]))

    zip_buf.seek(0)
    return send_file(
        zip_buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"T_{name}_UE5_PBR.zip",
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
