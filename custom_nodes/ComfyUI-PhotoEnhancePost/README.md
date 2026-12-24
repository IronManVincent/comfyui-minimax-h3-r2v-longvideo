# ComfyUI-PhotoEnhancePost

面向人像照片后期加工的一组确定性/受控混合节点，配套工作流：`workflows/portrait_photo_enhance_v0.12.json`。

核心目标：在**保留原图人物五官、妆容、服饰、配饰与背景**的前提下，做适度重绘美化、氛围感水光妆、单反浅景深虚化和全图 4K 真实细节重建。节点本身不联网、不上传图片。

## 安装

1. 将本目录复制到 `ComfyUI/custom_nodes/ComfyUI-PhotoEnhancePost`（若直接克隆主仓库，请复制 `custom_nodes/ComfyUI-PhotoEnhancePost` 目录）。
2. 安装依赖（多数 ComfyUI 整合包已内置）：

```bash
cd ComfyUI/custom_nodes/ComfyUI-PhotoEnhancePost
pip install -r requirements.txt
```

3. 重启 ComfyUI。

依赖：`torch`、`numpy`、`Pillow`、`mediapipe`、`opencv-python`、`scikit-image`。工作流中的 Qwen-Image 2.1 / Qwen3VL / RealESRGAN 节点来自 ComfyUI 本体或对应模型加载器，不在本包内。

## v0.12 主链路节点

| 节点 | 作用 | v0.12 默认参数 |
|---|---|---|
| `PE_ReframeCenterCropV2` | 最大保留裁切 9:16：只去白边、纯裁切、不补边不额外放大；检测人脸中心；可选左侧手动裁切 | `1080×1920`、`trim_blank_borders=true`、`blank_luma=238`、`blank_line_ratio=0.95`、`left_trim_percent=0`、`center_deadzone=0.03` |
| `PE_ControlledBeautyBlend` | 受控融合：Qwen 重绘与原图结构、高频纹理、眼周原貌按比例融合 | `repaint_strength=0.62`、`texture_restore=0.55`、`eye_keep_strength=0.50` |
| `PE_CeramicGlowGrade` | 高调瓷感调色；`auto_exposure=true` 时按原图亮度自动决定提亮幅度并加高光软肩 | `exposure_ev=0.24`、`mid_gamma=1.08`、`glow=0.035`、`skin_brighten=4.0`、`reduce_yellow=3.3`、`rosy=1.2`、`cheek_rosy=2.0`、`texture_restore=1.0`、`auto_exposure=true` |
| `PE_DewyMakeup` | 氛围感水光妆层：局部水光高光 + 眼下牛奶粉腮红 + 珊瑚蜜桃水光唇（唯一固定风格） | `dewy_strength=0.65`、`blush_strength=0.55`、`lip_gloss_strength=0.60` |
| `PE_BackgroundBokeh` | 单反背景虚化：MediaPipe 人像分割保护主体，背景多半径散景 + 高光柔化 | `bokeh_strength=48`、`edge_feather=3.0`、`highlight_boost=0.08` |
| `PE_Global4KDetail` | 全图 4K 真实细节重建：RealESRGAN 亮度细节与 Lanczos 色度锚定在全图融合，全像素参与，不限眼睛局部 | `detail_strength=0.82`、`skin_detail_scale=0.78`、`chroma_mix=0.12` |
| `PE_CeramicAudit` | 瓷感双目标质检：全局亮度/高光溢出、皮肤亮度/去黄、皮肤纹理、眼部细节能量/色度/结构相关；`auto_exposure=true` 按亮图/暗图切换阈值 | `min_global_lift=0.06`、`min_skin_l_lift=4.0`、`min_yellow_reduction=1.5`、`min_skin_texture_ratio=0.55`、`max_eye_chroma_shift=5.0`、`auto_exposure=true` |

> 质检节点输出自动报告与布尔结果，仅作预警，仍建议在未压缩 PNG 上按 1:1 人工复核眼皮、睫毛、虹膜、皮肤微纹理与面料。

## 其他内置节点（兼容/辅助）

- `PE_ReframeCenterCrop`：旧版确定性居中裁切（无白边检测）。
- `PE_DetailGuardBlend` / `PE_FidelityAudit` / `PE_CompareReport`：细节保护融合与保真对比报告。
- `PE_NaturalPorcelainSkin`：皮肤蒙版内 LAB 轻提亮去黄，无模糊、无重绘。
- `PE_DepthGrade`：基于深度图的背景虚化与调色。
- `PE_AtmosphereMakeup`：历史双预设兼容节点，v0.12 工作流不使用。
- `PE_SmartCenterCanvas` / `PE_EyeProtect` / `PE_ToRGB`：旧版构图/眼部保护/通道转换兼容节点。

## 隐私与安全

- 所有图像仅在本地 ComfyUI 进程内通过张量传递，不联网、不上传。
- 请仅处理自己拥有处理授权的照片；公开分享前请自行脱敏。

## 版本记录

- **v0.12（2026-12-24）**：参考图亮度自适应（节点 40/100 `auto_exposure`）；亮图接近零提亮 + 高光软肩；暗图完整提亮；唯一默认风格固定为氛围感水光妆；全图 4K 真实细节重建；Qwen 提示词强调原有元素优先、服饰保留原色与面料。
- **v0.11 及更早**：迭代形成受控重绘、单反虚化、4K 细节与自适应质检链路，旧版参数与历史节点保持兼容。