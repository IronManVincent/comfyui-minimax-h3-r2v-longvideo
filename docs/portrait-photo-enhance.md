# 人像后期工作流 v0.12

> 返回项目主页：[README](../README.md)

一张普通人像照片输入，在**保留原有五官、妆容、服饰、配饰与背景**的前提下，完成受控重绘美化、氛围感水光妆、单反浅景深背景虚化和全图 4K 真实细节重建。

<p align="center">
  <img src="../assets/examples/photo_enhance/portrait_hero.jpg" alt="人像后期工作流 v0.12 效果总览" width="100%">
</p>

| 输入 | 输出 | 默认风格 | 单张耗时 / 峰值显存 |
|---|---|---|---|
| 竖版人像（裁切为 1080×1920） | 2160×3840 PNG | 氛围感水光妆 | 约 105s / 约 7.4GB（RTX 5060 8GB） |

- 工作流文件：[`workflows/portrait_photo_enhance_v0.12.json`](../workflows/portrait_photo_enhance_v0.12.json)
- 自定义节点：[`custom_nodes/ComfyUI-PhotoEnhancePost`](../custom_nodes/ComfyUI-PhotoEnhancePost/README.md)
- 公开示例素材：[`assets/examples/photo_enhance`](../assets/examples/photo_enhance)
- 4K 原图与对比图：[GitHub Release `portrait-v0.12`](https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo/releases/tag/portrait-v0.12)

---

## 一、这是什么

这不是“换一张脸”或“重新生成一张图”的 AI 写真工作流，而是**基于原图的受控后期加工**：

1. 保留人物身份、五官比例、表情、妆容风格、发型发色、服饰款式/颜色/面料、配饰与背景构图；
2. 在原有基础上提升照片质感：减轻噪点和压缩涂抹，匀净肤色、去黄增粉，增强发丝、面料与皮肤细节，柔化背景；
3. 唯一默认风格为**氛围感水光妆**（局部水光 + 眼下粉晕 + 珊瑚蜜桃水光唇），兼顾瓷感肌肤的通透感，不过度磨皮；
4. **参考图亮度自适应**：暗图自动提亮，亮图接近零提亮并加高光软肩，避免“本来就很亮还被洗白”；
5. 全图所有像素都参与 4K 细节重建，而不是只对眼睛局部做锐化。

**核心原则：原有元素优先**

- **服饰**：保留原始版型、颜色与面料。白色/浅色衣物仍是原来的白色/浅色，只增强织纹与质感，不换装、不改色。
- **五官与眼睛**：保留原图眼周比例（默认 50%），不重画瞳孔/虹膜颜色与纹理，不放大眼睛、不漂白眼白、不液化瘦脸。
- **皮肤**：保留毛孔、细绒毛、细纹与轻微肤色不均，拒绝塑料磨皮蛋壳脸。
- **背景**：保留原有景物、灯光与构件位置，只做自然浅景深虚化，不新增灯珠、光斑、物体或文字。

---

## 二、处理链路

```mermaid
flowchart LR
    A[LoadImage 原图] --> B[最大保留裁切V2<br/>1080×1920 只去白边]
    B --> C[Qwen2.1 受控适度重绘<br/>864×1536 / 24步 / cfg1]
    C --> D[受控融合<br/>重绘0.62 + 纹理0.55 + 眼周0.50]
    D --> E[高调瓷感调色<br/>auto_exposure 亮度自适应]
    E --> F[氛围感水光妆层<br/>唯一固定风格]
    F --> G[单反背景虚化<br/>人像分割 + 多半径散景]
    G --> H[Lanczos 4K 底图]
    G --> I[RealESRGAN 4× 细节层]
    H --> J[全图4K真实细节重建]
    I --> J
    J --> K[SaveImage 4K PNG]
    J --> L[PE 瓷感双目标质检]
```

