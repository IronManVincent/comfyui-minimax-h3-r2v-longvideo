# -*- coding: utf-8 -*-
"""Local metering QC for the Qwen-Image 4K wallpaper workflow (v1.1+).

Uses MediaPipe Selfie Multiclass (the same model as the workflow's
`easy humanSegmentation` node) to separate background / person / face-skin /
body-skin regions, then reports BT.709 luma statistics per region.

Usage:
  python scripts/wallpaper_local_metering_qc.py --image before.png
  python scripts/wallpaper_local_metering_qc.py --image before.png --toned after.png --out report.json

The model file is read from --model, or from $COMFYUI_DIR/models/mediapipe/,
or from ./models/mediapipe/ if present.

Decision logic (replaces global-mean-only QC):
  - only flag "over-bright" if background median/highlights are high while
    face/body skin are already in a normal mid-tone range -> background-only
    highlight control, never global darkening;
  - global darkening is only suggested when skin itself is clipped/hot;
  - low-skin cases suggest lifting the person region, not the background.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

MODEL_NAME = "selfie_multiclass_256x256.tflite"
REGION_NAMES = {
    0: "background",
    1: "hair",
    2: "body_skin",
    3: "face_skin",
    4: "clothes",
    5: "others",
}


def resolve_model_path(explicit):
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_file():
            raise SystemExit(f"Model file not found: {p}")
        return p
    candidates = []
    env_dir = os.environ.get("COMFYUI_DIR")
    if env_dir:
        candidates.append(Path(env_dir) / "models" / "mediapipe" / MODEL_NAME)
    candidates.append(Path("models") / "mediapipe" / MODEL_NAME)
    for p in candidates:
        if p.is_file():
            return p
    raise SystemExit(
        "MediaPipe model not found. Download selfie_multiclass_256x256.tflite "
        "and place it at ComfyUI/models/mediapipe/, or pass --model PATH "
        "(you can also set COMFYUI_DIR to your ComfyUI root)."
    )


def luma_array(im):
    a = np.asarray(im.convert("RGB"), dtype=np.float32)
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def segment(model_path, im):
    import mediapipe as mp
    base = mp.tasks.BaseOptions(model_asset_path=str(model_path))
    opts = mp.tasks.vision.ImageSegmenterOptions(
        base_options=base,
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        output_confidence_masks=False,
        output_category_mask=True,
    )
    with mp.tasks.vision.ImageSegmenter.create_from_options(opts) as seg:
        res = seg.segment(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im.convert("RGB")))
        )
        return np.asarray(res.category_mask.numpy_view())


def stats(y, mask):
    q = y[mask]
    if q.size == 0:
        return None
    return {
        "pixels": int(q.size),
        "mean": round(float(q.mean()), 1),
        "median": round(float(np.median(q)), 1),
        "p10": round(float(np.percentile(q, 10)), 1),
        "p90": round(float(np.percentile(q, 90)), 1),
        "clip_hi_pct": round(100.0 * float((q >= 250).mean()), 2),
        "clip_lo_pct": round(100.0 * float((q <= 10).mean()), 2),
    }


def region_stats(im, cat):
    y = luma_array(im)
    if y.shape != cat.shape:
        y = np.asarray(
            Image.fromarray(y).resize((cat.shape[1], cat.shape[0]), Image.BILINEAR),
            dtype=np.float32,
        )
    out = {"global": stats(y, np.ones_like(cat, dtype=bool))}
    out["background"] = stats(y, cat == 0)
    out["person"] = stats(y, cat > 0)
    out["face_skin"] = stats(y, cat == 3)
    out["body_skin"] = stats(y, cat == 2)
    out["hair"] = stats(y, cat == 1)
    out["clothes"] = stats(y, cat == 4)
    return out


def decide(orig_stats):
    face = orig_stats.get("face_skin")
    body = orig_stats.get("body_skin")
    bg = orig_stats.get("background")
    gl = orig_stats["global"]
    skin_samples = [s for s in (face, body) if s and s["pixels"] > 1500]

    if not skin_samples:
        return {
            "verdict": "no_person",
            "action": "none",
            "reason": "未检到足够面积的人脸/身体皮肤区域；按非人像壁纸处理，不做人物保护调色。",
        }

    skin_median = max(s["median"] for s in skin_samples)
    skin_clip = max(s["clip_hi_pct"] for s in skin_samples)
    bg_median = bg["median"] if bg else 0.0
    bg_clip = bg["clip_hi_pct"] if bg else 0.0

    if skin_clip >= 3.0 and skin_median >= 200:
        return {
            "verdict": "skin_overexposed",
            "action": "person_highlights_only",
            "reason": "人物皮肤自身高光裁切明显，建议只轻压人物高光，避免压中间调。",
        }
    if bg_median >= 185 and (bg_clip >= 0.5 or gl["mean"] >= 165) and 90 <= skin_median <= 185:
        return {
            "verdict": "background_bright_person_normal",
            "action": "background_only_darken_protect_person",
            "reason": "背景/天空偏亮拉高全图均值，但人物脸部与身体处于正常中间调；应只压背景高光并保护人物。",
        }
    if skin_median < 85:
        return {
            "verdict": "skin_underexposed",
            "action": "person_lift_only",
            "reason": "人物皮肤整体偏暗，建议只提亮人物中间调与暗部，保留背景高光。",
        }
    return {
        "verdict": "balanced",
        "action": "none",
        "reason": "人物与背景亮度均在合理范围，不做全局压暗。",
    }


def compare(before, after):
    def delta(key):
        a, b = before.get(key), after.get(key)
        if not a or not b:
            return None
        return {k: round(b[k] - a[k], 1) for k in ("mean", "median", "p10", "p90")}
    return {k: delta(k) for k in ("global", "background", "person", "face_skin", "body_skin")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, help="原图或待检查图片")
    ap.add_argument("--toned", default=None, help="调色后图片，用于对比并给出局部调色质检结论")
    ap.add_argument("--model", default=None, help="selfie_multiclass_256x256.tflite 路径")
    ap.add_argument("--out", default=None, help="将 JSON 报告写入该路径")
    args = ap.parse_args()

    model_path = resolve_model_path(args.model)
    im = Image.open(args.image).convert("RGB")
    cat = segment(model_path, im)
    before = region_stats(im, cat)
    report = {
        "image": args.image,
        "size": list(im.size),
        "metering": "BT.709 luma on MediaPipe selfie_multiclass_256x256 regions",
        "before": before,
        "decision": decide(before),
    }
    if args.toned:
        im2 = Image.open(args.toned).convert("RGB")
        report["toned_image"] = args.toned
        report["after"] = region_stats(im2, cat)
        report["delta"] = compare(before, report["after"])
        d = report["delta"]
        if d.get("background") and d.get("face_skin"):
            report["checks"] = {
                "background_changed": abs(d["background"]["mean"]) >= 15,
                "face_preserved": abs(d["face_skin"]["mean"]) <= 6,
                "body_preserved": (not d.get("body_skin")) or abs(d["body_skin"]["mean"]) <= 8,
            }
            report["checks"]["local_tone_pass"] = bool(
                report["checks"]["background_changed"]
                and report["checks"]["face_preserved"]
                and report["checks"]["body_preserved"]
            )
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print("WROTE", args.out)
    print(text)


if __name__ == "__main__":
    main()