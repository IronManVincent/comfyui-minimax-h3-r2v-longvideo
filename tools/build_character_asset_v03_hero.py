"""生成人物资产四视图 v0.3 预览页 Hero 图（读取仓内两张 16:9 成品预览，重写服务端实测耗时）。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets" / "examples" / "character_asset"
T2I = BASE / "character_asset_v03_t2i_preview.jpg"
REF = BASE / "character_asset_v03_ref_preview.jpg"
OUT = BASE / "character_asset_v03_hero.jpg"

FONT_BD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BD if bold else FONT_REG, size)


def rounded_paste(canvas, img, xy, size, radius=14):
    img = img.resize(size, Image.LANCZOS).convert("RGB")
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    canvas.paste(img, xy, mask)


def pill(draw, x, y, text, fnt):
    tw = int(draw.textlength(text, font=fnt))
    draw.rounded_rectangle([x, y, x + tw + 36, y + 48], radius=24, fill=(13, 16, 23))
    draw.text((x + 18, y + 7), text, font=fnt, fill=(238, 243, 250))


def main():
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), (13, 15, 22))
    dr = ImageDraw.Draw(img)
    # 顶部微亮渐变
    for y in range(0, 340):
        t = 1 - y / 340
        col = (int(13 + 11 * t), int(15 + 12 * t), int(22 + 16 * t))
        dr.line([(0, y), (W, y)], fill=col)

    title = "人物资产四视图 v0.3"
    ft = font(64, True)
    dr.text(((W - dr.textlength(title, font=ft)) / 2, 34), title, font=ft, fill=(246, 249, 253))

    sub = "文生 / 参考图二合一 · Qwen-Image 2.1 · 2K 原生 → 4K 超分"
    fs = font(29)
    dr.text(((W - dr.textlength(sub, font=fs)) / 2, 122), sub, font=fs, fill=(174, 190, 212))

    panel_w, panel_h = 884, 498
    y0 = 188
    for x0, path, label in [
        (68, T2I, "文生 4K · 酒红丝绒高定"),
        (968, REF, "参考图 4K · 绿缎面会客厅"),
    ]:
        dr.rounded_rectangle([x0 - 2, y0 - 2, x0 + panel_w + 2, y0 + panel_h + 2], radius=16, fill=(48, 58, 74))
        rounded_paste(img, Image.open(path), (x0, y0), (panel_w, panel_h), radius=13)
        pill(dr, x0 + 18, y0 + 16, label, font(24, True))

    line = "四视图固定版式：左侧头肩近景 + 右侧正面 / 90°侧面 / 背面全身"
    fl = font(28)
    dr.text(((W - dr.textlength(line, font=fl)) / 2, 716), line, font=fl, fill=(203, 214, 230))

    cards = [
        ("3840×2160", "成品分辨率"),
        ("19 节点 / 5 分组", "工作流结构"),
        ("251.7s / 317.0s", "服务端实测：文生 / 参考图 4K"),
    ]
    cw, ch, gap, cy = 440, 190, 90, 798
    start_x = (W - (3 * cw + 2 * gap)) // 2
    for i, (big, small) in enumerate(cards):
        x = start_x + i * (cw + gap)
        dr.rounded_rectangle([x, cy, x + cw, cy + ch], radius=20, fill=(23, 27, 38), outline=(52, 62, 78), width=2)
        fb = font(52, True) if i < 2 else font(48, True)
        dr.text((x + (cw - dr.textlength(big, font=fb)) / 2, cy + 42), big, font=fb, fill=(125, 211, 252))
        fsn = font(24)
        dr.text((x + (cw - dr.textlength(small, font=fsn)) / 2, cy + 122), small, font=fsn, fill=(154, 167, 186))

    img.save(OUT, quality=93, subsampling=0)
    print(f"WROTE {OUT} ({W}, {H})")


if __name__ == "__main__":
    main()