| 阶段 | 节点 | 作用 |
|---|---|---|
| ① 输入与裁切 | `LoadImage` → `PE_ReframeCenterCropV2` | 1080×1920 最大保留裁切：只去白边，不补边、不额外放大；没人脸也能安全直通 |
| ② 受控重绘 | `ImageScale 864` → Qwen-Image 2.1 → `PE_ControlledBeautyBlend` | Qwen 只做克制的真实后期重绘；受控融合把重绘、原图结构、高频纹理与眼周原貌按比例混合 |
| ③ 调色与妆容 | `PE_CeramicGlowGrade` → `PE_DewyMakeup` | 自适应亮度瓷感调色；固定氛围感水光妆层 |
| ④ 景深 | `PE_BackgroundBokeh` | MediaPipe 人像分割保护主体，背景多半径散景与高光柔化 |
| ⑤ 全图 4K | `Lanczos 4K` + `RealESRGAN` → `PE_Global4KDetail` | 全图亮度细节融合 + 色度锚定，提升整张图清晰度并保护眼妆与服饰原色 |
| ⑥ 保存与质检 | `SaveImage` + `PE_CeramicAudit` | 输出 2160×3840 PNG；自动报告亮度、高光、皮肤与眼部指标 |

---

## 三、效果对比

以下两张测试原图均由 Qwen-Image 2.1 文生图生成（成年女性、日常着装、非真实人物），输入 1088×1920，经本工作流全链处理为 2160×3840 PNG。

### 3.1 明亮场景（窗边自然光）

<p align="center">
  <img src="../assets/examples/photo_enhance/bright_before_after.jpg" alt="明亮场景处理前后对比" width="760">
</p>

- 原图曝光充足，工作流自动走**亮图保护分支**：不做明显整体提亮，重点匀净肤色、去黄增粉、柔化窗边高光，并保留米白针织开衫的原色与织纹。
- 背景书架、绿植与窗外建筑呈自然浅景深虚化，主体发丝与面部保持清晰。

### 3.2 暗光场景（夜间街角）

<p align="center">
  <img src="../assets/examples/photo_enhance/dark_before_after.jpg" alt="暗光场景处理前后对比" width="760">
</p>

- 原图明显欠曝，工作流走**暗图提亮分支**：脸部由暗沉提亮为通透白里透红，减少暗沉蜡黄；黑色大衣仍保持深色，没有把暗部整体洗灰。
- 夜景背景灯光柔化为散景，人物与背景分离度提高。

### 3.3 1:1 细节对比（全图 4K 真实细节）

> 每组左侧为原图同区域 2× 放大（对齐物理取景），右侧为 4K 输出原生 100% 裁切。可重点看皮肤微纹理与毛孔、眼睛与睫毛、服饰织纹、发丝暗部与背景散景。

**明亮场景 1:1 细节**

<p align="center">
  <img src="../assets/examples/photo_enhance/bright_details.jpg" alt="明亮场景1:1细节" width="100%">
</p>

**暗光场景 1:1 细节**

<p align="center">
  <img src="../assets/examples/photo_enhance/dark_details.jpg" alt="暗光场景1:1细节" width="100%">
</p>

### 3.4 实测指标

| 指标 | 明亮场景 | 暗光场景 |
|---|---:|---:|
| 输入 → 输出尺寸 | 1088×1920 → 2160×3840 | 1088×1920 → 2160×3840 |
| 全局平均亮度 L（0–255） | 145.8 → 155.2（+9.4） | 20.5 → 28.7（+8.2） |
| 高光 ≥245 像素占比 | 8.47% → 8.31%（未增加） | 0.65% → 0.52%（未增加） |
| 皮肤 L（LAB，质检节点口径） | 149.7 → 160.6（+10.9） | 63.7 → 138.6（+74.9） |
| 皮肤去黄（LAB b 降低） | 4.5 | 2.0 |
| 皮肤纹理保留比（合理区间 0.55–1.55） | 0.87 | 1.29 |
| 眼部细节能量（合理区间 0.75–1.65） | 1.05 | 1.39 |
| 眼部色度偏移 Δ(a,b)（≤5.0） | 2.73 | 3.21 |
| 输出 PNG 大小 | 7.75 MB | 6.45 MB |

> 自动质检为预警参考。明亮样张因窗边大光比，自动报告给出高光 P99 与眼部高频结构预警；已按 1:1 人工复核，高光溢出面积没有增加，眼部形状、睫毛与瞳色未见异常。

---

## 四、安装与模型

### 4.1 自定义节点

