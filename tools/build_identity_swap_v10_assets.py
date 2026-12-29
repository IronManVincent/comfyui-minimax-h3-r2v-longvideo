# -*- coding: utf-8 -*-
"""生成「Qwen-Image 2.1 人物参考图 · 锁五官换装换景 · 双方案 v1.0」发布素材。

用法：
    python tools/build_identity_swap_v10_assets.py

输入（仓库内已入库的测试素材）：
    assets/examples/character_ref_identity_swap/original_identity_ref.jpg（720×1280）
    assets/examples/character_ref_identity_swap/identity_swap_A.jpg（768×1344）
    assets/examples/character_ref_identity_swap/identity_swap_B.jpg（768×1344）
    workflows/qwen_character_ref_identity_swap_v1.0.json

输出：
    assets/examples/character_ref_identity_swap/identity_swap_hero.jpg
    assets/examples/character_ref_identity_swap/identity_swap_face_compare.jpg
    assets/examples/character_ref_identity_swap/identity_swap_v10_architecture.png
    assets/examples/character_ref_identity_swap/identity_swap_v10_workflow_map.png
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets" / "examples" / "character_ref_identity_swap"
WF_PATH = ROOT / "workflows" / "qwen_character_ref_identity_swap_v1.0.json"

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
    "LATENT": "#fb923c",
}

GROUP_COLORS = {
    "01 模型加载": "#3f789e",
    "02 身份参考图与输出画幅": "#7c5e2a",
    "03 方案A · 提示词 → 采样 → 解码 → 保存": "#2d6a4f",
    "04 方案B · 提示词 → 采样 → 解码 → 保存": "#6a4c93",
}

MAP_NODE_LABEL = {
    1: ("Qwen-Image 2.1", ["UNETLoader", "int8 · 6.76GB"]),
    2: ("Qwen3-VL 8B", ["CLIPLoader", "int8 · qwen_image"]),
    3: ("Qwen 2.1 VAE", ["VAELoader", "bf16"]),
    4: ("身份参考图", ["LoadImage", "identity_ref.png", "images.image_1 → A/B", "只锁五官样貌"]),
    5: ("768×1344 画幅", ["EmptyLatentImage", "9:16 · batch 1"]),
    7: ("方案 A 提示词", ["TextEncodeQwenImage21", "保留五官骨相 / 比例", "服饰 / 妆容 / 配饰 / 场景换新", "resolution = 1024", "images.image_1 ← #4"]),
    8: ("方案 B 提示词", ["TextEncodeQwenImage21", "保留五官骨相 / 比例", "服饰 / 妆容 / 配饰 / 场景换新", "resolution = 1024", "images.image_1 ← #4"]),
    9: ("方案 A 采样", ["KSampler", "40 steps · CFG 1.0", "euler / simple", "seed 2026122903"]),
    10: ("方案 B 采样", ["KSampler", "40 steps · CFG 1.0", "euler / simple", "seed 2026122903"]),
    11: ("方案 A 解码", ["VAEDecode", "768×1344"]),
    12: ("方案 B 解码", ["VAEDecode", "768×1344"]),
    13: ("输出 A", ["SaveImage", "character_refs/", "identity_swap_A"]),
    14: ("输出 B", ["SaveImage", "character_refs/", "identity_swap_B"]),
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def rounded(draw: ImageDraw.ImageDraw, xy, radius=18, fill=None, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def text_wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in str(text).split("\n"):
        cur = ""
        for ch in para:
            if draw.textlength(cur + ch, font=fnt) <= max_w:
                cur += ch
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        if cur or not para:
            lines.append(cur)
    return lines


def draw_text_block(draw, x, y, text, fnt, fill, max_w, line_gap=7):
    cy = y
    for line in text_wrap(draw, text, fnt, max_w):
        draw.text((x, cy), line, font=fnt, fill=fill)
        cy += fnt.size + line_gap
    return cy


def arrow_head(draw, tip, angle, color, size=12):
    p1 = (tip[0] - size * math.cos(angle - 0.45), tip[1] - size * math.sin(angle - 0.45))
    p2 = (tip[0] - size * math.cos(angle + 0.45), tip[1] - size * math.sin(angle + 0.45))
    draw.polygon([tip, p1, p2], fill=color)


def arrow(draw, p0, p1, color, width=4, head=12):
    draw.line([p0, p1], fill=color, width=width)
    arrow_head(draw, p1, math.atan2(p1[1] - p0[1], p1[0] - p0[0]), color, head)


def bezier(p0, p1, p2, p3, steps=32):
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
    for y in range(0, 150):
        c = max(0, 20 - y // 7)
        dr.line([(0, y), (w, y)], fill=(13 + c // 2, 18 + c, 26 + c + 4))
    for y in range(28, h, 36):
        for x in range(28, w, 36):
            dr.point((x, y), fill=(34, 44, 58))
    return img


def rounded_paste(canvas: Image.Image, im: Image.Image, xy, size, radius=14):
    im = im.resize(size, Image.LANCZOS).convert("RGB")
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    canvas.paste(im, xy, mask)


def fit_paste(canvas: Image.Image, im: Image.Image, box, radius=14):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    im = im.convert("RGB")
    scale = min(bw / im.width, bh / im.height)
    tw, th = int(im.width * scale), int(im.height * scale)
    px, py = x0 + (bw - tw) // 2, y0 + (bh - th) // 2
    rounded_paste(canvas, im, (px, py), (tw, th), radius=radius)
    return (px, py, px + tw, py + th)


def build_hero(ref: Image.Image, a: Image.Image, b: Image.Image) -> Image.Image:
    W, H = 1920, 1200
    img = make_background(W, H)
    dr = ImageDraw.Draw(img)

    title = "人物参考图 · 锁五官换装换景 v1.0"
    ft = font(56, True)
    dr.text(((W - dr.textlength(title, font=ft)) / 2, 38), title, font=ft, fill=TEXT)
    sub = "Qwen-Image 2.1 · 只锁定五官样貌，发型可保留 · 服饰 / 妆容 / 配饰 / 场景 / 构图按任务重新设计"
    fs = font(24)
    dr.text(((W - dr.textlength(sub, font=fs)) / 2, 118), sub, font=fs, fill=(174, 190, 212))

    cols = [
        (ref, "原始身份参考图", "720×1280 · 黑双马尾 / 学院造型 / 深灰棚拍", AMBER),
        (a, "换装后 · 方案 A", "768×1344 · 奶白毛绒披肩 + 蜜桃粉针织裙", GREEN),
        (b, "换装后 · 方案 B", "768×1344 · 奶白针织裙 + 樱花粉泡泡袖", PINK),
    ]
    pw, ph, gap = 430, 760, 46
    total = 3 * pw + 2 * gap
    x0 = (W - total) // 2
    y0 = 272
    for i, (im, label, note, col) in enumerate(cols):
        x = x0 + i * (pw + gap)
        # column label
        dr.text((x, 188), label, font=font(24, True), fill=col)
        dr.text((x, 226), note, font=font(15), fill=MUTED)
        # frame
        dr.rounded_rectangle([x - 2, y0 - 2, x + pw + 2, y0 + ph + 2], radius=16, fill=PANEL_2, outline=LINE, width=2)
        fit_paste(img, im, (x + 2, y0 + 2, x + pw - 2, y0 + ph - 2), radius=13)

    facts = [
        ("同脸 · 同构图", "两方案共用同一参考图与 seed，只换服饰造型"),
        ("768×1344", "9:16 竖版 · 适配视频参考图尺寸 · 单次双图输出"),
        ("88.4–113.0s", "RTX 5060 8GB 双路服务端实测（2 次）"),
        ("15 节点 · 4 分组", "仅用 ComfyUI 原生节点，本地离线可跑"),
    ]
    cw, ch, cgap, cy = 410, 126, 26, 1052
    sx = (W - (len(facts) * cw + (len(facts) - 1) * cgap)) // 2
    for i, (big, small) in enumerate(facts):
        x = sx + i * (cw + cgap)
        rounded(dr, [x, cy, x + cw, cy + ch], 16, fill=PANEL, outline=LINE, width=1)
        dr.text((x + 20, cy + 14), big, font=font(31, True), fill=CYAN)
        draw_text_block(dr, x + 20, cy + 64, small, font(15), MUTED, cw - 40, 4)

    img.save(BASE / "identity_swap_hero.jpg", quality=93, subsampling=0, optimize=True)
    return img


def build_face_compare(ref: Image.Image, a: Image.Image, b: Image.Image) -> Image.Image:
    W, H = 1800, 720
    img = make_background(W, H)
    dr = ImageDraw.Draw(img)
    dr.text((60, 34), "身份一致性对比 · 同一张脸，不同妆容与造型", font=font(40, True), fill=TEXT)
    dr.text((62, 90), "原图五官骨相 / 眼型 / 鼻型 / 唇形保持一致；美瞳、眼影、眉形、腮红、高光与唇妆按新主题重新设计", font=font(20), fill=MUTED)

    crops = [
        (ref.crop((230, 70, 540, 430)), "身份参考图", "wink 表情 · 黑双马尾", AMBER),
        (a.crop((220, 110, 560, 540)), "方案 A 脸部近景", "灰茶美瞳 · 猫眼线 · 水光唇", GREEN),
        (b.crop((220, 110, 560, 540)), "方案 B 脸部近景", "灰茶美瞳 · 猫眼线 · 水光唇", PINK),
    ]
    pw, ph, gap = 500, 480, 50
    sx = (W - (3 * pw + 2 * gap)) // 2
    y0 = 142
    for i, (crop, label, note, col) in enumerate(crops):
        x = sx + i * (pw + gap)
        dr.rounded_rectangle([x - 2, y0 - 2, x + pw + 2, y0 + ph + 2], radius=16, fill=PANEL_2, outline=LINE, width=2)
        fit_paste(img, crop, (x + 2, y0 + 2, x + pw - 2, y0 + ph - 2), radius=13)
        dr.text((x + 4, y0 + ph + 16), label, font=font(22, True), fill=col)
        dr.text((x + 4, y0 + ph + 48), note, font=font(15), fill=MUTED)

    img.save(BASE / "identity_swap_face_compare.jpg", quality=93, subsampling=0, optimize=True)
    return img


def build_architecture(wf: dict) -> Image.Image:
    W, H = 1800, 1120
    img = make_background(W, H)
    dr = ImageDraw.Draw(img)

    dr.text((64, 42), "人物参考图 · 锁五官换装换景 v1.0 · 工作流总览", font=font(44, True), fill=TEXT)
    dr.text((66, 106), "一张身份参考图 → 两条同 seed 提示词分支 → 方案 A / 方案 B 双图输出；模型、参考图与画幅共用，零云端依赖", font=font(21), fill=MUTED)

    badges = [("15 节点 · 20 连线", CYAN), ("4 分组", GREEN), ("本地离线", PINK)]
    bx = 1210
    for label, col in badges:
        f = font(17, True)
        tw = int(dr.textlength(label, font=f))
        rounded(dr, [bx, 52, bx + tw + 26, 90], 19, fill="#111a25", outline=col, width=2)
        dr.text((bx + 13, 59), label, font=f, fill=col)
        bx += tw + 38

    top, bottom = 170, 864
    cards = [
        (64, 414, "01", "模型与输入", "#3f789e"),
        (500, 420, "02", "方案 A 分支", "#2d6a4f"),
        (948, 420, "03", "方案 B 分支", "#6a4c93"),
        (1396, 340, "04", "双方案输出", "#7c5e2a"),
    ]
    for x, w, num, title, col in cards:
        rounded(dr, [x, top, x + w, bottom], 22, fill=PANEL, outline=LINE, width=2)
        rounded(dr, [x + 18, top + 16, x + 66, top + 54], 12, fill=col)
        dr.text((x + 28, top + 21), num, font=font(20, True), fill="#081018")
        dr.text((x + 80, top + 19), title, font=font(25, True), fill=TEXT)

    # Stage 1
    x, w = 64, 414
    y = 248
    dr.text((x + 22, y), "共享模型底座", font=font(18, True), fill=MUTED)
    y += 34
    for label, sub, col in [
        ("UNET · Qwen-Image 2.1 int8", "#1", "#a78bfa"),
        ("CLIP · Qwen3-VL 8B int8", "#2", "#60a5fa"),
        ("VAE · Qwen Image 2.1 bf16", "#3", "#34d399"),
    ]:
        rounded(dr, [x + 18, y, x + w - 18, y + 62], 12, fill=PANEL_2, outline=LINE, width=1)
        dr.rectangle([x + 18, y + 10, x + 24, y + 52], fill=col)
        dr.text((x + 38, y + 8), label, font=font(17, True), fill=TEXT)
        dr.text((x + 38, y + 34), f"节点 {sub} · qwen_image 2.1 系列权重", font=font(13), fill=MUTED)
        y += 74
    y += 4
    dr.text((x + 22, y), "任务输入", font=font(18, True), fill=MUTED)
    y += 34
    rounded(dr, [x + 18, y, x + w - 18, y + 78], 12, fill="#2b2110", outline="#7c5e2a", width=2)
    dr.text((x + 38, y + 9), "LoadImage #4 · 唯一身份锚点", font=font(17, True), fill=AMBER)
    dr.text((x + 38, y + 36), "identity_ref.png → images.image_1", font=font(15), fill=TEXT)
    dr.text((x + 38, y + 57), "只锁五官样貌，不锁服饰 / 妆容 / 场景", font=font(13), fill=MUTED)
    y += 92
    rounded(dr, [x + 18, y, x + w - 18, y + 64], 12, fill=PANEL_2, outline=LINE, width=1)
    dr.text((x + 38, y + 9), "EmptyLatentImage #5", font=font(16, True), fill=CYAN)
    dr.text((x + 38, y + 34), "768 × 1344 · 9:16 竖版 · batch 1", font=font(16), fill=TEXT)

    # Stage 2 & 3 branches
    for stage_x, accent, tag, enc_id, ks_id, dec_id, save_id, prefix in [
        (500, GREEN, "方案 A", 7, 9, 11, 13, "identity_swap_A"),
        (948, PINK, "方案 B", 8, 10, 12, 14, "identity_swap_B"),
    ]:
        x, w = stage_x, 420
        y = 248
        rounded(dr, [x + 18, y, x + w - 18, y + 202], 14, fill="#172536", outline="#3f789e", width=1)
        dr.text((x + 38, y + 10), f"TextEncodeQwenImage21 #{enc_id}", font=font(15, True), fill=CYAN)
        dr.text((x + 38, y + 36), f"{tag} 中文提示词", font=font(20, True), fill=accent)
        lines = [
            "以参考图1为唯一五官身份锚点，保留脸型 / 五官比例 / 眼型 / 鼻型 / 唇形",
            "发型可保留或调整；服饰、妆容、配饰、场景、构图、光线全部重新设计",
            "resolution = 1024 · images.image_1 ← LoadImage #4 · CFG=1 护栏写入正向",
        ]
        yy = y + 72
        for line in lines:
            yy = draw_text_block(dr, x + 38, yy, "· " + line, font(13), MUTED, w - 74, 4) + 2
        # arrow
        arrow(dr, (x + w // 2, y + 206), (x + w // 2, y + 244), CYAN, 4, 10)
        y = 468
        rounded(dr, [x + 18, y, x + w - 18, y + 146], 14, fill="#10251d", outline="#2d6a4f", width=2)
        dr.text((x + 38, y + 10), f"KSampler #{ks_id}", font=font(15, True), fill=CYAN)
        dr.text((x + 38, y + 36), "40 steps · CFG 1.0 · euler / simple", font=font(18, True), fill=TEXT)
        dr.text((x + 38, y + 68), "denoise 1.0 · seed 2026122903（A/B 共用）", font=font(14), fill=MUTED)
        dr.text((x + 38, y + 94), "MODEL ← #1 · CONDITIONING ← 本分支编码", font=font(14), fill=MUTED)
        dr.text((x + 38, y + 118), "LATENT ← EmptyLatentImage #5", font=font(14), fill=MUTED)
        arrow(dr, (x + w // 2, y + 150), (x + w // 2, y + 188), ORANGE, 4, 10)
        y = 660
        rounded(dr, [x + 18, y, x + w - 18, y + 60], 12, fill=PANEL_2, outline=LINE, width=1)
        dr.text((x + 38, y + 8), f"VAEDecode #{dec_id} · VAE ← #3", font=font(15, True), fill="#34d399")
        dr.text((x + 38, y + 33), "768 × 1344 位图", font=font(16), fill=TEXT)
        arrow(dr, (x + w // 2, y + 64), (x + w // 2, y + 96), PINK, 4, 10)
        y = 760
        rounded(dr, [x + 18, y, x + w - 18, y + 74], 12, fill=PANEL_2, outline="#7c5e2a", width=1)
        dr.text((x + 38, y + 8), f"SaveImage #{save_id} · PNG", font=font(15, True), fill=GREEN)
        dr.text((x + 38, y + 34), f"character_refs/{prefix}", font=font(14), fill=TEXT)
        dr.text((x + 38, y + 54), "输出归档可自行修改 filename_prefix", font=font(12), fill=MUTED)

    # Stage 4 output
    x, w = 1396, 340
    y = 250
    rounded(dr, [x + 18, y, x + w - 18, y + 150], 14, fill="#2b1230", outline="#6a4c93", width=2)
    dr.text((x + 36, y + 12), "同 seed 双方案对照", font=font(21, True), fill=PINK)
    dr.text((x + 36, y + 48), "方案 A：奶白毛绒披肩 + 蜜桃粉针织裙", font=font(14), fill=TEXT)
    dr.text((x + 36, y + 76), "方案 B：奶白针织裙 + 樱花粉泡泡袖", font=font(14), fill=TEXT)
    dr.text((x + 36, y + 108), "同脸 · 同构图 · 只对比服饰与造型", font=font(14), fill=MUTED)
    y += 174
    for label, val, col in [
        ("输出规格", "768×1344 PNG × 2", CYAN),
        ("服务端实测", "88.4s / 113.0s（双路）", GREEN),
        ("实测环境", "RTX 5060 8GB · 热启动", AMBER),
        ("质检结果", "同人五官稳定 · 无文字水印", PINK),
    ]:
        rounded(dr, [x + 18, y, x + w - 18, y + 68], 12, fill=PANEL_2, outline=LINE, width=1)
        dr.text((x + 36, y + 8), label, font=font(13), fill=MUTED)
        dr.text((x + 36, y + 34), val, font=font(16, True), fill=col)
        y += 80

    # arrows between stages
    arrow(dr, (478, 440), (500, 440), "#60a5fa", 4, 10)
    arrow(dr, (478, 620), (500, 620), "#7dd3fc", 4, 10)
    arrow(dr, (920, 620), (948, 620), "#f0abfc", 4, 10)
    arrow(dr, (1368, 440), (1396, 440), "#86efac", 4, 10)

    # bottom takeaways
    by = 900
    dr.text((64, by), "关键设计取舍", font=font(23, True), fill=TEXT)
    by += 42
    notes = [
        ("只锁五官，不锁造型", "提示词将参考图定义为唯一五官身份锚点；服饰、妆容、配饰、背景、光线、构图可自由替换。", GREEN),
        ("同 seed 双路对照", "A/B 共用参考图、画幅与 seed；一次运行出两套造型，方便对比挑选，不重复跑模型。", CYAN),
        ("本地固化能力", "复用 Qwen-Image 2.1 原生参考条件，无需临时脚本或在线换脸；CFG=1 时约束写入正向提示词。", AMBER),
    ]
    bw = (W - 128 - 36) // 3
    for i, (title_, body, col) in enumerate(notes):
        bx = 64 + i * (bw + 18)
        rounded(dr, [bx, by, bx + bw, by + 112], 14, fill=PANEL, outline=LINE, width=1)
        dr.rectangle([bx, by + 18, bx + 5, by + 94], fill=col)
        dr.text((bx + 22, by + 14), title_, font=font(20, True), fill=col)
        draw_text_block(dr, bx + 22, by + 50, body, font(14), MUTED, bw - 42, 5)

    dr.text((64, H - 34), "依据 workflows/qwen_character_ref_identity_swap_v1.0.json 绘制 · 节点编号与工作流一致 · 测试输入 720×1280", font=font(13), fill="#6f8096")
    return img


def node_slot_y(n: dict, count: int, idx: int) -> float:
    _, y = n["pos"]
    _, h = n["size"]
    if count <= 1:
        return y + h / 2
    return y + h * (0.2 + 0.6 * idx / (count - 1))


def tr_pos(pos, size, slot, count, is_output):
    x, y = pos
    w, h = size
    sy = node_slot_y({"pos": pos, "size": size}, count, slot)
    return (x + w if is_output else x, sy)


def build_workflow_map(wf: dict) -> Image.Image:
    nodes = {n["id"]: n for n in wf["nodes"]}
    groups = wf["groups"]
    links = wf["links"]

    gx0 = min(g["bounding"][0] for g in groups)
    gy0 = min(g["bounding"][1] for g in groups)
    gx1 = max(g["bounding"][0] + g["bounding"][2] for g in groups)
    gy1 = max(g["bounding"][1] + g["bounding"][3] for g in groups)

    W, H = 1800, 1360
    img = make_background(W, H)
    dr = ImageDraw.Draw(img)

    dr.text((56, 30), "人物参考图 · 锁五官换装换景 v1.0 · 工作流分组与节点连线", font=font(38, True), fill=TEXT)
    dr.text((58, 84), f"按实际工作流 JSON 画布布局等比绘制 · {len(nodes)} 节点 / {len(links)} 连线 / {len(groups)} 分组 · 连线颜色 = 数据类型", font=font(18), fill=MUTED)

    lx, ly = 58, 122
    legend = [
        ("01 模型加载", "#3f789e"),
        ("02 身份参考图与画幅", "#7c5e2a"),
        ("03 方案A", "#2d6a4f"),
        ("04 方案B", "#6a4c93"),
        ("MODEL", "#a78bfa"),
        ("CLIP", "#60a5fa"),
        ("VAE", "#34d399"),
        ("IMAGE", "#f472b6"),
        ("LATENT", "#fb923c"),
    ]
    for label, col in legend:
        dr.ellipse([lx, ly + 5, lx + 12, ly + 17], fill=col)
        dr.text((lx + 18, ly), label, font=font(14), fill=MUTED)
        lx += 32 + int(dr.textlength(label, font=font(14))) + 18

    avail_w = W - 112
    avail_h = H - 230
    scale = min(avail_w / (gx1 - gx0), avail_h / (gy1 - gy0))
    off_x = (W - (gx1 - gx0) * scale) / 2 - gx0 * scale
    off_y = 180 - gy0 * scale

    def tr(x, y):
        return (x * scale + off_x, y * scale + off_y)

    for g in groups:
        gx, gy, gw, gh = g["bounding"]
        X0, Y0 = tr(gx, gy)
        X1, Y1 = tr(gx + gw, gy + gh)
        col = GROUP_COLORS.get(g["title"], g.get("color", "#3f789e"))
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.rounded_rectangle([X0, Y0, X1, Y1], radius=16, fill=col + "18", outline=col, width=3)
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        dr = ImageDraw.Draw(img)
        gf = font(16, True)
        title_short = g["title"].replace(" · 提示词 → 采样 → 解码 → 保存", " 链路")
        gtw = int(dr.textlength(title_short, font=gf))
        dr.rounded_rectangle([X0 + 10, Y0 + 10, X0 + gtw + 34, Y0 + 44], radius=10, fill="#0e151f", outline=col, width=2)
        dr.text((X0 + 20, Y0 + 15), title_short, font=gf, fill=col)

    for lid, oid, oslot, tid, tslot, typ in links:
        if oid not in nodes or tid not in nodes:
            continue
        on, tn = nodes[oid], nodes[tid]
        if on["type"] == "MarkdownNote" or tn["type"] == "MarkdownNote":
            continue
        ox, oy = tr(*tr_pos(on["pos"], on["size"], oslot, len(on.get("outputs", [])), True))
        tx, ty = tr(*tr_pos(tn["pos"], tn["size"], tslot, len(tn.get("inputs", [])), False))
        dx = max(50, abs(tx - ox) * 0.42)
        pts = bezier((ox, oy), (ox + dx, oy), (tx - dx, ty), (tx, ty))
        col = TYPE_COLORS.get(typ, "#9fb0c5")
        dr.line(pts, fill=col, width=3, joint="curve")
        arrow_head(dr, (tx, ty), math.atan2(ty - pts[-3][1], tx - pts[-3][0]), col, 10)

    for n in wf["nodes"]:
        if n["type"] == "MarkdownNote":
            continue
        x, y = n["pos"]
        w, h = n["size"]
        X0, Y0 = tr(x, y)
        X1, Y1 = tr(x + w, y + h)
        col = "#3f789e"
        for g in groups:
            gx, gy, gw, gh = g["bounding"]
            if gx <= x and gy <= y and x + w <= gx + gw and y + h <= gy + gh:
                col = GROUP_COLORS.get(g["title"], g.get("color", col))
                break
        dr.rounded_rectangle([X0, Y0, X1, Y1], radius=10, fill="#182231", outline=col, width=3)
        dr.rounded_rectangle([X0 + 8, Y0 + 8, X0 + 40, Y0 + 40], radius=9, fill=col)
        dr.text((X0 + 14 if n["id"] < 10 else X0 + 9, Y0 + 11), str(n["id"]), font=font(17, True), fill="#081018")
        label, details = MAP_NODE_LABEL.get(n["id"], (n.get("title") or n["type"], [n["type"]]))
        ty = Y0 + 12
        for line in text_wrap(dr, label, font(13, True), int(X1 - X0 - 54))[:2]:
            dr.text((X0 + 48, ty), line, font=font(13, True), fill=TEXT)
            ty += 18
        ty = max(ty + 2, Y0 + 50)
        for i, line in enumerate(details):
            f = font(11, i == 0)
            fill = MUTED if i == 0 else "#c6d3e3"
            for wrapped in text_wrap(dr, line, f, int(X1 - X0 - 26))[:2]:
                dr.text((X0 + 13, ty), wrapped, font=f, fill=fill)
                ty += 16
                if ty > Y1 - 10:
                    break
            if ty > Y1 - 10:
                break

    dr.rounded_rectangle([56, H - 86, W - 56, H - 28], radius=12, fill=PANEL, outline=LINE, width=1)
    dr.text((78, H - 72), "画布顶部另有 2 张 MarkdownNote 说明卡（使用说明 / 核心机制与质检），不参与执行；完整提示词、参数与质检清单见工作流 JSON 与详细文档。", font=font(15), fill=MUTED)
    return img


def main():
    wf = json.loads(WF_PATH.read_text(encoding="utf-8"))
    ref = Image.open(BASE / "original_identity_ref.jpg").convert("RGB")
    a = Image.open(BASE / "identity_swap_A.jpg").convert("RGB")
    b = Image.open(BASE / "identity_swap_B.jpg").convert("RGB")

    hero = build_hero(ref, a, b)
    hero.save(BASE / "identity_swap_hero.jpg", quality=93, subsampling=0, optimize=True)
    print("WROTE identity_swap_hero.jpg", hero.size)

    faces = build_face_compare(ref, a, b)
    faces.save(BASE / "identity_swap_face_compare.jpg", quality=93, subsampling=0, optimize=True)
    print("WROTE identity_swap_face_compare.jpg", faces.size)

    arch = build_architecture(wf)
    arch.save(BASE / "identity_swap_v10_architecture.png", optimize=True)
    print("WROTE identity_swap_v10_architecture.png", arch.size)

    wmap = build_workflow_map(wf)
    wmap.save(BASE / "identity_swap_v10_workflow_map.png", optimize=True)
    print("WROTE identity_swap_v10_workflow_map.png", wmap.size)


if __name__ == "__main__":
    main()