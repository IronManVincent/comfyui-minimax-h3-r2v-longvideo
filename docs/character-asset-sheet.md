# Qwen-Image 2.1 人物资产四视图工作流 v0.3

> 返回项目主页：[README](../README.md) · 在线预览：[v0.3 演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html)

一条工作流同时支持 **文生人物资产图** 与 **参考图人物资产图**：默认不开参考图开关，按中文提示词生成 16:9 四视图角色设定图；打开开关后，以参考图为唯一人物与场景基准，保留原场景与人物身份生成四视图。两种模式统一走 **2K 原生直出 → RealESRGAN 4× → Lanczos 4K**，输出 **3840×2160 PNG**。

<p align="center">
  <img src="../assets/examples/character_asset/character_asset_v03_hero.jpg" alt="人物资产四视图 v0.3：文生 / 参考图二合一" width="100%">
</p>

| 输入 | 输出 | 原生采样 | 默认耗时口径 |
|---|---|---|---|
| 中文提示词（文生）或人物参考图（参考图模式） | 3840×2160 PNG（16:9 四视图） | 2560×1440（2K） | RTX 5060 8GB：文生约 325 秒；参考图约 323 秒 |

- 当前工作流：[`workflows/qwen_character_asset_sheet_v0.3.json`](../workflows/qwen_character_asset_sheet_v0.3.json)
- 在线预览：[v0.3 演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html)
- GitHub Release：[`character-asset-v0.3`](https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo/releases/tag/character-asset-v0.3)
- 本地 ComfyUI 文件名：`Qwen2.1_人物资产四视图_文生参考图二合一_v0.3.json`
- 公开示例素材：[`assets/examples/character_asset`](../assets/examples/character_asset)

---

## 一、v0.3 改了什么

| 版本 | 定位 | 关键变化 | 实测结果 |
|---|---|---|---|
| v0.1 | 二合一初版 | Qwen-Image 2.1，1536×864 直出；文生 / 参考图双分支 | 功能正常，但人物造型普通、分辨率偏低 |
| v0.2 | 造型与画质升级 | 按人物 / 穿搭 / 妆容知识库重写文生提示词；2K 原生直出 → 4K 超分；酒红丝绒高定棚拍 | 文生 4K 325s 通过；旧参考图回归 321s，但旧花房日常装不够吸睛 |
| **v0.3** | **参考图体验升级** | 重新设计并生成参考图（港风红唇 + 绿缎面会客厅），工作流只更新默认参考图文件与参考 seed；文生提示词与 4K 链路保持不变 | 新参考图 124s；参考图 4K 323s 通过，严格四视图、保留人物与原场景 |

- 默认开关 `参考图模式开关（默认关=文生）` 为 `false`：走文生分支，不加载参考图。
- 打开开关后只走参考图分支：以参考图为唯一人物与场景基准，不替换为纯色棚拍背景。
- 工作流结构：**19 节点 / 22 连线 / 5 分组**；无重叠、无孤立节点，结构校验 0 错误。

---

## 二、两种模式与效果对比

| 模式 | 输入 | 造型 / 场景 | 预览 |
|---|---|---|---|
| 文生 4K | 中文提示词 | 22 岁成年东亚女性；狐狸系鹅蛋脸、猫眼红唇妆、黑色大波浪；酒红丝绒深 V 大露背短裙；浅灰无缝棚拍 | ![文生 4K](../assets/examples/character_asset/character_asset_v03_t2i_preview.jpg) |
| 参考图 4K | `character_asset_ref_scene_02.png` | 保留参考图人物身份、港风红唇妆、深棕大波浪、祖母绿缎面深 V 短裙与金饰；保留暖调法式会客厅 | ![参考图 4K](../assets/examples/character_asset/character_asset_v03_ref_preview.jpg) |

**参考图升级前后对比（同一工作流与 4K 链路，仅更换参考图与参考 seed）**

![参考图升级前后对比](../assets/examples/character_asset/character_asset_v03_ref_compare.jpg)

**4K 面部细节质检**

![4K 面部细节](../assets/examples/character_asset/character_asset_v03_face_detail.jpg)

---

## 三、处理链路