1. 安装主仓库 `comfyui-minimax-h3-r2v-longvideo` 到 `ComfyUI/custom_nodes/` 即可，插件会自动加载内置的 `custom_nodes/ComfyUI-PhotoEnhancePost` 节点，**无需单独复制**；
2. 依赖通常已随 ComfyUI 环境安装：`torch`、`numpy`、`Pillow`、`mediapipe`、`opencv-python`、`scikit-image`；
3. 重启 ComfyUI，将 [`workflows/portrait_photo_enhance_v0.12.json`](../workflows/portrait_photo_enhance_v0.12.json) 拖入画布。

### 4.2 模型

| 组件 | 文件 | 类型 |
|---|---|---|
| 扩散模型 UNet | `qwen_image_2.1_int8_convrot.safetensors` | Qwen-Image 2.1 int8 |
| 文本编码器 CLIP | `qwen3vl_8b_int8_convrot.safetensors` | Qwen3VL 8B int8 |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | bf16 |
| 超分模型 | `RealESRGAN_x4plus.safetensors` | 4× 细节层 |

> 工作流还用到 ComfyUI 本体/社区通用的 `TextEncodeQwenImage21`、`UNETLoader`、`CLIPLoader`、`VAELoader`、`UpscaleModelLoader` 节点；如缺少 Qwen-Image 2.1 相关节点，请先安装对应版本 ComfyUI 或 Qwen-Image 节点扩展。模型文件请自行从官方/合规渠道获取并按 ComfyUI 目录规范放置。

---

## 五、使用步骤

1. 打开 `workflows/portrait_photo_enhance_v0.12.json`；
2. 在 **节点 10 `LoadImage`** 选择需要后期加工的人像照片（默认留空，不绑定任何示例图）；
3. 确认节点 40 / 100 的 `auto_exposure=true`（默认已开启）；
4. 其余参数保持默认，点击 Queue；
5. 输出位于 `output/photo_enhance/photo_enhance_v0.12_*.png`，尺寸 2160×3840；
6. 查看 `ShowText` 日志与质检报告，必要时按下方速查微调。

**构图与裁切**：工作流默认只做**最大保留的 9:16 竖版裁切和主体居中**——先剔除四周纯白空白边，再在 9:16 比例下取能保留最多原画面信息的裁切窗；纯裁切、不扩图、不补边，也不额外缩小窗口或放大人物。当前仅支持竖版 9:16，不提供其他画幅比例。

<p align="center">
  <img src="../assets/examples/photo_enhance/crop_9x16_guide.jpg" alt="9:16 竖版裁切与主体居中说明" width="92%">
</p>

### 常用调参速查

| 现象 | 调整 |
|---|---|
| 水光妆太浓/太湿亮 | `PE_DewyMakeup`：`dewy_strength 0.65→0.50`、`blush_strength 0.55→0.40` 或 `lip_gloss_strength 0.60→0.45` |
| 4K 细节仍不够清晰 | `PE_Global4KDetail`：`detail_strength 0.82→0.88`；皮肤敏感则 `skin_detail_scale 0.78→0.70`；`chroma_mix ≤0.15` 防服饰/眼妆偏色 |
| 磨皮/塑料感偏重 | `PE_ControlledBeautyBlend`：`texture_restore 0.55→0.62` 或 `repaint_strength 0.62→0.58`；不要靠加锐化解决 |
| 眼睛过锐/假 | `eye_keep_strength 0.50→0.58` 或降低 `repaint_strength` |
| 背景虚化太强/主体边缘发虚 | `PE_BackgroundBokeh`：`bokeh_strength 48→42` 或 `edge_feather 3.0→4.0` |
| 原图太亮被洗白 | 确认节点 40 `auto_exposure=true`；若原图高光已严重溢出，降低节点 40 的曝光/提亮上限或换曝光正常的原图 |

---

## 六、性能开销

### 6.1 测试环境

| 项目 | 配置 |
|---|---|
| GPU | NVIDIA GeForce RTX 5060 8GB |
| CPU | Intel Core i5-14490F |
| 内存 | 16GB DDR4 |
| 系统 | Windows 11 64 位 |
| ComfyUI | 0.49.3 |
| 输入 | 1088×1920 PNG（裁切为 1080×1920） |

### 6.2 实测数据（全链默认参数）

