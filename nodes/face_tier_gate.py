# -*- coding: utf-8 -*-
"""MiniMax-H3 人脸质检与自动分档节点。

用途：给动作迁移/提示词直出工作流做“小样质检 → 自动决定平衡档/1MP档”。

判定口径（与本项目 2026-12-27 远景糊脸实测一致）：
- 以生成源分辨率下的人脸检测框宽度为准；
- >= face_px_high(默认110px)：平衡档（544×960 → SeedVR2×2）；
- face_px_low~face_px_high(默认80~110px)：临界区，普通镜头平衡档，主角关键镜头 1MP；
- < face_px_low(默认80px)：1MP（768×1344 → SeedVR2×1.4167）；
- 检测不到正脸：按提示词景别兜底（远景/全身/多人/超远景 → 1MP，否则平衡档）；
- 多人小脸：第二张脸也小于 high 阈值时 → 1MP。

本节点只做检测与决策，不修改图像内容，也不负责采样；由工作流中的
惰性开关根据 use_1mp 选择正片分支。
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import numpy as np
import torch

_LOG = logging.getLogger("MiniMaxH3FaceTierGate")
_DETECTOR_CACHE: dict[str, Any] = {}

DEFAULT_DETECTOR = "face_yolov8m.pt"
MODE_AUTO = "自动判断"
MODE_BALANCE = "强制平衡档"
MODE_1MP = "强制1MP"
MODES = (MODE_AUTO, MODE_BALANCE, MODE_1MP)
PRIORITY_NORMAL = "普通镜头"
PRIORITY_HERO = "主角关键镜头"
PRIORITIES = (PRIORITY_NORMAL, PRIORITY_HERO)

FAR_KEYWORDS = (
    "超远景", "远景", "全景", "全身", "小脸", "多人", "群像",
    "far", "wide shot", "full body", "full-body", "long shot", "extreme long",
)
CLOSE_KEYWORDS = (
    "大特写", "特写", "近景", "中近景", "半身", "面部特写",
    "close-up", "close up", "medium close", "portrait",
)


def detector_choices() -> list[str]:
    """列出可用的人脸检测权重；导入节点时不报错。"""
    import folder_paths

    names: list[str] = []
    for key in ("ultralytics_bbox", "ultralytics"):
        try:
            names.extend(folder_paths.get_filename_list(key))
        except Exception:
            pass
    seen: set[str] = set()
    out: list[str] = []
    for name in names:
        if name not in seen:
            seen.add(name)
            out.append(name)
    if out:
        return out

    base = getattr(folder_paths, "models_dir", "models")
    for sub in ("ultralytics/bbox", "ultralytics"):
        folder = os.path.join(base, *sub.split("/"))
        if not os.path.isdir(folder):
            continue
        for fname in sorted(os.listdir(folder)):
            if fname.lower().endswith(".pt") and fname not in seen:
                seen.add(fname)
                out.append(fname)
    return out or [DEFAULT_DETECTOR]


def load_detector(name: str):
    if name in _DETECTOR_CACHE:
        return _DETECTOR_CACHE[name]

    import folder_paths

    path = None
    for key in ("ultralytics_bbox", "ultralytics"):
        try:
            path = folder_paths.get_full_path(key, name)
        except Exception:
            path = None
        if path:
            break
    if path is None:
        base = getattr(folder_paths, "models_dir", "models")
        for sub in ("ultralytics/bbox", "ultralytics", "ultralytics/segm"):
            cand = os.path.join(base, *sub.split("/"), name)
            if os.path.isfile(cand):
                path = cand
                break
    if path is None:
        raise FileNotFoundError(
            f"FaceTierGate 检测器 '{name}' 未找到。请将 face_yolov8m.pt 放到 "
            "models/ultralytics/bbox/。"
        )
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise ImportError("FaceTierGate 需要 ultralytics。请执行: pip install ultralytics") from exc

    model = YOLO(path)
    _DETECTOR_CACHE[name] = model
    return model


def _to_bgr_u8(img: torch.Tensor) -> np.ndarray:
    arr = (img[..., :3].clamp(0, 1).detach().cpu().numpy() * 255.0).astype(np.uint8)
    return arr[..., ::-1].copy()


def _sample_indices(n_frames: int, sample_frames: int) -> list[int]:
    if n_frames <= 0:
        return []
    k = max(1, min(int(sample_frames), n_frames))
    if k == 1:
        return [n_frames // 2]
    vals = np.linspace(0, n_frames - 1, k)
    out: list[int] = []
    for v in vals:
        idx = int(round(float(v)))
        if not out or idx != out[-1]:
            out.append(idx)
    return out


def _prompt_fallback(prompt_text: str) -> tuple[bool, str]:
    text = (prompt_text or "").strip().lower()
    if not text:
        return False, "无提示词兜底，默认平衡档"
    # 先看近景词；只要同时出现“超远景/全身”等强远景词，优先判远景。
    far_hits = [w for w in FAR_KEYWORDS if w.lower() in text]
    close_hits = [w for w in CLOSE_KEYWORDS if w.lower() in text]
    if far_hits and not close_hits:
        return True, f"提示词含远景/全身词: {', '.join(far_hits[:3])}"
    if close_hits and not far_hits:
        return False, f"提示词含近景词: {', '.join(close_hits[:3])}"
    if far_hits and close_hits:
        # 混合时看是否明确写“超远景/全身/多人”；否则保守走平衡档。
        strong = [w for w in far_hits if w.lower() in ("超远景", "远景", "全身", "full body", "full-body", "extreme long")]
        if strong:
            return True, f"提示词含强远景词: {', '.join(strong[:3])}"
        return False, "提示词远近混合，保守走平衡档"
    return False, "提示词未命中景别词，默认平衡档"


class MiniMaxH3FaceTierGate:
    """检测小样人脸像素宽度并输出 use_1mp 决策。"""

    CATEGORY = "MiniMaxH3/Quality"
    FUNCTION = "analyze"
    RETURN_TYPES = ("BOOLEAN", "FLOAT", "FLOAT", "STRING", "STRING")
    RETURN_NAMES = ("use_1mp", "face_px", "face_ratio", "decision", "report_json")
    DESCRIPTION = (
        "输入 544×960 质检小样帧，检测源分辨率下的人脸框宽度并输出自动分档决策。"
        "默认 >=110px 平衡档、80~110px 普通镜头平衡/主角关键镜头1MP、<80px 1MP；"
        "可强制平衡档或强制1MP。"
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "detector": (
                    detector_choices(),
                    {"default": DEFAULT_DETECTOR, "tooltip": "人脸检测权重，默认 face_yolov8m.pt。"},
                ),
                "mode": (
                    list(MODES),
                    {"default": MODE_AUTO, "tooltip": "自动判断 / 强制平衡档 / 强制1MP。"},
                ),
                "shot_priority": (
                    list(PRIORITIES),
                    {"default": PRIORITY_NORMAL, "tooltip": "临界区 80~110px 时，主角关键镜头优先升 1MP。"},
                ),
                "face_px_high": (
                    "INT",
                    {"default": 110, "min": 40, "max": 400, "step": 1, "tooltip": "源分辨率下脸宽 >= 此值走平衡档。"},
                ),
                "face_px_low": (
                    "INT",
                    {"default": 80, "min": 20, "max": 400, "step": 1, "tooltip": "源分辨率下脸宽 < 此值强制 1MP。"},
                ),
                "confidence": (
                    "FLOAT",
                    {"default": 0.35, "min": 0.05, "max": 0.95, "step": 0.05, "tooltip": "人脸检测阈值。"},
                ),
                "sample_frames": (
                    "INT",
                    {"default": 5, "min": 1, "max": 41, "step": 1, "tooltip": "从质检小样均匀抽取的帧数。"},
                ),
            },
            "optional": {
                "prompt_text": (
                    "STRING",
                    {"default": "", "multiline": False, "tooltip": "可选：检测不到正脸时按提示词景别兜底。"},
                ),
            },
        }

    def analyze(
        self,
        images,
        detector=DEFAULT_DETECTOR,
        mode=MODE_AUTO,
        shot_priority=PRIORITY_NORMAL,
        face_px_high=110,
        face_px_low=80,
        confidence=0.35,
        sample_frames=5,
        prompt_text="",
    ):
        if images is None:
            raise ValueError("FaceTierGate: images 不能为空")
        if not torch.is_tensor(images):
            raise TypeError("FaceTierGate: images 必须是 IMAGE 张量 [N,H,W,C]")
        if images.ndim == 3:
            images = images.unsqueeze(0)
        if images.ndim != 4 or images.shape[0] < 1:
            raise ValueError("FaceTierGate: images 必须是 [N,H,W,C]，N>=1")

        n_frames, height, width, _ = images.shape
        low = float(min(face_px_low, face_px_high))
        high = float(max(face_px_low, face_px_high))
        mode = str(mode or MODE_AUTO)
        shot_priority = str(shot_priority or PRIORITY_NORMAL)
        detector = str(detector or DEFAULT_DETECTOR)
        indices = _sample_indices(n_frames, int(sample_frames))

        model = load_detector(detector)
        per_frame: list[dict[str, Any]] = []
        widths: list[float] = []
        second_widths: list[float] = []
        face_counts: list[int] = []

        for idx in indices:
            frame = images[idx]
            boxes: list[list[float]] = []
            try:
                res = model.predict(
                    _to_bgr_u8(frame), conf=float(confidence), verbose=False, device="cpu"
                )[0]
                if len(res.boxes):
                    boxes = res.boxes.xyxy.tolist()
            except Exception as exc:
                _LOG.warning("FaceTierGate 检测第 %s 帧失败: %s", idx, exc)
            widths_frame: list[float] = []
            for b in boxes:
                x0, y0, x1, y1 = [float(v) for v in b[:4]]
                w_box = max(0.0, x1 - x0)
                h_box = max(0.0, y1 - y0)
                if w_box > 0 and h_box > 0:
                    widths_frame.append(w_box)
            widths_frame.sort(reverse=True)
            face_counts.append(len(widths_frame))
            if widths_frame:
                widths.append(widths_frame[0])
                if len(widths_frame) >= 2:
                    second_widths.append(widths_frame[1])
            per_frame.append({
                "frame": int(idx),
                "faces": len(widths_frame),
                "face_widths_px": [round(v, 2) for v in widths_frame[:5]],
            })

        detected = len(widths) > 0
        face_px = float(np.median(widths)) if detected else 0.0
        face_px_min = float(np.min(widths)) if detected else 0.0
        face_px_max = float(np.max(widths)) if detected else 0.0
        face_ratio = float(face_px / float(width)) if detected and width > 0 else 0.0
        second_face_px = float(np.median(second_widths)) if second_widths else 0.0
        max_faces = int(max(face_counts)) if face_counts else 0
        scale_to_1088 = 1088.0 / float(width) if width > 0 else 1.0
        face_px_at_1088 = face_px * scale_to_1088

        # ---- 决策 ----
        if mode == MODE_BALANCE:
            use_1mp = False
            reason = "手动强制平衡档"
        elif mode == MODE_1MP:
            use_1mp = True
            reason = "手动强制1MP"
        elif not detected:
            use_1mp, reason = _prompt_fallback(prompt_text)
            reason = f"未检测到正脸，按提示词兜底：{reason}"
        elif face_px < low:
            use_1mp = True
            reason = f"源脸宽 {face_px:.1f}px < {low:.0f}px，强制 1MP"
        elif face_px <= high:
            if max_faces >= 2 and second_face_px > 0 and second_face_px < high:
                use_1mp = True
                reason = (
                    f"源脸宽 {face_px:.1f}px 处于 {low:.0f}-{high:.0f}px 临界区，"
                    f"多人小脸(第二张 {second_face_px:.1f}px) → 1MP"
                )
            elif shot_priority == PRIORITY_HERO:
                use_1mp = True
                reason = (
                    f"源脸宽 {face_px:.1f}px 处于 {low:.0f}-{high:.0f}px 临界区，"
                    "主角关键镜头 → 1MP"
                )
            else:
                use_1mp = False
                reason = (
                    f"源脸宽 {face_px:.1f}px 处于 {low:.0f}-{high:.0f}px 临界区，"
                    "普通镜头 → 平衡档"
                )
        else:
            use_1mp = False
            reason = f"源脸宽 {face_px:.1f}px > {high:.0f}px，平衡档"

        target = "1MP 768×1344 → SeedVR2×1.4167" if use_1mp else "平衡 544×960 → SeedVR2×2.0"
        decision = (
            f"[FaceTierGate] {width}x{height} 小样 {n_frames} 帧 / 抽 {len(indices)} 帧；"
            f"源脸宽 median={face_px:.1f}px (min={face_px_min:.1f}, max={face_px_max:.1f})，"
            f"1088 口径≈{face_px_at_1088:.1f}px；{reason} → {target}"
        )
        report = {
            "node": "MiniMaxH3FaceTierGate",
            "input_size": [int(width), int(height)],
            "input_frames": int(n_frames),
            "sample_indices": [int(i) for i in indices],
            "detector": detector,
            "confidence": float(confidence),
            "thresholds": {"low_px": low, "high_px": high},
            "mode": mode,
            "shot_priority": shot_priority,
            "face_px": round(face_px, 2),
            "face_px_min": round(face_px_min, 2),
            "face_px_max": round(face_px_max, 2),
            "face_px_at_1088": round(face_px_at_1088, 2),
            "face_ratio": round(face_ratio, 4),
            "second_face_px": round(second_face_px, 2),
            "max_faces_per_frame": max_faces,
            "detected_frames": len(widths),
            "use_1mp": bool(use_1mp),
            "reason": reason,
            "target": target,
            "per_frame": per_frame,
        }
        report_json = json.dumps(report, ensure_ascii=False, indent=2)
        print(decision, flush=True)
        _LOG.info(decision)
        return (bool(use_1mp), float(face_px), float(face_ratio), decision, report_json)


NODE_CLASS_MAPPINGS = {
    "MiniMaxH3FaceTierGate": MiniMaxH3FaceTierGate,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MiniMaxH3FaceTierGate": "MiniMax-H3 人脸质检/自动分档",
}