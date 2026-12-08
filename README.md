# TexForge 3D: Interactive PBR Material Studio & Map Generator

**TexForge 3D** is a lightweight, self-contained desktop/browser application that converts any 2D photograph into a complete, seamless Physically Based Rendering (PBR) material suite—complete with a real-time WebGL 3D shader preview and one-click **Unreal Engine 5** `.zip` export.

---

## ✨ Features

* **Automated Multi-Map PBR Engine (`src/pbr_engine.py`):**
  * **Albedo / Base Color (`_BC`):** Seamlessly tiled diffuse texture.
  * **Height / Displacement (`_H`):** Contrast-stretched and Gaussian-smoothed luminance elevation map.
  * **Tangent-Space Normal (`_N`):** Gradient-derived surface normals computed via Sobel operators with wrap-around edge padding (automatically flipped to DirectX Y- format on Unreal export).
  * **Roughness:** Inverted and range-clamped micro-surface roughness estimation.
  * **Ambient Occlusion (`AO`):** Multi-scale crevice shadowing approximated by comparing local height against neighborhood blur.
  * **ORM Channel Packing (`_ORM`):** Combines **O**cclusion (Red), **R**oughness (Green), and **M**etallic (Blue) into a single linear texture  
* ** Texture Tiling:** Eliminates visible repeating edges using offset image shifting (`np.roll`) blended through a falloff mask.
  * Interactive 3D **Sphere** and **Tiled 2×2 Plane** meshes with drag-to-orbit camera controls.
  * Real-time Blinn-Phong / PBR fragment shader evaluating normal perturbation, specular roughness, and ambient occlusion under a movable 360° directional light.
  * Live parameter sliders with fast 512px preview caching.
* **Full-Resolution Unreal Engine 5 Export:** Processes the original full-resolution upload on demand and packages `T_<Name>_BC.png`, `T_<Name>_N.png` (DirectX), `T_<Name>_H.png`, and `T_<Name>_ORM.png` into a downloadable .zip

---

##  Project Structure

```text
Programing For Digital arts final project
├── proposal.md            # Original project proposal & milestones
├── README.md              # Setup, architecture, and usage documentation
├── requirements.txt       # Python dependencies
├── samples/
│   └── input_texture.png  # Default sample surface texture
├── src/
│   ├── pbr_engine.py      # Core NumPy/OpenCV PBR & seamless tiling algorithms
│   ├── app.py             # Flask server, preview cache, and UE5 ZIP packager
│   └── main.py            # CLI batch test runner
├── static/
│   └── app.js             #  3D renderer & UI event logic
└── templates/
    └── index.html         #  layout parameter controls
```

---

## 🚀 Installation & Setup

https://github.com/ajf230002/Programing-for-digital-arts-final-project-

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd texforge-3d
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   *(On Windows, you can also run `py -m pip install -r requirements.txt`.)*

3. **Launch the 3D Material Studio:**
   ```bash
   python src/app.py
   ```
   *(Or `py src/app.py` on Windows.)*

4. **Open in your browser:**
   Navigate to **`http://127.0.0.1:5000`**. or click link provided in terminal

---

## How to Use

1. **Load a Texture:** The app loads `samples/input_texture.png` automatically on startup, or click **Source Texture** in the top-left sidebar to upload any `.png` or `.jpg` photo.
2. **Inspect in 3D:** Click and drag inside the 3D viewport to orbit the mesh, scrub **Light Angle** to inspect surface depth, or switch **3D Preview Mesh** to **Plane (Tiled 2x2)** to verify seamless tiling.
3. **Tune PBR Parameters:** Adjust **Seamless Blend**, **Height Contrast**, **Height Blur**, **Normal Strength**, and **AO Strength**—both the 3D viewport and the 6 bottom map previews update in real time.
4. **Export for Unreal Engine 5:** Click **Export Unreal Engine PBR (.zip)** to download your full-resolution texture set.

### Importing into Unreal Engine 5
1. Drag the extracted `.png` files (`T_<Name>_BC`, `T_<Name>_N`, `T_<Name>_H`, `T_<Name>_ORM`) into your UE5 **Content Drawer**.
2. Open **`T_<Name>_ORM`** and **uncheck `sRGB`** (or set *Compression Settings* to **Masks**) so Unreal reads the Red (AO), Green (Roughness), and Blue (Metallic) channels linearly.
3. Wire `T_<Name>_BC` to **Base Color**, `T_<Name>_N` to **Normal**, and the R/G/B pins of `T_<Name>_ORM` to **Ambient Occlusion**, **Roughness**, and **Metallic**.

---

##  Technologies Used

* **Backend & Image Processing:** Python, Flask, NumPy, OpenCV (`cv2`), Pillow (`PIL`), SciPy
* **Frontend & 3D Graphics:** HTML5, CSS3, Vanilla JavaScript, Native WebGL / GLSL Shaders

if there are any questions my email is: ajf230002@utdallas.edu 
also you have my full permition tp use this on your own projects