| 场景 | 全链耗时 | 峰值显存 | 平均 GPU 利用率 | 输出 |
|---|---:|---:|---:|---|
| 明亮场景 | 105.3s | 7395 MiB / 8151 MiB | 78.6% | 2160×3840 PNG，7.75 MB |
| 暗光场景 | 101.0s | 7437 MiB / 8151 MiB | 82.0% | 2160×3840 PNG，6.45 MB |

- **8GB 显存可运行**：两条测试峰值约 7.4GB，接近 8GB 上限；建议运行时关闭其他占显存程序。
- **首次运行**包含模型加载时间；上表为模型已加载后的单张处理耗时，实际因显卡、驱动、输入尺寸与磁盘速度而异。
- 耗时主要来自 Qwen-Image 2.1 的 24 步受控重绘、RealESRGAN 4× 超分与全图 4K 细节融合。
- 6GB 显存卡不保证稳定运行；16GB 及以上显存卡可更从容运行。

---

## 七、自动质检怎么看

`PE_CeramicAudit` 会输出一份文本报告与是否通过：

- **亮图分支**（`auto_exposure=true` 且原图偏亮）：检查全局亮度稳定、皮肤亮度稳定、高光溢出增量、产出 P99、皮肤纹理、眼部细节能量/色度/结构相关；
- **暗图分支**：检查全局与皮肤提亮、去黄、高光溢出、纹理与眼部指标；
- 合理区间参考：皮肤纹理保留比 `0.55–1.55`（<0.55 磨皮风险，>1.55 噪点/过锐）；眼部细节能量 `0.75–1.65`；眼部色度偏移 `≤5.0`；眼部高频结构相关 `≥0.82`。
- 自动报告是**预警**，不替代最终 1:1 目检；遇到窗边大光比、强逆光或夜景光源直射，可能出现高光分位或眼部高频结构预警。

---

## 八、已知限制

1. 输入需为清晰、人脸可见的人像；遮挡严重、极小脸或背影图无法稳定触发妆容/皮肤蒙版。
2. 工作流不做智能扩图或补边；原图比例与 9:16 差异过大时，只会在最大保留范围内裁切。当前仅支持竖版 9:16。
3. 大光比或高光已经溢出的原图无法恢复原本不存在的细节，建议先使用曝光正常的原图。
4. 自动质检依赖 MediaPipe 人脸关键点与皮肤蒙版，极端角度、浓妆或遮挡时指标可能波动，需人工 1:1 复核。
5. 8GB 显存下与大型视频工作流同时运行可能 OOM；建议单任务运行。
6. 本工作流面向本地隐私照片处理，不联网上传；公开分享前请确认肖像与版权授权。

---

## 九、演示素材与复现

| 文件 | 说明 |
|---|---|
| `assets/examples/photo_enhance/portrait_hero.jpg` | 文档总览图：明亮/暗光场景前后对比 |
| `assets/examples/photo_enhance/crop_9x16_guide.jpg` | 9:16 竖版裁切与主体居中说明 |
| `assets/examples/photo_enhance/bright_before_after.jpg` | 明亮场景整图前后对比（1088×1920 → 2160×3840） |
| `assets/examples/photo_enhance/bright_details.jpg` | 明亮场景脸部/服饰/背景 1:1 细节对比 |
| `assets/examples/photo_enhance/dark_before_after.jpg` | 暗光场景整图前后对比 |
| `assets/examples/photo_enhance/dark_details.jpg` | 暗光场景脸部/发丝暗部/背景 1:1 细节对比 |
| GitHub Release `portrait-v0.12` | 原始 4K PNG 输出、输入测试图与对比图打包 |

复现步骤：使用相同模型与默认参数，输入 1088×1920 竖版人像，在 RTX 5060 8GB 上单张运行；处理耗时约 101–105 秒，输出 2160×3840 PNG。测试图由 Qwen-Image 2.1 生成，仅作效果演示，不代表真实人物。

---

## 十、版本与许可

- 当前版本：**v0.12**
- 版本摘要：参考图亮度自适应、亮图高光保护、唯一默认风格氛围感水光妆、全图 4K 真实细节重建、原有元素优先的 Qwen 提示词。
- 许可：MIT（与主仓库一致）。使用即表示你已阅读并同意仅处理拥有合法授权的照片。