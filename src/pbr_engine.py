import cv2
import numpy as np
from PIL import Image


def load_image(path: str) -> np.ndarray:
    """Loads an image as an RGB float32 array normalized to [0.0, 1.0]."""
    img = Image.open(path).convert("RGB")
    return np.asarray(img, dtype=np.float32) / 255.0


def save_image(array: np.ndarray, path: str) -> None:
    """Saves a normalized [0.0, 1.0] float array to disk."""
    clipped = np.clip(array * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(clipped).save(path)


def make_seamless(img: np.ndarray, overlap_ratio: float = 0.25) -> np.ndarray:
    """Removes tiling seams """
    h, w, c = img.shape
    shifted = np.roll(img, shift=(h // 2, w // 2), axis=(0, 1))

    # Create a smooth radial blend mask on image
    y = np.linspace(-1, 1, h)[:, None]
    x = np.linspace(-1, 1, w)[None, :]
    dist = np.maximum(np.abs(x), np.abs(y))

    edge_start = 1.0 - overlap_ratio
    mask = np.clip((1.0 - dist) / overlap_ratio, 0.0, 1.0)
    mask = mask**2 * (3.0 - 2.0 * mask)  # Smoothstep falloff
    mask = mask[:, :, None]

    return img * mask + shifted * (1.0 - mask)


def generate_height_map(
    albedo: np.ndarray, contrast: float = 1.2, blur_radius: int = 3
) -> np.ndarray:
    """Converts RGB albedo to grayscale height map."""
    gray = 0.299 * albedo[:, :, 0] + 0.587 * albedo[:, :, 1] + 0.114 * albedo[:, :, 2]

    if blur_radius > 0:
        ksize = blur_radius * 2 + 1
        gray = cv2.GaussianBlur(gray, (ksize, ksize), 0)

    # Stretch contrast around midpoint
    height = (gray - 0.5) * contrast + 0.5
    return np.clip(height, 0.0, 1.0)


def generate_normal_map(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Computes a tangent-space RGB normal map from a height map using filters."""
    # Wrap border padding ensures normals have edges
    padded = np.pad(height, pad_width=1, mode="wrap")

    dx = cv2.Sobel(padded, cv2.CV_32F, 1, 0, ksize=3)[1:-1, 1:-1] * strength
    dy = cv2.Sobel(padded, cv2.CV_32F, 0, 1, ksize=3)[1:-1, 1:-1] * strength
    dz = np.ones_like(height)

    
    normals = np.stack((-dx, -dy, dz), axis=-1)
    norm = np.linalg.norm(normals, axis=-1, keepdims=True)
    normals = normals / np.maximum(norm, 1e-6)

    # Remap from [-1, 1] to [0, 1] RGB color space
    return (normals * 0.5) + 0.5


def generate_roughness_map(
    height: np.ndarray, invert: bool = True, min_rough: float = 0.15, max_rough: float = 0.95
) -> np.ndarray:
    """Estimates surface roughness """
    base = 1.0 - height if invert else height
    roughness = min_rough + base * (max_rough - min_rough)
    return np.clip(roughness, 0.0, 1.0)


def generate_ao_map(height: np.ndarray, radius: int = 15, strength: float = 1.5) -> np.ndarray:
    """Approximates Ambient Occlusion."""
    ksize = radius * 2 + 1
    padded = np.pad(height, pad_width=radius, mode="wrap")
    blurred = cv2.GaussianBlur(padded, (ksize, ksize), 0)[radius:-radius, radius:-radius]

    # Areas lower than  surroundings receive occlusion
    diff = np.clip(blurred - height, 0.0, 1.0)
    ao = 1.0 - (diff * strength * 4.0)
    return np.clip(ao, 0.0, 1.0)


def pack_orm_map(ao: np.ndarray, roughness: np.ndarray, metallic_val: float = 0.0) -> np.ndarray:
    """Packs AO (R), Roughness (G), and Metallic (B) into a single game-ready texture."""
    metallic = np.full_like(ao, metallic_val)
    return np.stack((ao, roughness, metallic), axis=-1)
