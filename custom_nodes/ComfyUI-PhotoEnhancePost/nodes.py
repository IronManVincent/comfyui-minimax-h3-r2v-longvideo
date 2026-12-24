# -*- coding: utf-8 -*-
"""本地人像后期节点：智能居中构图、深度虚化调色、保真度对比报告。

设计原则：
- 只做基于原图的构图补边准备与确定性后处理，不在此处调用生成模型；
- 所有随机/生成式步骤（Qwen 扩图、Qwen 瓷感精修）仍由 ComfyUI 原生节点显式执行；
- 不读取也不写入个人图片目录，所有数据通过 ComfyUI 张量传递。
"""

import math
import numpy as np
import torch
from PIL import Image, ImageFilter


def _tensor_to_pil(img_tensor):
    """ComfyUI IMAGE tensor [H,W,C] -> PIL RGB."""
    arr = img_tensor.detach().cpu().numpy()
    arr = np.clip(arr, 0.0, 1.0)
    return Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), mode="RGB")


def _pil_to_tensor(im):
    arr = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    return torch.from_numpy(arr)[None, ...]


class PE_SmartCenterCanvas:
    """检测最大人脸中心，将主体尽量放到目标画布中心；留白不足处生成模糊延展带。

    输出:
      image         目标尺寸画布（原图区域保持清晰，补边区域为边缘延展+高斯模糊）
      mask          待补全区域掩码（1=需要 Qwen 补全）
      need_outpaint 是否存在需要补全的边缘带（可直接接 ComfySwitchNode 跳过扩图）
      info          构图决策日志（人物中心、裁切/补边像素、是否触发扩图）
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "target_width": ("INT", {"default": 864, "min": 256, "max": 4096, "step": 32}),
                "target_height": ("INT", {"default": 1536, "min": 256, "max": 4096, "step": 32}),
                "max_expand_percent": ("FLOAT", {"default": 15.0, "min": 0.0, "max": 30.0, "step": 1.0}),
                "center_x_override": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 1.0, "step": 0.01,
                                                "tooltip": "0=自动检测人脸中心；0.05~0.95=手动指定主体水平中心比例"}),
                "center_deadzone": ("FLOAT", {"default": 0.12, "min": 0.0, "max": 0.25, "step": 0.01,
                                               "tooltip": "自动模式下，主体中心在 0.5±该值内视为已居中，不平移不裁切（推荐 0.10~0.12）"}),
                "face_confidence": ("FLOAT", {"default": 0.40, "min": 0.10, "max": 0.90, "step": 0.05}),
                "fallback_center": ("FLOAT", {"default": 0.50, "min": 0.0, "max": 1.0, "step": 0.01}),
            }
        }

    RETURN_TYPES = ("IMAGE", "MASK", "BOOLEAN", "STRING")
    RETURN_NAMES = ("居中画布", "待补全遮罩", "需要扩图", "构图信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _detect_face_center(im, confidence):
        """返回 (center_x_normalized 或 None, 描述)。

        依次尝试 MediaPipe 近距离模型(0)与全范围模型(1)、OpenCV Haar、肤色质心兜底；
        人像特写/半张脸被裁时 Haar 与肤色兜底比单纯默认 0.5 更可靠。
        """
        rgb = np.asarray(im.convert("RGB"))
        h, w = rgb.shape[:2]
        best = None  # (score, cx, source)
        try:
            import mediapipe as mp
            for sel in (0, 1):
                try:
                    detector = mp.solutions.face_detection.FaceDetection(
                        model_selection=sel, min_detection_confidence=float(confidence)
                    )
                    res = detector.process(rgb)
                    try:
                        detector.close()
                    except Exception:
                        pass
                    if res.detections:
                        for det in res.detections:
                            b = det.location_data.relative_bounding_box
                            area = float(b.width) * float(b.height)
                            score = float(area) + (0.05 if sel == 0 else 0.0)
                            if best is None or score > best[0]:
                                cx = max(0.03, min(0.97, float(b.xmin + b.width / 2.0)))
                                best = (score, cx, f"mediapipe-{sel}")
                except Exception:
                    continue
        except Exception:
            pass
        if best is not None and best[0] > 0.0001:
            return best[1], best[2]
        try:
            import cv2
            gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            cascade = cv2.CascadeClassifier(cascade_path)
            faces = cascade.detectMultiScale(gray, scaleFactor=1.08, minNeighbors=4, minSize=(28, 28))
            if len(faces) > 0:
                x, y, fw, fh = max(faces, key=lambda r: r[2] * r[3])
                return max(0.03, min(0.97, (x + fw / 2.0) / w)), "opencv-haar"
            # 肤色质心兜底：仅在没有检测到人脸时使用，取较大肤色连通区域加权中心
            ycrcb = cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb)
            Y, Cr, Cb = ycrcb[..., 0], ycrcb[..., 1], ycrcb[..., 2]
            skin = ((Y > 45) & (Y < 245) & (Cr >= 133) & (Cr <= 178) & (Cb >= 77) & (Cb <= 130)).astype(np.uint8)
            if 0.008 < skin.mean() < 0.45:
                num, labels, stats, centroids = cv2.connectedComponentsWithStats(skin, connectivity=8)
                comps = [(stats[i, cv2.CC_STAT_AREA], centroids[i][0]) for i in range(1, num)
                         if stats[i, cv2.CC_STAT_AREA] >= 0.15 * max(1, stats[1:, cv2.CC_STAT_AREA].max())]
                if comps:
                    total = sum(a for a, _ in comps)
                    cx = sum(a * x for a, x in comps) / float(total) / float(w)
                    return max(0.03, min(0.97, float(cx))), "skin-centroid"
        except Exception:
            pass
        return None, "none"

    @staticmethod
    def _placeholder_canvas(src_crop, tw, th, p):
        """把已经缩放到高度 th 的 src_crop（宽 sw）按水平偏移 p 放入目标画布，
        补边区域用最近边缘列复制 + 高斯模糊占位，返回 (PIL canvas, valid_x0, valid_x1)。"""
        sw = src_crop.width
        arr = np.asarray(src_crop).astype(np.uint8)
        canvas = np.zeros((th, tw, 3), dtype=np.uint8)
        valid_x0 = max(0, p)
        valid_x1 = min(tw, p + sw)
        sx_start = valid_x0 - p
        sx_end = sx_start + (valid_x1 - valid_x0)
        canvas[:, valid_x0:valid_x1] = arr[:, sx_start:sx_end]
        # 边缘列延展
        if valid_x0 > 0:
            canvas[:, :valid_x0] = arr[:, sx_start:sx_start + 1]
        if valid_x1 < tw:
            canvas[:, valid_x1:] = arr[:, sx_end - 1:sx_end]
        base = Image.fromarray(canvas, mode="RGB")
        blurred = base.filter(ImageFilter.GaussianBlur(radius=max(12, tw // 48)))
        out = np.asarray(base).copy()
        b = np.asarray(blurred)
        if valid_x0 > 0:
            out[:, :valid_x0] = b[:, :valid_x0]
        if valid_x1 < tw:
            out[:, valid_x1:] = b[:, valid_x1:]
        # 接缝处轻微羽化 6px，避免硬直线
        if valid_x0 > 0:
            for k in range(1, 7):
                if valid_x0 - k >= 0 and valid_x0 + k <= tw:
                    alpha = k / 7.0
                    out[:, valid_x0 - k] = (out[:, valid_x0 - k].astype(np.float32) * alpha +
                                            out[:, valid_x0].astype(np.float32) * (1 - alpha)).astype(np.uint8)
        if valid_x1 < tw:
            for k in range(1, 7):
                if valid_x1 + k <= tw:
                    alpha = k / 7.0
                    out[:, valid_x1 + k - 1] = (out[:, valid_x1 + k - 1].astype(np.float32) * alpha +
                                                out[:, valid_x1 - 1].astype(np.float32) * (1 - alpha)).astype(np.uint8)
        return Image.fromarray(out, mode="RGB"), valid_x0, valid_x1

    def run(self, image, target_width, target_height, max_expand_percent, center_x_override,
            center_deadzone, face_confidence, fallback_center):
        tw, th = int(target_width), int(target_height)
        max_pad = int(round(tw * float(max_expand_percent) / 100.0))
        deadzone = float(center_deadzone)
        outs, masks, infos = [], [], []
        any_outpaint = False
        batch = image.shape[0]
        for i in range(batch):
            pil = _tensor_to_pil(image[i])
            W, H = pil.size
            if float(center_x_override) > 0.0:
                cx = float(center_x_override)
                src = "manual"
            else:
                detected, src = self._detect_face_center(pil, face_confidence)
                if detected is None:
                    cx = float(fallback_center)
                    src = f"{src}->fallback"
                else:
                    cx = detected

            # cover 缩放：保证短边填满目标画布
            scale = max(tw / float(W), th / float(H))
            sw = max(tw, int(round(W * scale)))
            sh = max(th, int(round(H * scale)))
            resized = pil.resize((sw, sh), Image.LANCZOS)
            y_off = max(0, (sh - th) // 2)
            resized = resized.crop((0, y_off, sw, y_off + th))

            # 让主体中心对齐画布中心；自动模式下若人脸中心已在 0.5±deadzone（轻微偏头/侧脸），
            # 保持原图中心不动，避免把本来居中的人物平移、截断一侧再补右侧。
            if float(center_x_override) > 0.0:
                align_cx = cx
                dead_note = "manual"
            elif abs(cx - 0.5) <= deadzone:
                align_cx = 0.5
                dead_note = f"deadzone±{deadzone:.2f}"
            else:
                align_cx = cx
                dead_note = f"outside±{deadzone:.2f}"
            p_raw = int(round(tw / 2.0 - align_cx * sw))
            p_min = tw - sw - max_pad
            p_max = max_pad
            p = max(p_min, min(p_max, p_raw))
            # 进一步安全限制：自动居中的水平裁切不超过画布宽度 5%，避免为了“居中”切掉人物/背景主体
            auto_mode = float(center_x_override) <= 0.0
            if auto_mode and sw >= tw:
                max_left_crop = int(round(tw * 0.05))
                p = max(-max_left_crop, min(p, max_left_crop))
            left_pad = max(0, p)
            right_pad = max(0, tw - (p + sw))
            need = (left_pad + right_pad) > 0
            any_outpaint = any_outpaint or need

            canvas, vx0, vx1 = self._placeholder_canvas(resized, tw, th, p)
            mask = np.zeros((th, tw), dtype=np.float32)
            mask[:, :vx0] = 1.0
            mask[:, vx1:] = 1.0

            subject_x_canvas = (p + cx * sw) / float(tw)
            info = (
                f"[图{i + 1}] 源图 {W}x{H} → 画布 {tw}x{th}；检测={src}；主体中心_x={cx:.3f}；基准={dead_note}；"
                f"放置偏移={p}px；左补边={left_pad}px 右补边={right_pad}px（上限{max_pad}px）；"
                f"画布内主体_x={subject_x_canvas:.3f}；需要扩图={'是' if need else '否'}"
            )
            outs.append(_pil_to_tensor(canvas))
            masks.append(torch.from_numpy(mask)[None, ...])
            infos.append(info)

        out_img = torch.cat(outs, dim=0)
        out_mask = torch.cat(masks, dim=0)
        return (out_img, out_mask, bool(any_outpaint), "\n".join(infos))


class PE_DepthGrade:
    """基于深度图的轻量后期：背景双层高斯虚化 + 高光柔化 + 去黄提亮 + 轻微氛围调色。

    所有强度 0 = 完全关闭，100 = 与 2026-12-23 原版后处理一致；默认给较克制的中低强度，
    保留原图光影方向和背景内容，不做生成式重绘。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "depth": ("IMAGE",),
                "bokeh_strength": ("FLOAT", {"default": 45.0, "min": 0.0, "max": 100.0, "step": 1.0}),
                "glow_strength": ("FLOAT", {"default": 30.0, "min": 0.0, "max": 100.0, "step": 1.0}),
                "whiten_strength": ("FLOAT", {"default": 40.0, "min": 0.0, "max": 100.0, "step": 1.0}),
                "vignette_strength": ("FLOAT", {"default": 25.0, "min": 0.0, "max": 100.0, "step": 1.0}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("调色虚化图像",)
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _smoothstep(edge0, edge1, x):
        t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    @staticmethod
    def _gauss(arr, radius):
        if radius <= 0.05:
            return arr
        im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
        im = im.filter(ImageFilter.GaussianBlur(float(radius)))
        return np.asarray(im).astype(np.float32) / 255.0

    def run(self, image, depth, bokeh_strength, glow_strength, whiten_strength, vignette_strength):
        outs = []
        bs = float(bokeh_strength) / 100.0
        gs = float(glow_strength) / 100.0
        ws = float(whiten_strength) / 100.0
        vs = float(vignette_strength) / 100.0
        for i in range(image.shape[0]):
            src = image[i].detach().cpu().numpy()
            if src.shape[-1] > 3:
                src = src[..., :3]
            img = np.clip(src, 0, 1).astype(np.float32)
            H, W = img.shape[:2]
            d_t = depth[min(i, depth.shape[0] - 1)].detach().cpu().numpy()
            if d_t.ndim == 3:
                d_t = d_t[..., :3].mean(axis=-1)
            d_im = Image.fromarray((np.clip(d_t, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
            d = np.asarray(d_im).astype(np.float32) / 255.0
            d_s = np.asarray(
                Image.fromarray((d * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))
            ).astype(np.float32) / 255.0
            w_bg = 1.0 - self._smoothstep(0.38, 0.80, d_s)

            out = img.copy()
            if bs > 0.01:
                blur1 = self._gauss(img, max(0.5, 7.0 * bs))
                blur2 = self._gauss(img, max(0.5, 14.0 * bs))
                lum = 0.299 * blur1[..., 0] + 0.587 * blur1[..., 1] + 0.114 * blur1[..., 2]
                hi = np.clip((lum - 0.55) / 0.45, 0, 1)[..., None]
                blur1_b = blur1 + 0.18 * hi * blur1
                blur2_b = blur2 + 0.10 * hi * blur2
                bg = 0.65 * blur1_b + 0.35 * blur2_b
                w = w_bg[..., None]
                out = img * (1 - w) + bg * w

            if gs > 0.01:
                glow = self._gauss(out, max(0.5, 18.0 * gs))
                lum_g = 0.299 * glow[..., 0] + 0.587 * glow[..., 1] + 0.114 * glow[..., 2]
                gmask = np.clip((lum_g - 0.55) / 0.45, 0, 1)[..., None]
                out = 1.0 - (1.0 - out) * (1.0 - 0.14 * gs * glow * gmask)

            if ws > 0.01:
                out[..., 0] *= 1.0 - 0.008 * ws
                out[..., 1] *= 1.0 + 0.006 * ws
                out[..., 2] *= 1.0 + 0.034 * ws
                out = np.clip(out, 0, 1) ** (1.0 - 0.035 * ws)
                contrast = 1.0 + 0.045 * ws
                out = (out - 0.5) * contrast + 0.5
                lum = (0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2])[..., None]
                sat = 1.0 + 0.06 * ws
                out = lum + (out - lum) * sat
                lum2 = (0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2])[..., None]
                hmask = np.clip((lum2 - 0.72) / 0.28, 0, 1)
                tint = np.array([1.0, 0.955, 0.975], dtype=np.float32)
                out = out * (1 - 0.05 * ws * hmask) + (out * tint) * (0.05 * ws * hmask)

            if vs > 0.01:
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                nx = (xx / max(1, W - 1) - 0.5) * 2
                ny = (yy / max(1, H - 1) - 0.5) * 2
                r2 = nx * nx * 0.55 + ny * ny * 0.45
                vig = 1.0 - 0.055 * vs * np.clip(r2, 0, 1)
                out *= vig[..., None]

            outs.append(torch.from_numpy(np.clip(out, 0, 1).astype(np.float32))[None, ...])
        return (torch.cat(outs, dim=0),)


class PE_CompareReport:
    """比较参考图与最终图的结构相似度/平均差异，输出文本报告和是否通过。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image_a": ("IMAGE",),
                "image_b": ("IMAGE",),
                "min_ssim": ("FLOAT", {"default": 0.50, "min": 0.0, "max": 1.0, "step": 0.01}),
                "max_mean_diff": ("FLOAT", {"default": 0.18, "min": 0.0, "max": 1.0, "step": 0.01}),
            }
        }

    RETURN_TYPES = ("STRING", "BOOLEAN")
    RETURN_NAMES = ("质检报告", "通过")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    def run(self, image_a, image_b, min_ssim, max_mean_diff):
        pa = _tensor_to_pil(image_a[0])
        pb = _tensor_to_pil(image_b[0])
        pb_orig_size = pb.size
        pb = pb.resize(pa.size, Image.LANCZOS)
        a = np.asarray(pa).astype(np.float32) / 255.0
        b = np.asarray(pb).astype(np.float32) / 255.0
        diff = np.abs(a - b)
        mean_diff = float(diff.mean())
        mse = float(np.mean((a - b) ** 2))
        psnr = 99.0 if mse < 1e-12 else float(10.0 * math.log10(1.0 / mse))
        try:
            from skimage.metrics import structural_similarity as ssim_fn
            ga = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
            gb = 0.299 * b[..., 0] + 0.587 * b[..., 1] + 0.114 * b[..., 2]
            ssim = float(ssim_fn(ga, gb, data_range=1.0))
        except Exception:
            ga = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
            gb = 0.299 * b[..., 0] + 0.587 * b[..., 1] + 0.114 * b[..., 2]
            ssim = float(np.corrcoef(ga.ravel(), gb.ravel())[0, 1])
        la = float(a.mean())
        lb = float(b.mean())

        def _hf_std(gray):
            if gray.shape[0] < 3 or gray.shape[1] < 3:
                return 0.0
            lap = (4.0 * gray[1:-1, 1:-1] - gray[:-2, 1:-1] - gray[2:, 1:-1]
                   - gray[1:-1, :-2] - gray[1:-1, 2:])
            return float(lap.std())

        hf_a = _hf_std(ga)
        hf_b = _hf_std(gb)
        detail_ratio = hf_b / max(hf_a, 1e-6)
        passed = bool(ssim >= float(min_ssim) and mean_diff <= float(max_mean_diff))
        report = (
            "【PE 精修保真质检】\n"
            f"参考图尺寸: {pa.size[0]}x{pa.size[1]}；输出尺寸: {pb_orig_size[0]}x{pb_orig_size[1]}（比对时缩到参考尺寸）\n"
            f"SSIM: {ssim:.4f}（阈值 ≥ {float(min_ssim):.2f}）\n"
            f"平均绝对差异: {mean_diff:.4f}（阈值 ≤ {float(max_mean_diff):.2f}）\n"
            f"PSNR: {psnr:.2f} dB\n"
            f"平均亮度: 参考 {la:.3f} → 输出 {lb:.3f}\n"
            f"高频细节保留比: {detail_ratio:.2f}（≥0.90 说明发丝/皮肤纹理/服饰细节未明显丢失；<0.75 需重点检查磨皮与发丝）\n"
            f"结论: {'通过（结构变化在阈值内）' if passed else '需人工复核（差异偏大，请检查是否换脸/新增元素/过度重绘）'}\n"
            "说明: 此报告只是自动预警，不替代人工 1:1 检查脸部、手部、发丝、背景边缘与新增元素。"
        )
        return (report, passed)


class PE_ToRGB:
    """安全转换为 3 通道 RGB（Qwen2.1 的 RGBA VAE 解码输出为 4 通道，直接喂 DA3/RealESRGAN 会报错）。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",)}}

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("RGB图像",)
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    def run(self, image):
        img = image
        if img.shape[-1] == 4:
            # Qwen2.1 输出为 RGB+全不透明 alpha；去掉 alpha 即可
            img = img[..., :3]
        elif img.shape[-1] == 1:
            img = img.repeat(1, 1, 1, 3)
        elif img.shape[-1] > 4:
            img = img[..., :3]
        return (img.contiguous().clamp(0.0, 1.0),)


class PE_EyeProtect:
    """用 FaceMesh 眼部轮廓+虹膜区域做羽化蒙版，把原图眼球（瞳孔/虹膜/眼神光/美瞳花纹）保留回精修结果。

    无论人物是否佩戴美瞳都只做“原样保留”，不识别、不替换、不新增眼球装饰；
    找不到人脸时安全直通，不报错。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "original": ("IMAGE",),
                "edited": ("IMAGE",),
                "protect_strength": ("FLOAT", {"default": 90.0, "min": 0.0, "max": 100.0, "step": 1.0,
                                                "tooltip": "原图眼部保留强度%；90=90%原眼+10%精修，建议85~95"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("护眼成片", "护眼信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    def _make_mask(self, rgb):
        try:
            import cv2
            import mediapipe as mp
            mesh = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35
            )
            res = mesh.process(rgb)
            try:
                mesh.close()
            except Exception:
                pass
            if not res.multi_face_landmarks:
                return None, "未检测到人脸"
            H, W = rgb.shape[:2]
            lm = res.multi_face_landmarks[0].landmark
            pts = np.array([[p.x * W, p.y * H] for p in lm], dtype=np.float32)
            mask = np.zeros((H, W), dtype=np.uint8)
            left_eye = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
            right_eye = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
            for idx in (left_eye, right_eye):
                hull = cv2.convexHull(pts[idx].astype(np.int32))
                cv2.fillPoly(mask, [hull], 255)
            # refine_landmarks=True 时 468-477 为左右虹膜额外点
            if len(pts) >= 478:
                for ir in (range(468, 473), range(473, 478)):
                    hull = cv2.convexHull(pts[list(ir)].astype(np.int32))
                    cv2.fillPoly(mask, [hull], 255)
            rad = max(1, int(round(W * 0.0035)))
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1))
            mask = cv2.dilate(mask, kernel)
            sigma = max(1.0, W * 0.0025)
            mask = cv2.GaussianBlur(mask, (0, 0), sigma).astype(np.float32) / 255.0
            return mask, "左右眼轮廓+虹膜区域"
        except Exception as e:
            return None, f"检测异常({type(e).__name__})"

    def run(self, original, edited, protect_strength):
        outs, infos = [], []
        ps = max(0.0, min(100.0, float(protect_strength))) / 100.0
        for i in range(edited.shape[0]):
            ed = edited[i].detach().cpu().numpy()
            orig = original[min(i, original.shape[0] - 1)].detach().cpu().numpy()
            if ed.shape[-1] > 3:
                ed = ed[..., :3]
            if orig.shape[-1] > 3:
                orig = orig[..., :3]
            if orig.shape[:2] != ed.shape[:2]:
                out = np.clip(ed, 0, 1).astype(np.float32)
                infos.append(f"[图{i + 1}] 眼部保护跳过：原图/精修尺寸不一致 {orig.shape[:2]} vs {ed.shape[:2]}")
            else:
                rgb8 = (np.clip(orig, 0, 1) * 255.0).astype(np.uint8)
                mask, msg = self._make_mask(rgb8)
                if mask is None:
                    out = np.clip(ed, 0, 1).astype(np.float32)
                    infos.append(f"[图{i + 1}] 眼部保护跳过：{msg}")
                else:
                    m = (mask * ps)[..., None]
                    out = np.clip(ed * (1.0 - m) + np.clip(orig, 0, 1) * m, 0, 1).astype(np.float32)
                    infos.append(
                        f"[图{i + 1}] 眼部保护：{msg}；原眼保留强度={ps * 100:.0f}%；"
                        "瞳孔/虹膜颜色与纹理、眼神光、美瞳花纹全部按原图保留（无美瞳者不新增）"
                    )
            outs.append(torch.from_numpy(out)[None, ...])
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_ReframeCenterCrop:
    """确定性居中裁切：FaceMesh 瞳孔/面部中心检测 + 纯裁切重构 9:16，不扩图、不生成补边。

    经验来源（2026-12-23 单图特感人像后期）：
    - 生成式窄条补边会产生重复毛绒/发丝与竖直接缝，居中优先纯裁切；
    - 人脸检测框中心会被人脸框大小/发型带偏，改用 FaceMesh 双瞳孔中点/鼻尖中心；
    - 保留头顶/帽顶（vertical_anchor 默认 top），避免为居中裁掉头部；
    - 自动居中受 max_crop_percent 限制，超过上限只做最大允许裁切，不产生补边。
    输出: 居中画布 IMAGE、构图决策信息 STRING。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "target_width": ("INT", {"default": 1080, "min": 256, "max": 4096, "step": 32}),
                "target_height": ("INT", {"default": 1920, "min": 256, "max": 4096, "step": 32}),
                "max_crop_percent": ("FLOAT", {"default": 20.0, "min": 0.0, "max": 40.0, "step": 1.0,
                                               "tooltip": "自动居中允许的最大裁切比例%；不足时只裁到上限，不扩图补边"}),
                "center_deadzone": ("FLOAT", {"default": 0.04, "min": 0.0, "max": 0.20, "step": 0.01,
                                               "tooltip": "真实面部中心在 0.5±该值内视为已居中，不再裁切"}),
                "center_x_override": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 1.0, "step": 0.01,
                                                "tooltip": "0=自动检测；0.05~0.95=手动指定人物中心比例"}),
                "face_confidence": ("FLOAT", {"default": 0.40, "min": 0.10, "max": 0.90, "step": 0.05}),
                "fallback_center": ("FLOAT", {"default": 0.50, "min": 0.0, "max": 1.0, "step": 0.01}),
                "vertical_anchor": (["top", "center", "bottom"], {"default": "top"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("居中裁切图像", "构图信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _detect_face_center(im, confidence, fallback):
        rgb = np.asarray(im.convert("RGB"))
        h, w = rgb.shape[:2]
        # 1) FaceMesh：优先双瞳孔中点，其次鼻尖/脸部轮廓中心（避免检测框被发型拉偏）
        try:
            import mediapipe as mp
            mesh = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=3, refine_landmarks=True,
                min_detection_confidence=float(confidence)
            )
            res = mesh.process(rgb)
            try:
                mesh.close()
            except Exception:
                pass
            candidates = []
            if res.multi_face_landmarks:
                for fm in res.multi_face_landmarks:
                    lm = fm.landmark
                    xs = [p.x for p in lm]
                    area = (max(xs) - min(xs))
                    if len(lm) >= 474:
                        cx = 0.5 * (lm[468].x + lm[473].x)
                    elif len(lm) > 263:
                        cx = 0.5 * ((lm[33].x + lm[133].x) * 0.5 + (lm[362].x + lm[263].x) * 0.5)
                    else:
                        cx = lm[1].x
                    candidates.append((area, max(0.02, min(0.98, float(cx)))))
            if candidates:
                candidates.sort(reverse=True)
                return candidates[0][1], "facemesh-双瞳孔中点"
        except Exception:
            pass
        # 2) 旧检测兜底（bbox 中心，可能受发型影响，只在 FaceMesh 失败时使用）
        det_cx, det_src = PE_SmartCenterCanvas._detect_face_center(im, confidence)
        if det_cx is not None:
            return det_cx, f"fallback-{det_src}"
        return float(fallback), "none->fallback"

    def run(self, image, target_width, target_height, max_crop_percent, center_deadzone,
            center_x_override, face_confidence, fallback_center, vertical_anchor):
        tw, th = int(target_width), int(target_height)
        max_crop = max(0.0, min(100.0, float(max_crop_percent))) / 100.0
        deadzone = float(center_deadzone)
        outs, infos = [], []
        for i in range(image.shape[0]):
            pil = _tensor_to_pil(image[i])
            W, H = pil.size
            if float(center_x_override) > 0.0:
                cx, src = float(center_x_override), "manual"
            else:
                cx, src = self._detect_face_center(pil, face_confidence, fallback_center)
            if abs(cx - 0.5) <= deadzone:
                align_cx = 0.5
                mode_note = f"deadzone±{deadzone:.2f} 视为已居中"
            else:
                align_cx = cx
                mode_note = f"自动居中（检测中心{cx:.3f}）"
            # 目标比例下不放大原图的最大裁切窗口（cover 裁切到目标比例，不扩图）
            target_ratio = tw / float(th)
            if W / float(H) > target_ratio:
                cw_base = float(W)
                ch_base = W / target_ratio
            else:
                ch_base = float(H)
                cw_base = H * target_ratio
            cw_base = min(cw_base, float(W))
            ch_base = min(ch_base, float(H))
            # 若需要把 align_cx 放到画布中心，最大可居中窗口宽度 = 2*min(cx,1-cx)*W
            cw_center_limit = 2.0 * min(max(align_cx, 1e-4), max(1.0 - align_cx, 1e-4)) * W
            cw = min(cw_base, cw_center_limit)
            cw_min = cw_base * (1.0 - max_crop)
            if cw < cw_min:
                cw = cw_min
            cw = max(32.0, min(cw, float(W)))
            ch = min(float(H), cw / target_ratio)
            if ch > H:
                ch = float(H)
                cw = min(float(W), ch * target_ratio)
            x0 = align_cx * W - cw / 2.0
            x0 = max(0.0, min(x0, W - cw))
            if vertical_anchor == "bottom":
                y0 = max(0.0, H - ch)
            elif vertical_anchor == "center":
                y0 = max(0.0, (H - ch) / 2.0)
            else:
                y0 = 0.0
            crop_w = max(16, int(round(cw)))
            crop_h = max(16, int(round(ch)))
            x0i, y0i = int(round(x0)), int(round(y0))
            x0i = max(0, min(x0i, W - crop_w))
            y0i = max(0, min(y0i, H - crop_h))
            crop = pil.crop((x0i, y0i, x0i + crop_w, y0i + crop_h))
            out = crop.resize((tw, th), Image.LANCZOS)
            subject_x_out = (cx * W - x0i) / max(1.0, float(crop_w))
            crop_percent = (1.0 - crop_w / float(W)) * 100.0
            info = (
                f"[图{i+1}] 源图 {W}x{H} → 输出 {tw}x{th}；检测={src}；主体_x={cx:.3f}；{mode_note}；"
                f"裁切窗口 x={x0i}..{x0i+crop_w} y={y0i}..{y0i+crop_h}（{crop_w}x{crop_h}，"
                f"锚点={vertical_anchor}，宽度裁切≈{crop_percent:.1f}%）；输出主体_x={subject_x_out:.3f}；纯裁切无补边"
            )
            outs.append(_pil_to_tensor(out))
            infos.append(info)
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_NaturalPorcelainSkin:
    """非生成式自然瓷感肤色：皮肤蒙版内做轻量 LAB 提亮去黄，零磨皮、零重绘。

    经验来源（2026-12-23 调研与实测）：
    - 瓷感不等于无瑕磨皮；不做任何模糊/重绘，只逐像素微调 L/a/b，高频皮肤纹理原样保留；
    - 用 SelfieSegmentation + FaceMesh 脸部轮廓 + YCrCb/HSV 阈值生成皮肤蒙版，排除眼睛、嘴唇、
      眉毛暗部、头发与白色毛绒/浅色衣物；
    - 眼睛、头发、服饰、背景不经过本节点生成式处理；找不到人脸/人体时安全直通并输出提示。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "brighten": ("FLOAT", {"default": 3.8, "min": 0.0, "max": 12.0, "step": 0.1,
                                       "tooltip": "LAB L 轻提亮幅度；0=关闭。建议 2.0~6.0，越大越白"}),
                "reduce_yellow": ("FLOAT", {"default": 2.4, "min": -5.0, "max": 8.0, "step": 0.1,
                                            "tooltip": "LAB b 去黄幅度；0=关闭。建议 1.5~4.0"}),
                "reduce_red": ("FLOAT", {"default": 0.6, "min": -5.0, "max": 5.0, "step": 0.1,
                                         "tooltip": "LAB a 降红幅度；0=关闭。建议 0~1.5"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("自然瓷感图像", "肤色处理信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _build_skin_mask(arr):
        import cv2
        import mediapipe as mp
        H, W = arr.shape[:2]
        bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        person = np.ones((H, W), dtype=np.uint8)
        try:
            seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
            res = seg.process(bgr)
            try:
                seg.close()
            except Exception:
                pass
            person = (res.segmentation_mask > 0.45).astype(np.uint8)
        except Exception:
            person = np.ones((H, W), dtype=np.uint8)
        face_oval = np.zeros((H, W), dtype=np.uint8)
        lips = np.zeros((H, W), dtype=np.uint8)
        eyes = np.zeros((H, W), dtype=np.uint8)
        has_face = False
        try:
            fm = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35
            )
            fr = fm.process(bgr)
            try:
                fm.close()
            except Exception:
                pass
            if fr.multi_face_landmarks:
                has_face = True
                lm = fr.multi_face_landmarks[0].landmark
                oval_idx = sorted({j for edge in mp.solutions.face_mesh.FACEMESH_FACE_OVAL for j in edge})
                pts = np.array([[int(lm[j].x * W), int(lm[j].y * H)] for j in oval_idx], np.int32)
                cv2.fillConvexPoly(face_oval, pts, 1)
                lip_idx = sorted({j for edge in mp.solutions.face_mesh.FACEMESH_LIPS for j in edge})
                lp = np.array([[int(lm[j].x * W), int(lm[j].y * H)] for j in lip_idx], np.int32)
                cv2.fillConvexPoly(lips, lp, 1)
                for edge_set in (mp.solutions.face_mesh.FACEMESH_LEFT_EYE,
                                 mp.solutions.face_mesh.FACEMESH_RIGHT_EYE):
                    idxs = sorted({j for edge in edge_set for j in edge})
                    ep = np.array([[int(lm[j].x * W), int(lm[j].y * H)] for j in idxs], np.int32)
                    cv2.fillConvexPoly(eyes, ep, 1)
                eyes = cv2.dilate(eyes, np.ones((9, 9), np.uint8))
        except Exception:
            pass
        ycrcb = cv2.cvtColor(arr, cv2.COLOR_RGB2YCrCb)
        hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)
        Y = ycrcb[..., 0].astype(np.int16)
        Cr = ycrcb[..., 1].astype(np.int16)
        Cb = ycrcb[..., 2].astype(np.int16)
        S = hsv[..., 1].astype(np.int16)
        skin_col = ((Cr >= 133) & (Cr <= 178) & (Cb >= 75) & (Cb <= 132) &
                    (Y >= 35) & (Y <= 248) & (S >= 22) & (S <= 170)).astype(np.uint8)
        skin = (face_oval | (person & skin_col)) & (1 - eyes) & (1 - lips)
        lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        skin[(face_oval > 0) & (lum < 55)] = 0
        skin[(person > 0) & (face_oval == 0) & (S < 22)] = 0
        skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        return skin, has_face

    def run(self, image, brighten, reduce_yellow, reduce_red):
        outs, infos = [], []
        br = float(brighten)
        dy = float(reduce_yellow)
        dr = float(reduce_red)
        for i in range(image.shape[0]):
            src = image[i].detach().cpu().numpy()
            if src.shape[-1] > 3:
                src = src[..., :3]
            arr8 = (np.clip(src, 0, 1) * 255.0 + 0.5).astype(np.uint8)
            if abs(br) < 1e-4 and abs(dy) < 1e-4 and abs(dr) < 1e-4:
                outs.append(torch.from_numpy(np.clip(src, 0, 1).astype(np.float32))[None, ...])
                infos.append(f"[图{i+1}] 肤色调整全部为 0：直通原图")
                continue
            try:
                import cv2
                skin, has_face = self._build_skin_mask(arr8)
                mask_im = Image.fromarray((skin * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))
                sm = np.asarray(mask_im).astype(np.float32) / 255.0
                # 羽化只在皮肤蒙版内部生效，禁止权重溢出到眼睛/嘴唇/头发/服饰/背景
                sm = sm * skin.astype(np.float32)
                if float(sm.mean()) < 1e-4:
                    out = np.clip(src, 0, 1).astype(np.float32)
                    infos.append(f"[图{i+1}] 未检测到可用皮肤区域：安全直通")
                else:
                    lab = cv2.cvtColor(arr8, cv2.COLOR_RGB2LAB).astype(np.float32)
                    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
                    L_before = float(L[sm > 0.5].mean()) if np.any(sm > 0.5) else float(L.mean())
                    b_before = float(b[sm > 0.5].mean()) if np.any(sm > 0.5) else float(b.mean())
                    t = np.clip((L - 205.0) / 40.0, 0, 1)
                    prot = 1.0 - t * t * (3.0 - 2.0 * t)
                    L2 = np.clip(L + br * sm * prot, 0, 255)
                    a2 = np.clip(a - dr * sm, 0, 255)
                    b2 = np.clip(b - dy * sm, 0, 255)
                    lab2 = np.stack([L2, a2, b2], axis=-1).astype(np.uint8)
                    rgb2 = cv2.cvtColor(lab2, cv2.COLOR_LAB2RGB)
                    out = rgb2.astype(np.float32) / 255.0
                    L_after = float(L2[sm > 0.5].mean()) if np.any(sm > 0.5) else float(L2.mean())
                    b_after = float(b2[sm > 0.5].mean()) if np.any(sm > 0.5) else float(b2.mean())
                    infos.append(
                        f"[图{i+1}] 非生成式自然瓷感：皮肤占比={float(sm.mean())*100:.1f}%；"
                        f"L {L_before:.1f}→{L_after:.1f}，b {b_before:.1f}→{b_after:.1f}；"
                        f"仅皮肤蒙版内逐像素 LAB 微调，无模糊/无磨皮/无重绘；眼睛嘴唇头发服饰背景不改"
                    )
            except Exception as e:
                out = np.clip(src, 0, 1).astype(np.float32)
                infos.append(f"[图{i+1}] 肤色调整异常({type(e).__name__})：安全直通")
            outs.append(torch.from_numpy(np.clip(out, 0, 1).astype(np.float32))[None, ...])
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_CeramicGlowGrade:
    """非生成式高调瓷感美化：整体提亮奶油底 + 奶油柔光 + 皮肤低频提亮去黄增粉 + 高频纹理回叠。

    设计目的：复现用户认可的高明度、粉嫩白里透红的瓷感观感，同时避免生成式全图重绘导致的
    磨皮假面、眼球/眼线重绘、发丝糊黑与服饰纹理丢失。全程不做生成、不做磨皮模糊、不新增内容。
    - 全局：轻曝光提亮 + 柔肩高光保护 + 柔和奶油高光柔光；
    - 皮肤：仅在皮肤蒙版内对低频层提亮、去黄、轻增粉润，原图高频纹理按比例回叠，保留毛孔细绒毛；
    - 眼睛/嘴唇/眉毛/头发/服饰/背景不参与肤色美白；找不到人脸时仅做全局影调，安全直通肤色步骤。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "exposure_ev": ("FLOAT", {"default": 0.35, "min": 0.0, "max": 1.2, "step": 0.05,
                                          "tooltip": "全局曝光提亮(EV)，0=关闭；建议0.25~0.5"}),
                "mid_gamma": ("FLOAT", {"default": 1.12, "min": 0.8, "max": 1.6, "step": 0.02,
                                        "tooltip": "全局中间调提亮gamma；1=关闭；建议1.08~1.18"}),
                "glow_strength": ("FLOAT", {"default": 0.07, "min": 0.0, "max": 0.25, "step": 0.01,
                                            "tooltip": "奶油高光柔光强度；建议0.04~0.10"}),
                "skin_brighten": ("FLOAT", {"default": 8.0, "min": 0.0, "max": 16.0, "step": 0.5,
                                            "tooltip": "皮肤低频LAB L提亮；建议6~11，明显提亮但不死白"}),
                "reduce_yellow": ("FLOAT", {"default": 3.0, "min": -2.0, "max": 8.0, "step": 0.1,
                                            "tooltip": "皮肤去黄(LAB b减小)；建议2.2~3.6"}),
                "rosy": ("FLOAT", {"default": 0.8, "min": -2.0, "max": 3.0, "step": 0.1,
                                   "tooltip": "皮肤粉嫩红润(LAB a增加)，形成白里透红；建议0.4~1.2"}),
                "cheek_rosy": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 3.0, "step": 0.1,
                                         "tooltip": "双颊柔和腮红感补充(a)，仅皮肤内；建议0.5~1.5"}),
                "texture_restore": ("FLOAT", {"default": 1.0, "min": 0.6, "max": 1.3, "step": 0.05,
                                              "tooltip": "原图皮肤高频纹理回叠比例；1=完整保留"}),
            },
            "optional": {
                "auto_exposure": ("BOOLEAN", {"default": False,
                                              "tooltip": "按输入亮度自适应：暗图保留完整提亮，亮图自动降低提亮并保护高光"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("瓷感高调图像", "瓷感调色信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _cheek_mask(arr8, skin_mask):
        import cv2
        import mediapipe as mp
        H, W = arr8.shape[:2]
        mask = np.zeros((H, W), np.float32)
        try:
            fm = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35)
            fr = fm.process(arr8)
            try:
                fm.close()
            except Exception:
                pass
            if fr.multi_face_landmarks:
                lm = fr.multi_face_landmarks[0].landmark
                idx = sorted({j for e in mp.solutions.face_mesh.FACEMESH_FACE_OVAL for j in e})
                xs = [lm[j].x * W for j in idx]
                ys = [lm[j].y * H for j in idx]
                x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
                fw, fh = x1 - x0, y1 - y0
                for cxr, cyr in ((0.27, 0.62), (0.73, 0.62)):
                    cx, cy = int(x0 + fw * cxr), int(y0 + fh * cyr)
                    ax, ay = max(4, int(fw * 0.18)), max(4, int(fh * 0.12))
                    cv2.ellipse(mask, (cx, cy), (ax, ay), 0, 0, 360, 1.0, -1)
                mask = cv2.GaussianBlur(mask, (0, 0), max(3.0, fw * 0.05))
        except Exception:
            pass
        return np.clip(mask, 0.0, 1.0) * skin_mask

    def run(self, image, exposure_ev, mid_gamma, glow_strength, skin_brighten,
            reduce_yellow, rosy, cheek_rosy, texture_restore, auto_exposure=False):
        import cv2
        outs, infos = [], []
        ev = float(exposure_ev)
        gm = float(mid_gamma)
        gs = float(glow_strength)
        br = float(skin_brighten)
        dy = float(reduce_yellow)
        ro = float(rosy)
        cr = float(cheek_rosy)
        tr = float(texture_restore)
        for i in range(image.shape[0]):
            src = image[i].detach().cpu().numpy()
            if src.shape[-1] > 3:
                src = src[..., :3]
            arr8 = (np.clip(src, 0, 1) * 255.0 + 0.5).astype(np.uint8)
            ev_i, gm_i, gs_i, br_i = ev, gm, gs, br
            auto_msg = ""
            try:
                x = np.clip(src, 0, 1).astype(np.float32)
                if auto_exposure:
                    lum0 = 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
                    p50, p90, p95 = [float(v) for v in np.percentile(lum0, [50, 90, 95])]
                    clip_hi = float((x.max(axis=2) >= 0.96).mean())
                    exp_idx = 0.55 * p50 + 0.25 * p90 + 0.20 * p95
                    darkness = float(np.clip((0.70 - exp_idx) / (0.70 - 0.44), 0.0, 1.0))
                    hl_pressure = float(np.clip((p95 - 0.78) / 0.14, 0.0, 1.0))
                    lift = darkness * (1.0 - 0.85 * max(hl_pressure, min(clip_hi / 0.10, 1.0)))
                    ev_i = 0.03 + 0.21 * lift
                    gm_i = 1.0 + 0.08 * lift
                    gs_i = 0.01 + 0.025 * lift
                    br_i = 1.5 + 2.5 * lift
                    auto_msg = (f"亮度自适应：原图P50={p50*100:.0f}% P90={p90*100:.0f}% P95={p95*100:.0f}% "
                                f"高光>=245占比={clip_hi*100:.1f}% → lift={lift:.2f}；")
                # 1) 全局高调奶油底：线性曝光 + 中间调gamma + 柔肩高光，不做全图模糊/重绘
                if ev_i > 1e-4:
                    x = x * (2.0 ** ev_i)
                # 软肩保护高光，避免白毛绒/灯串/脸一起死白
                shoulder = 0.86
                over = np.maximum(x - shoulder, 0.0)
                x = np.minimum(x, shoulder) + (1.0 - shoulder) * (1.0 - np.exp(-over / (1.0 - shoulder)))
                if abs(gm_i - 1.0) > 1e-4:
                    x = 1.0 - np.power(np.clip(1.0 - x, 0.0, 1.0), gm_i)
                # 2) 奶油高光柔光：只让亮部产生轻微光晕，低亮度区不被灰雾吞没
                if gs_i > 1e-4:
                    lum = 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
                    hl = np.clip((lum - 0.58) / 0.42, 0.0, 1.0)
                    sig = max(3.0, min(x.shape[:2]) * 0.012)
                    halo = cv2.GaussianBlur((hl * lum).astype(np.float32), (0, 0), sig)
                    halo = halo / max(float(halo.max()), 1e-5)
                    # 仅按高光轮廓叠一层很轻的柔光，不改结构
                    x = 1.0 - (1.0 - x) * (1.0 - gs_i * halo[..., None])
                    x = np.clip(x, 0.0, 1.0)
                mid8 = (x * 255.0 + 0.5).astype(np.uint8)
                # 3) 皮肤低频瓷感：皮肤蒙版内提亮去黄增粉，高频原纹理回叠
                skin, has_face = PE_NaturalPorcelainSkin._build_skin_mask(mid8)
                sm = np.asarray(Image.fromarray((skin * 255).astype(np.uint8)).filter(
                    ImageFilter.GaussianBlur(7))).astype(np.float32) / 255.0
                sm = sm * skin.astype(np.float32)
                skin_applied = False
                if float(sm.mean()) >= 1e-4 and (abs(br_i) > 1e-4 or abs(dy) > 1e-4 or abs(ro) > 1e-4 or abs(cr) > 1e-4):
                    lab = cv2.cvtColor(mid8, cv2.COLOR_RGB2LAB).astype(np.float32)
                    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
                    L_before = float(L[sm > 0.5].mean()) if np.any(sm > 0.5) else float(L.mean())
                    a_before = float(a[sm > 0.5].mean()) if np.any(sm > 0.5) else float(a.mean())
                    b_before = float(b[sm > 0.5].mean()) if np.any(sm > 0.5) else float(b.mean())
                    # 频率分离：低频承载明暗/肤色，高频保留毛孔、细绒毛、细纹
                    sig_l = max(1.2, min(x.shape[:2]) * 0.0022)
                    L_low = cv2.GaussianBlur(L, (0, 0), sig_l)
                    H = L - L_low
                    # 皮肤低频用柔和gamma提亮：中间调抬得多、高光自然压住，保留鼻梁/额头/脸颊明暗层次
                    skin_g = 1.0 + max(br_i, 0.0) * 0.025
                    L_low2 = 255.0 * np.power(np.clip(L_low / 255.0, 0.0, 1.0), 1.0 / skin_g)
                    L2 = np.clip(L_low2 + H * tr, 0, 255)
                    cheek = self._cheek_mask(mid8, skin) if cr > 1e-4 else 0.0
                    a2 = np.clip(a + ro + cr * cheek, 0, 255)
                    b2 = np.clip(b - dy, 0, 255)
                    # 蒙版内融合；羽化仅向皮肤内部收，不溢出眼唇发丝服饰
                    L_out = L * (1.0 - sm) + L2 * sm
                    a_out = a * (1.0 - sm) + a2 * sm
                    b_out = b * (1.0 - sm) + b2 * sm
                    lab2 = np.stack([L_out, a_out, b_out], axis=-1)
                    rgb2 = cv2.cvtColor(np.clip(lab2, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
                    x = rgb2.astype(np.float32) / 255.0
                    skin_applied = True
                    L_after = float(L2[sm > 0.5].mean()) if np.any(sm > 0.5) else float(L2.mean())
                    a_after = float(a2[sm > 0.5].mean()) if np.any(sm > 0.5) else float(a2.mean())
                    b_after = float(b2[sm > 0.5].mean()) if np.any(sm > 0.5) else float(b2.mean())
                    skin_msg = (f"皮肤占比={float(sm.mean())*100:.1f}%，L {L_before:.1f}→{L_after:.1f}，"
                                f"a {a_before:.1f}→{a_after:.1f}，b {b_before:.1f}→{b_after:.1f}；"
                                f"低频提亮去黄增粉，高频纹理回叠{tr*100:.0f}%，无磨皮模糊/无重绘")
                else:
                    skin_msg = "未检测到可用皮肤或皮肤参数为0：仅全局影调，肤色安全直通"
                if auto_exposure:
                    # 亮图高光软上限：只压缩 94% 以上极亮区，保留层次，防止后续4K/妆容把高光推爆
                    knee, ceil = 0.94, 0.985
                    over_hl = np.maximum(x - knee, 0.0)
                    x = np.where(x > knee, knee + (ceil - knee) * (1.0 - np.exp(-over_hl / (ceil - knee))), x)
                out = np.clip(x, 0, 1).astype(np.float32)
                infos.append(
                    f"[图{i+1}] {auto_msg}高调瓷感：全局EV+{ev_i:.2f}、gamma={gm_i:.2f}、柔光{gs_i*100:.0f}%；{skin_msg}；"
                    f"眼唇眉/头发/服饰/背景不参与肤色步骤，无生成/无新增元素"
                )
            except Exception as e:
                out = np.clip(src, 0, 1).astype(np.float32)
                infos.append(f"[图{i+1}] 瓷感调色异常({type(e).__name__})：安全直通")
            outs.append(torch.from_numpy(out)[None, ...])
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_ReframeCenterCropV2:
    """最小必要裁剪 + 空白边剔除 + 人物尽量居中（9:16 纯裁切，不放大补边）。

    与 v1 的区别：先在目标比例下取“能保留最多原画面”的最大裁切窗，只裁掉
    上下/左右纯白空白边与为了 9:16 必须舍弃的最小边带；在剩余水平/垂直余量内
    尽量把 FaceMesh 双瞳孔中心移到画面中心，不用缩小裁切窗来强行居中。
    可选 left_trim_percent 用于剔除画面左侧明确不想保留的旁人区域（特定图手动）。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "target_width": ("INT", {"default": 1080, "min": 256, "max": 4096, "step": 32}),
                "target_height": ("INT", {"default": 1920, "min": 256, "max": 4096, "step": 32}),
                "trim_blank_borders": ("BOOLEAN", {"default": True}),
                "blank_luma_threshold": ("INT", {"default": 238, "min": 200, "max": 252, "step": 1}),
                "blank_chroma_tolerance": ("INT", {"default": 18, "min": 2, "max": 60, "step": 1}),
                "blank_line_ratio": ("FLOAT", {"default": 0.95, "min": 0.70, "max": 1.0, "step": 0.01}),
                "left_trim_percent": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 50.0, "step": 0.5,
                                                 "tooltip": "特定图可手动裁掉左侧旁人区域（占源图宽度%）；通用默认0"}),
                "center_deadzone": ("FLOAT", {"default": 0.03, "min": 0.0, "max": 0.2, "step": 0.01}),
                "center_x_override": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 1.0, "step": 0.01}),
                "face_confidence": ("FLOAT", {"default": 0.35, "min": 0.1, "max": 0.9, "step": 0.05}),
                "fallback_center": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01}),
                "vertical_anchor": (["top", "center", "bottom"], {"default": "top"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("最大保留居中裁切", "裁切决策信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _trim_blank(arr, luma_th, chroma_tol, line_ratio):
        """只裁掉四周几乎整行/整列纯白且无明显色偏的空白边。"""
        h, w = arr.shape[:2]
        white = ((arr.min(axis=2) >= int(luma_th)) &
                 ((arr.max(axis=2).astype(np.int16) - arr.min(axis=2).astype(np.int16)) <= int(chroma_tol)))
        row_frac = white.mean(axis=1)
        col_frac = white.mean(axis=0)
        top = 0
        while top < h - 1 and row_frac[top] >= line_ratio:
            top += 1
        bottom = h
        while bottom > top + 1 and row_frac[bottom - 1] >= line_ratio:
            bottom -= 1
        left = 0
        while left < w - 1 and col_frac[left] >= line_ratio:
            left += 1
        right = w
        while right > left + 1 and col_frac[right - 1] >= line_ratio:
            right -= 1
        return left, top, right, bottom

    def run(self, image, target_width, target_height, trim_blank_borders, blank_luma_threshold,
            blank_chroma_tolerance, blank_line_ratio, left_trim_percent, center_deadzone,
            center_x_override, face_confidence, fallback_center, vertical_anchor):
        tw, th = int(target_width), int(target_height)
        ratio = tw / float(th)
        outs, infos = [], []
        for i in range(image.shape[0]):
            pil = _tensor_to_pil(image[i])
            W0, H0 = pil.size
            arr = np.asarray(pil.convert("RGB"))
            if trim_blank_borders:
                bl, bt, br, bb = self._trim_blank(arr, blank_luma_threshold, blank_chroma_tolerance, blank_line_ratio)
            else:
                bl, bt, br, bb = 0, 0, W0, H0
            # 安全保护：空白检测不能把内容裁没
            if br - bl < 32 or bb - bt < 32:
                bl, bt, br, bb = 0, 0, W0, H0
            blank_left, blank_top = bl, bt
            blank_right, blank_bottom = W0 - br, H0 - bb
            if float(left_trim_percent) > 0.0:
                manual_left = int(round(W0 * min(50.0, float(left_trim_percent)) / 100.0))
                manual_left = min(br - 32 - bl, manual_left)
                manual_left = max(0, manual_left)
                bl = bl + manual_left
            else:
                manual_left = 0
            content = pil.crop((bl, bt, br, bb))
            W, H = content.size
            # 取能保留最多内容的最大 9:16 窗口
            if W / float(H) > ratio:
                ch = float(H)
                cw = ch * ratio
            else:
                cw = float(W)
                ch = cw / ratio
            cw = max(16.0, min(cw, float(W)))
            ch = max(16.0, min(ch, float(H)))
            # 人物检测：在内容裁切图上用 FaceMesh 双瞳孔中点
            rgb = np.asarray(content)
            cx, src = float(center_x_override), "manual"
            if cx <= 0.0:
                try:
                    import mediapipe as mp
                    fm = mp.solutions.face_mesh.FaceMesh(
                        static_image_mode=True, max_num_faces=2, refine_landmarks=True,
                        min_detection_confidence=float(face_confidence))
                    fr = fm.process(rgb)
                    try:
                        fm.close()
                    except Exception:
                        pass
                    cands = []
                    if fr.multi_face_landmarks:
                        for face in fr.multi_face_landmarks:
                            lm = face.landmark
                            if len(lm) >= 474:
                                c = 0.5 * (lm[468].x + lm[473].x)
                            elif len(lm) > 263:
                                c = 0.5 * ((lm[33].x + lm[133].x) * 0.5 + (lm[362].x + lm[263].x) * 0.5)
                            else:
                                c = lm[1].x
                            xs = [p.x for p in lm]
                            cands.append((max(xs) - min(xs), max(0.02, min(0.98, float(c)))))
                    if cands:
                        cands.sort(reverse=True)
                        cx, src = cands[0][1], "facemesh-双瞳孔中点"
                except Exception:
                    pass
                if cx <= 0.0:
                    cx, src = float(fallback_center), "fallback"
            # 最大窗口在内容内的可移动余量（不缩小窗口 -> 不额外放大人物）
            slack_x = max(0.0, W - cw)
            slack_y = max(0.0, H - ch)
            x0 = cx * W - cw / 2.0
            x0 = max(0.0, min(x0, slack_x))
            if float(center_x_override) <= 0.0 and abs(cx - 0.5) <= float(center_deadzone):
                x0 = slack_x * 0.5
            if vertical_anchor == "bottom":
                y0 = slack_y
            elif vertical_anchor == "center":
                y0 = slack_y * 0.5
            else:
                y0 = 0.0
            x0i, y0i = int(round(x0)), int(round(y0))
            crop_w, crop_h = max(16, int(round(cw))), max(16, int(round(ch)))
            crop_w = min(crop_w, W - x0i)
            crop_h = min(crop_h, H - y0i)
            crop = content.crop((x0i, y0i, x0i + crop_w, y0i + crop_h))
            out = crop.resize((tw, th), Image.LANCZOS)
            out_cx = (cx * W - x0i) / float(crop_w)
            kept = (crop_w * crop_h) / float(W0 * H0) * 100.0
            ox0, oy0 = bl + x0i, bt + y0i
            info = (
                f"[图{i+1}] 源图 {W0}x{H0}；白边剔除 左{blank_left}/上{blank_top}/右{blank_right}/下{blank_bottom}；"
                f"特定手动左裁{manual_left}px；有效内容 {br-bl}x{bb-bt}；最大保留裁切窗 {crop_w}x{crop_h}（源图坐标 x={ox0}..{ox0+crop_w} "
                f"y={oy0}..{oy0+crop_h}，保留原画面≈{kept:.1f}%）；检测={src}；内容中心_x={cx:.3f}；"
                f"输出主体_x={out_cx:.3f}；输出 {tw}x{th}（纯裁切、无补边、无额外缩小裁切）"
            )
            outs.append(_pil_to_tensor(out))
            infos.append(info)
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_DetailGuardBlend:
    """把 RealESRGAN 等细节层仅用于发丝/服饰/背景，人脸五官与皮肤 100% 用保真基础图。

    protected_mask = FaceMesh 脸轮廓（外扩）+ 眼部/唇部 + 人体皮肤阈值区域；
    眼部、双眼皮、睫毛线、虹膜/瞳孔、嘴唇、面部及身体皮肤均不进入细节重建层。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base_image": ("IMAGE",),
                "detail_image": ("IMAGE",),
                "detail_strength": ("FLOAT", {"default": 0.35, "min": 0.0, "max": 1.0, "step": 0.05}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("保真融合图像", "保护信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _protect_mask(rgb):
        import cv2
        import mediapipe as mp
        H0, W0 = rgb.shape[:2]
        # MediaPipe 在 2160×3840 大图上直接检测不稳定（FaceMesh 易漏检导致眼部未受保护）；
        # 统一在最长边≤1024 的工作副本上生成人体/五官保护蒙版，再插值回原尺寸。
        sc = min(1.0, 1024.0 / float(max(H0, W0)))
        if sc < 1.0:
            rgb_w = cv2.resize(rgb, (max(1, int(round(W0 * sc))), max(1, int(round(H0 * sc)))),
                               interpolation=cv2.INTER_AREA)
        else:
            rgb_w = rgb
        H, W = rgb_w.shape[:2]
        mask = np.zeros((H, W), dtype=np.uint8)
        # 脸轮廓 + 五官：整个脸部区域默认禁止细节模型参与
        try:
            fm = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35)
            fr = fm.process(rgb_w)
            try:
                fm.close()
            except Exception:
                pass
            if fr.multi_face_landmarks:
                lm = fr.multi_face_landmarks[0].landmark
                # 注意：直接 sorted(set(edge indices)) 不是顺时针环，fillConvexPoly 会画出错误多边形并漏掉眉眼。
                # 用全部 468 个面部关键点做凸包，完整覆盖额头/眉眼/鼻/唇/下颌，确保整张脸 100% 保护。
                all_pts = np.array([[int(lm[j].x * W), int(lm[j].y * H)] for j in range(len(lm))], np.int32)
                hull = cv2.convexHull(all_pts)
                cv2.fillConvexPoly(mask, hull, 1)
                # 额外保护整块脸部矩形（含眼侧发丝/鬓角/眉尾），避免 RealESRGAN 对贴脸发丝加锐后让眼周结构显得假。
                fx0, fx1 = int(all_pts[:, 0].min()), int(all_pts[:, 0].max())
                fy0, fy1 = int(all_pts[:, 1].min()), int(all_pts[:, 1].max())
                ex, ey = int((fx1 - fx0) * 0.20), int((fy1 - fy0) * 0.12)
                cv2.rectangle(mask, (max(0, fx0 - ex), max(0, fy0 - ey)),
                              (min(W - 1, fx1 + ex), min(H - 1, fy1 + ey)), 1, -1)
                for es in (mp.solutions.face_mesh.FACEMESH_LEFT_EYE,
                           mp.solutions.face_mesh.FACEMESH_RIGHT_EYE,
                           mp.solutions.face_mesh.FACEMESH_LIPS):
                    idxs = sorted({j for e in es for j in e})
                    ep = np.array([[int(lm[j].x * W), int(lm[j].y * H)] for j in idxs], np.int32)
                    cv2.fillConvexPoly(mask, cv2.convexHull(ep), 1)
        except Exception:
            pass
        # 脖子/肩胸/手部等其他真实皮肤也保护，避免被超分磨平
        person = np.ones((H, W), dtype=np.uint8)
        try:
            seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
            sr = seg.process(rgb_w)
            try:
                seg.close()
            except Exception:
                pass
            person = (sr.segmentation_mask > 0.45).astype(np.uint8)
        except Exception:
            pass
        ycrcb = cv2.cvtColor(rgb_w, cv2.COLOR_RGB2YCrCb)
        hsv = cv2.cvtColor(rgb_w, cv2.COLOR_RGB2HSV)
        Y, Cr, Cb = ycrcb[..., 0].astype(np.int16), ycrcb[..., 1].astype(np.int16), ycrcb[..., 2].astype(np.int16)
        S = hsv[..., 1].astype(np.int16)
        skin_col = ((Cr >= 133) & (Cr <= 178) & (Cb >= 75) & (Cb <= 132) &
                    (Y >= 35) & (Y <= 248) & (S >= 22) & (S <= 170)).astype(np.uint8)
        mask = ((mask > 0) | ((person > 0) & (skin_col > 0))).astype(np.uint8)
        rad = max(2, int(round(W * 0.004)))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1))
        mask = cv2.dilate(mask, k)
        mask = cv2.GaussianBlur(mask * 255, (0, 0), max(1.0, W * 0.002)).astype(np.float32) / 255.0
        if (H, W) != (H0, W0):
            mask = cv2.resize(mask, (W0, H0), interpolation=cv2.INTER_LINEAR)
        return np.clip(mask, 0.0, 1.0)

    def run(self, base_image, detail_image, detail_strength):
        ds = max(0.0, min(1.0, float(detail_strength)))
        outs, infos = [], []
        for i in range(base_image.shape[0]):
            b = base_image[i].detach().cpu().numpy()
            d = detail_image[min(i, detail_image.shape[0] - 1)].detach().cpu().numpy()
            if b.shape[-1] > 3:
                b = b[..., :3]
            if d.shape[-1] > 3:
                d = d[..., :3]
            b = np.clip(b, 0, 1).astype(np.float32)
            if d.shape[:2] != b.shape[:2]:
                d_im = Image.fromarray((np.clip(d, 0, 1) * 255).astype(np.uint8)).resize(
                    (b.shape[1], b.shape[0]), Image.LANCZOS)
                d = np.asarray(d_im).astype(np.float32) / 255.0
            rgb8 = (b * 255.0 + 0.5).astype(np.uint8)
            prot = self._protect_mask(rgb8)[..., None]
            out = b * prot + (b * (1.0 - ds) + d * ds) * (1.0 - prot)
            outs.append(torch.from_numpy(np.clip(out, 0, 1).astype(np.float32))[None, ...])
            infos.append(
                f"[图{i+1}] 细节保护融合：人脸/眼/唇/皮肤保护占比={float((prot > 0.5).mean()) * 100:.1f}%；"
                f"保护区域=100%保真基础图（纯Lanczos，无RealESRGAN重建）；"
                f"发丝/服饰/背景细节层强度={ds * 100:.0f}%")
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_FidelityAudit:
    """分区保真质检：不仅看全图，还单独检查眼部重绘/过度锐化与皮肤纹理保留。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "reference": ("IMAGE",),
                "final": ("IMAGE",),
                "min_global_ssim": ("FLOAT", {"default": 0.80, "min": 0.0, "max": 1.0, "step": 0.01}),
                "max_mean_diff": ("FLOAT", {"default": 0.16, "min": 0.0, "max": 1.0, "step": 0.01}),
                "max_eye_hf_ratio": ("FLOAT", {"default": 1.30, "min": 0.8, "max": 2.5, "step": 0.05}),
                "min_skin_texture_ratio": ("FLOAT", {"default": 0.70, "min": 0.3, "max": 1.2, "step": 0.05}),
            }
        }

    RETURN_TYPES = ("STRING", "BOOLEAN")
    RETURN_NAMES = ("分区保真质检报告", "通过")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _hf_std(gray):
        lap = (4.0 * gray[1:-1, 1:-1] - gray[:-2, 1:-1] - gray[2:, 1:-1]
               - gray[1:-1, :-2] - gray[1:-1, 2:])
        return float(lap.std())

    @staticmethod
    def _band_std(gray, sigma=1.5):
        import cv2
        g = gray.astype(np.float32)
        hi = g - cv2.GaussianBlur(g, (0, 0), sigma)
        return float(hi.std())

    def run(self, reference, final, min_global_ssim, max_mean_diff, max_eye_hf_ratio, min_skin_texture_ratio):
        ref_pil = _tensor_to_pil(reference[0])
        fin_pil = _tensor_to_pil(final[0])
        fw, fh = fin_pil.size
        ref_up = ref_pil.resize((fw, fh), Image.LANCZOS)
        a = np.asarray(ref_up).astype(np.float32) / 255.0
        b = np.asarray(fin_pil).astype(np.float32) / 255.0
        diff = np.abs(a - b)
        mean_diff = float(diff.mean())
        mse = float(np.mean((a - b) ** 2))
        psnr = 99.0 if mse < 1e-12 else float(10.0 * math.log10(1.0 / mse))
        ga = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
        gb = 0.299 * b[..., 0] + 0.587 * b[..., 1] + 0.114 * b[..., 2]
        try:
            from skimage.metrics import structural_similarity as ssim_fn
            gssim = float(ssim_fn(ga, gb, data_range=1.0))
        except Exception:
            gssim = float(np.corrcoef(ga.ravel(), gb.ravel())[0, 1])
        eye_ssim = None
        eye_de = None
        eye_hf_ratio = None
        skin_ratio = None
        face_msg = "未检测到人脸：仅执行全局检查，无法判定眼/肤分区"
        import cv2
        import mediapipe as mp
        rgb = np.asarray(ref_pil).astype(np.uint8)
        try:
            fm = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35)
            fr = fm.process(rgb)
            try:
                fm.close()
            except Exception:
                pass
            if fr.multi_face_landmarks:
                lm = fr.multi_face_landmarks[0].landmark
                H0, W0 = rgb.shape[:2]
                sx, sy = fw / float(W0), fh / float(H0)
                pts = np.array([[p.x * W0, p.y * H0] for p in lm], dtype=np.float32)
                face_idx = sorted({j for e in mp.solutions.face_mesh.FACEMESH_FACE_OVAL for j in e})
                fx0, fy0 = pts[face_idx, 0].min(), pts[face_idx, 1].min()
                fx1, fy1 = pts[face_idx, 0].max(), pts[face_idx, 1].max()
                eye_idx = sorted({j for es in (mp.solutions.face_mesh.FACEMESH_LEFT_EYE,
                                               mp.solutions.face_mesh.FACEMESH_RIGHT_EYE) for e in es for j in e})
                ex0, ey0 = pts[eye_idx, 0].min(), pts[eye_idx, 1].min()
                ex1, ey1 = pts[eye_idx, 0].max(), pts[eye_idx, 1].max()
                pad = int(0.08 * (fx1 - fx0))
                # 同时包住眉眼尾部，避免漏掉眼线/睫毛线
                bx0 = int(max(0, (ex0 - pad * 1.4)) * sx)
                by0 = int(max(0, (ey0 - pad * 0.8)) * sy)
                bx1 = int(min(W0, (ex1 + pad * 1.4)) * sx)
                by1 = int(min(H0, (ey1 + pad * 0.8)) * sy)
                bx0, by0 = max(0, bx0), max(0, by0)
                bx1, by1 = min(fw, max(bx0 + 8, bx1)), min(fh, max(by0 + 8, by1))
                ra = ga[by0:by1, bx0:bx1]
                rb = gb[by0:by1, bx0:bx1]
                try:
                    from skimage.metrics import structural_similarity as ssim_fn
                    eye_ssim = float(ssim_fn(ra, rb, data_range=1.0))
                except Exception:
                    eye_ssim = float(np.corrcoef(ra.ravel(), rb.ravel())[0, 1])
                eye_hf_ratio = self._hf_std(rb) / max(self._hf_std(ra), 1e-6)
                # 眼部 Lab 平均色差
                la = cv2.cvtColor(np.asarray(ref_up.crop((bx0, by0, bx1, by1))).astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
                lb = cv2.cvtColor(np.asarray(fin_pil.crop((bx0, by0, bx1, by1))).astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
                eye_de = float(np.mean(np.sqrt(np.sum((la - lb) ** 2, axis=-1))))
                # 双颊皮肤细纹带通能量比
                ratios = []
                for (rx0, rx1) in ((0.16, 0.36), (0.64, 0.84)):
                    cx0 = int((fx0 + (fx1 - fx0) * rx0) * sx)
                    cx1 = int((fx0 + (fx1 - fx0) * rx1) * sx)
                    cy0 = int((fy0 + (fy1 - fy0) * 0.48) * sy)
                    cy1 = int((fy0 + (fy1 - fy0) * 0.68) * sy)
                    if cx1 > cx0 + 8 and cy1 > cy0 + 8:
                        r0 = self._band_std(ga[cy0:cy1, cx0:cx1])
                        r1 = self._band_std(gb[cy0:cy1, cx0:cx1])
                        ratios.append(r1 / max(r0, 1e-6))
                if ratios:
                    skin_ratio = float(np.mean(ratios))
                face_msg = (f"眼部选区 {bx1-bx0}x{by1-by0}px（含眼睑/眼线/睫毛/虹膜）")
        except Exception as e:
            face_msg = f"人脸分区检测异常({type(e).__name__})：仅执行全局检查"
        ok_global = gssim >= float(min_global_ssim) and mean_diff <= float(max_mean_diff)
        ok_eye = True if eye_hf_ratio is None else (0.80 <= eye_hf_ratio <= float(max_eye_hf_ratio))
        ok_skin = True if skin_ratio is None else (float(min_skin_texture_ratio) <= skin_ratio <= 1.35)
        ok_de = True if eye_de is None else eye_de <= 4.0
        passed = bool(ok_global and ok_eye and ok_skin and ok_de)
        lines = [
            "【PE 分区保真质检】",
            face_msg,
            f"全局 SSIM: {gssim:.4f}（阈值≥{min_global_ssim:.2f}）；平均差异: {mean_diff:.4f}（阈值≤{max_mean_diff:.2f}）；PSNR: {psnr:.2f}dB",
            f"平均亮度: {float(a.mean()):.3f}→{float(b.mean()):.3f}",
        ]
        if eye_hf_ratio is not None:
            lines.append(f"眼部细节能量比: {eye_hf_ratio:.2f}（合理 0.80~{max_eye_hf_ratio:.2f}；过高=超分重绘/锐化假眼，过低=眼部被磨平）")
            lines.append(f"眼部 SSIM: {eye_ssim:.4f}；眼部 Lab 平均色差ΔE: {eye_de:.2f}（≤4.0）")
        if skin_ratio is not None:
            lines.append(f"双颊皮肤细纹保留比: {skin_ratio:.2f}（合理 {min_skin_texture_ratio:.2f}~1.35；过高=过度锐化，过低=磨皮过度）")
        lines.append(f"结论: {'通过（全局+眼部分区+皮肤分区均在阈值内）' if passed else '需人工复核（存在分区超阈值）'}")
        lines.append("说明：自动分区指标用于预警，仍建议人工 1:1 复核双眼皮、眼线、虹膜/瞳孔、皮肤细纹、发丝和服饰织纹。")
        return ("\n".join(lines), passed)


class PE_CeramicAudit:
    """v0.8 双目标质检：既检查“明显提亮美白瓷感”的审美提升，也检查眼结构与皮肤纹理未被破坏。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "reference": ("IMAGE",),
                "final": ("IMAGE",),
                "min_global_lift": ("FLOAT", {"default": 0.04, "min": 0.0, "max": 0.3, "step": 0.01}),
                "min_skin_l_lift": ("FLOAT", {"default": 5.0, "min": 0.0, "max": 20.0, "step": 0.5}),
                "min_yellow_reduction": ("FLOAT", {"default": 1.5, "min": 0.0, "max": 8.0, "step": 0.1}),
                "min_skin_texture_ratio": ("FLOAT", {"default": 0.72, "min": 0.3, "max": 1.2, "step": 0.02}),
                "max_eye_chroma_shift": ("FLOAT", {"default": 4.0, "min": 0.0, "max": 20.0, "step": 0.2}),
            },
            "optional": {
                "auto_exposure": ("BOOLEAN", {"default": False,
                                              "tooltip": "按参考图亮度切换质检阈值：亮图不要求提亮，改查亮度稳定与高光溢出"}),
            }
        }

    RETURN_TYPES = ("STRING", "BOOLEAN")
    RETURN_NAMES = ("瓷感双目标质检报告", "通过")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _band_std(g, sigma=1.5):
        import cv2
        hi = g - cv2.GaussianBlur(g, (0, 0), sigma)
        return float(hi.std())

    def run(self, reference, final, min_global_lift, min_skin_l_lift,
            min_yellow_reduction, min_skin_texture_ratio, max_eye_chroma_shift,
            auto_exposure=False):
        import cv2
        import mediapipe as mp
        rp = _tensor_to_pil(reference[0]).convert("RGB")
        fp = _tensor_to_pil(final[0]).convert("RGB")
        # 统一到 720 宽做指标，避免 4K 全图重复检测拖慢；结构对比同尺寸同插值
        Wm = 720
        Hm = int(round(Wm * rp.size[1] / rp.size[0]))
        ra_pil = rp.resize((Wm, Hm), Image.LANCZOS)
        fb_pil = fp.resize((Wm, Hm), Image.LANCZOS)
        ra = np.asarray(ra_pil).astype(np.float32) / 255.0
        fb = np.asarray(fb_pil).astype(np.float32) / 255.0
        ga = 0.299 * ra[..., 0] + 0.587 * ra[..., 1] + 0.114 * ra[..., 2]
        gb = 0.299 * fb[..., 0] + 0.587 * fb[..., 1] + 0.114 * fb[..., 2]
        glob_lift = float(gb.mean() - ga.mean())
        # 参考图亮度画像：用于亮图/暗图分支，防止对本来就很亮的图套用“必须明显提亮”的旧标准
        ref_p50, ref_p95, ref_p99 = [float(v) for v in np.percentile(ga, [50, 95, 99])]
        fin_p99 = float(np.percentile(gb, 99))
        ref_clip = float((ra.max(axis=2) >= 0.96).mean())   # ≥245/255 高光溢出面积占比
        fin_clip = float((fb.max(axis=2) >= 0.96).mean())
        bright_ref = (ref_p50 >= 0.62) or (ref_p95 >= 0.86) or (ref_clip >= 0.06)
        bright_mode = bool(auto_exposure and bright_ref)
        # SSIM 作为辅助参考，不再作为唯一通过标准
        try:
            from skimage.metrics import structural_similarity as ssim_fn
            gssim = float(ssim_fn(ga, gb, data_range=1.0))
        except Exception:
            gssim = float(np.corrcoef(ga.ravel(), gb.ravel())[0, 1]) if np.std(ga) > 1e-6 else 1.0
        eye_hf = None
        eye_chroma = None
        eye_struct = None
        skin_l_before = skin_l_after = skin_tex = None
        yellow_red = None
        skin_cover = None
        face_msg = "未检测到人脸：仅检查全局提亮，肤色/眼部分区无法判定"
        rgb8 = np.asarray(ra_pil).astype(np.uint8)
        try:
            fm = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35)
            fr = fm.process(rgb8)
            try:
                fm.close()
            except Exception:
                pass
            if fr.multi_face_landmarks:
                lm = fr.multi_face_landmarks[0].landmark
                H, W = ra.shape[:2]
                pts = np.array([[p.x * W, p.y * H] for p in lm], np.float32)
                face_idx = sorted({j for e in mp.solutions.face_mesh.FACEMESH_FACE_OVAL for j in e})
                fx0, fy0 = pts[face_idx, 0].min(), pts[face_idx, 1].min()
                fx1, fy1 = pts[face_idx, 0].max(), pts[face_idx, 1].max()
                # 眼部结构/颜色（含上下眼睑、眼线、睫毛、虹膜）
                # 用左右眼凸包多边形替代外接矩形：避免把眼下腮红/鼻梁/面颊皮肤算进“眼部色度偏移”
                def _eye_poly(edge_set, dilate=3):
                    eidx = sorted({j for e in edge_set for j in e})
                    ep = np.array([[int(pts[j, 0]), int(pts[j, 1])] for j in eidx], np.int32)
                    m = np.zeros((H, W), np.uint8)
                    cv2.fillConvexPoly(m, cv2.convexHull(ep), 1)
                    if dilate > 0:
                        m = cv2.dilate(m, np.ones((dilate * 2 + 1, dilate * 2 + 1), np.uint8))
                    return m.astype(bool)
                eye_m = _eye_poly(mp.solutions.face_mesh.FACEMESH_LEFT_EYE, 3) | \
                        _eye_poly(mp.solutions.face_mesh.FACEMESH_RIGHT_EYE, 3)
                ega = 0.299 * ra[..., 0] + 0.587 * ra[..., 1] + 0.114 * ra[..., 2]
                egb = 0.299 * fb[..., 0] + 0.587 * fb[..., 1] + 0.114 * fb[..., 2]
                hpa = ega - cv2.GaussianBlur(ega, (0, 0), 1.3)
                hpb = egb - cv2.GaussianBlur(egb, (0, 0), 1.3)
                eye_hf = float(hpb[eye_m].std() / max(float(hpa[eye_m].std()), 1e-6))
                # 高频结构相关：只比局部结构，不比绝对亮度
                eye_struct = float(np.corrcoef(hpa[eye_m], hpb[eye_m])[0, 1]) if np.std(hpa[eye_m]) > 1e-6 and np.std(hpb[eye_m]) > 1e-6 else 1.0
                la = cv2.cvtColor(ra, cv2.COLOR_RGB2LAB).astype(np.float32)
                lb = cv2.cvtColor(fb, cv2.COLOR_RGB2LAB).astype(np.float32)
                # 只看色度偏移（a/b），亮度随全局提亮合理上升；色度偏移大=虹膜/眼线颜色被改
                eye_chroma = float(np.mean(np.sqrt((la[..., 1] - lb[..., 1]) ** 2 + (la[..., 2] - lb[..., 2]) ** 2)[eye_m]))
                # 皮肤蒙版（按参考图原肤色生成，再套用到同坐标的输出）
                skin, _ = PE_NaturalPorcelainSkin._build_skin_mask(rgb8)
                sm = np.asarray(Image.fromarray((skin * 255).astype(np.uint8)).filter(
                    ImageFilter.GaussianBlur(5))).astype(np.float32) / 255.0
                sm = sm * skin.astype(np.float32)
                skin_cover = float((sm > 0.5).mean())
                if np.count_nonzero(sm > 0.5) > 100:
                    lab_a = cv2.cvtColor(rgb8, cv2.COLOR_RGB2LAB).astype(np.float32)
                    lab_b = cv2.cvtColor(np.asarray(fb_pil).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
                    m = sm > 0.5
                    skin_l_before = float(lab_a[..., 0][m].mean())
                    skin_l_after = float(lab_b[..., 0][m].mean())
                    yellow_red = float(lab_a[..., 2][m].mean() - lab_b[..., 2][m].mean())
                    ratios = []
                    for (rx0, rx1) in ((0.16, 0.36), (0.64, 0.84)):
                        cx0, cx1 = int(fx0 + (fx1 - fx0) * rx0), int(fx0 + (fx1 - fx0) * rx1)
                        cy0, cy1 = int(fy0 + (fy1 - fy0) * 0.48), int(fy0 + (fy1 - fy0) * 0.68)
                        if cx1 > cx0 + 8 and cy1 > cy0 + 8:
                            r0 = self._band_std(ga[cy0:cy1, cx0:cx1], 1.5)
                            r1 = self._band_std(gb[cy0:cy1, cx0:cx1], 1.5)
                            ratios.append(r1 / max(r0, 1e-6))
                    if ratios:
                        skin_tex = float(np.mean(ratios))
                face_msg = f"眼部多边形选区 {int(eye_m.sum())}px（左右眼+眼睑/眼线，膨胀3px）；皮肤蒙版覆盖 {skin_cover*100 if skin_cover else 0:.1f}%"
        except Exception as e:
            face_msg = f"人脸分区检测异常({type(e).__name__})：仅执行全局检查"
        checks = []
        if bright_mode:
            checks.append(("全局亮度稳定", -0.02 <= glob_lift <= 0.035,
                           f"{glob_lift:+.3f}（亮图合理 -0.02~+0.035，禁止继续明显提亮）"))
        else:
            checks.append(("全局提亮", glob_lift >= float(min_global_lift), f"{glob_lift:+.3f}（阈值≥+{min_global_lift:.2f}）"))
        if skin_l_before is not None:
            skin_delta = skin_l_after - skin_l_before
            if bright_mode:
                checks.append(("皮肤亮度稳定", -2.0 <= skin_delta <= 5.0,
                               f"{skin_l_before:.1f}→{skin_l_after:.1f}（{skin_delta:+.1f}，亮图合理 -2~+5）"))
            else:
                checks.append(("皮肤亮度提升", skin_delta >= float(min_skin_l_lift),
                               f"{skin_l_before:.1f}→{skin_l_after:.1f}（{skin_delta:+.1f}，阈值≥+{min_skin_l_lift:.1f}）"))
            checks.append(("皮肤去黄", (yellow_red or 0.0) >= float(min_yellow_reduction),
                           f"b降低 {yellow_red:.1f}（阈值≥{min_yellow_reduction:.1f}）"))
        if auto_exposure:
            clip_inc = fin_clip - ref_clip
            max_inc = 0.02 if bright_mode else 0.06
            checks.append(("高光溢出控制", clip_inc <= max_inc,
                           f"≥245像素 {ref_clip*100:.1f}%→{fin_clip*100:.1f}%（增量{clip_inc*100:+.1f}%，允许≤+{max_inc*100:.0f}%）"))
            p99_cap = 0.985 if bright_mode else 0.995
            checks.append(("高光分位控制", fin_p99 <= p99_cap,
                           f"产出P99={fin_p99:.3f}（允许≤{p99_cap:.3f}，防止高光顶到255）"))
        if skin_tex is not None:
            # v0.9 允许适度重绘+原图高频回叠带来的细节增强，但仍拦截过度磨皮(<0.55)与锐化噪点(>1.55)
            checks.append(("皮肤纹理保留", float(min_skin_texture_ratio) <= skin_tex <= 1.55,
                           f"{skin_tex:.2f}（合理 {min_skin_texture_ratio:.2f}~1.55；<下限=磨皮风险，>上限=噪点/过锐）"))
        if eye_hf is not None:
            # v0.9 为受控重绘，眼睛细节可比原图略清晰，但限制上限防止眼线/虹膜被重绘得过锐虚假
            checks.append(("眼部细节能量", 0.75 <= eye_hf <= 1.65, f"{eye_hf:.2f}（合理 0.75~1.65，过高=重绘锐化，过低=糊眼）"))
        if eye_chroma is not None:
            checks.append(("眼部色度偏移", eye_chroma <= float(max_eye_chroma_shift), f"Δ(a,b)={eye_chroma:.2f}（≤{max_eye_chroma_shift:.1f}）"))
        if eye_struct is not None:
            # v0.9 全图受控重绘后眼周结构相关允许略低，但低于0.82说明眼睛形态可能被明显改动
            checks.append(("眼部高频结构相关", eye_struct >= 0.82, f"{eye_struct:.3f}（≥0.82；过低=眼睛被明显重绘/变形）"))
        passed = all(c[1] for c in checks)
        lines = ["【PE 瓷感双目标质检（自适应亮度 + 细节保护）】", face_msg,
                 (f"亮度模式: {'亮图自适应保护（不强制提亮，严控高光）' if bright_mode else ('自适应常规提亮' if auto_exposure else '固定阈值（旧工作流兼容）')}"),
                 (f"亮度分布: 原图 P50={ref_p50:.3f} P95={ref_p95:.3f} P99={ref_p99:.3f} 高光≥245={ref_clip*100:.1f}% → "
                  f"产出 P99={fin_p99:.3f} 高光≥245={fin_clip*100:.1f}%"),
                 f"全局亮度: {float(ga.mean()):.3f}→{float(gb.mean()):.3f}；全局SSIM(辅助): {gssim:.4f}"]
        for name, ok, val in checks:
            lines.append(f"- {'✓' if ok else '✗'} {name}: {val}")
        ok_msg = "通过（亮图曝光/高光保护与细节达标）" if bright_mode else "通过（审美提升明显且眼部/皮肤/服饰细节未破坏）"
        lines.append(f"结论: {ok_msg if passed else '需复核（有指标未达标）'}")
        lines.append("说明：自动质检仅作预警，仍需在未压缩PNG上按最终观看比例人工复核双眼皮、眼线、虹膜、皮肤微纹理与面料。")
        return ("\n".join(lines), passed)


class PE_ControlledBeautyBlend:
    """受控美化重绘融合：把 Qwen 适度重绘结果与原图底图按比例融合，并回叠原图亮度高频纹理。

    目的：既获得生成式重绘带来的瓷感肤质、妆容洁净度、发丝与面料细节提升，
    又用原图底图锚定身份、五官结构、服饰颜色纹样、背景元素与构图，避免整图换皮/换装。
    - repaint_strength：Qwen 重绘占比（0=纯原图，1=纯重绘；建议 0.60~0.72）；
    - texture_restore：从原图亮度层提取高频细节（毛孔/细绒毛/织纹/发丝）回叠到融合图（0~1）。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base_image": ("IMAGE",),
                "repaint_image": ("IMAGE",),
                "repaint_strength": ("FLOAT", {"default": 0.68, "min": 0.0, "max": 1.0, "step": 0.01,
                                                "tooltip": "Qwen适度重绘占比；建议0.60~0.72，其余保留原图结构"}),
                "texture_restore": ("FLOAT", {"default": 0.35, "min": 0.0, "max": 1.0, "step": 0.02,
                                               "tooltip": "原图亮度高频纹理回叠强度；建议0.25~0.45"}),
                "eye_keep_strength": ("FLOAT", {"default": 0.35, "min": 0.0, "max": 0.7, "step": 0.05,
                                                 "tooltip": "眼周（眼睑/眼线/睫毛/虹膜）额外保留原图比例；建议0.25~0.45，避免眼妆被重绘过锐"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("受控融合图像", "融合信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _eye_mask(arr8):
        """用 FaceMesh 眼圈关键点生成双眼柔和保护蒙版（含眼睑/眼线/睫毛/虹膜）。"""
        import cv2
        import mediapipe as mp
        H, W = arr8.shape[:2]
        mask = np.zeros((H, W), np.float32)
        try:
            fm = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35)
            fr = fm.process(arr8)
            try:
                fm.close()
            except Exception:
                pass
            if fr.multi_face_landmarks:
                lm = fr.multi_face_landmarks[0].landmark
                oval = sorted({j for e in mp.solutions.face_mesh.FACEMESH_FACE_OVAL for j in e})
                xs = [lm[j].x * W for j in oval]
                ys = [lm[j].y * H for j in oval]
                fw = max(xs) - min(xs)
                for key in ("FACEMESH_LEFT_EYE", "FACEMESH_RIGHT_EYE"):
                    ids = sorted({j for e in getattr(mp.solutions.face_mesh, key) for j in e})
                    ex = [lm[j].x * W for j in ids]
                    ey = [lm[j].y * H for j in ids]
                    cx, cy = (min(ex) + max(ex)) * 0.5, (min(ey) + max(ey)) * 0.5
                    ax = max(4, int((max(ex) - min(ex)) * 0.72))
                    ay = max(4, int((max(ey) - min(ey)) * 1.15))
                    cv2.ellipse(mask, (int(cx), int(cy)), (ax, ay), 0, 0, 360, 1.0, -1)
                mask = cv2.GaussianBlur(mask, (0, 0), max(4.0, fw * 0.035))
        except Exception:
            pass
        return np.clip(mask, 0.0, 1.0)

    def run(self, base_image, repaint_image, repaint_strength, texture_restore, eye_keep_strength):
        import cv2
        w = float(repaint_strength)
        tr = float(texture_restore)
        ek = float(eye_keep_strength)
        outs, infos = [], []
        for i in range(base_image.shape[0]):
            base = np.clip(base_image[i].detach().cpu().numpy()[..., :3], 0, 1).astype(np.float32)
            rep = repaint_image[min(i, repaint_image.shape[0] - 1)].detach().cpu().numpy()[..., :3]
            rep = np.clip(rep, 0, 1).astype(np.float32)
            H, W = base.shape[:2]
            if rep.shape[:2] != (H, W):
                rep = cv2.resize(rep, (W, H), interpolation=cv2.INTER_LANCZOS4)
            b8 = (base * 255.0 + 0.5).astype(np.uint8)
            eye = self._eye_mask(b8) if ek > 1e-4 else np.zeros((H, W), np.float32)
            # 眼周降低 Qwen 占比，让原始眼球/眼睑/眼线形态更自然地保留下来
            w_map = w * (1.0 - ek * eye)
            blend = base * (1.0 - w_map[..., None]) + rep * w_map[..., None]
            if tr > 1e-4:
                lab_b = cv2.cvtColor(b8, cv2.COLOR_RGB2LAB).astype(np.float32)
                Lb = lab_b[..., 0]
                sig = max(1.2, min(H, W) * 0.0014)
                L_low = cv2.GaussianBlur(Lb, (0, 0), sig)
                hf = np.clip(Lb - L_low, -18.0, 18.0)
                o8 = (np.clip(blend, 0, 1) * 255.0 + 0.5).astype(np.uint8)
                lab_o = cv2.cvtColor(o8, cv2.COLOR_RGB2LAB).astype(np.float32)
                lab_o[..., 0] = np.clip(lab_o[..., 0] + hf * tr * (1.0 - 0.5 * eye), 0, 255)
                blend = cv2.cvtColor(lab_o.astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32) / 255.0
            diff = float(np.abs(blend - base).mean() * 100.0)
            outs.append(torch.from_numpy(np.clip(blend, 0, 1).astype(np.float32))[None, ...])
            infos.append(
                f"[图{i+1}] 受控融合：Qwen重绘{w*100:.0f}% + 原图底图{(1-w)*100:.0f}%；"
                f"眼周额外保留原图{ek*100:.0f}%（覆盖{float(eye.mean()*100):.1f}%）；"
                f"原图亮度高频回叠{tr*100:.0f}%；相对原图平均差异{diff:.2f}%（仅作参考）"
            )
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_BackgroundBokeh:
    """真实单反浅景深背景虚化：只用本地 MediaPipe 人像分割保护主体，背景做多半径高斯散景 + 高光柔和化。

    不新增灯珠/光斑/景物，不改变背景内容与颜色，只把已有背景与高光柔化。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "bokeh_strength": ("FLOAT", {"default": 55.0, "min": 0.0, "max": 100.0, "step": 1.0,
                                              "tooltip": "背景虚化强度；建议45~65"}),
                "edge_feather": ("FLOAT", {"default": 3.0, "min": 0.0, "max": 12.0, "step": 0.5,
                                            "tooltip": "主体边缘羽化像素；建议2~5"}),
                "highlight_boost": ("FLOAT", {"default": 0.15, "min": 0.0, "max": 0.5, "step": 0.01,
                                               "tooltip": "背景原有高光柔和放大；建议0.10~0.20"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("背景虚化图像", "虚化信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _gauss(arr, radius):
        import cv2
        if radius <= 0.05:
            return arr
        return cv2.GaussianBlur(arr.astype(np.float32), (0, 0), float(radius))

    @staticmethod
    def _subject_mask(arr8):
        import mediapipe as mp
        H, W = arr8.shape[:2]
        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        res = seg.process(arr8)
        try:
            seg.close()
        except Exception:
            pass
        m = res.segmentation_mask.astype(np.float32)
        if m.shape[:2] != (H, W):
            m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        return np.clip(m, 0.0, 1.0)

    def run(self, image, bokeh_strength, edge_feather, highlight_boost):
        import cv2
        bs = float(bokeh_strength) / 100.0
        ef = float(edge_feather)
        hb = float(highlight_boost)
        outs, infos = [], []
        for i in range(image.shape[0]):
            img = np.clip(image[i].detach().cpu().numpy()[..., :3], 0, 1).astype(np.float32)
            H, W = img.shape[:2]
            arr8 = (img * 255.0 + 0.5).astype(np.uint8)
            try:
                subj = self._subject_mask(arr8)
                # 只把明确属于背景的区域推入虚化：主体概率高（头发/服饰/脸）严格保护
                t = np.clip((subj - 0.30) / (0.72 - 0.30), 0.0, 1.0)
                subj_s = t * t * (3.0 - 2.0 * t)
                if ef > 0.05:
                    subj_s = self._gauss(subj_s, ef)
                w_bg = np.clip(1.0 - subj_s, 0.0, 1.0)
                if bs > 0.01:
                    b1 = self._gauss(img, max(0.8, 8.0 * bs))
                    b2 = self._gauss(img, max(1.2, 16.0 * bs))
                    if hb > 1e-4:
                        lum = 0.299 * b1[..., 0] + 0.587 * b1[..., 1] + 0.114 * b1[..., 2]
                        hi = np.clip((lum - 0.52) / 0.48, 0.0, 1.0)[..., None]
                        b1 = b1 + hb * hi * b1
                        b2 = b2 + 0.6 * hb * hi * b2
                    bg = 0.65 * b1 + 0.35 * b2
                    out = img * (1.0 - w_bg[..., None]) + np.clip(bg, 0, 1) * w_bg[..., None]
                else:
                    out = img
                bg_ratio = float(w_bg.mean() * 100.0)
                infos.append(
                    f"[图{i+1}] 单反背景虚化：强度{bs*100:.0f}%，主体保护分割（背景占比{bg_ratio:.1f}%），"
                    f"多半径高斯散景+原有高光柔和{hb*100:.0f}%；不新增任何景物/灯珠"
                )
            except Exception as e:
                out = img
                infos.append(f"[图{i+1}] 背景虚化异常({type(e).__name__})：安全直通原图")
            outs.append(torch.from_numpy(np.clip(out, 0, 1).astype(np.float32))[None, ...])
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_AtmosphereMakeup:
    """氛围感妆容层（非生成式、可切换预设）：仅通过软蒙版叠加水光高光、眼下粉晕与唇部水光。

    - 预设「清冷瓷感」：完全直通，不叠加任何妆容层（v0.9 基线风格安全开关）；
    - 预设「瓷感水光氛围妆」：在瓷感底上叠加局部湿润高光（鼻梁/鼻尖/卧蚕/眼头/唇峰/苹果肌高点）、
      眼下牛奶粉腮红与鼻尖微粉、珊瑚蜜桃水光唇；不改变五官/眼型/虹膜/脸型/服饰/背景，不磨皮。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "preset": (["清冷瓷感", "瓷感水光氛围妆"], {"default": "清冷瓷感",
                    "tooltip": "两种预设：清冷瓷感=直通不叠加；瓷感水光氛围妆=叠加局部水光/眼下粉晕/水光唇"}),
                "dewy_strength": ("FLOAT", {"default": 0.65, "min": 0.0, "max": 1.0, "step": 0.05,
                                            "tooltip": "局部水光高光强度（仅氛围妆预设生效）；建议0.55~0.8"}),
                "blush_strength": ("FLOAT", {"default": 0.55, "min": 0.0, "max": 1.0, "step": 0.05,
                                             "tooltip": "眼下牛奶粉腮红+鼻尖微粉强度；建议0.45~0.75"}),
                "lip_gloss_strength": ("FLOAT", {"default": 0.60, "min": 0.0, "max": 1.0, "step": 0.05,
                                                 "tooltip": "珊瑚蜜桃水光唇强度；建议0.45~0.8"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("妆容层输出图像", "妆容层信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _masks(rgb8):
        import cv2
        import mediapipe as mp
        H0, W0 = rgb8.shape[:2]
        sc = min(1.0, 1024.0 / float(max(H0, W0)))
        if sc < 1.0:
            sw, sh = max(1, int(round(W0 * sc))), max(1, int(round(H0 * sc)))
            small = cv2.resize(rgb8, (sw, sh), interpolation=cv2.INTER_AREA)
        else:
            sw, sh = W0, H0
            small = rgb8
        H, W = small.shape[:2]
        zeros = np.zeros((H, W), np.float32)
        out = {"ok": False, "shape": (H0, W0)}
        try:
            fm = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                min_detection_confidence=0.35)
            fr = fm.process(small)
            try:
                fm.close()
            except Exception:
                pass
            if not fr.multi_face_landmarks:
                return out
            lm = fr.multi_face_landmarks[0].landmark
            pts = np.array([[lm[j].x * W, lm[j].y * H] for j in range(len(lm))], np.float32)
            all_i = pts.astype(np.int32)
            fx0, fy0 = float(pts[:, 0].min()), float(pts[:, 1].min())
            fx1, fy1 = float(pts[:, 0].max()), float(pts[:, 1].max())
            fw, fh = fx1 - fx0, fy1 - fy0
            face = np.zeros((H, W), np.uint8)
            cv2.fillConvexPoly(face, cv2.convexHull(all_i), 1)
            face = face.astype(np.float32)

            def poly(edge_set, dilate=0):
                idxs = sorted({j for e in edge_set for j in e})
                ep = np.array([[int(lm[j].x * W), int(lm[j].y * H)] for j in idxs], np.int32)
                m = np.zeros((H, W), np.uint8)
                cv2.fillConvexPoly(m, cv2.convexHull(ep), 1)
                if dilate > 0:
                    m = cv2.dilate(m, np.ones((dilate, dilate), np.uint8))
                return m.astype(np.float32)

            eye_l = poly(mp.solutions.face_mesh.FACEMESH_LEFT_EYE)
            eye_r = poly(mp.solutions.face_mesh.FACEMESH_RIGHT_EYE)
            eye_all = np.clip(eye_l + eye_r, 0, 1)
            lips = poly(mp.solutions.face_mesh.FACEMESH_LIPS)
            # 皮肤阈值（仅用于面内腮红/高光软约束，不改变肤色整体）
            ycrcb = cv2.cvtColor(small, cv2.COLOR_RGB2YCrCb)
            hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
            Y, Cr, Cb = ycrcb[..., 0].astype(np.int16), ycrcb[..., 1].astype(np.int16), ycrcb[..., 2].astype(np.int16)
            S = hsv[..., 1].astype(np.int16)
            skin_col = ((Cr >= 128) & (Cr <= 182) & (Cb >= 70) & (Cb <= 138) &
                        (Y >= 35) & (Y <= 252) & (S >= 12) & (S <= 185)).astype(np.float32)
            safe = face * (1.0 - eye_all) * (1.0 - lips) * np.clip(skin_col, 0, 1)
            safe = cv2.GaussianBlur(safe, (0, 0), max(1.0, fw * 0.006))

            # 1) 眼下苹果肌牛奶粉腮红 + 鼻尖微粉
            blush = np.zeros((H, W), np.float32)
            ex_l = np.array([[pts[j, 0], pts[j, 1]] for j in (33, 133, 159, 145)])
            ex_r = np.array([[pts[j, 0], pts[j, 1]] for j in (362, 263, 386, 374)])
            for ex in (ex_l, ex_r):
                cx, cy = float(ex[:, 0].mean()), float(ex[:, 1].mean())
                ew = float(ex[:, 0].max() - ex[:, 0].min())
                eh = float(ex[:, 1].max() - ex[:, 1].min())
                # 眼下到苹果肌横向晕染，位置偏高（微醺感）
                cv2.ellipse(blush, (int(cx), int(cy + eh * 1.15)),
                            (max(4, int(ew * 1.15)), max(4, int(fh * 0.105))),
                            0, 0, 360, 1.0, -1)
            cv2.ellipse(blush, (int(fx0 + fw * 0.50), int(fy0 + fh * 0.60)),
                        (max(4, int(fw * 0.26)), max(4, int(fh * 0.045))), 0, 0, 360, 0.55, -1)
            blush = cv2.GaussianBlur(blush, (0, 0), max(1.5, fw * 0.040))
            nose_c = pts[4] if len(pts) > 4 else pts[1]
            nose_tip = np.zeros((H, W), np.float32)
            cv2.ellipse(nose_tip, (int(nose_c[0]), int(nose_c[1] + fh * 0.005)),
                        (max(3, int(fw * 0.048)), max(3, int(fh * 0.028))), 0, 0, 360, 1.0, -1)
            nose_tip = cv2.GaussianBlur(nose_tip, (0, 0), max(1.0, fw * 0.025))
            blush = np.clip(blush * safe, 0, 1)
            nose_tip = np.clip(nose_tip * safe, 0, 1)

            # 2) 局部湿润高光：鼻梁细带/鼻尖/卧蚕中段/眼头/唇峰/苹果肌高点
            hl = np.zeros((H, W), np.float32)
            bridge_top = pts[168] if len(pts) > 168 else pts[6]
            tip = pts[4] if len(pts) > 4 else pts[1]
            cv2.line(hl, (int(bridge_top[0]), int(bridge_top[1])), (int(tip[0]), int(tip[1])),
                     1.0, max(2, int(fw * 0.018)), lineType=cv2.LINE_AA)
            cv2.ellipse(hl, (int(tip[0]), int(tip[1])),
                        (max(3, int(fw * 0.030)), max(3, int(fh * 0.020))), 0, 0, 360, 0.9, -1)
            for ex, eye_idx in ((ex_l, (33, 133)), (ex_r, (362, 263))):
                cx, cy = float(ex[:, 0].mean()), float(ex[:, 1].mean())
                ew = float(ex[:, 0].max() - ex[:, 0].min())
                eh = float(ex[:, 1].max() - ex[:, 1].min())
                # 卧蚕中段轻提亮
                cv2.ellipse(hl, (int(cx), int(cy + eh * 1.00)),
                            (max(3, int(ew * 0.42)), max(2, int(fh * 0.018))), 0, 0, 360, 0.65, -1)
            # 眼头小提亮
            for j in (133, 362):
                cv2.circle(hl, (int(pts[j, 0]), int(pts[j, 1])), max(2, int(fw * 0.018)), 0.55, -1, lineType=cv2.LINE_AA)
            # 唇峰与人中轻提亮
            cupid = pts[0]
            cv2.ellipse(hl, (int(cupid[0]), int(cupid[1])),
                        (max(3, int(fw * 0.035)), max(2, int(fh * 0.012))), 0, 0, 360, 0.7, -1)
            # 苹果肌高点（轻）
            for cxr in (0.22, 0.78):
                cv2.ellipse(hl, (int(fx0 + fw * cxr), int(fy0 + fh * 0.50)),
                            (max(3, int(fw * 0.07)), max(3, int(fh * 0.045))), 0, 0, 360, 0.45, -1)
            hl = cv2.GaussianBlur(hl, (0, 0), max(1.2, fw * 0.020))
            hl = np.clip(hl * face * (1.0 - eye_all * 0.85) * (1.0 - lips * 0.5), 0, 1)

            # 3) 唇部水光蒙版
            lip_m = cv2.GaussianBlur(lips, (0, 0), max(0.8, fw * 0.006))
            out.update({"ok": True, "blush": blush, "nose_tip": nose_tip, "highlight": hl,
                        "lips": np.clip(lip_m, 0, 1), "fw": fw})
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"
            return out
        return out

    def run(self, image, preset, dewy_strength, blush_strength, lip_gloss_strength):
        import cv2
        if preset != "瓷感水光氛围妆":
            return (image, "清冷瓷感预设：不叠加氛围妆层（瓷感底直通；如需水光氛围感切换为『瓷感水光氛围妆』）")
        ds = float(dewy_strength); bs = float(blush_strength); lg = float(lip_gloss_strength)
        outs, infos = [], []
        for i in range(image.shape[0]):
            src = image[i].detach().cpu().numpy()[..., :3]
            src = np.clip(src, 0, 1).astype(np.float32)
            arr8 = (src * 255.0 + 0.5).astype(np.uint8)
            H0, W0 = arr8.shape[:2]
            mk = self._masks(arr8)
            if not mk.get("ok"):
                outs.append(torch.from_numpy(src)[None, ...])
                err = mk.get("error")
                if err:
                    infos.append(f"[图{i+1}] 氛围妆蒙版生成异常({err})，安全直通")
                else:
                    infos.append(f"[图{i+1}] 氛围妆：未检测到人脸，安全直通")
                continue
            def up(m):
                return cv2.resize(m.astype(np.float32), (W0, H0), interpolation=cv2.INTER_LINEAR) if m.shape[:2] != (H0, W0) else m
            blush = np.clip(up(mk["blush"]), 0, 1)
            nose = np.clip(up(mk["nose_tip"]), 0, 1)
            hl = np.clip(up(mk["highlight"]), 0, 1)
            lips = np.clip(up(mk["lips"]), 0, 1)
            lab = cv2.cvtColor(arr8, cv2.COLOR_RGB2LAB).astype(np.float32)
            L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
            # 只改颜色/明暗，不做任何模糊、磨皮或结构变形；保留原高频纹理
            L2 = L.copy(); a2 = a.copy(); b2 = b.copy()
            # 腮红：低饱和牛奶粉，a 增、b 略降；鼻尖同色系更轻
            a2 += blush * bs * 2.8 + nose * bs * 2.2
            b2 += -blush * bs * 0.45 - nose * bs * 0.30
            L2 += blush * bs * 0.8 + nose * bs * 0.5
            # 局部湿润高光：只提亮 L，不加大颗粒闪片
            L2 += hl * ds * (4.5 + 7.0 * np.clip(L / 255.0, 0.0, 1.0))
            # 水光唇：珊瑚蜜桃粉微增色 + 唇纹高光（保留唇纹）
            sig_l = max(1.0, min(H0, W0) * 0.002)
            lh = np.clip((L - cv2.GaussianBlur(L, (0, 0), sig_l)) / 8.0, 0.0, 1.0)
            L2 += lips * lg * (3.5 + 5.0 * lh)
            a2 += lips * lg * 2.0
            b2 += lips * lg * 0.7
            lab2 = np.stack([np.clip(L2, 0, 255), np.clip(a2, 0, 255), np.clip(b2, 0, 255)], axis=-1).astype(np.uint8)
            rgb2 = cv2.cvtColor(lab2, cv2.COLOR_LAB2RGB).astype(np.float32) / 255.0
            outs.append(torch.from_numpy(np.clip(rgb2, 0, 1).astype(np.float32))[None, ...])
            infos.append(
                f"[图{i+1}] 瓷感水光氛围妆：眼下腮红+鼻尖微粉强度{bs*100:.0f}%，局部水光高光{ds*100:.0f}%，"
                f"水光唇{lg*100:.0f}%；软蒙版覆盖腮红{float(blush.mean())*100:.1f}%/高光{float(hl.mean())*100:.1f}%/唇{float(lips.mean())*100:.1f}%；"
                f"不改五官/眼型/虹膜/脸型，不磨皮、不新增元素")
        return (torch.cat(outs, dim=0), "\n".join(infos))


class PE_DewyMakeup(PE_AtmosphereMakeup):
    """氛围感水光妆层（唯一固定风格，无 preset 切换参数）。

    在瓷感底上固定叠加：眼下牛奶粉腮红+鼻尖微粉、局部湿润高光（鼻梁/鼻尖/卧蚕/眼头/唇峰/苹果肌高点）、
    珊瑚蜜桃水光唇；不磨皮、不模糊、不改五官/眼型/虹膜/脸型/服饰/背景。
    `PE_AtmosphereMakeup` 仅保留给 v0.10 历史工作流回退，新工作流统一使用本节点。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "dewy_strength": ("FLOAT", {"default": 0.65, "min": 0.0, "max": 1.0, "step": 0.05,
                                            "tooltip": "局部水光高光强度；建议0.55~0.8"}),
                "blush_strength": ("FLOAT", {"default": 0.55, "min": 0.0, "max": 1.0, "step": 0.05,
                                             "tooltip": "眼下牛奶粉腮红+鼻尖微粉强度；建议0.45~0.75"}),
                "lip_gloss_strength": ("FLOAT", {"default": 0.60, "min": 0.0, "max": 1.0, "step": 0.05,
                                                 "tooltip": "珊瑚蜜桃水光唇强度；建议0.45~0.8"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("氛围感水光妆图像", "水光妆信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    def run(self, image, dewy_strength, blush_strength, lip_gloss_strength):
        return super().run(image, "瓷感水光氛围妆", dewy_strength, blush_strength, lip_gloss_strength)


class PE_Global4KDetail:
    """全图 4K 真实细节重建：以 RealESRGAN 4x 细节层为主、Lanczos 底图为锚，亮度细节全图融合。

    与旧 PE_DetailGuardBlend（人脸100%排除）不同，本节点让全图所有区域都参与 4K 细节重建：
    - 亮度 L 按区域权重混合：非皮肤区域 detail_strength；皮肤区域略降为 detail_strength*skin_detail_scale，
      既保留皮肤细腻纹理又避免噪声/塑料感；
    - 色度 a/b 大部分保留底图，只混入少量详情层（chroma_mix），保护虹膜/妆容/服饰原色不漂移；
    - 不生成、不新增内容；全部结构来自同一张底图的确定性超分结果。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base_image": ("IMAGE",),
                "detail_image": ("IMAGE",),
                "detail_strength": ("FLOAT", {"default": 0.70, "min": 0.0, "max": 1.0, "step": 0.02,
                                              "tooltip": "全图 L 细节层强度；0.65~0.8 为真实4K细节，0=纯Lanczos"}),
                "skin_detail_scale": ("FLOAT", {"default": 0.80, "min": 0.4, "max": 1.0, "step": 0.02,
                                                "tooltip": "皮肤区细节比例（相对全图）；建议0.75~0.88，避免皮肤过锐/噪声"}),
                "chroma_mix": ("FLOAT", {"default": 0.12, "min": 0.0, "max": 0.5, "step": 0.02,
                                         "tooltip": "细节层色度混入比例；建议0.08~0.18，保护眼妆/服饰原色"}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("全图4K细节图像", "全图4K细节信息")
    FUNCTION = "run"
    CATEGORY = "PhotoEnhance"

    @staticmethod
    def _skin_mask(rgb8):
        import cv2
        import mediapipe as mp
        H0, W0 = rgb8.shape[:2]
        sc = min(1.0, 1024.0 / float(max(H0, W0)))
        if sc < 1.0:
            small = cv2.resize(rgb8, (max(1, int(round(W0 * sc))), max(1, int(round(H0 * sc)))), interpolation=cv2.INTER_AREA)
        else:
            small = rgb8
        H, W = small.shape[:2]
        person = np.ones((H, W), np.uint8)
        try:
            seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
            sr = seg.process(small)
            try:
                seg.close()
            except Exception:
                pass
            person = (sr.segmentation_mask > 0.45).astype(np.uint8)
        except Exception:
            person = np.ones((H, W), np.uint8)
        ycrcb = cv2.cvtColor(small, cv2.COLOR_RGB2YCrCb)
        hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
        Y, Cr, Cb = ycrcb[..., 0].astype(np.int16), ycrcb[..., 1].astype(np.int16), ycrcb[..., 2].astype(np.int16)
        S = hsv[..., 1].astype(np.int16)
        skin = ((Cr >= 128) & (Cr <= 182) & (Cb >= 70) & (Cb <= 138) &
                (Y >= 35) & (Y <= 252) & (S >= 12) & (S <= 185)).astype(np.uint8) & person
        rad = max(2, int(round(W * 0.006)))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1))
        skin = cv2.dilate(skin, k)
        skin = cv2.GaussianBlur(skin.astype(np.float32) * 255, (0, 0), max(1.0, W * 0.004)) / 255.0
        if (H, W) != (H0, W0):
            skin = cv2.resize(skin, (W0, H0), interpolation=cv2.INTER_LINEAR)
        return np.clip(skin, 0.0, 1.0)

    def run(self, base_image, detail_image, detail_strength, skin_detail_scale, chroma_mix):
        import cv2
        ds = float(detail_strength); ss = float(skin_detail_scale); cm = float(chroma_mix)
        outs, infos = [], []
        for i in range(base_image.shape[0]):
            b = np.clip(base_image[i].detach().cpu().numpy()[..., :3], 0, 1).astype(np.float32)
            d = np.clip(detail_image[min(i, detail_image.shape[0] - 1)].detach().cpu().numpy()[..., :3], 0, 1).astype(np.float32)
            H, W = b.shape[:2]
            if d.shape[:2] != (H, W):
                d = cv2.resize(d, (W, H), interpolation=cv2.INTER_LANCZOS4)
            b8 = (b * 255.0 + 0.5).astype(np.uint8)
            d8 = (np.clip(d, 0, 1) * 255.0 + 0.5).astype(np.uint8)
            skin = self._skin_mask(b8)
            w_map = ds * (1.0 - skin * (1.0 - ss))
            lb = cv2.cvtColor(b8, cv2.COLOR_RGB2LAB).astype(np.float32)
            ld = cv2.cvtColor(d8, cv2.COLOR_RGB2LAB).astype(np.float32)
            L_o = lb[..., 0] * (1.0 - w_map) + ld[..., 0] * w_map
            a_o = lb[..., 1] * (1.0 - cm) + ld[..., 1] * cm
            b_o = lb[..., 2] * (1.0 - cm) + ld[..., 2] * cm
            lab = np.stack([np.clip(L_o, 0, 255), np.clip(a_o, 0, 255), np.clip(b_o, 0, 255)], axis=-1).astype(np.uint8)
            rgb = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB).astype(np.float32) / 255.0
            outs.append(torch.from_numpy(np.clip(rgb, 0, 1).astype(np.float32))[None, ...])
            infos.append(
                f"[图{i+1}] 全图4K真实细节：L细节强度{ds*100:.0f}%（皮肤区{ds*ss*100:.0f}%，皮肤占比{float(skin.mean())*100:.1f}%），"
                f"色度仅混入{cm*100:.0f}%（保护眼妆/服饰原色）；全图所有像素均参与超分细节重建，无人脸排除区")
        return (torch.cat(outs, dim=0), "\n".join(infos))


NODE_CLASS_MAPPINGS = {
    "PE_DewyMakeup": PE_DewyMakeup,
    "PE_AtmosphereMakeup": PE_AtmosphereMakeup,
    "PE_Global4KDetail": PE_Global4KDetail,
    "PE_ControlledBeautyBlend": PE_ControlledBeautyBlend,
    "PE_BackgroundBokeh": PE_BackgroundBokeh,
    "PE_SmartCenterCanvas": PE_SmartCenterCanvas,
    "PE_ReframeCenterCrop": PE_ReframeCenterCrop,
    "PE_ReframeCenterCropV2": PE_ReframeCenterCropV2,
    "PE_DetailGuardBlend": PE_DetailGuardBlend,
    "PE_FidelityAudit": PE_FidelityAudit,
    "PE_NaturalPorcelainSkin": PE_NaturalPorcelainSkin,
    "PE_CeramicGlowGrade": PE_CeramicGlowGrade,
    "PE_CeramicAudit": PE_CeramicAudit,
    "PE_ToRGB": PE_ToRGB,
    "PE_EyeProtect": PE_EyeProtect,
    "PE_DepthGrade": PE_DepthGrade,
    "PE_CompareReport": PE_CompareReport,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "PE_DewyMakeup": "PE 氛围感水光妆层（唯一固定风格：局部水光+粉晕+水光唇）",
    "PE_AtmosphereMakeup": "PE 氛围感妆容层（历史兼容：v0.10 双预设回退用）",
    "PE_Global4KDetail": "PE 全图4K真实细节重建（RealESRGAN亮度细节全图融合）",
    "PE_ControlledBeautyBlend": "PE 受控美化融合（Qwen重绘+原图结构锚定+高频纹理回叠）",
    "PE_BackgroundBokeh": "PE 单反背景虚化（人像分割保护+多半径散景）",
    "PE_SmartCenterCanvas": "PE 智能居中构图（旧版/补边遮罩）",
    "PE_ReframeCenterCrop": "PE 确定性居中裁切（9:16 纯裁切不扩图）",
    "PE_ReframeCenterCropV2": "PE 最大保留裁切居中V2（去白边/不额外放大）",
    "PE_DetailGuardBlend": "PE 细节保护融合（眼肤用保真底图/发丝服饰用细节层）",
    "PE_FidelityAudit": "PE 分区保真质检（眼部/皮肤/全局）",
    "PE_NaturalPorcelainSkin": "PE 自然瓷感肤色（非生成式·零磨皮）",
    "PE_CeramicGlowGrade": "PE 高调瓷感美化（全局提亮+奶油柔光+肤色低频提亮增粉+纹理回叠）",
    "PE_CeramicAudit": "PE 瓷感双目标质检（审美提升+眼肤细节保护）",
    "PE_ToRGB": "PE RGBA 转 RGB（通道安全）",
    "PE_EyeProtect": "PE 眼部原貌保护（瞳孔/虹膜/美瞳）",
    "PE_DepthGrade": "PE 深度虚化与自然调色",
    "PE_CompareReport": "PE 保真质检报告",
}