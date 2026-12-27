# Qwen-Image 2.1 人物资产四视图工作流 v0.3

> 返回项目主页：[README](../README.md) · 在线预览：[v0.3 演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html)

一条工作流同时支持 **文生人物资产图** 与 **参考图人物资产图**：默认关闭参考图开关，按中文提示词生成 16:9 四视图角色设定图；打开开关后，以参考图为唯一人物与场景基准，保留原场景与人物身份生成四视图。两种模式统一走 **2K 原生采样 → RealESRGAN 4× → Lanczos 4K**，输出 **3840×2160 PNG**。

<p align="center">
  <img src="../assets/examples/character_asset/character_asset_v03_hero.jpg" alt="人物资产四视图 v0.3：文生 / 参考图二合一" width="100%">
</p>

| 项 | v0.3 |
|---|---|
| 输入 | 中文提示词（文生）或人物参考图（参考图模式） |
| 输出 | 3840×2160 PNG（16:9 四视图） |
| 原生采样 | 2560×1440（2K），40 steps / CFG 1 / euler / simple |
| 实测耗时（服务端） | 文生 4K 251.7s；参考图 4K 317.0s；新参考图生成 103.3s（RTX 5060 8GB，热启动） |
| 工作流结构 | 19 节点 / 22 连线 / 5 分组，仅 ComfyUI 原生节点，结构校验 0 错误 |

- 当前工作流：[`workflows/qwen_character_asset_sheet_v0.3.json`](../workflows/qwen_character_asset_sheet_v0.3.json)
- 在线预览：[v0.3 演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html)
- GitHub Release：[`character-asset-v0.3`](https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo/releases/tag/character-asset-v0.3)
- 本地 ComfyUI 文件名：`Qwen2.1_人物资产四视图_文生参考图二合一_v0.3.json`
- 公开示例素材：[`assets/examples/character_asset`](../assets/examples/character_asset)

---

## 一、项目定位与适用场景

**它解决什么问题**：把「角色四视图设定图」做成一条可复用工作流——既可以从零用中文提示词设计角色，也可以拿一张参考图保留人物身份、服装与原始场景，输出统一版式、可放大的 4K 成图，便于后续建模、换装或视频参考。

| 场景 | 是否适合 | 说明 |
|---|---|---|
| 从零生成原创角色设定图 | ✅ 推荐 | 文生模式，默认 `false`，无需准备参考图 |
| 已有角色参考图，做四视图资产 | ✅ 推荐 | 参考图模式，开关切 `true`，保留人物与场景 |
| 固定版式：左近景 + 右三全身 | ✅ 内置 | 左约 45% 正面头肩近景，右约 55% 正面 / 90°侧面 / 正背面三全身 |
| 逐像素复刻参考图背景 | ⚠️ 不保证 | 四个面板背景由模型重绘，面板间可能有轻微竖向拼接感 |
| 半身 / 近景参考图补全全身 | ⚠️ 需验收 | 全身与背面细节由模型合理补全，需人工确认 |
| 批量角色资产生产 | ⚠️ 可用但需质检 | 多面板风险与 seed / 分辨率相关，需逐张数视图与人物数量 |

---

## 二、工作原理与设计取舍

### 2.1 一条后段链路，两处输入

两种模式**不复制整张工作流**，只在最前面的条件层分流：`TextEncodeQwenImage21` 生成 positive / negative 两路 conditioning，经 `ComfySwitchNode` 二选一后，进入同一个 `KSampler`、同一个 `VAEDecode` 与同一套 4K 超分链路。

<p align="center">
  <img src="../assets/examples/character_asset/character_asset_v03_architecture.png" alt="人物资产四视图 v0.3 工作流总览架构图" width="100%">
</p>

| 阶段 | 做什么 | 关键节点 |
|---|---|---|
| 01 输入与模型 | 加载 Qwen-Image 2.1 UNET、Qwen3-VL 8B 编码器、VAE；准备文生 / 参考图两条提示词分支 | `UNETLoader` #1、`CLIPLoader` #2、`VAELoader` #3、`TextEncodeQwenImage21` #8 / #9、`LoadImage` #7 |
| 02 模式切换 | `PrimitiveBoolean` 默认 `false`；同一开关同时驱动正向与负向两个 SwitchNode | `PrimitiveBoolean` #4、`ComfySwitchNode` #5 / #6 |
| 03 2K 原生采样 | `ResolutionSelector` 选 16:9 / 3.515625MP / multiple 8 → 2560×1440；`EmptyLatentImage` + `KSampler` 40 步采样 | `ResolutionSelector` #10、`EmptyLatentImage` #11、`KSampler` #12 |
| 04 4K 超分输出 | VAE 解码 2K 位图 → RealESRGAN 4× → Lanczos 落到 3840×2160 → 保存 PNG | `VAEDecode` #13、`UpscaleModelLoader` #14、`ImageUpscaleWithModel` #15、`ImageScale` #16、`SaveImage` #17 |

