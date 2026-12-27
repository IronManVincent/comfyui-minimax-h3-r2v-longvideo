# -*- coding: utf-8 -*-
"""生成人物资产四视图 v0.3 发布用架构图与工作流分组图。

用法:
    python tools/build_character_asset_v03_diagrams.py

输出:
    assets/examples/character_asset/character_asset_v03_architecture.png
    assets/examples/character_asset/character_asset_v03_workflow_map.png

数据来源:
    workflows/qwen_character_asset_sheet_v0.3.json
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WF_PATH = ROOT / "workflows" / "qwen_character_asset_sheet_v0.3.json"
OUT_DIR = ROOT / "assets" / "examples" / "character_asset"

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

BG = "#0c1118"
PANEL = "#141c28"
PANEL_2 = "#1a2433"
LINE = "#2a3749"
TEXT = "#edf3fb"
MUTED = "#9fb0c5"
CYAN = "#7dd3fc"
GREEN = "#86efac"
AMBER = "#fbbf24"
PINK = "#f0abfc"
PURPLE = "#c4b5fd"
ORANGE = "#fdba74"

TYPE_COLORS = {
    "MODEL": "#a78bfa",
    "CLIP": "#60a5fa",
    "VAE": "#34d399",
    "IMAGE": "#f472b6",
    "CONDITIONING": "#22d3ee",
    "BOOLEAN": "#fbbf24",
    "LATENT": "#fb923c",
    "UPSCALE_MODEL": "#c084fc",
}

GROUP_FILLS = {
    "01 模型加载": "#3f789e",
    "02 模式切换（默认文生）": "#8a8a8a",
    "03 文生分支（默认）": "#2d6a4f",
    "04 参考图分支（可选）": "#7c5e2a",
    "05 采样与 4K 超分": "#3f789e",
}

NODE_SUMMARY = {
    1: ["Qwen-Image 2.1", "int8 · 6.76 GB"],
    2: ["Qwen3-VL 8B", "int8 · 8.71 GB"],
    3: ["Qwen Image 2.1 VAE", "bf16 · 0.63 GB"],
    4: ["参考图模式开关", "默认 false（关）"],
    5: ["切正向条件", "on_false=文生 / on_true=参考图"],
    6: ["切负向条件", "CFG=1 时不参与引导"],
    7: ["参考图输入", "character_asset_ref_scene_02.png"],
    8: ["中文正向 / 负向提示词", "resolution=1024 · 默认文生"],
    9: ["保留原场景提示词", "images.image_1 接参考图"],
    10: ["16:9 · 3.515625MP", "multiple 8 → 2560×1440"],
    11: ["2560×1440", "batch_size 1"],
    12: ["40 steps · CFG 1", "euler / simple · denoise 1"],
    13: ["VAE 解码", "2560×1440 位图"],
    14: ["RealESRGAN_x4plus", "4× 模型放大"],
    15: ["模型超分", "2K → 10240×5760 位图"],
    16: ["Lanczos 3840×2160", "crop disabled"],
    17: ["CharacterAsset_Qwen21_v0.3_4K", "PNG 输出"],
}

# 工作流分组图使用的紧凑标注（标题过长时只保留可读短标题，类型名仍为真实节点类型）
MAP_NODE_LABEL = {
    1: ("Qwen-Image 2.1 int8", ["UNETLoader", "6.76 GB"]),
    2: ("Qwen3-VL 8B int8", ["CLIPLoader", "8.71 GB"]),
    3: ("Qwen Image 2.1 VAE", ["VAELoader", "bf16 · 0.63 GB"]),
    4: ("参考图模式开关", ["PrimitiveBoolean", "默认 false（文生）"]),
    5: ("正向条件切换", ["ComfySwitchNode", "on_false=文生 / on_true=参考图"]),
    6: ("负向条件切换", ["ComfySwitchNode", "CFG=1 时不参与引导"]),
    7: ("参考图输入", ["LoadImage", "character_asset_ref_scene_02.png"]),
    8: ("文生提示词（默认）", ["TextEncodeQwenImage21", "中文正向 / 负向约束", "resolution = 1024", "版式：左近景 + 右三全身", "人物 / 服饰 / 背景写入正向"]),
    9: ("参考图提示词", ["TextEncodeQwenImage21", "images.image_1 接参考图", "resolution = 1024", "保留人物身份 / 服装 / 配饰", "保留并还原原始场景"]),
    10: ("16:9 → 2560×1440", ["ResolutionSelector", "3.515625MP · multiple 8"]),
    11: ("2560×1440 Latent", ["EmptyLatentImage", "batch_size 1"]),
    12: ("40 steps · CFG 1", ["KSampler", "euler / simple · denoise 1", "seed 2026122803 / 2026122806"]),
    13: ("VAE解码", ["VAEDecode", "2560×1440 位图"]),
    14: ("RealESRGAN x4plus", ["UpscaleModelLoader", "4× 模型"]),
    15: ("模型超分", ["ImageUpscale", "WithModel", "2K → 10240×5760 位图"]),
    16: ("Lanczos 输出", ["ImageScale", "3840×2160 · crop disabled"]),
    17: ("4K PNG 输出", ["SaveImage", "CharacterAsset_Qwen21_v0.3_4K"]),
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, size)


def rounded(draw: ImageDraw.ImageDraw, xy, radius=18, fill=None, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def text_wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    """按像素宽度折行；英文/数字/文件名等 ASCII 连续串尽量不拆开。"""
    tokens: list[str] = []
    cur_ascii = ""
    for ch in text:
        if ch == "×" or (ord(ch) < 128 and (ch.isalnum() or ch in "._/-:+")):
            cur_ascii += ch
        elif ch == "_":
            if cur_ascii:
                tokens.append(cur_ascii)
                cur_ascii = ""
            tokens.append(ch)
        else:
            if cur_ascii:
                tokens.append(cur_ascii)
                cur_ascii = ""
            if ch == "_":
                tokens.append(ch)
            elif ch == "\n":
                tokens.append("\n")
            else:
                tokens.append(ch)
    if cur_ascii:
        tokens.append(cur_ascii)

    lines: list[str] = []
    cur = ""
    for tok in tokens:
        if tok == "\n":
            lines.append(cur)
            cur = ""
            continue
        if draw.textlength(cur + tok, font=fnt) <= max_w:
            cur += tok
            continue
        if cur:
            lines.append(cur)
            cur = ""
        if draw.textlength(tok, font=fnt) <= max_w:
            cur = tok
        else:
            # 超长 token 才按字符硬拆
            for ch in tok:
                if draw.textlength(cur + ch, font=fnt) <= max_w:
                    cur += ch
                else:
                    if cur:
                        lines.append(cur)
                    cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_text_block(draw, x, y, text, fnt, fill, max_w, line_gap=8):
    lines = text_wrap(draw, text, fnt, max_w)
    cy = y
    for line in lines:
        draw.text((x, cy), line, font=fnt, fill=fill)
        cy += fnt.size + line_gap
    return cy


def arrow_head(draw, tip, angle, color, size=14):
    import math

    a = angle
    p1 = (tip[0] - size * math.cos(a - 0.45), tip[1] - size * math.sin(a - 0.45))
    p2 = (tip[0] - size * math.cos(a + 0.45), tip[1] - size * math.sin(a + 0.45))
    draw.polygon([tip, p1, p2], fill=color)


def bezier(p0, p1, p2, p3, steps=36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def make_background(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w, h), BG)
    dr = ImageDraw.Draw(img)
    # subtle vignette bands and dot grid
    for y in range(0, 120):
        c = max(0, 18 - y // 8)
        dr.line([(0, y), (w, y)], fill=(12 + c // 2, 17 + c, 24 + c + 4))
    step = 36
    for y in range(24, h, step):
        for x in range(24, w, step):
            dr.point((x, y), fill=(34, 44, 58))
    return img


def build_architecture(wf: dict) -> Image.Image:
    nodes = {n["id"]: n for n in wf["nodes"]}
    W, H = 1800, 1140
    img = make_background(W, H)
    dr = ImageDraw.Draw(img)

    dr.text((64, 46), "人物资产四视图 v0.3 · 工作流总览", font=font(48, True), fill=TEXT)
    dr.text(
        (66, 118),
        "文生 / 参考图二合一 · 默认文生，打开开关切参考图 · 两条输入共享同一套采样与 4K 超分链路",
        font=font(24),
        fill=MUTED,
    )

    badges = [("默认：文生", GREEN), ("开关：参考图", AMBER), ("19 节点 · 22 连线 · 5 分组", CYAN)]
    bx = 1118
    for label, col in badges:
        f = font(18, True)
        tw = int(dr.textlength(label, font=f))
        rounded(dr, [bx, 62, bx + tw + 28, 102], 20, fill="#111a25", outline=col, width=2)
        dr.text((bx + 14, 70), label, font=f, fill=col)
        bx += tw + 42

    # Stage cards
    top, bottom = 186, 878
    cards = [
        (64, 432, "01", "输入与模型", "#3f789e"),
        (526, 432, "02", "模式切换", "#8a8a8a"),
        (988, 390, "03", "2K 原生采样", "#2d6a4f"),
        (1408, 328, "04", "4K 超分输出", "#7c5e2a"),
    ]
    for x, w, num, title, col in cards:
        rounded(dr, [x, top, x + w, bottom], 22, fill=PANEL, outline=LINE, width=2)
        rounded(dr, [x + 20, top + 18, x + 70, top + 56], 12, fill=col)
        dr.text((x + 31, top + 23), num, font=font(20, True), fill="#081018")
        dr.text((x + 84, top + 21), title, font=font(26, True), fill=TEXT)

    # Stage 1: models + inputs
    x, w = 64, 432
    y = 264
    dr.text((x + 24, y), "模型底座", font=font(20, True), fill=MUTED)
    y += 36
    for label, sub, col in [
        ("UNET · Qwen-Image 2.1 int8", "qwen_image_2.1_int8_convrot.safetensors", "#a78bfa"),
        ("CLIP · Qwen3-VL 8B int8", "qwen3vl_8b_int8_convrot.safetensors", "#60a5fa"),
        ("VAE · Qwen Image 2.1 bf16", "qwen_image_2.1_vae_bf16.safetensors", "#34d399"),
    ]:
        rounded(dr, [x + 22, y, x + w - 22, y + 66], 12, fill=PANEL_2, outline=LINE, width=1)
        dr.rectangle([x + 22, y + 10, x + 28, y + 56], fill=col)
        dr.text((x + 42, y + 8), label, font=font(18, True), fill=TEXT)
        dr.text((x + 42, y + 35), sub, font=font(14), fill=MUTED)
        y += 78

    y += 12
    dr.text((x + 24, y), "两条输入分支", font=font(20, True), fill=MUTED)
    y += 36
    rounded(dr, [x + 22, y, x + w - 22, y + 104], 14, fill="#10251d", outline="#2d6a4f", width=2)
    dr.text((x + 40, y + 12), "文生（默认）", font=font(20, True), fill=GREEN)
    dr.text((x + 40, y + 44), "中文提示词 → TextEncodeQwenImage21 #8", font=font(17), fill=TEXT)
    dr.text((x + 40, y + 72), "正向 + 负向约束 · resolution=1024", font=font(15), fill=MUTED)
    y += 122
    rounded(dr, [x + 22, y, x + w - 22, y + 124], 14, fill="#2b2110", outline="#7c5e2a", width=2)
    dr.text((x + 40, y + 12), "参考图（可选）", font=font(20, True), fill=AMBER)
    dr.text((x + 40, y + 44), "LoadImage #7 → TextEncodeQwenImage21 #9", font=font(17), fill=TEXT)
    dr.text((x + 40, y + 72), "参考图占位 images.image_1", font=font(15), fill=MUTED)
    dr.text((x + 40, y + 96), "保留人物身份与原始场景", font=font(15), fill=MUTED)

    # Stage 2: switch
    x, w = 526, 432
    y = 268
    rounded(dr, [x + 22, y, x + w - 22, y + 88], 14, fill="#242a34", outline="#8a8a8a", width=2)
    dr.text((x + 42, y + 12), "PrimitiveBoolean #4", font=font(17, True), fill=CYAN)
    dr.text((x + 42, y + 42), "参考图模式开关 · 默认 false", font=font(20, True), fill=TEXT)
    y += 112
    rounded(dr, [x + 22, y, x + w - 22, y + 150], 14, fill="#172536", outline="#3f789e", width=2)
    dr.text((x + 42, y + 12), "ComfySwitchNode #5 / #6", font=font(17, True), fill=CYAN)
    dr.text((x + 42, y + 44), "正向 / 负向条件切换", font=font(21, True), fill=TEXT)
    dr.text((x + 42, y + 82), "同一开关同时驱动两路", font=font(17), fill=MUTED)
    dr.text((x + 42, y + 110), "on_false = 文生 · on_true = 参考图", font=font(17), fill=MUTED)
    y += 178
    # truth table
    rows = [("false（默认）", "文生分支", GREEN), ("true（开关）", "参考图分支", AMBER)]
    for i, (a, b, col) in enumerate(rows):
        yy = y + i * 64
        rounded(dr, [x + 22, yy, x + w - 22, yy + 50], 10, fill=PANEL_2, outline=LINE, width=1)
        dr.text((x + 40, yy + 11), a, font=font(19, True), fill=col)
        dr.text((x + 212, yy + 11), "→", font=font(19, True), fill=MUTED)
        dr.text((x + 250, yy + 11), b, font=font(19, True), fill=TEXT)
    y += 148
    dr.text((x + 24, y), "未选中的分支由 ComfyUI 惰性绕过，", font=font(17), fill=MUTED)
    dr.text((x + 24, y + 28), "不执行、不增加采样开销。", font=font(17), fill=MUTED)
    y += 78
    # mini switch flow visual
    rounded(dr, [x + 22, y, x + 150, y + 44], 10, fill="#10251d", outline="#2d6a4f", width=1)
    dr.text((x + 38, y + 9), "文生条件", font=font(16, True), fill=GREEN)
    rounded(dr, [x + 282, y, x + w - 22, y + 44], 10, fill="#2b2110", outline="#7c5e2a", width=1)
    dr.text((x + 298, y + 9), "参考图条件", font=font(16, True), fill=AMBER)
    dr.line([x + 160, y + 22, x + 272, y + 22], fill=MUTED, width=2)
    arrow_head(dr, (x + 274, y + 22), 0, MUTED, 9)

    # Stage 3: sampling
    x, w = 988, 390
    y = 268
    rounded(dr, [x + 22, y, x + w - 22, y + 96], 14, fill=PANEL_2, outline=LINE, width=1)
    dr.text((x + 40, y + 10), "ResolutionSelector #10", font=font(17, True), fill=CYAN)
    dr.text((x + 40, y + 38), "16:9 · 3.515625MP · multiple 8", font=font(19, True), fill=TEXT)
    dr.text((x + 40, y + 66), "→ 2560×1440（2K 原生）", font=font(17), fill=GREEN)
    y += 118
    rounded(dr, [x + 22, y, x + w - 22, y + 70], 14, fill=PANEL_2, outline=LINE, width=1)
    dr.text((x + 40, y + 10), "EmptyLatentImage #11", font=font(17, True), fill=CYAN)
    dr.text((x + 40, y + 38), "2560 × 1440 Latent", font=font(19, True), fill=TEXT)
    y += 92
    rounded(dr, [x + 22, y, x + w - 22, y + 172], 14, fill="#10251d", outline="#2d6a4f", width=2)
    dr.text((x + 40, y + 12), "KSampler #12", font=font(17, True), fill=CYAN)
    dr.text((x + 40, y + 42), "40 steps · CFG 1", font=font(21, True), fill=TEXT)
    dr.text((x + 40, y + 78), "euler · simple · denoise 1", font=font(18), fill=MUTED)
    dr.text((x + 40, y + 108), "seed 固定便于复盘：", font=font(16), fill=MUTED)
    dr.text((x + 40, y + 134), "文生 2026122803 / 参考图 2026122806", font=font(15), fill=TEXT)
    y += 206
    dr.text((x + 24, y), "CFG=1：负向文本不参与引导，", font=font(17), fill=MUTED)
    dr.text((x + 24, y + 28), "人物 / 版式 / 禁止项主要以正向写清。", font=font(17), fill=MUTED)
    y += 88
    rounded(dr, [x + 22, y, x + w - 22, y + 64], 12, fill=PANEL_2, outline=LINE, width=1)
    dr.text((x + 40, y + 9), "输入连接", font=font(16, True), fill=CYAN)
    dr.text((x + 40, y + 34), "MODEL + 条件(正/负) + Latent", font=font(16), fill=TEXT)

    # Stage 4: decode + upscale
    x, w = 1408, 328
    y = 268
    items = [
        ("VAEDecode #13", "2560×1440 位图", "#34d399", 76),
        ("UpscaleModelLoader #14", "RealESRGAN_x4plus", "#c084fc", 76),
        ("ImageUpscaleWithModel #15", "4× 模型超分", "#f472b6", 76),
        ("ImageScale #16", "Lanczos 3840×2160", "#f472b6", 76),
        ("SaveImage #17", "CharacterAsset_Qwen21_v0.3_4K.png", "#86efac", 86),
    ]
    for label, sub, col, hh in items:
        rounded(dr, [x + 20, y, x + w - 20, y + hh], 14, fill=PANEL_2, outline=LINE, width=1)
        dr.rectangle([x + 20, y + 12, x + 26, y + hh - 12], fill=col)
        dr.text((x + 40, y + 10), label, font=font(17, True), fill=col)
        dr.text((x + 40, y + 38), sub, font=font(16 if len(sub) < 28 else 14), fill=TEXT)
        y += hh + 18
    # small flow line inside stage
    for yy in [y]:
        pass

    # Stage arrows
    for (x0, y0, x1, y1, col) in [
        (496, 332, 526, 312, "#60a5fa"),
        (496, 560, 526, 560, GREEN),
        (496, 700, 526, 560, AMBER),
        (958, 440, 988, 440, CYAN),
        (1378, 640, 1408, 640, PINK),
    ]:
        dr.line([x0, y0, x1, y1], fill=col, width=4)
        import math

        arrow_head(dr, (x1, y1), math.atan2(y1 - y0, x1 - x0), col, 12)

    # bottom design tradeoff band
    by = 912
    dr.text((64, by), "关键设计取舍", font=font(24, True), fill=TEXT)
    by += 44
    notes = [
        ("单一后段链路", "两模式只在条件层切换，采样与超分完全共用；新增模式不复制整张图。", GREEN),
        ("2K 原生 → 4K 超分", "2K 原生细节足够；4K 直出约 13 分钟，超出官方 2K 上限。", CYAN),
        ("CFG=1 + 固定 seed", "负向不参与引导；约束写进正向提示词；固定 seed 便于复盘与质检。", AMBER),
    ]
    bw = (W - 128 - 36) // 3
    for i, (title, body, col) in enumerate(notes):
        bx = 64 + i * (bw + 18)
        rounded(dr, [bx, by, bx + bw, by + 118], 14, fill=PANEL, outline=LINE, width=1)
        dr.rectangle([bx, by + 18, bx + 5, by + 100], fill=col)
        dr.text((bx + 22, by + 14), title, font=font(21, True), fill=col)
        draw_text_block(dr, bx + 22, by + 52, body, font(15), MUTED, bw - 40, 5)

    dr.text(
        (64, H - 44),
        "依据 workflows/qwen_character_asset_sheet_v0.3.json 绘制 · 节点编号与工作流一致 · 测试环境 RTX 5060 8GB",
        font=font(14),
        fill="#6f8096",
    )
    return img


def node_slot_y(n: dict, count: int, idx: int) -> float:
    x, y = n["pos"]
    _, h = n["size"]
    if count <= 1:
        return y + h / 2
    return y + h * (0.2 + 0.6 * idx / (count - 1))


def build_workflow_map(wf: dict) -> Image.Image:
    nodes = {n["id"]: n for n in wf["nodes"]}
    groups = wf["groups"]
    links = wf["links"]

    # bounds of grouped content
    gx0 = min(g["bounding"][0] for g in groups)
    gy0 = min(g["bounding"][1] for g in groups)
    gx1 = max(g["bounding"][0] + g["bounding"][2] for g in groups)
    gy1 = max(g["bounding"][1] + g["bounding"][3] for g in groups)

    W, H = 1800, 1840
    img = make_background(W, H)
    dr = ImageDraw.Draw(img)

    dr.text((56, 34), "人物资产四视图 v0.3 · 工作流分组与节点连线", font=font(42, True), fill=TEXT)
    dr.text((58, 92), "按实际工作流 JSON 画布布局等比绘制 · 19 节点 / 22 连线 / 5 分组 · 连线颜色 = 数据类型", font=font(20), fill=MUTED)

    # legend
    lx, ly = 58, 134
    legend_items = [
        ("01 模型加载", "#3f789e"),
        ("02 模式切换", "#8a8a8a"),
        ("03 文生分支", "#2d6a4f"),
        ("04 参考图分支", "#7c5e2a"),
        ("05 采样与 4K 超分", "#3f789e"),
    ]
    for label, col in legend_items:
        dr.ellipse([lx, ly + 5, lx + 12, ly + 17], fill=col)
        dr.text((lx + 20, ly), label, font=font(15), fill=MUTED)
        lx += 34 + int(dr.textlength(label, font=font(15))) + 26

    # transform (fit width and available height)
    avail_w = W - 112
    avail_h = H - 240
    scale = min(avail_w / (gx1 - gx0), avail_h / (gy1 - gy0))
    off_x = (W - (gx1 - gx0) * scale) / 2 - gx0 * scale
    off_y = 196 - gy0 * scale

    def tr(x, y):
        return (x * scale + off_x, y * scale + off_y)

    # group containers
    for g in groups:
        x, y, w, h = g["bounding"]
        X0, Y0 = tr(x, y)
        X1, Y1 = tr(x + w, y + h)
        col = g.get("color", "#3f789e")
        # translucent fill simulated by blending
        base = Image.new("RGBA", (int(X1 - X0), int(Y1 - Y0)), col + "22")
        img.paste(base, (int(X0), int(Y0)), base)
        dr.rounded_rectangle([X0, Y0, X1, Y1], radius=16, outline=col, width=3)
        gf = font(17, True)
        gtw = int(dr.textlength(g["title"], font=gf))
        dr.rounded_rectangle([X0 + 10, Y0 + 10, X0 + gtw + 38, Y0 + 48], radius=10, fill="#0e151f", outline=col, width=2)
        dr.text((X0 + 20, Y0 + 16), g["title"], font=gf, fill=col)

    # links behind nodes
    for lid, oid, oslot, tid, tslot, typ in links:
        if oid not in nodes or tid not in nodes:
            continue
        on, tn = nodes[oid], nodes[tid]
        if on["type"] == "MarkdownNote" or tn["type"] == "MarkdownNote":
            continue
        ox, oy = tr(*tr_pos(on["pos"], on["size"], oslot, len(on.get("outputs", [])), True))
        tx, ty = tr(*tr_pos(tn["pos"], tn["size"], tslot, len(tn.get("inputs", [])), False))
        sx, sy = ox, oy
        ex, ey = tx, ty
        dx = max(60, abs(ex - sx) * 0.42)
        p1 = (sx + dx, sy)
        p2 = (ex - dx, ey)
        col = TYPE_COLORS.get(typ, "#9fb0c5")
        pts = bezier((sx, sy), p1, p2, (ex, ey))
        dr.line(pts, fill=col, width=3, joint="curve")
        import math

        arrow_head(dr, (ex, ey), math.atan2(ey - pts[-3][1], ex - pts[-3][0]), col, 11)

    # nodes
    for n in wf["nodes"]:
        if n["type"] == "MarkdownNote":
            continue
        x, y = n["pos"]
        w, h = n["size"]
        X0, Y0 = tr(x, y)
        X1, Y1 = tr(x + w, y + h)
        # group color by containment
        col = "#3f789e"
        for g in groups:
            gx, gy, gw, gh = g["bounding"]
            if gx <= x and gy <= y and x + w <= gx + gw and y + h <= gy + gh:
                col = g.get("color", col)
                break
        # card
        dr.rounded_rectangle([X0, Y0, X1, Y1], radius=10, fill="#182231", outline=col, width=3)
        dr.rounded_rectangle([X0 + 8, Y0 + 8, X0 + 42, Y0 + 42], radius=9, fill=col)
        dr.text((X0 + 16 if n["id"] < 10 else X0 + 11, Y0 + 11), str(n["id"]), font=font(18, True), fill="#081018")
        label, details = MAP_NODE_LABEL.get(n["id"], (n.get("title") or n["type"], [n["type"]]))
        ty = Y0 + 12
        for line in text_wrap(dr, label, font(15, True), int(X1 - X0 - 58))[:2]:
            dr.text((X0 + 50, ty), line, font=font(15, True), fill=TEXT)
            ty += 20
        ty = max(ty + 3, Y0 + 54)
        for i, line in enumerate(details):
            f = font(11, i == 0)
            fill = MUTED if i == 0 else "#c6d3e3"
            for wrapped in text_wrap(dr, line, f, int(X1 - X0 - 28))[:2]:
                dr.text((X0 + 14, ty), wrapped, font=f, fill=fill)
                ty += 17
                if ty > Y1 - 12:
                    break
            if ty > Y1 - 12:
                break

    # note about MarkdownNote nodes
    dr.rounded_rectangle([56, H - 76, W - 56, H - 24], radius=12, fill=PANEL, outline=LINE, width=1)
    dr.text(
        (78, H - 64),
        "画布顶部另有 2 张 MarkdownNote 说明卡（使用说明 / 版式与质检），不参与执行；完整提示词与参数见工作流 JSON 与详细文档。",
        font=font(16),
        fill=MUTED,
    )
    return img


def tr_pos(pos, size, slot, count, is_output):
    x, y = pos
    w, h = size
    sy = node_slot_y({"pos": pos, "size": size}, count, slot)
    return (x + w if is_output else x, sy)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    wf = json.loads(WF_PATH.read_text(encoding="utf-8"))
    arch = build_architecture(wf)
    arch_path = OUT_DIR / "character_asset_v03_architecture.png"
    arch.save(arch_path, optimize=True)
    print("WROTE", arch_path, arch.size)

    wmap = build_workflow_map(wf)
    map_path = OUT_DIR / "character_asset_v03_workflow_map.png"
    wmap.save(map_path, optimize=True)
    print("WROTE", map_path, wmap.size)


if __name__ == "__main__":
    main()