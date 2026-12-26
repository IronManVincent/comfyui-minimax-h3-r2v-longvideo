# -*- coding: utf-8 -*-
"""壁纸通透校正节点（v1.3 引入）。

依据「照片通透 = 光影层黑白分明 + 颜色层纯净无杂色」整理：
1. 光影层：用亮度分位数判断黑白两端是否缺失，温和重定义黑场/白场起点；
2. 颜色层：只看低彩度的中性高光/中性暗部，检测亮部偏黄与暗部偏绿，
   用互补色小幅度中和（加蓝=减黄，减绿=加洋红），不碰高彩度主体肤色；
3. 可选低强度柔光补光（邪修调色法，默认 0=关闭），只对高反差画面有意义。

设计原则：不抠图、不做人物蒙版（避免 v1.1 发丝/肩部光圈）；所有校正按图像统计自适应且设上限；
参数保守，宁可少改也不破坏模型直出质感。
"""

import json
import math

import torch


def _smoothstep(edge0, edge1, x):
    if edge1 <= edge0:
        return torch.zeros_like(x)
    t = ((x - edge0) / (edge1 - edge0)).clamp(0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _luma(x):
    return 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]


def _soft_light(base, blend):
    """W3C soft-light，base/blend 均为 0-1。"""
    d = torch.where(
        blend <= 0.5,
        base - (1.0 - 2.0 * blend) * base * (1.0 - base),
        base + (2.0 * blend - 1.0) * (
            torch.where(base <= 0.25, ((16.0 * base - 12.0) * base + 4.0) * base, torch.sqrt(base.clamp_min(0.0))) - base
        ),
    )
    return d.clamp(0.0, 1.0)