### 2.2 三项关键设计取舍

1. **条件层切换而不是复制工作流**：只有条件编码不同，采样、解码、超分完全共用；后续升级画质或参数时只改一处。
2. **2K 原生 → 4K 超分**：2K 原生细节足够，耗时约为 4K 直出的 1/3，且不超过 Qwen-Image 2.1 官方原生 2K 上限；4K 直出约 13 分钟，仅用于 A/B 对照。
3. **CFG=1 + 固定 seed**：负向文本不参与引导，人物、版式与禁止项写进中文正向提示词；固定 seed 便于同条件复盘、对比与质检。

---

## 三、工作流设计与节点职责

### 3.1 分组与连线总览

工作流共 **5 个分组、19 个节点、22 条连线**，按真实画布坐标组织。节点编号与 JSON 一致；顶部 2 个 `MarkdownNote`（#18 / #19）为使用说明与版式质检说明卡，不参与执行。

<p align="center">
  <img src="../assets/examples/character_asset/character_asset_v03_workflow_map.png" alt="人物资产四视图 v0.3 工作流分组与节点连线图" width="100%">
</p>

| 分组 | 节点 | 职责 |
|---|---|---|
| 01 模型加载 | `UNETLoader` #1 / `CLIPLoader` #2 / `VAELoader` #3 | 加载 Qwen-Image 2.1 int8、Qwen3-VL 8B int8（type `qwen_image`）、Qwen2.1 VAE |
| 02 模式切换（默认文生） | `PrimitiveBoolean` #4、`ComfySwitchNode` #5 / #6 | 一个布尔开关驱动正向 / 负向两路条件切换 |
| 03 文生分支（默认） | `TextEncodeQwenImage21` #8 | 中文正向 / 负向提示词，`resolution=1024` |
| 04 参考图分支（可选） | `LoadImage` #7、`TextEncodeQwenImage21` #9 | 参考图经 `images.image_1` 进入编码器，提示词约束保留原场景 |
| 05 采样与 4K 超分 | `ResolutionSelector` #10 → `EmptyLatentImage` #11 → `KSampler` #12 → `VAEDecode` #13 → `UpscaleModelLoader` #14 → `ImageUpscaleWithModel` #15 → `ImageScale` #16 → `SaveImage` #17 | 两模式共用：2K 原生采样、RealESRGAN 4×、Lanczos 3840×2160 输出 |

**关键连线（22 条）**：`CLIPLoader` → #8 / #9；`VAELoader` → #9 / #13；`LoadImage` #7 → #9（IMAGE）；#8 / #9 的条件分别进入 #5 / #6 的 `on_false`（文生）与 `on_true`（参考图）；#4 布尔值同时进入 #5 / #6 的 `switch`；#5 / #6 输出 → `KSampler` 的 positive / negative；`ResolutionSelector` #10 → `EmptyLatentImage` 宽高；`UNETLoader` #1 → `KSampler`；`EmptyLatentImage` → `KSampler` → `VAEDecode` → `ImageUpscaleWithModel` → `ImageScale` → `SaveImage`；`UpscaleModelLoader` #14 → `ImageUpscaleWithModel`。

### 3.2 二合一开关真值表

参考图开关为 `PrimitiveBoolean #4`，默认 `false`：

| 开关 #4 | #5（positive） | #6（negative） | 实际执行分支 | 输出 |
|---|---|---|---|---|
| `false`（默认） | 选 `on_false` = 文生 #8 | 选 `on_false` = 文生 #8 | 文生分支；#7 / #9 与 LoadImage 惰性绕过，不执行 | 文生四视图 |
| `true`（开启） | 选 `on_true` = 参考图 #9 | 选 `on_true` = 参考图 #9 | 参考图分支；#8 不执行，参考图经 #7 输入 | 保留原场景四视图 |

> **为什么是两个 SwitchNode**：Qwen-Image 的条件输入分为 positive 与 negative 两路；只切一路会造成文本与参考图条件错配，因此 #5 切正向、#6 切负向，两路必须由同一个 #4 开关同步驱动。
>
> **为什么默认是文生**：开箱即用不需要参考图；需要参考图时只打开 #4 一个开关，避免同时改多条连线。参考图默认文件名为 `character_asset_ref_scene_02.png`。

---

## 四、模型与参数