```mermaid
flowchart LR
    A[UNET / CLIP / VAE 加载] --> B[文生提示词<br/>TextEncodeQwenImage21]
    A --> C[加载参考图<br/>TextEncodeQwenImage21]
    B --> D{参考图模式开关<br/>默认 false}
    C --> D
    D --> E[ResolutionSelector<br/>16:9 · 3.515625MP · multiple 8]
    E --> F[EmptyLatentImage + KSampler<br/>40 steps · CFG 1 · euler / simple · denoise 1]
    F --> G[VAEDecode 2K 位图]
    G --> H[RealESRGAN_x4plus 4× 超分]
    H --> I[ImageScale Lanczos<br/>3840×2160 · crop disabled]
    I --> J[SaveImage<br/>4K PNG]
```

| 分区 | 节点 | 作用 |
|---|---|---|
| ① 模型加载 | `UNETLoader` / `CLIPLoader` / `VAELoader` | Qwen-Image 2.1 int8 + Qwen3VL 8B int8 + Qwen2.1 VAE |
| ② 模式选择 | `PrimitiveBoolean` + 两个 `ComfySwitchNode` | 默认文生；打开后切换为参考图提示词分支，关闭时参考图分支惰性绕过 |
| ③ 提示词编码 | 文生 / 参考图 `TextEncodeQwenImage21` | 中文正向提示词 + resolution 1024；参考图输入键 `images.image_1` |
| ④ 采样 | `ResolutionSelector` → `EmptyLatentImage` → `KSampler` | 2K 原生 2560×1440，40 步 / CFG 1 / euler / simple |
| ⑤ 4K 超分 | `UpscaleModelLoader` → `ImageUpscaleWithModel` → `ImageScale` → `SaveImage` | RealESRGAN 4× → Lanczos 3840×2160 → 4K PNG |
| ⑥ 说明卡 | 2 个 `MarkdownNote` | 流程说明与提示词要点 |

---

## 四、模型与参数