class WQ_TransparencyGrade:
    """温和自适应通透校正：补黑白场 + 清理中性高光偏黄/暗部偏绿。"""

    CATEGORY = "Wallpaper/Tone"
    FUNCTION = "grade"
    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("image", "report")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "tone_strength": (
                    "FLOAT",
                    {
                        "default": 0.55,
                        "min": 0.0,
                        "max": 1.0,
                        "step": 0.01,
                        "display": "slider",
                        "tooltip": "光影层黑白场校正强度；0=关闭。建议 0.35~0.65，越大越明显但可能压暗部。",
                    },
                ),
                "cast_strength": (
                    "FLOAT",
                    {
                        "default": 0.55,
                        "min": 0.0,
                        "max": 1.0,
                        "step": 0.01,
                        "display": "slider",
                        "tooltip": "颜色层中性高光去黄/中性暗部去绿强度；0=关闭。建议 0.35~0.65。",
                    },
                ),
                "soft_fill": (
                    "FLOAT",
                    {
                        "default": 0.0,
                        "min": 0.0,
                        "max": 0.5,
                        "step": 0.01,
                        "display": "slider",
                        "tooltip": "可选柔光补光（邪修调色法）强度；默认 0 关闭，仅逆光/大光比可试 0.15~0.3。",
                    },
                ),
                "protect_skin": ("BOOLEAN", {"default": True}),
            }
        }

    def grade(self, image, tone_strength=0.55, cast_strength=0.55, soft_fill=0.0, protect_skin=True):
        if image is None:
            raise ValueError("image is required")
        if image.ndim == 3:
            image = image.unsqueeze(0)
        device = image.device
        dtype = image.dtype if image.is_floating_point() else torch.float32
        x_all = image.clamp(0.0, 1.0).to(dtype)
        reports = []
        outputs = []
        for b in range(x_all.shape[0]):
            out, rep = self._grade_one(
                x_all[b:b + 1],
                tone_strength=float(tone_strength),
                cast_strength=float(cast_strength),
                soft_fill=float(soft_fill),
                protect_skin=bool(protect_skin),
                device=device,
            )
            outputs.append(out)
            reports.append(rep)
        out_tensor = torch.cat(outputs, dim=0)
        report = json.dumps(
            {"node": "WQ_TransparencyGrade", "items": reports},
            ensure_ascii=False,
            indent=2,
        )
        return (out_tensor, report)

    def _grade_one(self, x, tone_strength, cast_strength, soft_fill, protect_skin, device=None):
        # x: [1,H,W,3] 0-1
        H, W = x.shape[1], x.shape[2]
        x_s = x[0]

        # ---- 局部测光式分析：均匀抽样到最长边 <= 512，避免全图平均被大面积背景带偏 ----
        stride = max(1, int(math.ceil(max(H, W) / 512.0)))
        xs = x_s[::stride, ::stride, :]
        ys = _luma(xs)
        flat = ys.reshape(-1)
        n = flat.numel()
        if n == 0:
            return x, {"note": "empty image"}

        def q(p):
            # 用 torch.quantile 在 CPU 上算，512px 以内开销很小
            return float(torch.quantile(flat.detach().float().cpu(), p).item())

        p005, p01, p05, p50, p95, p99, p995 = q(0.005), q(0.01), q(0.05), q(0.50), q(0.95), q(0.99), q(0.995)
        lo_gap = p005
        hi_gap = 1.0 - p995
        gap = lo_gap + hi_gap
        haze = float(_smoothstep(0.06, 0.28, torch.tensor(gap, dtype=torch.float32)).item())

        # ---- 1) 光影层：温和补黑白场 ----
        # 黑场起点最多前移 0.05，白场起点最多后移 0.035 / 且不高于 0.995，避免死黑死白
        bp = max(0.0, min(0.05, p005 - 0.012))
        wp = max(0.88, min(0.995, p995 + 0.03))
        if wp <= bp + 0.2:
            bp, wp = 0.0, 1.0
        tone_w = max(0.0, min(1.0, tone_strength)) * haze
        # 高调/低反差画面轻一点；暗调画面不要被大幅拉起
        if p50 > 0.58 and (p95 - p05) < 0.55:
            tone_w *= 0.65
        if tone_w > 1e-4:
            x_t = ((x - bp) / (wp - bp)).clamp(0.0, 1.0)
            x = x * (1.0 - tone_w) + x_t * tone_w

        # ---- 2) 颜色层：中性高光去黄 / 中性暗部去绿 ----
        # 中性像素：低彩度；排除明显肤色/高彩度主体，避免把脸调冷/调洋红
        rgb = x[0]
        y = _luma(rgb)
        mx = rgb.max(dim=-1).values
        mn = rgb.min(dim=-1).values
        chroma = mx - mn
        neutral = 1.0 - _smoothstep(0.06, 0.16, chroma)  # chroma<=0.06 权重 1，>=0.16 权重 0
        if protect_skin:
            r, g, bch = rgb[..., 0], rgb[..., 1], rgb[..., 2]
            skin_like = (
                (r > g)
                & (g > bch * 0.85)
                & ((r - bch) > 0.045)
                & (y > 0.16)
                & (y < 0.92)
            ).to(rgb.dtype)
            neutral = neutral * (1.0 - 0.95 * skin_like)

        # 高光：亮部中性像素取色，计算 (R+G)/2-B 的偏黄量
        hl_zone = _smoothstep(max(0.55, p95 - 0.18), min(0.98, p95 + 0.05), y)
        hl_mask = hl_zone * neutral
        hl_sum = float(hl_mask.sum().item())
        hl_delta = 0.0
        hl_yellow = 0.0
        if hl_sum > max(32.0, 0.001 * H * W / (stride * stride)):
            w = hl_mask
            r, g, bch = rgb[..., 0], rgb[..., 1], rgb[..., 2]
            hl_yellow = float((((r + g) * 0.5 - bch) * w).sum().item() / w.sum().item())
            if hl_yellow > 0.015:
                # 加蓝=减黄；上限 0.035，避免把高光洗成蓝白
                hl_delta = min(0.035, max(0.0, cast_strength) * 1.15 * (hl_yellow - 0.008))
                rgb = rgb.clone()
                rgb[..., 2] = (rgb[..., 2] + hl_delta * hl_zone).clamp(0.0, 1.0)
                x = rgb.unsqueeze(0)

        # 暗部：暗部中性像素取色，计算 G-(R+B)/2 的偏绿量
        sh_zone = 1.0 - _smoothstep(max(0.0, p005 + 0.02), max(0.16, p05 + 0.10), y)
        sh_mask = sh_zone * neutral
        sh_sum = float(sh_mask.sum().item())
        sh_delta = 0.0
        sh_green = 0.0
        if sh_sum > max(32.0, 0.001 * H * W / (stride * stride)):
            w = sh_mask
            r, g, bch = rgb[..., 0], rgb[..., 1], rgb[..., 2]
            sh_green = float(((g - (r + bch) * 0.5) * w).sum().item() / w.sum().item())
            if sh_green > 0.015:
                # 减绿=加洋红；上限 0.03，避免暗部发紫
                sh_delta = min(0.03, max(0.0, cast_strength) * 1.05 * (sh_green - 0.008))
                rgb = rgb.clone()
                rgb[..., 1] = (rgb[..., 1] - sh_delta * sh_zone).clamp(0.0, 1.0)
                x = rgb.unsqueeze(0)

        # ---- 3) 可选柔光补光（邪修调色法，默认关闭）----
        fill_used = 0.0
        if soft_fill > 1e-4:
            base = x[0]
            inv = 1.0 - base
            soft = _soft_light(base, inv)
            y0 = _luma(base)
            y1 = _luma(soft)
            # 近似「颜色」模式还原：保持原始色度偏移，只取柔光后的亮度变化
            restored = (base + (y1 - y0).unsqueeze(-1) * 0.85).clamp(0.0, 1.0)
            # 仅高反差时启用：p95-p05 越大越有效
            range_val = p95 - p05
            fill_gate = float(_smoothstep(0.55, 0.82, torch.tensor(range_val, dtype=torch.float32)).item())
            fill_used = min(0.5, soft_fill) * fill_gate
            if fill_used > 1e-4:
                x = (x * (1.0 - fill_used) + restored.unsqueeze(0) * fill_used).clamp(0.0, 1.0)

        # 最终统计（用于 report）
        yf = _luma(x[0])
        rep = {
            "size": [int(W), int(H)],
            "analysis_stride": int(stride),
            "luma_percentiles": {
                "p0.5": round(p005, 4),
                "p1": round(p01, 4),
                "p5": round(p05, 4),
                "p50": round(p50, 4),
                "p95": round(p95, 4),
                "p99": round(p99, 4),
                "p99.5": round(p995, 4),
            },
            "gap": round(gap, 4),
            "haze_factor": round(haze, 3),
            "tone": {
                "black_point": round(bp, 4),
                "white_point": round(wp, 4),
                "strength_applied": round(tone_w, 4),
            },
            "color": {
                "highlight_yellow_excess": round(hl_yellow, 4),
                "highlight_blue_add": round(hl_delta, 4),
                "shadow_green_excess": round(sh_green, 4),
                "shadow_green_sub": round(sh_delta, 4),
            },
            "soft_fill": {"requested": round(float(soft_fill), 3), "applied": round(fill_used, 4)},
            "out_luma_mean": round(float(yf.mean().item()), 4),
            "tone_strength": round(float(tone_strength), 3),
            "cast_strength": round(float(cast_strength), 3),
        }
        return x.to(device), rep


NODE_CLASS_MAPPINGS = {"WQ_TransparencyGrade": WQ_TransparencyGrade}
NODE_DISPLAY_NAME_MAPPINGS = {"WQ_TransparencyGrade": "壁纸通透校正（光影层+颜色层）"}