| 项 | v0.3 值 | 选型说明 |
|---|---|---|
| UNET | `qwen_image_2.1_int8_convrot.safetensors` | Qwen-Image 2.1 主模型，int8 量化适配 8GB 显存 |
| CLIP / 文本视觉编码器 | `qwen3vl_8b_int8_convrot.safetensors`（type `qwen_image`） | 同时处理中文提示词与参考图多模态条件 |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | 与 Qwen-Image 2.1 匹配的 bf16 解码器 |
| 采样尺寸 | `ResolutionSelector` 16:9 / 3.515625MP / multiple 8 → **2560×1440** | 2K 原生细节足够，细节与耗时平衡最好 |
| 超分模型 | `RealESRGAN_x4plus.safetensors` | 4× 模型放大 |
| 最终尺寸 | Lanczos **3840×2160**（`crop disabled`） | 等比落到 4K 横版，不裁切构图 |
| 采样 | 40 steps / CFG 1 / `euler` / `simple` / denoise 1 | 40 步保证四视图与服饰细节；CFG 1 遵循模型推荐设置 |
| Seed | 文生 `2026122803`；参考图 `2026122806` | 固定便于复盘与质检；换图时可自行修改 |
| 参考图默认文件 | `character_asset_ref_scene_02.png`（放 ComfyUI `input/` 目录） | 工作流通用文件名，首次使用需复制或改名 |
| 输出前缀 | `CharacterAsset_Qwen21_v0.3_4K` | 区分版本与 4K 成品，便于归档 |

> **CFG=1 说明**：负向文本框保留作对照，但 CFG=1 时实际不参与引导，质量主要靠正向提示词约束。

**提示词约束要点**

- **共同版式**：16:9 横幅；左侧约 45% 为正面头肩近景，右侧约 55% 为正面 / 严格 90°侧面 / 正背面三张全身；同一人物、同一套服装配饰与身材比例；三张全身头顶与脚底对齐；严格四个视图，无第五视图、无重复面板、无额外人物、无文字 / 标签 / 水印。
- **文生**：按知识库人物底座 / 穿搭库 / 妆容库组合；22 岁成年东亚女性、狐狸系鹅蛋脸、冷艳猫眼红唇妆、黑色大波浪长卷发、冷白瓷感肌（保留毛孔与细软绒毛、低磨皮）；超模八头身 S 曲线；酒红丝绒深 V 大露背短裙、酒红宝石长坠耳环 + 细钻锁骨链、黑色尖头包头细高跟；浅灰无缝棚拍背景 + 主光 / 轮廓光 / 脚底接触阴影。
- **参考图**：以参考图为唯一人物与场景基准，保留脸、发型发色、妆容、服装鞋袜与配饰；保留并还原原始场景、陈设、背景结构、色调与光线方向，不替换为纯色棚拍背景。默认参考图为 24 岁成年东亚女性：港风红唇妆、深棕大波浪长卷发、祖母绿真丝缎面深 V 吊带修身短裙、金色流苏耳坠 + 细金项链 + 细金手链、黑色尖头细高跟；暖调法式奢华会客厅（深胡桃木护墙板、金色壁灯、焦糖色真皮沙发、米色大理石与地毯、蓝调黄昏窗景）。

---

## 五、版本演进

| 版本 | 定位 | 关键变化 | 实测结果 |
|---|---|---|---|
| v0.1 | 二合一初版 | Qwen-Image 2.1，1536×864 直出；文生 / 参考图双分支 | 功能正常，但人物造型普通、分辨率偏低 |
| v0.2 | 造型与画质升级 | 按人物 / 穿搭 / 妆容知识库重写文生提示词；2K 原生直出 → 4K 超分；酒红丝绒高定棚拍 | 文生 4K 通过；旧参考图回归通过，但旧花房日常装不够吸睛 |
| **v0.3** | **参考图体验升级** | 重新设计并生成参考图（港风红唇 + 绿缎面会客厅），工作流只更新默认参考图文件与参考 seed；文生提示词与 4K 链路保持不变 | 新参考图生成 103.3s；参考图 4K 317.0s 通过，严格四视图、保留人物与原场景 |

工作流结构：**19 节点 / 22 连线 / 5 分组**；无重叠、无孤立节点，结构校验 0 错误。

---

## 六、实测数据（2026-12-28，RTX 5060 8GB）

**测试环境**：RTX 5060 8GB（8151 MiB，驱动 621.47） / ComfyUI 0.50.0 / Python 3.12.10 / PyTorch 2.9.1+cu130。  
**耗时口径**：下表统一为 ComfyUI 服务端执行时间（`execution_start → execution_success`），模型加载节点均命中缓存，属热启动口径。