| 项 | v0.3 值 |
|---|---|
| UNET | `qwen_image_2.1_int8_convrot.safetensors` |
| CLIP | `qwen3vl_8b_int8_convrot.safetensors`（type `qwen_image`） |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` |
| 采样尺寸 | `ResolutionSelector` 16:9 / 3.515625MP / multiple 8 → **2560×1440** |
| 超分模型 | `RealESRGAN_x4plus.safetensors` |
| 最终尺寸 | Lanczos **3840×2160**（`crop disabled`） |
| 采样 | 40 steps / CFG 1 / `euler` / `simple` / denoise 1 |
| Seed | 文生 `2026122803`；参考图 `2026122806`（固定便于复盘） |
| 参考图默认文件 | `character_asset_ref_scene_02.png`（放 ComfyUI `input/` 目录） |
| 输出前缀 | `CharacterAsset_Qwen21_v0.3_4K` |

> **CFG=1 说明**：负向文本框保留作对照，但 CFG=1 时实际不参与引导，质量主要靠正向提示词约束。

**提示词约束要点**

- **共同版式**：16:9 横幅；左侧约 45% 为正面头肩近景，右侧约 55% 为正面 / 严格 90° 侧面 / 正背面三张全身；同一人物、同一套服装配饰与身材比例；三张全身头顶与脚底对齐；严格四个视图，无第五视图、无重复面板、无额外人物、无文字 / 标签 / 水印。
- **文生**：按知识库人物底座 / 穿搭库 / 妆容库组合；22 岁成年东亚女性、狐狸系鹅蛋脸、冷艳猫眼红唇妆、黑色大波浪长卷发、冷白瓷感肌（保留毛孔与细软绒毛、低磨皮）；超模八头身 S 曲线；酒红丝绒深 V 大露背短裙、酒红宝石长坠耳环 + 细钻锁骨链、黑色尖头包头细高跟；浅灰无缝棚拍背景 + 主光 / 轮廓光 / 脚底接触阴影。
- **参考图**：以参考图为唯一人物与场景基准，保留脸、发型发色、妆容、服装鞋袜与配饰；保留并还原原始场景、陈设、背景结构、色调与光线方向，不替换为纯色棚拍背景。默认参考图为 24 岁成年东亚女性：港风红唇妆、深棕大波浪长卷发、祖母绿真丝缎面深 V 吊带修身短裙、金色流苏耳坠 + 细金项链 + 细金手链、黑色尖头细高跟；暖调法式奢华会客厅（深胡桃木护墙板、金色壁灯、焦糖色真皮沙发、米色大理石与地毯、蓝调黄昏窗景）。

---

## 五、实测记录（2026-12-28，RTX 5060 8GB）

| 测试 | 开关 | 耗时 | 输出 | 质检结果 |
|---|---|---:|---|---|
| 文生模式（v0.2 提示词 / 链路，v0.3 沿用） | `false` | 325s | 3840×2160 PNG | 四视图齐全：左近景 + 右正 / 90°侧 / 背三全身；无第五视图 / 重复面板；造型、肤色、手足鞋履与背景曝光正常 |
| 参考图旧版回归（v0.2） | `true` | 321s | 3840×2160 PNG | 四视图齐全；保留旧花房日常装，造型偏日常，已由 v0.3 替换 |
| 新参考图生成（v0.3 测试输入） | — | 124s | 1088×1920 PNG | 祖母绿缎面裙 + 暖调法式会客厅；头脚完整、双脚高跟完整、无文字水印 |
| 参考图模式（v0.3） | `true` | 323s | 3840×2160 PNG | 四视图齐全；保留会客厅场景与人物身份、港风妆发、绿缎面裙、金饰与黑高跟；无第五视图 / 重复面板；脸部近景、正面双手、背面全身与三组高跟鞋局部通过 |

### 分辨率选型结论

| 方案 | 耗时 / 质量口径 | 结论 |
|---|---|---|
| 低质量 1536×864 直出 → 超分 4K | 最快，但 1.33MP 原生细节不足，脸部、发丝与面料经超分后易偏软、塑料感更明显 | 不推荐作为成品，只适合快速定构图 / 草图 |
| **2K 原生直出 → 超分 4K** | 本机 40 步 2K 约 4–8 分钟 + 超分约 10–30 秒；细节与耗时平衡最好 | **默认推荐** |
| 4K 直出 | 本机 40 步横版约 13 分钟，约 2K 的 3.2 倍；超出 Qwen-Image 2.1 官方原生 2K 上限 | 仅用于原生 4K 画布或 A/B 对照 |

> 同 seed 更换分辨率会改变构图，不能“2K 试构图再用同 seed 出 4K”；正式出 4K 直接用 v0.3 的 2K → 超分链路。

### 质检与已知限制

- **多面板风险**：v0.1 / v0.2 / v0.3 共 5 次实出（文生 2 次、参考图 3 次）均严格四视图，未见第五视图、重复面板或额外人物；该风险与 seed、分辨率相关，验收时仍需逐张数视图与人物数量。
- **参考图背景接缝**：参考图模式的四个面板背景为模型重绘而非逐像素复现，面板之间可见轻微竖向背景拼接感；作为角色设定图可接受。
- **半身参考图**：若参考图只有半身 / 近景，全身与背面细节属于模型合理补全，验收时需标注清楚。
- **参考图默认文件**：工作流里的 `LoadImage` 填的是通用文件名 `character_asset_ref_scene_02.png`；首次使用需把参考图复制到 ComfyUI `input/` 目录（或改成自己的文件名）。

---

## 六、安装与使用

1. 确认模型文件已放入对应目录：

```text
ComfyUI/models/diffusion_models/qwen_image_2.1_int8_convrot.safetensors
ComfyUI/models/text_encoders/qwen3vl_8b_int8_convrot.safetensors
ComfyUI/models/vae/qwen_image_2.1_vae_bf16.safetensors
ComfyUI/models/upscale_models/RealESRGAN_x4plus.safetensors
```

2. 把 [`workflows/qwen_character_asset_sheet_v0.3.json`](../workflows/qwen_character_asset_sheet_v0.3.json) 拖入 ComfyUI 画布。
3. **文生模式**：保持「参考图模式开关」为 `false`，改中文提示词与 seed 后运行。
4. **参考图模式**：把参考图放入 `ComfyUI/input/`，打开「参考图模式开关」即可；默认值为 `character_asset_ref_scene_02.png`。
5. 如需换参考图：替换 `LoadImage` 文件名即可；参考图模式的提示词会保留参考图的脸、发型、妆容、服装、鞋袜、配饰与原始场景。

**常见问题**

- **为什么打开开关后参考图分支没运行？** 开关默认关闭，且两个 `ComfySwitchNode` 需要同时切换 positive / negative；确认 `PrimitiveBoolean` 为 `true`。
- **为什么 CFG=1 改负向提示词没变化？** CFG=1 时负向不参与采样，请把约束写到正向提示词。
- **为什么 4K 图和 2K 构图不同？** 分辨率变化会改变采样布局；请直接用 2K → 超分链路出 4K。