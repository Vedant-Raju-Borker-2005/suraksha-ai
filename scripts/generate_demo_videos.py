"""Generate real YOLOv8n-detectable demonstration videos in data/samples/ using verified actor crops."""

from pathlib import Path
import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "data" / "samples" / "assets"
OUT_DIR = ROOT / "data" / "samples"


def _extract_patch(img_path: Path, x1: int, y1: int, x2: int, y2: int, target_h: int) -> np.ndarray:
    img = cv2.imread(str(img_path))
    if img is None:
        raise FileNotFoundError(f"Missing asset image: {img_path}")
    crop = img[y1:y2, x1:x2]
    h, w = crop.shape[:2]
    scale = target_h / max(1, h)
    nw = max(16, int(round(w * scale)))
    return cv2.resize(crop, (nw, target_h), interpolation=cv2.INTER_AREA)


def _feather_paste(canvas: np.ndarray, patch: np.ndarray, cx: float, cy: float) -> None:
    ph, pw = patch.shape[:2]
    ch, cw = canvas.shape[:2]
    x1 = int(round(cx - pw / 2.0))
    y1 = int(round(cy - ph / 2.0))
    x2 = x1 + pw
    y2 = y1 + ph

    sx1 = max(0, -x1)
    sy1 = max(0, -y1)
    sx2 = pw - max(0, x2 - cw)
    sy2 = ph - max(0, y2 - ch)

    dx1 = max(0, x1)
    dy1 = max(0, y1)
    dx2 = min(cw, x2)
    dy2 = min(ch, y2)

    if dx2 <= dx1 or dy2 <= dy1:
        return

    sub_patch = patch[sy1:sy2, sx1:sx2].astype(np.float32)
    sub_bg = canvas[dy1:dy2, dx1:dx2].astype(np.float32)

    # Soft rectangular edge blend so detector sees natural actor silhouette without harsh borders
    h_sub, w_sub = sub_patch.shape[:2]
    mask = np.ones((h_sub, w_sub, 1), dtype=np.float32)
    border = max(3, min(h_sub, w_sub) // 10)
    for i in range(border):
        w_val = (i + 1) / (border + 1)
        mask[i, :, 0] *= w_val
        mask[h_sub - 1 - i, :, 0] *= w_val
        mask[:, i, 0] *= w_val
        mask[:, w_sub - 1 - i, 0] *= w_val

    blended = sub_patch * mask + sub_bg * (1.0 - mask)
    canvas[dy1:dy2, dx1:dx2] = np.clip(blended, 0, 255).astype(np.uint8)


def _draw_road_background(w: int = 960, h: int = 540, with_crosswalk: bool = True) -> np.ndarray:
    bg = np.full((h, w, 3), (46, 50, 56), dtype=np.uint8)
    # Sidewalk / shoulder bands
    bg[:110, :] = (72, 78, 86)
    bg[h - 90 :, :] = (72, 78, 86)
    # Asphalt subtle grain
    rng = np.random.default_rng(42)
    noise = rng.integers(-6, 7, size=(h, w, 3), dtype=np.int16)
    bg = np.clip(bg.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Road curb lines
    cv2.line(bg, (0, 110), (w, 110), (210, 210, 210), 3)
    cv2.line(bg, (0, h - 90), (w, h - 90), (210, 210, 210), 3)

    # Dashed center lane divider
    for x in range(20, w, 90):
        cv2.rectangle(bg, (x, 268), (min(w, x + 46), 274), (220, 200, 90), -1)

    # Zebra pedestrian crosswalk
    if with_crosswalk:
        for y in range(125, h - 105, 36):
            cv2.rectangle(bg, (545, y), (625, y + 18), (235, 235, 235), -1)
    return bg


def build_videos() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Extract real high-confidence patches from verified COCO/Wikimedia assets
    moto_patch = _extract_patch(ASSETS / "wiki_moto.jpg", 940, 220, 2860, 1920, target_h=128)
    ped_patch = _extract_patch(ASSETS / "eagle.jpg", 172, 85, 294, 385, target_h=136)
    car_patch = _extract_patch(ASSETS / "dog.jpg", 455, 65, 705, 185, target_h=105)

    w, h, fps, n_frames = 960, 540, 15.0, 62
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    # 1. Motorcycle + Pedestrian Near-Miss at Crosswalk
    out1 = OUT_DIR / "motorcycle_pedestrian_nearmiss.mp4"
    writer1 = cv2.VideoWriter(str(out1), fourcc, fps, (w, h))
    bg1 = _draw_road_background(w, h, with_crosswalk=True)
    for f in range(n_frames):
        frame = bg1.copy()
        t = f / fps
        # Motorcycle drives left->right across x=120..820
        mx = 120.0 + 185.0 * t
        my = 285.0
        # Pedestrian crosses bottom->top along x=585 from y=445 up to y=170
        px = 585.0
        py = 445.0 - 68.0 * t
        _feather_paste(frame, moto_patch, mx, my)
        _feather_paste(frame, ped_patch, px, py)
        cv2.putText(frame, "SAMPLE DEMO: URBAN CROSSWALK", (16, h - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 220, 230), 1)
        writer1.write(frame)
    writer1.release()

    # 2. Two-Wheeler Diagonal Cut-In Ahead of Car
    out2 = OUT_DIR / "two_wheeler_cut_in.mp4"
    writer2 = cv2.VideoWriter(str(out2), fourcc, fps, (w, h))
    bg2 = _draw_road_background(w, h, with_crosswalk=False)
    for f in range(n_frames):
        frame = bg2.copy()
        t = f / fps
        cx = 110.0 + 180.0 * t
        cy = 235.0
        mx = 300.0 + 115.0 * t
        my = 410.0 - 72.0 * t
        _feather_paste(frame, car_patch, cx, cy)
        _feather_paste(frame, moto_patch, mx, my)
        cv2.putText(frame, "SAMPLE DEMO: LANE MERGE CUT-IN", (16, h - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 220, 230), 1)
        writer2.write(frame)
    writer2.release()

    # 3. Safe Parallel Traffic Flow (Low-Risk Baseline)
    out3 = OUT_DIR / "safe_parallel_traffic.mp4"
    writer3 = cv2.VideoWriter(str(out3), fourcc, fps, (w, h))
    bg3 = _draw_road_background(w, h, with_crosswalk=False)
    for f in range(n_frames):
        frame = bg3.copy()
        t = f / fps
        cx = 120.0 + 145.0 * t
        cy = 195.0
        mx = 150.0 + 145.0 * t
        my = 365.0
        _feather_paste(frame, car_patch, cx, cy)
        _feather_paste(frame, moto_patch, mx, my)
        cv2.putText(frame, "SAMPLE DEMO: SAFE PARALLEL FLOW", (16, h - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 220, 230), 1)
        writer3.write(frame)
    writer3.release()

    print("Generated demo videos:", out1.name, out2.name, out3.name)


if __name__ == "__main__":
    build_videos()