| 测试 | 开关 | 服务端耗时 | 输出 | 输出指标 | 质检结果 |
|---|---|---:|---|---|---|
| 文生模式（v0.2 提示词 / 链路，v0.3 沿用） | `false` | **251.7s** | 3840×2160 PNG / 9.84 MB | 亮度 mean 0.577 / p1 0.004 / p99 0.902；高光裁切 0.006% | 四视图齐全：左近景 + 右正 / 90°侧 / 背三全身；无第五视图 / 重复面板；造型、肤色、手足鞋履与背景曝光正常 |
| 参考图旧版回归（v0.2，旧花房参考图） | `true` | **316.8s** | 3840×2160 PNG | — | 四视图齐全；保留旧花房日常装，造型偏日常，已由 v0.3 替换 |
| 新参考图生成（v0.3 测试输入） | — | **103.3s** | 1088×1920 PNG / 2.98 MB | 亮度 mean 0.316 | 祖母绿缎面裙 + 暖调法式会客厅；头脚完整、双脚高跟完整、无文字水印 |
| 参考图模式（v0.3 新参考图） | `true` | **317.0s** | 3840×2160 PNG / 10.82 MB | 亮度 mean 0.296 / p1 0.006 / p99 0.731；高光裁切 0.002% | 四视图齐全；保留会客厅场景与人物身份、港风妆发、绿缎面裙、金饰与黑高跟；无第五视图 / 重复面板；脸部近景、正面双手、背面全身与三组高跟鞋局部通过 |

> **口径说明**：早期文档里的 325s / 321s / 124s / 323s 是从提交到客户端轮询下载完成的墙钟时间，包含约 1 分钟轮询与文件取回延迟；本表统一改为服务端执行耗时，原始测试记录保留在本地测试工程中。

### 分辨率选型结论

| 方案 | 耗时 / 质量口径 | 结论 |
|---|---|---|
| 低质量 1536×864 直出 → 超分 4K | 最快，但 1.33MP 原生细节不足，脸部、发丝与面料经超分后易偏软、塑料感更明显 | 不推荐作为成品，只适合快速定构图 / 草图 |
| **2K 原生直出 → 超分 4K** | 本机 40 步 2K 约 4–8 分钟 + 超分约 10–30 秒；细节与耗时平衡最好 | **默认推荐** |
| 4K 直出 | 本机 40 步横版约 13 分钟，约 2K 的 3.2 倍；超出 Qwen-Image 2.1 官方原生 2K 上限 | 仅用于原生 4K 画布或 A/B 对照 |

> 同 seed 更换分辨率会改变构图，不能「2K 试构图再用同 seed 出 4K」；正式出 4K 直接用本工作流的 2K → 超分链路。

---

## 七、成果展示

| 模式 | 输入 | 造型 / 场景 | 预览 |
|---|---|---|---|
| 文生 4K | 中文提示词 | 22 岁成年东亚女性；狐狸系鹅蛋脸、猫眼红唇妆、黑色大波浪；酒红丝绒深 V 大露背短裙；浅灰无缝棚拍 | ![文生 4K](../assets/examples/character_asset/character_asset_v03_t2i_preview.jpg) |
| 参考图 4K | `character_asset_ref_scene_02.png` | 保留参考图人物身份、港风红唇妆、深棕大波浪、祖母绿缎面深 V 短裙与金饰；保留暖调法式会客厅 | ![参考图 4K](../assets/examples/character_asset/character_asset_v03_ref_preview.jpg) |

**新参考图输入（1088×1920）**

![新参考图](../assets/examples/character_asset/character_asset_v03_ref_scene.jpg)

**参考图升级前后对比（同一工作流与 4K 链路，仅更换参考图与参考 seed）**

![参考图升级前后对比](../assets/examples/character_asset/character_asset_v03_ref_compare.jpg)

**4K 面部细节质检**

![4K 面部细节](../assets/examples/character_asset/character_asset_v03_face_detail.jpg)

---

## 八、安装与使用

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

---

## 九、质检与已知限制

- **多面板风险**：v0.1 / v0.2 / v0.3 共 5 次实出（文生 2 次、参考图 3 次）均严格四视图，未见第五视图、重复面板或额外人物；该风险与 seed、分辨率相关，验收时仍需逐张数视图与人物数量。
- **参考图背景接缝**：参考图模式的四个面板背景为模型重绘而非逐像素复现，面板之间可见轻微竖向背景拼接感；作为角色设定图可接受。
- **半身 / 近景参考图**：若参考图只有半身 / 近景，全身与背面细节属于模型合理补全，验收时需标注清楚。
- **参考图默认文件**：工作流里的 `LoadImage` 填的是通用文件名 `character_asset_ref_scene_02.png`；首次使用需把参考图复制到 ComfyUI `input/` 目录（或改成自己的文件名）。
- **耗时口径**：251.7s / 316.8s / 103.3s / 317.0s 为热启动服务端执行耗时；不同显卡、是否冷启动、队列与插件版本会影响实际耗时。
- **4K 直出与低质量直出**：4K 直出约 13 分钟且超过官方原生 2K 上限；低质量 1536×864 直出再超分细节偏软。默认不推荐这两条路径作为成品。