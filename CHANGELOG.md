# 更新日志

本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/) 规范。

---

## [壁纸 v1.7] - 2027-01-03

### 版本定位

**Kandinsky ImageSR 2.0 原生 1.5× 超分版**：在 v1.3 的 Qwen-Image 2.1 2K 底图 + `WQ_TransparencyGrade` 通透校正基础上，弃用 `RealESRGAN 4× → Lanczos 缩小`，改用 ComfyUI 0.50.0+ 原生 **Kandinsky ImageSR 2.0 INT8 ConvRot** 单步扩散模型，以原生 1.5× 直接输出 3840×2160；底图提示词同步重写，重点解决肩颈/锁骨受光与手部结构。对应工作流：`workflows/qwen_wallpaper_4k_v1.7.json`（29 节点 / 27 连线 / 5 分组）。

### 核心变化

- **超分链路替换**：`RealESRGAN_x4plus 4× → 10240×5760 → Lanczos 缩 3840×2160` 改为 `ImageScaleBy bicubic 1.5× → SplitImageToTileList 1024 / overlap 256 → VAEEncode（FLUX ae）→ KandinskyImageSRScheduler scale 1.5 / creativity 6 → SamplerCustomAdvanced（euler + ConditioningEmpty + BasicGuider + DisableNoise）→ VAEDecode → ImageMergeTileList 3840×2160 → ColorTransfer（wavelet / per_frame / 1.0）`，避免 4× 生成的高频在缩小时被重采样平均，也不叠加高 alpha 锐化。
- **新底图提示词**：改为蓝调暮色海景公寓客厅；双臂自然垂放裙侧，肩颈左右对称平展；左前方落地窗冷调漫射主光 + 右侧暖灯与浅色墙面反射补光；负向追加锁骨凹陷 / 锁骨阴影 / 肩部凹陷 / 肩颈不对称 / 手臂扭转 / 缺手 / 手指融合等约束；默认 seed `2027010311`。
- **保留 2K 底图**：不降到 1080p；1080p 像素少约 44%，脸、锁骨、手部真实信息更少，超分更依赖模型补造。v1.7 保留 2560×1440 底图并只做 1.5× 原生超分，同时保存 2K 底图供质检对照。
- **依赖变化**：新增 `Kandinsky-ImageSR-2.0-INT8-ConvRot.safetensors`（`models/diffusion_models`）与 FLUX `ae.safetensors`（`models/vae`）；不再需要 `RealESRGAN_x4plus`；需 ComfyUI 0.50.0+ 原生节点，无第三方超分节点。
- **归档与清理**：根目录保留 v1.7（当前主推）与 v1.3（上一稳定版）；v1.2 移至 `workflows/archive/qwen_wallpaper_4k_v1.2.json`；v1.1 / v1.0 继续保留在归档目录。
- **预览素材**：新增 `assets/examples/wallpaper_4k/hero_v1.7.jpg`、`wallpaper_v1.7_cmp_face.jpg`、`wallpaper_v1.7_cmp_clavicle.jpg`、`wallpaper_v1.7_cmp_chest.jpg`；保留既有 v1.3 / v1.2 素材。

### 实测（RTX 5060 8GB）

| 测试 | 参数 | 耗时 | 输出 | 结果 |
|---|---|---:|---|---|
| 固定底图 Kandinsky A/B | 1.5× c4 / c6 / c8；2.0× c4→缩 4K | 33.1s / 33.1s / 30.1s / 51.1s | 3840×2160 | c6 细节与肤质平衡最佳；c8 纹理发硬 |
| v1.7 全流程 | 2560×1440 / 40 步 / CFG 1 / seed 2027010311 / Kandinsky 1.5× c6 | **234.4s** | 4K 3840×2160 PNG（约 10.2 MB）+ 2K 2560×1440 PNG | 一次跑通 |

以同一 2K 底图 Lanczos 4K 为基线：拉普拉斯方差 14.652 → 117.607（**8.027×**）；平均梯度 8.4645 → 12.5477（**1.482×**）；高通 std 2.0686 → 3.5474（**1.715×**）；≥250 高光溢出 0.0005%。

100% 分区质检：面部 / 眼部眼神光、虹膜、睫毛、唇纹明显更清楚，皮肤毛孔与细绒毛增强但无脆硬颗粒或塑料感；右锁骨 / 肩颈干净无凹痕；发丝飞丝清晰无白边；胸线饱满、细肩带对称、黑缎细织纹更清楚；双手五指 / 指甲 / 关节正常；海面灯火保持柔和虚化。

### 兼容性与注意事项

- 需 **ComfyUI 0.50.0+**；旧版缺少 `KandinskyImageSRScheduler` / `SplitImageToTileList` / `ImageMergeTileList` / `ColorTransfer`，请先升级。
- 仍依赖主仓库节点包中的 `WQ_TransparencyGrade`（`nodes/wallpaper_tone.py`）；更新节点包后需重启 ComfyUI。
- 扩散超分对光滑皮肤仍有轻微脑补风险；`creativity` 建议不超过 6，7–8 容易发硬；不要额外叠加锐化。
- 底图先天瑕疵超分只会放大，肩颈 / 锁骨 / 手部必须先看 2K 底图；保留 2K 底图输出便于 QC。
- 本版仅验证 1 组提示词 × 1 个 seed × 1 次完整流程；批量 seed 与多画幅模板仍属路线图；8GB 显存建议单任务运行。
- 发布素材：`docs/qwen-wallpaper-4k.md`、`assets/examples/wallpaper_4k/hero_v1.7.jpg` 与 3 张 100% 对照图；GitHub Release：`wallpaper-v1.7`。

---

## [动作迁移 · 参考帧类型开关 v1.21] - 2027-01-01

### 版本定位

在 v1.20 三工作流基础上做最小功能升级，新增 `SW_COLOR_REF` 参考帧类型开关；同时补充一个 12s 厚漆生长参考案例（v1.54），用于说明 `SW_COLOR_REF=true` 的原色参考帧路线。

对应工作流：

- `workflows/minimax_h3_r2v_action_transfer_base_v1.21.json`（63 节点 / 111 连线，v1.20 为 61 节点 / 108 连线）
- `workflows/minimax_h3_r2v_action_transfer_post_v1.21.json`（52 节点 / 69 连线，无功能改动）
- `workflows/minimax_h3_r2v_action_transfer_full_v1.21.json`（110 节点 / 178 连线，v1.20 为 108 节点 / 175 连线）

### 核心变化

- **`SW_COLOR_REF` 开关**：基片 / 全链路新增 `PrimitiveBoolean #2401`（默认 `false`）与 `ComfySwitchNode #2402`；`false` 走 `on_false ← 302:0` DA3 深度白模（保持 v1.20 行为），`true` 走 `on_true ← 300:0` 原色参考视频帧。
- **节点 303 输入切换**：参考帧降采样输入由固定 `302:0` 改为 `2402:0`，其余缩放参数保持 `lanczos / 0.22MP / 16`。
- **三件套同步**：post v1.21 仅同步版本号与节点说明，无功能改动；base / full 新增节点与 4 条连线（2401–2404），`last_node_id` / `last_link_id` 同步更新。
- **参考图脱敏**：`LoadImage #3` 默认参考图设为空，使用前选择自己的 768×1344 竖版人像图；Markdown Note 与标题移除本地素材名。
- **厚漆生长参考案例（v1.54）**：12s 竖版厚漆生长成片（参考视频 720×1280 / 24fps / 288 帧 / 12.0s；基片 544×960 / 294 帧 / 12.25s；最终 1088×1920 / 60fps / 723 帧 / 12.042s）；`SW_COLOR_REF=true`、`SW_AUD=false`、`SW_FACE_FIX=false`；提示词全文、参数与复现步骤写入 `docs/action-transfer.md` 与 `docs/examples.md`（提示词已脱敏为通用角色指代）。
- **文档与预览**：新增 `docs/action-transfer-v1.54-preview.html`；README 动作迁移卡片、在线预览入口、工作流表与版本说明同步到 v1.21；v1.20 文档与回归数据保留。

### 实测（RTX 5060 8GB / 16GB 内存）

| 测试 | 输入 / 参数 | 耗时 | 输出 | 结果 |
|---|---|---:|---|---|
| 三套结构校验 | `tools/validate_workflow.py` | — | base / post / full v1.21 | 0 项问题 |
| 开关冒烟（`SW_COLOR_REF=true`） | 1.0s 时长 / 39 帧 / seed 2027010121 / 短提示词 | 209s | 544×960 / 24fps / 1.63s / H.264 + AAC | 成功；验证 `on_true ← 300:0` 原色参考帧通路 |
| 开关冒烟（`SW_COLOR_REF=false`） | 同上 | 209s | 544×960 / 24fps / 1.625s / 39 帧 | 成功；验证 `on_false ← 302:0` DA3 深度白模通路，与 v1.20 行为一致 |

### 注意事项

- v1.21 只新增参考帧来源开关，未改动模型、LoRA、采样步数、默认分辨率或后期链路；`SW_COLOR_REF=false` 与 v1.20 行为一致。
- 本次未重跑 12s 基片 H3 全流程；v1.54 案例复用已验收成片与后期输出，v1.21 通过结构校验与短片段开关冒烟验证执行通路。
- 公开文档不包含参考原图 / 原始动作视频与本地绝对路径；厚漆生长提示词已脱敏为「参考图中的成年东亚少女」。
- 版本归档：根目录保留 v1.21 三件套（当前主推）与 v1.20 三件套（上一稳定版）；v1.19 / v1.16 保留为回退分支，更早版本在 `workflows/archive/`。
- 发布素材：`docs/action-transfer-v1.54-preview.html`、`assets/examples/action_transfer_v154_final.mp4`、`_poster.jpg`、`_frames_wide.jpg`。

---

## [动作迁移 · 三工作流拆分 v1.20] - 2026-12-30

### 版本定位

动作迁移从单条长链拆为三套独立工作流，作为一套整体迭代、质检与发版：

- **基片动作迁移**：参考图 + 参考视频/白模 + 提示词 → 24fps 低分辨率基片，只负责抽卡验收；
- **基片超分插帧**：基片 MP4 原路径 → SeedVR2 超分 + RIFE ×5 60fps 最终成片，直接读取原文件不复制；
- **全链路动作迁移**：基片段 + 后期段合并版，用于一步跑通与子工作流验收结果汇总。

对应工作流：

- `workflows/minimax_h3_r2v_action_transfer_base_v1.20.json`（61 节点 / 108 连线 / 3 分组）
- `workflows/minimax_h3_r2v_action_transfer_post_v1.20.json`（52 节点 / 69 连线 / 6 分组）
- `workflows/minimax_h3_r2v_action_transfer_full_v1.20.json`（108 节点 / 175 连线 / 7 分组）

### 核心变化

- **两段式执行**：日常先跑基片确认手部动线、表情与镜头，再把选中的基片路径交给「基片超分插帧」，避免废片占用超分插帧算力。
- **动态分段**：后期按基片实际帧数计算 SeedVR2 `ceil(帧数/81)` 段与 RIFE `ceil(帧数/39)` 段，末段时长自动收窄；自动按基片尺寸选择 ×2.0（1088×1920）或 ×1.4167（1088×1904）。
- **原路径直读**：`VHS_LoadVideoPath` 读取基片绝对路径，不复制、不改名、不产生中间副本；最终成片输出到 `output/action_transfer/final/`。
- **循环缓存**：两个 `StartLoop` 开启 `cache_iterations=true`，迭代索引与切片仍按段变化，重复运行同一输入时可复用未变化节点结果。
- **参考图输入**：动作迁移 v1.20 `LoadImage #3` 与长视频 v2.16.0 `LoadImage #7` 保持用户自选；仓库不分发参考原图，使用前选择自己的 768×1344 竖版人像图。
- **文档排版**：README 功能总览改为一行一个工作流（左图右文大图）并在顶部按「在线预览 / 工作流文件」分类表格化；动作迁移文档改为图文速览（成片、架构图、动态分段图、实测摘要、开关速查、关键演示）+ 折叠完整技术参考，原有固定章节保留；补充文档排版约定。
- **校验器兼容**：`tools/validate_workflow.py` 适配当前 ComfyUI 动态输入、带空格节点名、原生子图 GUID 与 `widgets_values_named`，增加连线双向一致性校验。

### 实测（RTX 5060 8GB，服务端执行耗时）

| 测试 | 输入 / 参数 | 耗时 | 输出 | 结果 |
|---|---|---:|---|---|
| 三套结构校验 | `validate_workflow.py` | — | 3 套工作流 | 0 项问题 |
| 后期短片段冒烟 | 311 帧基片前 48 帧（`frame_load_cap=48`） | 225.27s | 1088×1920 / 60fps / 117 帧 / 1.947s | 成功；临时输出已清理 |
| 后期完整回归 | 311 帧基片原路径 | 1473s（24m33s） | 1088×1920 / 60fps / 765 帧 / 12.741s / H.264+AAC | 成功；与已验收 311 帧参考成片 SSIM 0.9874，原声相关性 0.9979 |

### 注意事项

- 三套工作流均通过 `tools/validate_workflow.py` 结构校验（0 FAIL / 0 WARN）并在 ComfyUI 页面加载无缺失节点；本次发版未重跑基片 H3 全流程，基片版与全链路版未单独跑 GPU 全流程。
- 后期工作流按 24fps 基片设计；RIFE 末段帧数存在小幅边界偏差（311 帧基片输出 765 帧，而非理论 777/778 帧）。
- 版本归档：根目录保留 v1.20 三件套、回退版 v1.19 与正式稳定版 v1.16；v1.17 / v1.18 移入 `workflows/archive/`。长视频 v2.14.0 同步归档，根目录保留 v2.16.0（当前）与 v2.15.0（上一稳定版）。
- 发布素材：`docs/action-transfer-v1.20-preview.html`、`assets/examples/action_transfer_v120_demo.mp4`、`_poster.jpg`、`_frames.jpg`、`_frames_wide.jpg`；GitHub Release：`action-transfer-v1.20`。

---

## [人物参考图 · 锁五官换装换景 v1.0] - 2026-12-29

### 版本定位

人物参考图工作流首个正式版：基于本地 Qwen-Image 2.1 参考条件生成，输入一张人物身份参考图，只锁定脸型、五官比例、眼型、鼻型、唇形与面部骨相；发型可适当保留，服饰、妆容（美瞳 / 眉形 / 眼影 / 腮红 / 高光 / 唇妆）、配饰、场景、光线与构图全部按任务重新设计。方案 A / B 共用参考图、画幅与 seed，一次运行同时输出两套 768×1344 造型。

对应工作流：`workflows/qwen_character_ref_identity_swap_v1.0.json`（15 节点 / 20 连线 / 4 分组；13 个执行节点 + 2 张 MarkdownNote；仅使用 ComfyUI 原生节点）。

### 核心变化

- **锁五官不锁造型**：提示词以参考图为唯一五官身份锚点，只约束脸型、五官比例、眼型、鼻型、唇形与面部骨相；发型可保留或调整，美瞳、眉形、眼影、腮红、高光、唇妆、服饰、配饰、背景与构图全部可重新设计。
- **双方案同 seed 并行**：方案 A（奶白毛绒短披肩 + 蜜桃粉竖罗纹针织裙）与方案 B（奶白竖罗纹针织裙 + 樱花粉泡泡袖）共用 `LoadImage #4`、`EmptyLatentImage #5`、模型与 seed `2026122903`，两路独立采样，一次输出两套造型供对比。
- **原生双路结构**：`LoadImage #4 → TextEncodeQwenImage21 #7/#8 → KSampler #9/#10 → VAEDecode #11/#12 → SaveImage #13/#14`；4 分组 / 15 节点 / 20 连线；默认参考图 `identity_ref.png`，输出前缀 `character_refs/identity_swap_A` / `_B`。
- **采样与画幅**：768×1344 竖版（9:16），40 steps，CFG 1.0，`euler` / `simple`，denoise 1.0；CFG=1 时负向文本不参与引导，身份 / 造型 / 构图与禁止项约束写入中文正向提示词。
- **验证工具增强**：`tools/validate_workflow.py` 新增支持 `COMFY_AUTOGROW_V3` 动态输入（如 `images.image_1`）与前端 `MarkdownNote` 节点，工作流结构校验 0 项问题。

### 实测（RTX 5060 8GB，热启动，服务端执行耗时）

| 测试 | 参数 | 耗时 | 输出 | 结果 |
|---|---|---:|---|---|
| 正式测试 #1 | 768×1344 / 40 steps / CFG 1 / seed 2026122903 / 双路 | 88.4s | A/B 各 1 张 768×1344 PNG | 成功；两路输出齐全 |
| 正式测试 #2（最终提示词复测） | 同上 | 113.0s | A/B 各 1 张 768×1344 PNG | 成功；两路输出齐全 |
| 结构校验 | 15 节点 / 20 连线 / 4 分组 | — | — | 0 项问题 |

- **画面指标**：原始参考图 720×1280（灰度均值 75.5 / 高光裁切 0.74%）；方案 A 768×1344（mean 193.1 / 高光裁切 0.07%）；方案 B 768×1344（mean 199.7 / 高光裁切 0.08%）。
- **人工目检**：两路在脸型、眉眼间距、眼型、鼻梁鼻头、唇形与整体辨识度上与原参考图一致；未见明显换脸、五官错位、塑料假脸、文字、Logo、水印或明显多余手指。原图 wink 表情按提示词改为双眼直视镜头甜笑，属于表情重设计而非五官变化。
- **测试边界**：1 张身份参考图 × 2 套提示词 × 2 次独立运行；未做多身份 / 多角度泛化测试，未计算自动 FaceID 相似度分数。

### 文档与发版素材

- **详细文档**：[docs/character-ref-identity-swap.md](docs/character-ref-identity-swap.md) —— 定位与适用场景、锁五官原理、4 分组 / 15 节点职责、双路数据流、参数与提示词结构、安装步骤、实测数据与限制。
- **在线预览页**：[v1.0 原理、工作流设计与实测](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html) —— 首屏原始参考图与换装后 A/B 对比、架构图、分组节点连线图、性能质量指标、成果展示、运行步骤与限制。
- **发版素材**：`assets/examples/character_ref_identity_swap/`（`original_identity_ref.jpg`、`identity_swap_A.jpg`、`identity_swap_B.jpg`、`identity_swap_hero.jpg`、`identity_swap_face_compare.jpg`、`identity_swap_v10_architecture.png`、`identity_swap_v10_workflow_map.png`）；生成脚本 `tools/build_identity_swap_v10_assets.py`。
- **示例文档**：[docs/examples.md](docs/examples.md) 新增「七、人物参考图示例（v1.0）」章节。
- **GitHub Release**：`character-ref-identity-swap-v1.0`；提交 `2f5349b`。

---

## [长视频导演台 v2.16.0] - 2026-12-28

### 版本定位

长视频导演台 **节点拆分与画布治理版**：修复打开即红标的重复输入槽问题；把全局提示词、分镜头列表从导演参数节点拆出为独立用户编辑节点，导演节点只保留模型/上下文/画质等参数；分镜头列表节点随分镜数量动态变高/变矮（约 3 条以上改为内部滚动）；重新整理 6 个功能分组、主图用户参数与内部自动控制区的对齐和间距。

对应工作流：`workflows/minimax_h3_r2v_longvideo_v2.16.0.json`（52 节点 / 72 连线 / 6 分组；`MiniMaxH3GlobalPrompt`、`MiniMaxH3ShotList` 为新拆分节点）。

### 主要改动

- **红标修复**：节点 `MiniMaxH3LongVideoDirector #10` 的 `inputs` 中 `output_megapixels` 重复出现两次，导致前端节点输入槽冲突；v2.16 清理为单槽并保留连接，同时修复 v2.14/v2.15 的同一缺陷。
- **剧本与分镜拆分**：新增 `MiniMaxH3GlobalPrompt`（#700，全局提示词）与 `MiniMaxH3ShotList`（#701，分镜头列表），通过 STRING 连线接入导演节点；旧版导演节点保留内置控件兼容。
- **动态自适应高度**：`web/director_ui.js` 改为挂载到 `MiniMaxH3ShotList`，新增/删除分镜后按数量实时 `setSize`，1 条约 570px、2 条约 850px、3 条约 1120px，更高时封顶并内部滚动。
- **布局整理**：分组调整为模型加载、剧本与分镜、导演参数、输出与用户开关、SeedVR2 内部循环、自动高清/修脸内部逻辑 6 区；无分组重叠；用户开关 `SW_HD`、`SW_FACE_FIX` 留在主图输出区，内部路由/表达式/倍率节点集中标注为内部逻辑。

### 验证记录

- 本地重启 ComfyUI 后 `/api/object_info` 已注册 `MiniMaxH3GlobalPrompt`、`MiniMaxH3ShotList`；通过 API 连接 `PreviewAny` 实际执行成功（`prompt_id=726cabbe-42a4-42ce-9654-67b3adec6230`）。
- 结构校验：v2.16 节点类型全部可解析、无重复输入槽、无悬空连线、6 个分组无重叠；v2.14/v2.15 重复输入槽已清理；v2.14/v2.15/v2.16 的 `link 767`（`output_megapixels`）槽位修正为 node 10 slot 15。
- 页面加载：ComfyUI 页面加载 v2.16.0 工作流成功，无缺失节点弹窗，参考图输入节点显示正常；验证边界：本版为结构/画布迭代，仅做结构校验与页面加载验证，未重跑 H3 长视频 GPU 生成，成片质量以 v2.15.0 实测为准。
- 发布素材：`docs/longvideo-v216-preview.html`、`assets/examples/longvideo_v216_canvas.jpg`；GitHub Release：`longvideo-v2.16.0`。

---

## [动作迁移 v1.17] - 2026-12-28

### 版本定位

动作迁移工作流 **三模式输入 + 动态时长 + 原声兜底** 正式版：同一张工作流既支持「只有参考图 + 提示词直出」（Mode A）、「参考图 + 原始视频自动生成 DA3 深度白模」（Mode B），也支持「参考图 + 别人做好的外部白模直接动作迁移」（Mode C）；不再固定 10 秒，由输入视频帧数驱动 H3 长度、SeedVR2 超分段、RIFE 补帧段数与横竖屏选档；原声开关默认开启，有音轨 1:1 复用、无音轨自动回退 H3 生成。

对应工作流：`workflows/minimax_h3_r2v_action_transfer_v1.17.json`（111 节点 / 178 连线 / 8 分组；新增自定义节点 `MiniMaxH3ActionPlan`）。

### 原理与工作流设计

- **三模式入口分流，主链一份**：`SW_REF #207` 决定是否动作迁移；`SW_WHITE #215` 在 DA3 子图与 `VHS_LoadVideo #310` 外部白模间切换；提示词 / 视频帧 / 音轨三路惰性 `ComfySwitchNode` 汇合后，共用 H3 → SeedVR2 → RIFE → 合轨。未选中的分支不执行。
- **动态计划节点 `MiniMaxH3ActionPlan`（#320）**：输入当前生效视频帧数 / 音轨与 #5 `fallback_seconds`；输出 `h3_length`（向上对齐 `17n+5`，上限 3592）、`seedvr_chunks=ceil(length/81)`、`rife_total_frames=round(length×2.5)`、`rife_chunks=ceil(round(length×2.5)/66)`、`has_audio`、`is_landscape`。节点 5 的 10 秒仅作 Mode A 回退值。
- **RIFE 补帧公式**：每段 27 源帧 → `FrameInterpolate ×5`（输出 131 帧）→ 每 2 帧取 1 → 66 帧 @60fps；#51 起点 `i×1.1s`、#57 裁 66 帧；拼接后由 #329 裁 `round(frames×2.5)` → #330 `CreateVideo(60fps)`。
- **原声有效性闸门**：#331 仅在 `has_audio=true` 时透传原声；#332 最终条件 = `SW_REF AND SW_AUD AND has_audio`；否则 #206 自动选 H3 音轨。
- **横竖屏自适应**：#321 `ResolutionSelector` 按输入方向选 0.5MP（竖 544×960 / 横 960×544）；SeedVR2 目标竖 1088×1920 / 横 1920×1088；`SW_FACE_FIX=true` 仍保留 1MP 档。
- **DA3 子图动态时长**：`300.frame_count / 24` → #302 duration；`frame_load_cap=0`；`#300 custom_width=0` 保留原视频偶数尺寸，由 DA3 子图内 0.88MP 缩放统一处理，避免 1282×720 缩到 768 宽时出奇数高度导致 libx264 编码失败。
- **默认值**：参考图 `campus_girl_new_outfit_v117.png`；#4 写入 8 秒横版六段式中文提示词；输出前缀 `video/MiniMax_H3_ActionTransfer_v1.17`；#300 原始视频 `action_transfer_v117_raw_ref.mp4`；#310 外部白模 `action_transfer_v117_white_8s.mp4`。

### 实测性能与质量（RTX 5060 8GB，服务端执行耗时）

| 测试 | 关键开关 | 耗时 | 输出规格 | 结果 |
|---|---|---:|---|---|
| Mode C 8s 全链（主测试） | `SW_REF=true` `SW_WHITE=true` `SW_AUD=true` `SW_SUP=true` `SW_INT=true` `SW_FACE_FIX=false` | **2825s（47m05s）** | 1920×1088 / 60.01fps / 478 帧 / 7.965s / H.264 High + AAC stereo 44.1kHz 128kbps / 10.65MB | ✅ 惰性跳过 DA3；原声左声道相关 0.9983；双马尾/服饰/高踢腿/推手/舞蹈成立，无明显结构崩坏 |
| Mode A 2s 冒烟 | `SW_REF=false` `SW_SUP=false` `SW_INT=false` `fallback=1.625s` | 218.8s | 544×960 / 24.03fps / 39 帧 / 1.623s / H3 生成 AAC 32kHz stereo | 成功；无参考视频时按 fallback 1.625s 生成，音轨自动由 H3 生成 |
| Mode B 2s 冒烟 | `SW_REF=true` `SW_WHITE=false` 原始视频 2s `SW_SUP=false` `SW_INT=false` | 383.9s | 960×544 / 24.02fps / 56 帧 / 2.331s / AAC 44.1kHz stereo | 成功；DA3 自动白模跑通，48 帧对齐为 H3 合法长度 56 帧，保留原声 |
| Mode C 无音轨 2s 冒烟 | `SW_REF=true` `SW_WHITE=true` `SW_AUD=true` 无音轨白模 2s `SW_SUP=false` `SW_INT=false` | __STIMEN__ | __SPECN__ | __RESN__ |

- **音频验证**：成片解码 7.988s，输入白模原声 RMS 0.15678 / 峰值 0.7884，成片 RMS 0.15637 / 峰值 0.7831，相关系数 0.9983，确认复用原声而非 H3 生成。
- **已知差异 / 限制**：8s 目标 480 帧，成片 478 帧（少 2 帧，音画同步正常，待排查）；动作由模型参考重编而非逐帧骨骼复刻；28s 超长白模需后续 H3 分段循环 + 拼接，当前稳定参考范围约 2–15s；成片 3s 附近头顶裁切继承自输入白模构图。

### 文档重构与发版素材

- **长期文档规范落地**：本版起，发版文档/预览页除成果外，统一补齐「定位与场景 → 原理 → 工作流/节点数据流与开关实现 → 关键参数 → 性能耗时质量实测 → 成果 → 限制」。
- **预览页新建**：[动作迁移 v1.17 原理与实测](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v117-preview.html)（内嵌成片视频、架构图、分组地图、三模式/六开关真值表、动态时长算例、实测表、白模↔成片对照、细节与参考图）。
- **详细文档重写**：[docs/action-transfer.md](docs/action-transfer.md)（三模式真值表、架构与分组地图、动态时长公式与 8s 算例、音频真值表、参数、实测、限制与 FAQ）。
- **新增素材**：`assets/examples/action_transfer_v117_demo.mp4`（已去除内嵌 prompt 元数据）、`action_transfer_v117_compare.jpg`、`action_transfer_v117_details.jpg`、`action_transfer_v117_poster.jpg`、`action_transfer_v117_reference.jpg`、`action_transfer_v117_architecture.png`、`action_transfer_v117_workflow_map.png`。第三方外部白模原视频不随仓库分发。
- **归档**：根目录保留 v1.17（当前主推）与 v1.16（上一稳定版）；v1.13、v1.11 移入 `workflows/archive/`。
- **GitHub Release**：`action-transfer-v1.17`

---

## [人物资产四视图 v0.3] - 2026-12-28

### 版本定位

人物资产四视图工作流 **文生 / 参考图二合一 + 2K 原生采样 → 4K 超分**正式版：默认关闭参考图开关，按中文提示词生成 16:9 四视图角色设定图；打开开关后以参考图为唯一人物与场景基准，保留原场景生成四视图。v0.3 重新设计并生成参考图（港风红唇 + 祖母绿缎面裙 + 暖调法式会客厅），替换 v0.2 花房日常装参考图。

对应工作流：`workflows/qwen_character_asset_sheet_v0.3.json`（19 节点 / 22 连线 / 5 分组；仅使用 ComfyUI 原生节点）。

### 核心变化

- **新增第二条工作流分支**：`PrimitiveBoolean` 参考图模式开关（默认 `false` = 文生）；两个 `ComfySwitchNode` 分别切换 positive / negative，关闭时参考图分支与 `LoadImage` 惰性绕过，不执行、不增加开销。
- **2K 原生直出 → 4K 超分**：`ResolutionSelector` 16:9 / 3.515625MP / multiple 8 → 2560×1440；40 steps / CFG 1 / euler / simple / denoise 1；`RealESRGAN_x4plus` 4× → `ImageScale` Lanczos 3840×2160（crop disabled）。
- **文生提示词按知识库重写**：22 岁成年东亚女性、狐狸系鹅蛋脸、猫眼红唇妆、黑色大波浪、冷白瓷感肌、超模八头身 S 曲线；酒红丝绒深 V 大露背短裙、酒红宝石长坠耳环 + 细钻锁骨链、黑色尖头包头细高跟；浅灰无缝棚拍。
- **v0.3 新参考图**：24 岁成年东亚女性、港风红唇妆、深棕大波浪、祖母绿真丝缎面深 V 吊带修身短裙、金色流苏耳坠 / 项链 / 手链、黑色尖头细高跟；暖调法式奢华会客厅（胡桃木护墙板、金色壁灯、焦糖皮沙发、大理石与地毯、蓝调黄昏窗景）。
- **输出与命前缀**：`CharacterAsset_Qwen21_v0.3_4K`；默认参考图文件 `character_asset_ref_scene_02.png`。

### 实测（RTX 5060 8GB，服务端执行耗时）

| 测试 | 耗时 | 输出 | 结果 |
|---|---:|---|---|
| 文生模式（开关 `false`，v0.2 提示词 / 链路，v0.3 沿用） | 251.7s | 3840×2160 PNG / 9.84 MB | 严格四视图（左近景 + 右正 / 90°侧 / 背三全身）；无第五视图 / 重复面板；亮度 mean 0.577 / p99 0.902、高光裁切 0.006%；造型、肤色、手足鞋履与背景曝光正常 |
| 新参考图生成（v0.3 输入） | 103.3s | 1088×1920 PNG / 2.98 MB | 祖母绿缎面裙 + 暖调会客厅；头脚完整、双脚高跟完整、无文字水印 |
| 参考图旧版回归（开关 `true`，v0.2 旧花房参考图） | 316.8s | 3840×2160 PNG | 四视图齐全；保留旧花房日常装（已由 v0.3 替换） |
| 参考图模式（开关 `true`，v0.3 新参考图） | 317.0s | 3840×2160 PNG / 10.82 MB | 严格四视图；保留人物身份、港风妆发、绿缎面裙、金饰、黑高跟与会客厅场景；亮度 mean 0.296 / p99 0.731、高光裁切 0.002%；脸部近景、正面双手、背面全身与三组高跟鞋局部质检通过 |

- **耗时口径修正**：旧版记录中的 325s / 321s / 124s / 323s 是从提交到客户端轮询下载完成的墙钟时间，包含约 1 分钟轮询与文件取回延迟；上表统一为 ComfyUI 服务端执行时间（`execution_start → execution_success`），模型加载命中缓存，属热启动口径。
- **结构校验**：19 节点 / 22 连线 / 5 分组，0 错误，布局无重叠。
- **已知限制**：参考图模式四个面板背景由模型重绘而非逐像素复现，面板间有轻微竖向背景拼接感；半身参考图的全身 / 背面细节属于模型合理补全；多面板风险与 seed、分辨率相关，验收时需逐张数视图。
- **分辨率结论**：默认推荐 2K 原生直出 → 超分 4K；低质量 1536×864 直出再超分偏软，4K 直出约 13 分钟且超出官方原生 2K 上限。

### 文档重构与发版素材

- **预览页重写**：[v0.3 原理、工作流设计与实测演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html) —— 从纯成果展示升级为「定位场景 → 工作原理 → 分组与节点设计 → 开关真值 → 关键参数 → 服务端性能与质量指标 → 成果展示 → 快速开始与限制」。
- **详细文档重写**：[docs/character-asset-sheet.md](docs/character-asset-sheet.md) —— 补齐 5 分组 / 19 节点职责、双 SwitchNode 真值表、22 条连线说明、CFG=1 与固定 seed 原因、热启动服务端口径、输出亮度 / 高光裁切指标与完整限制。
- **新增 / 刷新示意图与封面**：`assets/examples/character_asset/character_asset_v03_architecture.png`（工作流总览架构图）、`character_asset_v03_workflow_map.png`（按真实画布坐标绘制的 5 分组节点连线图）、`character_asset_v03_hero.jpg`（封面耗时刷新为服务端 251.7s / 317.0s）；生成脚本 `tools/build_character_asset_v03_diagrams.py` 直接读取工作流 JSON，`tools/build_character_asset_v03_hero.py` 读取两张 16:9 成品预览。
- **预览素材**：`assets/examples/character_asset/`（hero、文生 4K、参考图 4K、新参考图、参考图升级对比、4K 面部细节、架构图、分组连线图）。
- **GitHub Release**：`character-asset-v0.3`
- **说明**：本轮仅重写文档与配套图形素材，工作流 JSON 与 tag 未变（tag 仍指向原 v0.3 提交）；历史版本 v0.1 / v0.2 未随仓库发布。

---

## [长视频导演台 v2.15.0] - 2026-12-28

### 版本定位

长视频导演台 **背景低频亮度闪烁修复**：针对 v2.14 最小回归中“人物近景稳定、背景亮窗与墙面间歇性明暗跳动”的问题，在逐镜防抖之后新增非生成式低频亮度稳定处理（`deflicker`），不重绘、不磨皮，先做背景时域亮度校准，再做硬切拼接与统一配乐混音。

对应工作流：`workflows/minimax_h3_r2v_longvideo_v2.15.0.json`（50 节点 / 70 连线 / 6 分组；v2.14.0 保留为上一稳定版）。

### 核心变化

- **新增 `deflicker_video_frames`**：提取每帧 8× 降采样低频亮度场 → 时间对称高斯平滑 → 计算限制在 ±6% 内的低频增益 → 空间平滑后乘回 RGB；保留窗框、发丝、五官等高频细节。镜头本身稳定（低频残差 <0.35）时自动跳过，异常安全回退原帧。
- **导演节点新增可选开关 `deflicker`（默认 `true`）**：逐镜后期顺序改为 `stabilize → deflicker → porcelain_grade`；耗时统计增加 `deflicker` 项，`shots_info` 增加 `deflickered` 字段。关闭开关即可完全回到 v2.14 前处理路径。
- **提示词正向约束**：工作流全局与示例分镜提示词追加“背景光照均匀稳定，窗景与窗帘低对比柔和虚化，整段画面亮度平稳。”等正向描述，不使用“无闪烁/无频闪”等可能被 CFG=1 反向放大的负向词。
- **输出与版本**：`pyproject.toml` 与 VHS 输出前缀更新为 `2.15.0`。

### 实测（RTX 5060 8GB，单镜 39 帧 / 1.625s / 480×848 / 24fps，seed 2026122701）

| 指标 | v2.14.0 基线 | v2.15.0 实测 | v2.14 同底片受控 A/B（去闪烁 ON） |
|---|---:|---:|---:|
| 窗区 ROI 相邻帧亮度 std（0–255） | 2.05 | **0.74** | **0.48**（-77%） |
| 窗区 ROI 最大单帧亮度跳变 | 5.91 | **1.54** | **0.87**（-85%） |
| 低频时域残差 / 触发状态 | — | 1.99 / 触发 | 触发 |
| `deflicker` 耗时 | — | **2.4s** | — |
| 总耗时（含模型加载） | 366.09s（冷启动） | **273.56s**（热启动/缓存命中） | — |

- **音轨**：AAC 32kHz stereo，峰值 -2.52 dBFS、RMS -13.8 dBFS；配乐按场景 RMS 相对混音（sceneRMS -13.98dB、musicTarget -25.98dB、peak -2.41dB），50ms 粒度仅结尾淡出段低于 -45dB。
- **对比素材**：`assets/examples/longvideo_v215_deflicker_compare.jpg`（v2.14 同一底片 OFF/ON 窗区逐帧条带）；实测成片 `assets/examples/longvideo_v215_deflicker_demo.mp4`。
- **验证边界**：本轮覆盖默认 0.4MP 单镜直出路径与 `deflicker` 默认开启；未重跑多镜长链、`SW_FACE_FIX=true` 的 1MP + SeedVR2 分支；大幅移动/主体遮挡背景的场景尚未单独验证。慢速推拉漂移仍保留，本版只抑制低频亮度闪烁，不锁死缩放。

### 发版素材与预览

- 在线预览页：[v2.15.0 背景闪烁修复演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html)（含实测成片、受控 A/B、数据表与下载入口）。
- 对比图：`assets/examples/longvideo_v215_deflicker_compare.jpg`；实测成片：`assets/examples/longvideo_v215_deflicker_demo.mp4`；关键帧封面：`assets/examples/longvideo_v215_deflicker_poster.jpg`。
- 本版同时包含 v2.14.0 的 Vue 节点按钮修复与界面整理；v2.14.0 未单独发版，随 v2.15.0 一并发布。
- 归档：v2.13.0 / v2.11.0 / v2.0.0 移入 `workflows/archive/`；根目录保留 v2.15.0（当前）与 v2.14.0（上一稳定）。

---

## [长视频导演台 v2.14.0] - 2026-12-27

### 版本定位

长视频导演台 **功能区按钮修复 + ComfyUI Nodes 2.0（Vue 节点）兼容 + 节点界面整理**：在不改变原有提示词直出、分镜编辑、配音/配乐与远景人脸修复能力的前提下，修复 Vue 节点模式下分镜编辑器找不到容器、点击「添加/删除分镜头」无响应的问题，并清理重复扩展路由。

对应工作流：`workflows/minimax_h3_r2v_longvideo_v2.14.0.json`（50 节点 / 70 连线 / 6 分组；上一稳定版 v2.13.0 保留）。

### 核心变化

- **重构 `web/director_ui.js`（v2.14.0）**：适配 ComfyUI Nodes 2.0 Vue 节点，不再依赖 `.dom-widget` 父节点。通过 `nodeCreated` / `loadedGraphNode` 钩子加短时重试完成初始化，使用 `_editorInitialized` 标志确保按钮和节点内编辑器挂载成功后才标记完成。
- **修复功能区按钮**：分镜编辑器改为节点内挂载，提供「➕ 添加分镜头」「➖ 删除最后一段」两个按钮；新增分镜默认空提示词、时长 3 秒、随机 seed、启用状态。移除「重置为 1 段」「加载五段模板」及五段硬编码模板。
- **界面整理**：`shots_data` 改为隐藏字段并从节点控件区移除；分镜卡片使用暗色面板、数量徽章、时长/种子双列输入与聚焦蓝边；节点宽高按编辑器内容自适应，分镜较多时在编辑器内部滚动。
- **清理重复扩展路由**：删除重复的 `web/js/director_ui.js`；将 `pyproject.toml` 项目名统一为 `comfyui-minimax-h3-r2v-longvideo`、版本号更新为 `2.14.0`，避免旧项目名产生第二条 `/extensions/comfyui-minimax-h3-longvideo/director_ui.js` 路由。

### 本地验证（ComfyUI 0.50.0 / frontend 1.62.3 / Vue 节点启用）

- 重启后 `/extensions` 仅保留 `/extensions/comfyui-minimax-h3-r2v-longvideo/director_ui.js` 一条扩展路由。
- 新浏览器标签加载 v2.14 工作流：显示 4 张分镜卡与 2 个按钮；`global_prompt` 保留 275 字；核心 `LoadAudio` 显示 18 秒配乐预览。
- 交互：点击添加后分镜 4→5→6，新卡默认空提示词、3 秒、随机 seed；编辑第 5 张为 4.2 秒并再次添加后值保留；点击删除最后一段后 6→5，已编辑分镜保留。浏览器测试使用临时副本，磁盘主工作流保持 4 个分镜未污染。
- 最小功能回归（单镜 39 帧 / 1.625s，480×848，seed 2026122701；`SW_FACE_FIX=false`、`SW_HD=false`、`porcelain_prompt/grade=false`、配乐 `cinematic_chamber_18s.wav`）：成功输出带 AAC 音频的 MP4；冷启动含模型加载总耗时 366.09s（conditioning 149.9s / sampling 128.0s / decode 76.4s / 其余 2.3s），导演台输出 1 个分镜、39 帧、音频=有。

> 本轮为单镜最小回归，覆盖按钮交互与默认 0.4MP 直出路径；未重跑多镜长链及 `SW_FACE_FIX=true` 的 1MP + SeedVR2 分支（该分支沿用 v2.13.0 已验证实现）。

---

## [长视频导演台 v2.13.0] - 2026-12-27

### 版本定位

长视频导演台 **远景小脸自动修复 + 曝光修正正式版**：引入动作迁移 v1.16 已验证的 `MiniMaxH3FaceTierGate` 人脸质检与 `SW_FACE_FIX` 总开关（默认关闭），并修复草稿版“远景仍糊、画面偏亮偏白”问题。开启 `SW_FACE_FIX` 或 `SW_HD` 时，导演台输出原生 1MP（32 对齐 **768×1344**）→ SeedVR2 ×1.4167 → **1088×1904**；关闭时保持 0.4MP 480×848 原路径。

对应工作流：`workflows/archive/minimax_h3_r2v_longvideo_v2.13.0.json`（已归档；50 节点 / 70 连线 / 6 分组）。

### 核心变化

- **原生 1MP 1:1 采样**：`MiniMaxH3LongVideoDirector` 的 `output_megapixels` 上限提升至 1.0MP；目标为 1MP 时宽高按 **32 的倍数对齐**（参考图 720×1280 → 768×1344）。修复 752×1328 等非 32 对齐尺寸导致 H3 偏离远景构图、自动拉成中近景的问题。
- **1MP / 0.4MP 动态档位**：614 合并 `SW_HD or SW_FACE_FIX` 为有效高清；616–618 在 0.4MP 与 1.0MP 之间切换导演台输出；619–621 同步切换 SeedVR2 倍率（0.4MP ×2.25；1MP **×1.4167** → 1088×1904）。622 生成 480×848 门控代理图，保持 `MiniMaxH3FaceTierGate` 阈值口径不变（<80px 强制 1MP；>110px 不触发）。
- **远景景别硬约束**：`build_prompt` 支持分镜 JSON 的 `summary` / `retention_analysis` 覆盖导演台默认 summary；远/全身镜头在 `summary` 中写清全身远景约束，避免 1MP 被拉近；未提供时沿用原默认逻辑。
- **曝光与肤色修正**：`porcelain_prompt`、`porcelain_grade` 默认改为 `False`；`PORCELAIN_SKIN_PROMPT` 改为自然健康肤色、保留红润血色、不过曝发白；`ceramic_grade_video_frames` 默认降低冷白/提亮（`wb_r=0.97, wb_b=1.06, exposure_ev=0.0, glow_strength=0.0`），自动曝光改为按镜头亮度补偿，高调镜头不再继续提亮。
- **输出命名**：VHS 输出前缀更新为 `MiniMax_H3_LongVideo_v2.13.0`。

### 实测（RTX 5060 8GB / 16GB，单镜 39 帧 / 1.625s，seed 2026122701，最小链路不插帧）

| 项目 | 草稿版 ON（问题版） | v2.13 OFF 远景 | v2.13 ON 远景 |
|---|---:|---:|---:|
| 输出分辨率 | 1080×1908 | 480×848 | **1088×1904** |
| 耗时 | 514s（冷启动） | 136.83s | **489.79s** |
| 人脸门控 | 67.2px 触发 | 未执行 | 代理脸 66.4px < 80px，强制 1MP + SeedVR2 |
| 亮度 p95 | 0.924 | 0.844 | **0.825** |
| 高光裁切 >0.98 | 0.03% | 0.07% | **0.01%** |
| 人脸宽度 | 172px（细节偏糊） | 71px | **163px（五官清晰）** |

> 实测 ON 成片为全身远景，曝光自然无发白；OFF 保持原流程并已消除瓷白偏亮。本轮只做最小链路单镜验证，未跑完整多镜长链与插帧。

### 发版素材与文档

- 对比图：`assets/examples/longvideo_v213_face_fix_compare.jpg`（问题版 / OFF / ON 第19帧 + 人脸放大）。
- 实测成片：`assets/examples/longvideo_v213_off_demo.mp4`、`assets/examples/longvideo_v213_face_fix_demo.mp4`。
- 在线预览页：`docs/longvideo-v213-preview.html`；README、`docs/minimax-longvideo.md` 与 GitHub Release 均提供入口。
- 归档：v2.8.0 / v2.9.0 / v2.9.1 / v2.10.0 / v2.12.0（草稿）移入 `workflows/archive/`；根目录保留 v2.13.0（当前）与 v2.11.0（上一稳定）。

---

## [动作迁移 v1.16] - 2026-12-27

### 版本定位

动作迁移工作流 **远景小脸糊脸修复 + 人脸质检 + 自动分档正式版**：在 v1.13 自动深度白模全链基础上，新增默认关闭的 `SW_FACE_FIX` 总开关与 `MiniMaxH3FaceTierGate` 人脸质检节点；开启后用 39 帧小样自动判断平衡档 / 1MP 档，关闭时惰性绕过全部质检与 1MP 分支。对应工作流：`workflows/minimax_h3_r2v_action_transfer_v1.16.json`（94 节点 / 147 连线 / 7 分区）。

### 核心变化

- **远景小脸糊脸修复**：超远景 / 全身镜头小脸只占画面约 4%–5% 时，旧平衡档 544×960 一采后再超分容易发糊；开启 `SW_FACE_FIX` 后自动升 1MP 档（768×1344 → SeedVR2 ×1.4167），同 seed 39 帧机制对照中眉眼、睫毛、发丝明显更清晰，全身构图不变；测试 C2 10 秒成片实测脸宽 140.4–145.9px，无糊脸 / 五官崩塌 / 棋盘伪影。
- **新增 `SW_FACE_FIX` 总开关（节点 213，默认 False）**：节点 1330 `ComfySwitchNode` 在 `on_false` 固定 false、`on_true` 接节点 1300 的 `use_1mp`。关闭时 1320 / 1321 / 223 走平衡档 544×960 → SeedVR2 ×2.0 → 1088×1920，且惰性求值不会执行节点 1300 及其 39 帧质检小样上游（1213→1214→1218→1219）。
- **新增 `MiniMaxH3FaceTierGate`（节点 1300）**：39 帧 / 544×960 质检小样，抽 5 帧，`face_yolov8m.pt`，confidence 0.35，`face_px_high=110`、`face_px_low=80`。判定口径：
  - `≥ 110px`：平衡档；
  - `80–110px`：普通镜头平衡档，`shot_priority=主角关键镜头` 时升 1MP；
  - `< 80px`：1MP 档；
  - 检测不到正脸：按提示词景别兜底（远景 / 全身 / 多人 / 超远景 → 1MP）；
  - 多人小脸：第二张脸小于 110px 时升 1MP。
- **两档输出路径**：
  - 平衡档：544×960 → SeedVR2 ×2.0 → 1088×1920（日常近 / 中景，省时）；
  - 1MP 档：768×1344（PrimitiveInt 常量）→ SeedVR2 ×1.4167 → 1088×1904（超远景 / 小脸 / 多人关键镜头）。
  - 节点 1320（图像）/ 1321（音频）/ 223（倍率）同步切换，SeedVR2 `original_resized_images` 同步取所选倍率；`mode` 可手动改为 `强制平衡档` / `强制1MP`。
- **说明与布局同步**：7 个分区不变；说明区、参数速查、循环说明同步 v1.16；节点 70 输出前缀更新为 `video/MiniMax_H3_ActionTransfer_v1.16`；参考图与参考视频节点默认留空。
- **版本整理**：v1.14 手动 `SW_1MP` 过渡版移入 `workflows/archive/`；根目录保留 v1.16 当前版、v1.13 与 v1.11 回退版。

### 实测（RTX 5060 8GB / 16GB 内存）

| 测试 | 开关与模式 | 总耗时 | 门控结果 | 输出规格 | 结论 |
|---|---|---|---|---|---|
| D 冒烟 | `SW_FACE_FIX=false`，其余后处理全关，39 帧 | 2m41s | 未执行（惰性绕过） | 544×960 / 24fps / 39 帧 / 1.62s | 仅节点 70 输出，确认未跑质检与 1MP 分支 |
| C2 远景 | `SW_FACE_FIX=true`，提示词直出，10 秒，不插帧 | 44m41s | median 72px < 80px → 1MP 档 | 1088×1904 / 24.01fps / 243 帧 / 10.12s / AAC | 实测脸宽 140.4–145.9px；全身远景构图保持，无糊脸 / 五官崩塌 / 棋盘伪影 |
| E 全链 | `SW_FACE_FIX=true`，动作迁移 + 超分 + 插帧 + 原声，10 秒 | 47m39s | median 165px ≥ 110px → 平衡档 | 1088×1920 / 60.06fps / 594 帧 / 9.89s / AAC 44.1kHz stereo | 实测脸宽 311.8–363.2px；动作迁移、变装、超分、60fps 插帧、原声合流正常 |

> 补充测试 C（5 秒、开关开启 + 超分 + 插帧）失败：SeedVR2 3 段×81 帧、RIFE 9 段×1.125s 均为约 10.125 秒固定循环，5 秒 / 124 帧素材在第三段切片越界，报 `Source duration: 5.199 ... Target duration: 3.3541667`。带超分/插帧请使用 10 秒标准时长（243 帧）。

### 依赖与注意事项

- 开启 `SW_FACE_FIX` 需安装 `ultralytics` 并在 `models/ultralytics/bbox/` 放置 `face_yolov8m.pt`；关闭时不依赖。
- 开启后增加一次 39 帧质检小样开销；判定 1MP 档时 10 秒正片在 8GB 显存上耗时明显高于平衡档，日常近 / 中景可保持默认关闭。
- 1MP 档需在提示词写清「超远景全身 / 镜头离人物约 5 米 / 人物占画面高度 70%–75% / 脸宽 4%–5% / 左右各留 1/5」，否则容易自行改成中近景。
- 旧版 `SW_1MP` 手动开关已由 `SW_FACE_FIX` 自动分档取代，不再作为正式开关；如需回退请使用 v1.13 或归档的 v1.14。

### 发版素材

- 新增 **远景小脸糊脸修复前后对比图** `assets/examples/action_transfer_v116_face_fix_compare.jpg`（同参考图 / 同提示词 / 同 seed 2026122699，旧平衡档 vs 自动 1MP）。
- 新增 `assets/examples/action_transfer_v116_far_demo.mp4`、`action_transfer_v116_far_faces.jpg`、`action_transfer_v116_far_poster.jpg`、`action_transfer_v116_balance_faces.jpg`。
- 新增在线预览页 `docs/action-transfer-v116-far-preview.html`；README、`docs/action-transfer.md` 与 GitHub Release 均内嵌前后对比图并同步提供入口。

---

---

## [壁纸 v1.3] - 2026-12-26（已被 v1.7 取代）

### 版本定位

**通透校正版**：在 v1.2 模型直出 2K → 4K 链路上新增自研节点 `WQ_TransparencyGrade`，温和补黑白场并清理中性高光偏黄/暗部偏绿；不抠图、不做人物蒙版。对应工作流：`workflows/qwen_wallpaper_4k_v1.3.json`。

### 核心变化

- **新增节点 18 `WQ_TransparencyGrade`**：最长边抽样 ≤512px，按亮度分位数判断灰雾；黑场最多前移 0.05、白场最多后移 0.035（上限 0.995）；只处理低彩度中性像素，`protect_skin` 默认排除肤色；中性高光偏黄加蓝（上限 0.035），中性暗部偏绿减绿（上限 0.03）。
- **默认参数**：`tone_strength 0.55 / cast_strength 0.55 / soft_fill 0 / protect_skin true`；`soft_fill` 对应可选柔光补光，默认关闭，仅逆光/大光比可试 0.15~0.3。
- **提示词升级**：写入「光影层黑白分明 + 颜色层纯净无杂色」的通透描述，以及低磨皮、保留毛孔/细软绒毛、自然肤色不均的真人感约束；默认案例改为「蓝调露台·夜色通透」（seed `2026122661`）。
- **拓扑与布局**：17 节点 / 13 连线 / 5 分区；`SplitImageWithAlpha` 与 RealESRGAN 之间插入节点 18；节点与分组对齐 20px 网格，无重叠。
- **依赖说明**：需更新主仓库节点包并重启 ComfyUI 才能加载 `WQ_TransparencyGrade`；不需要 MediaPipe 人物分割模型。
- **归档与清理**：v1.0 移至 `workflows/archive/qwen_wallpaper_4k_v1.0.json`；根目录保留 v1.3 与上一稳定版 v1.2；v1.1 继续保留在 `workflows/archive/`。
- **预览素材**：新增 `assets/examples/wallpaper_4k/01_terrace_night.jpg`，`hero.jpg` 更新为 v1.3 案例 01。

### 实测

- 案例 01 全链：RTX 5060 8GB 约 **258.5 秒**，输出 `Qwen2.1壁纸_16x9_4K_v1.3_00001_.png`，3840×2160 PNG（7.34 MB）。
- 质检：低端裁剪 1.28%、高端裁剪 0.075%；面部平均亮度 0.404；中性暗部偏绿 -0.0032（无偏绿）、中性高光偏黄 +0.0271；发丝/肩部无光圈，皮肤纹理与细软绒毛可见，无文字水印。
- 已知小备注：案例 01 双手落在画面底边被裁切，仅见部分手背/手指，无多指畸形。
- 案例 02/03 继承 v1.2 提示词与预览图，本版未重新出图复测。

### 兼容性与注意事项

- 旧版节点包会提示节点 18 `WQ_TransparencyGrade` 缺失；请先更新主仓库节点包并重启 ComfyUI。
- CFG=1 时负向提示基本不生效，通透、曝光、数量与画质护栏请写进正向提示词。
- 8GB 显存建议单任务运行，避免与视频工作流并行导致 OOM。

---

## [壁纸 v1.2] - 2026-12-26

### 版本定位

**模型直出版**：移除 v1.1 的自动局部测光调色与人物分割，Qwen-Image 2.1 直出 2K → RealESRGAN 4× → Lanczos 3840×2160。对应工作流：`workflows/qwen_wallpaper_4k_v1.2.json`。

### 核心变化

- **移除自动抠图与调色**：删除 `ColorsCorrectNode`、`easy humanSegmentation`、`GrowMaskWithBlur`、`ImageCompositeMasked`、`MaskPreview` 及对应说明节点，保留模型原始明暗与色彩。
- **直出链路**：`VAEDecode` → `SplitImageWithAlpha` → `ImageUpscaleWithModel`（RealESRGAN 4×）→ `ImageScale`（Lanczos 3840×2160）→ `SaveImage`。
- **零额外自定义节点**：仅需 ComfyUI 原生节点 + Qwen-Image 2.1 三个模型 + `RealESRGAN_x4plus`；不再依赖 `ComfyUI-Easy-Use`、`ComfyUI-KJNodes`、`ComfyUI_Custom_Nodes_AlekPet` 与 MediaPipe 分割模型。
- **结构与布局**：16 节点 / 12 连线 / 5 分区；节点与分组全部对齐 20px 网格，分组间距 ≥120px，主链分组内边距 ≥60/90px，说明卡等宽等高顶对齐。
- **归档与清理**：v1.1 归档至 `workflows/archive/qwen_wallpaper_4k_v1.1.json`；删除 `scripts/wallpaper_local_metering_qc.py`；根目录保留 v1.2 与上一稳定版 v1.0。
- **预览素材**：`assets/examples/wallpaper_4k/01_coast.jpg` 与 `hero.jpg` 更新为 v1.2 直出效果。

### 实测

- 案例 01 全链：RTX 5060 8GB 约 235.8 秒，输出 `Wallpaper_v1.2_test_case01_00001_.png`，3840×2160 PNG（9.24 MB）。
- 亮度核对：2K 原图平均 BT.709 luma 178.72 → v1.2 成图 179.15（仅超分/Lanczos 带来的微小差异）；v1.1 局部压暗版为 137.98。直出保留原图明暗，无人物蒙版边界。
- 案例 02/03 保持原提示词与 seed，不启用任何调色分支。

### 兼容性与注意事项

- v1.1 的 256×256 人物分割 + 扩边/羽化蒙版会在发丝、肩部产生一圈光圈，观感不如模型直出；v1.2 不再做自动抠图/调色，需要明暗调整时请在提示词中写明曝光光线，或自行后期处理。
- CFG=1 时负向提示基本不生效，画质与数量约束请写进正向提示词。
- 8GB 显存建议单任务运行，避免与视频工作流并行导致 OOM。

---

## [壁纸 v1.1] - 2026-12-26（已归档）

> ⚠️ 本版本自动局部测光/人物分割会在发丝、肩部周围产生光圈，已由 v1.2 模型直出版取代并归档，不建议新用户使用。

### 版本定位

在 v1.0 的 2K 起稿 → 4K 超分链路上，新增**局部测光 + 人物保护**：不再用全图平均亮度一刀切压暗，只压背景高光，保持人物脸部与身体原始亮度。对应工作流：`workflows/qwen_wallpaper_4k_v1.1.json`。

### 核心变化

- **人像保护蒙版**：新增 `easy humanSegmentation`（MediaPipe `selfie_multiclass_256x256.tflite`，`mask_components="1,2,3,4,5"`）→ `GrowMaskWithBlur`（expand 4 / blur 4 / fill_holes true），取反相蒙版作为背景区域。
- **仅背景压暗**：`ColorsCorrectNode`（案例 01 默认 `brightness 0.85 / gamma 0.70`）只作为背景压暗候选；`ImageCompositeMasked` 以原 2K 为 destination、压暗结果为 source、背景蒙版为 mask，人物区域保留原始亮度。
- **拓扑与布局**：22 节点 / 19 连线 / 6 分区；新增节点 17–22 归入「③ 局部测光调色」分区，分区与节点无重叠；`MaskPreview` 可直接查看背景蒙版（白=受调色区，黑=人物保护区）。
- **新增模型与依赖**：`ComfyUI-Easy-Use`（`easy humanSegmentation`）、`ComfyUI-KJNodes`（`GrowMaskWithBlur` / `MaskPreview`）、`models/mediapipe/selfie_multiclass_256x256.tflite`。
- **质检脚本**：新增 `scripts/wallpaper_local_metering_qc.py`，按背景 / 人物 / 脸部皮肤 / 身体皮肤分区输出 BT.709 luma 统计和 `local_tone_pass` 判定。
- **预览素材**：`assets/examples/wallpaper_4k/01_coast.jpg` 与 `hero.jpg` 更新为 v1.1 局部压暗效果。

### 实测

- 案例 01 全链：RTX 5060 8GB 约 233.6 秒，输出 3840×2160 PNG；背景 194.0 → 139.1，脸部皮肤 141.3 → 141.3，身体皮肤 151.2 → 148.4，人物不再被连带压暗。
- 案例 02/03 局部调色分支回归通过（节点 8 亮度/伽马=1.0），最大像素差 4–5，QC 判定 `no_person / none`。
- 局部测光 QC：`verdict=background_bright_person_normal`、`action=background_only_darken_protect_person`、`local_tone_pass=true`。

### 兼容性与注意事项

- 需安装 `ComfyUI-Easy-Use`、`ComfyUI-KJNodes`，并下载 `selfie_multiclass_256x256.tflite` 放到 `ComfyUI/models/mediapipe/`。
- 无人像壁纸请把节点 8 亮度/伽马设为 1.0 或 Bypass，避免把整张图当背景压暗。
- 256×256 分割对极细碎发/极小人物可能有 1–3px 边界误差；可用节点 19 的 `expand` / `blur_radius` 微调。

---

## [壁纸 v1.0] - 2026-12-26

### 版本定位

新增横版 4K 壁纸全流程工作流：`workflows/qwen_wallpaper_4k_v1.0.json`，与长视频、动作迁移、人像后期并列，互不依赖。

### 核心内容

- **2K → 4K 全链**：Qwen-Image 2.1 文生图 2560×1440（40 步 / CFG 1 / euler / simple）→ 可选调色 → RealESRGAN_x4plus 4× → Lanczos 3840×2160 → 保存 PNG。
- **可选调色口径**：案例 01 成图配方为“先伽马 1.45，再亮度 ×0.80”；按 `ColorsCorrectNode` 内部先亮度后 `pow(x,1/gamma)` 的实现，节点默认填 `brightness 0.85 / gamma 0.70`。实测输出平均亮度 123.6，与 v5 成图 125.8 相差约 2/255。
- **内置提示词库**：画布下方 MarkdownNote 收纳 3 条完整正向提示词：清晨海岸·元气笑容、未来科幻·蓝调海上都市、夕阳草地·金毛幼犬；默认参数对应案例 01（seed `2026122651`）。
- **结构与布局**：17 节点 / 13 连线 / 6 分组；模型加载、2K 文生图、可选调色、4K 超分保存、案例提示词库分区清晰。
- **文档与素材**：新增 `docs/qwen-wallpaper-4k.md` 与 `assets/examples/wallpaper_4k/`（3 张预览 + 总览图），README 工作流列表同步扩为四条。

### 实测

- RTX 5060 8GB 全链默认参数两次跑通，输出 3840×2160 RGB PNG（约 8.7–9.3 MB）；修正调色参数后实测输出 `wallpaper_wf_v1.0_tonefix_00001_.png` 平均亮度 123.6。
- 案例 03 提示词写“四爪腾空”，实测成片一只前爪抬起、一只靠近地面；已在文档中标注为采样波动，可通过换 seed 调整。

### 注意事项

- `ColorsCorrectNode` 来自 `ComfyUI_Custom_Nodes_AlekPet`；对 RGBA 输入会报 `wrong number of lut entries`，工作流已先用 `SplitImageWithAlpha` 分离 RGB。
- CFG=1 时负向提示基本不起作用，画质与数量约束需写进正向提示词。

---

## [动作迁移 v1.13] - 2026-12-26

### 版本定位

动作迁移工作流**全链整合版**：输入只需人物参考图 + 一段原始动作参考视频，工作流内自动生成深度白模并完成动作迁移、2× 超分与 60fps 补帧。对应工作流：`workflows/minimax_h3_r2v_action_transfer_v1.13.json`。

### 核心变化

- **自动深度白模**：300 VHS_LoadVideo 将原始视频归一化为 24fps / 243 帧 → 301 CreateVideo → 302 DA3 深度子图（Metric Large、10.125s、728、lower_bound_resize、v2_style、0.88MP 内置降采样）→ 303 ImageScaleToTotalPixels（lanczos、0.22MP、16 步）→ H3 `<Video 1>`；无需手工制作深度白模。
- **音频直通**：300 源音轨经 301 / 302 透传，接入 211 参考音频分支与 206 原声覆盖分支；音频有效开关为 `SW_REF AND SW_AUD`。
- **补帧稳定性**：在超分输出与 RIFE 循环之间新增 304 `VRAM_Debug`（ComfyUI-KJNodes；empty_cache / gc_collect / unload_all_models=true），补帧前释放 H3 / SeedVR2 / DA3 模型，避免 16GB 内存被占满导致补帧卡死。
- **RIFE 循环修正**：9 段 × 27 源帧，start=i×1.125s，每段裁前 66 帧，9×66=594 帧@60fps ≈ 9.89s。
- **布局重排**：说明区 / 功能开关区 / 📥 素材区 / ① 自动深度白模 + H3 一采 / ② SeedVR2 超分 / ③ RIFE 补帧 / ④ 音频 + 输出共 7 个独立分区，分区互不交叉、节点无重叠；每个分区标题写明主要工作内容。
- **独立素材区**：素材区只放 2 个输入素材节点，人物参考图在左、原始动作参考视频在右，同一 y 横向对齐、各自隔开；视频节点自带预览，放大预览不会遮挡参考图。
- **发版素材**：新增 v1.13 三方效果对比图（参考图 / 自动深度白模 / 成片）、人物参考图、去除原声与源视频元数据的深度白模视频、v1.13 成片视频；原始参考视频因涉及隐私不随仓库发布。
- **在线预览**：新增 `docs/action-transfer-preview.html` 预览页，支持深度白模与成片同步播放/暂停、共享时间轴、倍速与循环；README、动作迁移文档与 GitHub Release 均提供直达入口。
- **发版清理**：节点 3 参考图与节点 300 视频默认留空；说明卡、参数速查与循环说明同步至 v1.13。

### 工作流结构

- 74 节点 / 92 连线 / 7 分组；节点 302 为 DA3 深度子图（6 节点 + 1 说明卡）。`workflows/archive/` 收纳 v1.12，根目录保留 v1.13 与 v1.11。
- 四个开关：207 `SW_REF`、200 `SW_SUP`、201 `SW_INT`、202 `SW_AUD`，默认全 `true`；节点 212 `SW_REF AND SW_AUD` 控制节点 206 音频分支。
- 输出前缀：`video/MiniMax_H3_ActionTransfer_v1.13`。
- LoRA 保持 `MiniMaxH3TurboLoRA` + `minimax_h3_turbo_v4_step600_ema.safetensors`（strength 1.0）。

### 实测（RTX 5060 8GB / 16GB 内存 / 243 帧 / 10 秒）

- 全链总耗时 **41m28s**（约 00:21:13—01:02:17）：自动深度白模约 2m；H3 一采及解码约 20m08s（其中采样 16m06s）；SeedVR2 3 段超分 15m25s；304 释放模型后 RIFE 9 段补帧 2m36s。
- 输出规格：**1088×1920 / 60fps / 594 帧 / 9.890998s / AAC / 15.32MB**。
- 画面：动作顺序与深度白模 / 参考视频一致，无重复帧、无黑屏；人物参考图与场景延续正常。
- 音频：复用参考视频原声，与参考音轨相关系数 0.996；RMS -14.5 dB，峰值 0.951，无静音段。
- 与 v1.11 相比总耗时增加约 7m15s（34m13s → 41m28s），主要来自自动深度白模链路（模型加载 + 推理）与补帧前的模型卸载；超分与补帧段耗时基本持平。

### 兼容性与注意事项

- 实测环境：ComfyUI v0.34.3（秋叶整合包）、Python 3.12.10、PyTorch 2.8.0+cu129；需支持原生 Loop、子图（Nodes 2.0）、Depth Anything 3 节点与 ComfyUI-KJNodes（VRAM_Debug）。
- 8GB 显存 + 16GB 内存环境：保持 Dynamic VRAM 开启，启动器关闭「智能显存优化」（`--disable-smart-memory`）；保留节点 304 的 `unload_all_models=true`。
- `SW_REF=false` 只切换送入 H3 的输入；深度上游分支仍会被 ComfyUI 求值，不会自动跳过。
- 单镜上限 10.125 秒；更长素材仅取前 243 帧；超分细节与手指、人脸自然度仍受模型采样影响。

---

## [动作迁移 v1.12] - 2026-12-25

### 版本定位

动作迁移全链自动深度白模的**开发迭代版**，首次将 DA3 深度估计并入工作流，免去手工制作深度白模。对应工作流：`workflows/archive/minimax_h3_r2v_action_transfer_v1.12.json`。

### 主要变化

- 新增 300 / 301 / 302 / 303 自动深度链路：原始视频 24fps/243 帧归一化 → DA3 深度子图 → 0.22MP 深度降采样 → H3。
- 302 DA3 子图内部链路：`Video Slice` → `GetVideoComponents` → `ImageScaleToTotalPixels`（0.88MP）→ `LoadDA3Model`（Metric Large）→ `DA3Inference`（728 / lower_bound_resize）→ `DA3Render`（depth / v2_style）。
- 源音轨经 300 → 301 → 302 音频直通，接入 211 / 206 音频开关。
- 本地全链验证中发现补帧前内存不足与模型加载等待问题，由 v1.13 通过 304 释放节点、RIFE 参数修正与运行配置调整解决。

---

## [项目文档整理] - 2026-12-24

- README 精简为项目门户：三条工作流以卡片 + 对照表呈现，详细内容拆入独立文档
- 新增长视频导演台详细文档 `docs/minimax-longvideo.md`（原 README 长视频章节完整迁移）
- 人像后期文档补充总览图与 9:16 裁切说明图，统一面向社区用户的表述
- 新增文档配图：`assets/examples/photo_enhance/portrait_hero.jpg`、`crop_9x16_guide.jpg`

---

## [人像后期 v0.12] - 2026-12-24

### 版本定位

新增第三条工作流线：**人像后期**（单张人像照片 → 保留原有元素做受控重绘美化 + 氛围感水光妆 + 单反背景虚化 + 全图 4K 真实细节重建）。与长视频导演台、动作迁移并行、互不依赖；版本号 **v0.12**。

### 新增

- 工作流：`workflows/portrait_photo_enhance_v0.12.json`（UI 工作流，29 节点 / 4 分组 / 2 张 Markdown 说明卡，含完整安装、参数、性能与 FAQ）
- 自定义节点：`custom_nodes/ComfyUI-PhotoEnhancePost/`（`nodes.py`、`__init__.py`、`requirements.txt`、`README.md`）
- 文档：`docs/portrait-photo-enhance.md`（定位、链路、效果对比、指标、安装模型、参数、性能、质检、限制、复现）
- 公开示例：`assets/examples/photo_enhance/`（明亮/暗光整图前后对比、1:1 脸部/服饰/背景细节对比）
- GitHub Release `portrait-v0.12`：4K 原始输出 PNG、输入测试图与对比素材

### 核心能力

1. **原有元素优先**：Qwen-Image 2.1 受控重绘以原图为唯一事实来源，锁定五官、妆容、发型、服饰版型/颜色/面料、配饰与背景；白色/浅色服饰不变奶油白，只增强织纹质感。
2. **参考图亮度自适应**：节点 40/100 `auto_exposure=true`；暗图自动提亮、提肤色、去黄；亮图接近零提亮 + 高光软肩，避免洗白过曝。
3. **唯一默认风格：氛围感水光妆**：局部水光 + 眼下牛奶粉腮红 + 珊瑚蜜桃水光唇，已包含瓷感肌肤的通透特性，无 A/B 预设。
4. **保护眼肤细节**：眼周保留 50% 原图；不重画瞳孔/虹膜、不放大眼睛、不漂白眼白；保留毛孔/细绒毛，拒绝塑料磨皮与液化。
5. **全图 4K 真实细节重建**：RealESRGAN 亮度细节层 + Lanczos 色度/结构锚定在全图融合（全图 L 细节 0.82 / 皮肤 0.64 / 色度 0.12），全像素参与而非局部锐化。
6. **单反背景虚化**：MediaPipe 人像分割保护主体，多半径散景 + 高光柔化，主体边缘羽化。
7. **自动质检预警**：检查亮度/高光溢出、皮肤亮度/去黄/纹理、眼部细节能量/色度/结构相关，亮图/暗图两套阈值。

### 实测性能（RTX 5060 8GB / 1088×1920 → 2160×3840）

| 场景 | 耗时 | 峰值显存 | 平均 GPU 利用率 | 输出大小 |
|---|---:|---:|---:|---:|
| 明亮场景 | 105.3s | 7395 MiB / 8151 MiB | 78.6% | 7.75 MB |
| 暗光场景 | 101.0s | 7437 MiB / 8151 MiB | 82.0% | 6.45 MB |

| 效果指标 | 明亮场景 | 暗光场景 |
|---|---:|---:|
| 全局平均亮度 L（0–255） | 145.8 → 155.2 | 20.5 → 28.7 |
| 高光 ≥245 像素占比 | 8.47% → 8.31% | 0.65% → 0.52% |
| 皮肤 L | 149.7 → 160.6 | 63.7 → 138.6 |
| 皮肤去黄（b 降低） | 4.5 | 2.0 |
| 皮肤纹理保留比 | 0.87 | 1.29 |
| 眼部细节能量 | 1.05 | 1.39 |
| 眼部色度偏移 Δ(a,b) | 2.73 | 3.21 |

### 兼容性

- 自定义节点依赖：`torch`、`numpy`、`Pillow`、`mediapipe`、`opencv-python`、`scikit-image`。
- 模型：Qwen-Image 2.1 int8 UNet `qwen_image_2.1_int8_convrot.safetensors`、Qwen3VL 8B int8 CLIP `qwen3vl_8b_int8_convrot.safetensors`、Qwen VAE `qwen_image_2.1_vae_bf16.safetensors`、`RealESRGAN_x4plus.safetensors`。
- 工作流使用 ComfyUI 的 Qwen-Image 2.1 节点与 `UpscaleModelLoader`；需先在节点 10 选择自己的照片（默认留空）。
- 无网络上传，节点只在本地 ComfyUI 进程内通过张量处理图像。

### 已知限制

1. 不做智能扩图/补边；原图比例与 9:16 差异过大时只在最大保留范围内裁切。
2. 严重遮挡、极小脸或背影图无法稳定触发妆容/皮肤蒙版。
3. 原图已高光溢出的区域无法恢复不存在的细节，建议使用曝光正常的原图。
4. 自动质检为预警，亮图大光比/逆光/夜景强光源可能出现高光分位或眼部高频结构预警，需 1:1 人工复核。
5. 8GB 显存峰值约 7.4GB，建议单任务运行；6GB 显存不保证稳定。

---

## [动作迁移 v1.11] - 2026-12-21

### 版本定位

新增第二条工作流线：**动作迁移**（动作参考视频 + 人物参考图 → 视频，内建 2× 超分与 60fps 补帧）。
与长视频导演台并行、互不依赖，版本号独立演进（导演台 2.x / 动作迁移 1.x）。本次为首个公开版本，对应版本 v1.11。

### 新增

- 工作流：`workflows/minimax_h3_r2v_action_transfer_v1.11.json`（UI 工作流，含 3 张说明卡）
- 文档：`docs/action-transfer.md`（用途、链路、参数、耗时、提示词写法、FAQ、已知限制）
- 演示素材：`assets/examples/action_transfer_demo.mp4`（1088×1920 / 60fps / 9.9s）、`assets/examples/reference_motion.mp4`（352×640 / 24fps，纯深度灰度动作参考）、`assets/examples/action_transfer_demo_poster.jpg`
- README 新增两条工作流的导航与本节简介

### 核心能力

1. **四段流水线**：H3 Ref2VA 一采（544×960 / 243 帧 / 24fps / 8 步）→ SeedVR2 ×2 超分（1088×1920）→ RIFE ×5 补帧（60fps）→ 音频合流，全部用 ComfyUI 原生 Loop 节点做分段循环。
2. **四开关可拆**：`SW_REF`（参考视频）/ `SW_SUP`（超分）/ `SW_INT`（插帧）/ `SW_AUD`（原声），任意组合可单独验证某段能力；`SW_REF=false` 时自动切到「单图 + 提示词」模式并使用模型自生成音轨。
3. **8GB 显存可用**：H3 一采用「低显存注意力 + 分块前馈 + 内置稀疏注意力 sol-attn」三段补丁链，SeedVR2 走 int8 + 25 帧内层分块。
4. **提示词通配**：外观只写「以 `<Picture 1>` 为准」，不写死发型服饰配饰；脸部表演按拍点写时间轴（睁眼基线 + 快速眨眼 + 眉峰/嘴角变化）；律动节奏写成可数的次数与秒数。
5. **参考视频降采样方案**：视觉编码器按 2fps 采参考帧，参考视频先降到 352×640 / 24fps 可将参考 token 从约 2.4 万降到约 5500，避免 8GB 溢出。

### 测试效能（RTX 5060 8GB / 243 帧 / 10 秒）

| 项 | 实测值 |
|---|---|
| 全链总耗时 | 34m13s（2053.5s） |
| 其中 H3 一采 | 855s（41.6%） |
| 其中 SeedVR2 超分 | 900s（43.8%） |
| 其中 RIFE 补帧 | 132s（6.4%） |
| 其中 VAE 解码与合流 | 165s（8.0%） |
| 峰值显存 | 7.23 GB |
| 输出规格 | 1088×1920 / 60fps / 594 帧 / 9.89s / 12.7 MB |

| 局部组合 | 耗时 | 输出规格 |
|---|---|---|
| 动作迁移直出 | 1065s | 544×960 / 24fps / 10.1s |
| 动作迁移 + 补帧 | 1085s | 544×960 / 60fps / 594 帧 |
| 动作迁移 + 超分 | 1023s | 1088×1920 / 24fps（一采命中缓存） |
| 提示词直出 | 675s | 544×960 / 24fps |
| 提示词直出 + 补帧 | 75s | 544×960 / 60fps（一采命中缓存） |

### 与 v1.0 的差异（性能优化）

| 项 | v1.0 | v1.11 |
|---|---|---|
| H3 注意力 | 稠密 | 后 4 步走内置稀疏注意力 `sol-attn`（tau 1.3，0.4–0.9） |
| SeedVR2 内层重叠 | 3 | 1（每段 chunk 由 7+6 降为 7+4） |
| 全链耗时 | 42m05s | 34m13s |
| 峰值显存 | 7.55 GB | 7.23 GB |

### 兼容性

- ComfyUI 需支持原生 Loop 节点（StartLoop / EndLoop）与 Nodes 2.0。
- 依赖：`ComfyUI-MiniMax-H3-Turbo`（Turbo LoRA / Sampler）、`ComfyUI-SeedVR2_VideoUpscaler`、`ComfyUI-Frame-Interpolation`、`ComfyUI-VideoHelperSuite`、`ComfyUI-Easy-Use`（simpleMath）。
- 模型：MiniMax-H3 Ref2VA pruned int8 + Qwen3-VL 编码 + H3 Video/Audio VAE、SeedVR2 3B int8、RIFE 4.26 heavy，LoRA 用 `minimax_h3_turbo_v4_step600_ema.safetensors`（必须走 Turbo 专用节点，标准 LoraLoader 无法正确注入时间条件）。
- 提示词为中文正文，`<Subject 1>` / `<Picture 1>` / `<Video 1>` / `<Audio 1>` 标签保留英文，需与接线一致。
- 工作流中参考图为空、参考视频/音轨使用示例文件名，首次使用需自行指定素材。

### 已知限制

1. 参考视频轨迹优先于提示词：参考视频里有低头、闭眼、手挡脸，成片大概率复现；要自由表演请关 `SW_REF`。
2. 构图由参考视频决定，腰部以上中近景；要全身或更宽留白需改白模尺寸与景别提示词。
3. 补帧后时长略短：594 帧 ≈ 9.89s（源 10.125s，为分块边界不插值损耗）。
4. 超分后脸部锐度比一采原图低约 10%（int8 + 分块计算），可提高 denoise 或换后处理做 A/B。
5. 提示词里写「厘米 / 倍数」不会加大动作位移量，只会退化成小幅度高频抖动；位移量需在几何层处理。

---

## [v2.1.0] - 2026-09-25

### 版本定位

多节点工作流版本（非导演台），在v1.4.2基础上持续优化。导演台版本见v2.0.0。

### 核心改进

#### 1. 音频连续性修复（重大）

- **问题根因**：v1.4.2的MiniMaxH3MotionContext只连接context_latent，context_audio和audio_vae均为None，导致段间音频衰减
- **解决方案**：sg_b子图新增context_audio输入端口，主图建立4条段间audio连接，实现视频+音频双上下文传递
- **效果**：各段振幅稳定（0.157-0.162），无衰减，段间边界差异1%-31%（正常内容变化）

#### 2. 性能优化

- **context_length**：从22帧降到5帧（导演台最低值），提升为子图输入端口可灵活调整
- **audio_context_length**：从24（1秒）降到12（0.5秒），提升为子图输入端口
- **效果**：5段×3秒耗时从56分钟（v1.5.0开发版）降到41分钟（v2.1.0），优化27%
- **采样步数**：保持4步（Larry LoRA最低推荐）

#### 3. 镜头语言优化

- **景别层次化**：从全部"极特写"改为大特写→中近景→侧面特写→中景→中近景，有节奏变化
- **时间分段设计**：每个镜头按0-1s/1-2s/2-3s分段设计动作，有起承转合
- **运镜多样化**：固定+呼吸感、缓慢横移、低角度跟拍、从上往下摇移、缓慢推近
- **叙事逻辑**：从面部表情→身体曲线→动作展示→情绪收尾，而非简单的身体部位扫描

### 测试效能（RTX 5060 8GB）

| 项目 | 值 |
|---|-----|
| 工作流版本 | v2.1.0 多节点工作流 |
| 分镜头数量 | 5 段 |
| 每段时长 | 3 秒 |
| 总视频时长 | 约 15 秒 |
| 分辨率 | 0.3MP（9:16 竖屏） |
| 采样步数 | **4 步**（simple 调度器） |
| Larry Turbo LoRA | v4 step600 |
| context_length | 5帧（可调） |
| audio_context_length | 12帧（可调） |
| 输出格式 | MP4（带音频） |
| **总耗时** | **约 41 分钟** |

### 与 v2.0.0 对比

| 指标 | v2.0.0（导演台） | v2.1.0（多节点工作流） |
|---|-----------|-------------|
| 架构 | 自定义节点，动态增删 | 静态工作流，固定5段 |
| 音频连续性 | trim+交叉淡入淡出 | context_audio上下文传递 |
| 可调参数 | 节点内统一编辑 | 子图输入端口灵活调整 |
| 适用场景 | 需要灵活增减分镜头 | 固定5段标准人像写真 |

### 兼容性

- ComfyUI >= 0.34.3
- 依赖：ComfyUI-VideoHelperSuite、ComfyUI-Custom-Scripts、ComfyUI-H3-Motion-Context
- 推荐：ComfyUI-MiniMax-H3-Turbo（Larry加速）

---

## [v2.0.0] - 2026-09-03

### 架构级大版本变更

从静态工作流升级为**自定义节点包导演台**，实现真正的动态分镜头增删功能。

### 核心新功能

- **自定义节点包**：`MiniMaxH3LongVideoDirector` 导演节点，一个节点替代50+节点的复杂工作流
- **动态分镜头管理**：可视化UI，支持1-N段动态增删，最少保留1段
- **五段式人像写真模板**：内置头→肩颈胸→腰臀→腿→上半身ending pose的专业镜头调度
- **分镜头独立编辑**：每个分镜头可独立设置提示词、时长、随机种子

### 音画衔接优化

- **画面硬切**：分镜头之间硬切（Cut），符合电影分镜头语言，无重影模糊
- **音频交叉淡入淡出**：100ms等功率交叉淡化，解决衔接处静音和卡顿
- **音频静音裁剪**：自动trim首尾静音，提升衔接自然度
- **纯乐器配乐控制**：提示词中明确指定纯乐器配乐，避免人声歌唱

### 性能优化

- **bypass模式**：low_vram=false，速度更快，画质更锐利
- **context_length=5**：最小上下文帧数，速度最快
- **5步采样**：Larry Turbo v4 LoRA，质量与速度平衡
- **2段×3秒仅需13分钟**（RTX 5060 8G），比之前提升35%

### 提示词规范

- **六段式中文结构**：主体定义、概述、保留分析、详细描述、整体音景、非剧情音乐
- **五段式模板提示词**：专业人像写真镜头调度，每段局部特写避免人脸崩坏

### 安装方式

- **git clone即装即用**：仓库根目录直接作为节点包，clone到custom_nodes即可使用
- 支持ComfyUI Manager安装

### 兼容性

- ComfyUI >= 0.34.3
- 依赖：ComfyUI-VideoHelperSuite、ComfyUI-Custom-Scripts
- 推荐：ComfyUI-MiniMax-H3-Turbo（Larry加速）

### 测试效能（RTX 5060 8GB）

| 项目 | 值 |
|---|-----|
| 工作流版本 | v2.0.0 导演台 |
| 分镜头数量 | 2 段 |
| 每段时长 | 3 秒 |
| 总视频时长 | 约 6 秒 |
| 分辨率 | 0.3MP（9:16 竖屏） |
| 采样步数 | **5 步**（simple 调度器） |
| Larry Turbo LoRA | v4 step600，bypass模式 |
| 输出格式 | MP4（带音频） |
| **总耗时** | **约 13 分钟** |

### 与 v1.4.2 对比

| 指标 | v1.4.2（静态工作流） | v2.0.0（导演台） |
|---|------------|---------|
| 架构 | 静态工作流，固定5段 | 自定义节点，动态增删 |
| 分镜头数量 | 固定5段 | 最少1段，无上限 |
| 安装方式 | 手动加载JSON | git clone即装即用 |
| 分镜头编辑 | 5个独立提示词节点 | 节点内统一编辑界面 |
| 音频衔接 | 链式参考 | trim+100ms交叉淡入淡出 |
| 画面衔接 | 硬切 | 硬切 |
| 默认采样步数 | 4步 | 5步 |
| 6秒视频耗时 | ~10分钟 | ~13分钟 |
| 15秒视频耗时 | ~20-24分钟 | ~30分钟（预估） |

---

## [v1.4.2] - 2026-09-02

### 核心改进

- **采样步数 8→4 步**：性能提升约40%
  - 耗时从36.6分钟降至20-24分钟
  - 音频有轻微衰减但可接受，画面镜头表现更丰富
- **镜头语言全面优化（青春活力版）**：
  - 头→胸→臀→腿→上半身ending的身体部位特写序列
  - 极特写构图，禁止中远景，避免0.3MP低分辨率下人脸崩坏
  - 人物动态增强：姿态生动有张力，发丝飞扬，表情灵动
- **音频提示词优化**：
  - 明确纯乐器配乐约束，减少伪语言人声生成
  - 轻快钢琴与吉他旋律，青春活力感
- **随机种子randomize**：每次生成不同结果，避免重复

### 测试效能（RTX 5060 8GB）

| 项目 | 值 |
|---|-----|
| 工作流版本 | v1.4.2 |
| 分镜头数量 | 5 段 |
| 每段时长 | 3 秒 |
| 总视频时长 | 约 15 秒 |
| 分辨率 | 0.3MP（9:16 竖屏，416×736） |
| 采样步数 | **4 步**（simple 调度器） |
| Larry Turbo LoRA strength | 1.0 |
| context_length | 22 帧 |
| audio_context_length | 24 帧 |
| 输出格式 | MP4（带音频） |
| **总耗时** | **约 1200-1440 秒（20-24 分钟）** |

### 与 v1.4.1 对比

| 指标 | v1.4.1（8步） | v1.4.2（4步） |
|---|--------|--------|
| 耗时 | ~36.6分钟 | ~20-24分钟（-40%） |
| 画面延续性 | 良好 | 保持同等水平 |
| 镜头语言 | 中近景，有人脸崩坏 | 极特写，避免人脸崩坏 |
| 人物动态 | 偏缓慢僵硬 | 青春活力，生动 |
| 音频质量 | 最佳 | 轻微衰减，可接受 |
| 音频人声 | 偶有伪语言 | 明确约束，减少人声 |

### 注意事项

- 4步采样在性能和质量间取得平衡，适合大多数场景
- 对音质要求高的用户可将BasicScheduler步数改回8步
- 极特写镜头设计适合人像写真，不适合需要全景展示的场景

---

## [v1.4.1] - 2026-09-01

### 核心改进

- **采样步数 5→8 步**：音频质量显著提升
  - 消除后续段落音质衰减现象（v1.4.0中最后一段音频几乎无法使用）
  - 消除音频卡顿和重复现象
  - 各分镜音频风格统一，连贯性大幅改善
  - 原理：Larry Turbo LoRA作者指出步数太少会"thicken the sound"（音频变浑浊），8步是音质与速度的均衡点
- **CreateVideo 替换为 VHS_VideoCombine**：
  - CreateVideo的api_node=False在某些执行路径下会被跳过
  - VHS_VideoCombine支持API和前端运行，执行更稳定
- **Markdown Note 更新**：含v1.4.0 vs v1.4.1性能对照表

### 测试效能（RTX 5060 8GB）

| 项目 | 值 |
|---|-----|
| 工作流版本 | v1.4.1 |
| 分镜头数量 | 5 段 |
| 每段时长 | 3 秒 |
| 总视频时长 | 约 15 秒 |
| 分辨率 | 0.3MP（9:16 竖屏，416×736） |
| 采样步数 | **8 步**（simple 调度器） |
| Larry Turbo LoRA strength | 1.0 |
| context_length | 22 帧 |
| audio_context_length | 24 帧 |
| 输出格式 | MP4（带音频） |
| **总耗时** | **2196.5 秒（36.6 分钟）** |

### 与 v1.4.0 对比

| 指标 | v1.4.0（5步） | v1.4.1（8步） |
|---|--------|--------|
| 耗时 | ~22分钟 | ~36.6分钟（+66%） |
| 画面延续性 | 良好 | 保持同等水平 |
| 音频衰减 | 严重，末段崩坏 | 轻微，可接受 |
| 音频卡顿/重复 | 有 | 消除 |
| 音频连贯性 | 差 | 大幅提升 |

### 注意事项

- 8步采样耗时增加约66%，但音频质量提升显著
- 如需快速测试画面，可临时将BasicScheduler步数降为5步
- 正式产出建议使用8步默认配置

---

## [v1.4.0] - 2026-08-30

### 核心改进

- **引入 H3 Motion Context 社区方案**：基于 [NikoDemon80/ComfyUI-H3-Motion-Context](https://github.com/NikoDemon80/ComfyUI-H3-Motion-Context)，通过 latent 上下文传递实现画面+音频无缝衔接
- **子图化架构**：
  - `sg_a`（第1段）：独立生成，无上下文输入
  - `sg_b`（第2-5段）：接收上一段 latent 作为上下文，链式传递
  - 子图间直接 LATENT 连接，替代 Save/Load Latent，确保执行顺序严格从上到下
- **Trim 节点优化**：移除固定帧，fps 常量节点(24.0)直接连接，不依赖 widget 默认值
- **链式 ImageBatch**：替换单节点5输入为4个链式2输入节点，兼容 ComfyUI 原生 ImageBatch
- **7区域布局优化**：
  - 区域1：设置类（参考图/模型/分辨率/分镜头时长/采样器）
  - 区域2：提示词编辑（通用提示词 + 5段分镜头提示词）
  - 区域3：提示词拼接（5个 StringFunction 节点）
  - 区域4：视频生成子图（sg_a + 4个 sg_b）
  - 区域5：音频拼接（链式 AudioConcatenate）
  - 区域6：视频拼接 + CreateVideo + SaveVideo
  - 区域7：Markdown Note 参数指南
- **各分镜头默认时长 3 秒**：快速测试友好
- **禁用子图缓存**：确保每段重新执行，不复用缓存结果

### 新增依赖

- [ComfyUI-H3-Motion-Context](https://github.com/NikoDemon80/ComfyUI-H3-Motion-Context) — H3 Motion Context 上下文传递节点

### 测试效能（RTX 5060 8GB）

| 项目 | 值 |
|---|-----|
| 工作流版本 | v1.4.0 |
| 分镜头数量 | 5 段 |
| 每段时长 | 3 秒 |
| 总视频时长 | 约 15 秒 |
| 分辨率 | 0.3MP（9:16 竖屏，416×736） |
| 采样步数 | 5 步（simple 调度器） |
| Larry Turbo LoRA strength | 1.0 |
| context_length | 22 帧 |
| audio_context_length | 24 帧 |
| 输出格式 | MP4（带音频） |
| **总耗时** | **1326.8 秒（22 分 6 秒）** |

### 注意事项

- v1.4.0 耗时略高于 v1.3.1 是因为 Motion Context 增加了上下文编码/解码开销，但音画连贯性显著提升
- ComfyUI 版本要求 v0.34.0 及以上（含原生 H3 AV-mask 支持）
- v1.4.0 存在音频衰减问题，已在 v1.4.1 中通过8步采样解决

---

## [v1.3.1] - 2026-08-29

### 核心改进

- **音频星形参考方案**：第2-5段音频参考第1段最后1秒，减少音频风格跳变
- **CrossFade 视频过渡**：分镜头间添加交叉淡化过渡帧，减少硬切跳变
- **Protected Audio-Tail 探索**：尝试音频尾部保护传递方案

### 测试效能（RTX 5060 8GB）

- 5段×3秒=15秒视频，0.3MP分辨率
- 总耗时约 15-18 分钟

---

## [v1.2.0] - 2026-08-29

### 核心改进

- **5段分镜头长视频基础版**：从 v1.0.0-beta 演进，稳定的5段分镜头拼接
- **Larry 加速集成**：MiniMax-H3-Turbo 节点，5步采样
- **尾帧衔接**：上一段尾帧作为下一段首帧参考
- **通用提示词 + 分镜头提示词拼接**：StringFunction 节点自动拼接

### 测试效能（RTX 5060 8GB）

- 5段×3秒=15秒视频，0.3MP分辨率
- 总耗时约 18-20 分钟

---

## [v1.0.0-beta] - 2026-08-29

### 核心改进

- **六区域布局优化**：从五区域升级为六区域，提示词编辑与拼接分离
- **稳定输出方案**：放弃 VHS_VideoCombine（参数复杂、易报错），回到 v0.9 验证稳定的 CreateVideo + SaveVideo 方案
- **节点零重叠**：所有节点位置经过计算，无重叠
- **参考图默认留空**：工作流中不嵌入本地文件路径

### 测试效能（RTX 5060 8GB）

| 项目 | 值 |
|---|-----|
| 分镜头数量 | 5 段 |
| 每段时长 | 4 秒 |
| 总视频时长 | 约 20 秒 |
| 分辨率 | 0.3MP |
| 采样步数 | 5 步 |
| **总耗时** | **1346.62 秒（22.44 分钟）** |

---

## [v0.9.0] - 2026-08-28

### 核心改进

- **初始5段分镜头拼接版本**：从单段视频升级为5段分镜头拼接
- **通用提示词节点**：人物/场景/音频约束统一管理
- **Larry Turbo LoRA v4-600 加速**：6步采样
- **每段分镜头独立时长控制**：秒为单位，自动换算帧数
- **全局分辨率选择器**：统一控制画质
- **画面和音频自动拼接**：ImageBatch + AudioConcatenate

### 测试效能（RTX 5060 8GB）

- 5段×3秒=15秒视频，0.3MP分辨率，6步采样
- 总耗时约 18-22 分钟

---

## 版本说明

- **当前主推版**：v2.1.0（多节点工作流，音频连续性修复+镜头语言优化）
- **上一个稳定版**：v2.0.0（导演台版本，回退备用）
- **归档版本**：v1.4.2、v1.4.1、v1.4.0、v1.3.1、v1.2.0、v1.0.0-beta、v0.9.0（存放在 `workflows/archive/` 目录）

### 版本号规则

- **主版本号**：不兼容的架构变更
- **次版本号**：向下兼容的功能性新增
- **修订号**：向下兼容的问题修正

### 归档规则

- `workflows/` 根目录只保留两个版本：当前主推版 + 上一个稳定版
- 更早版本迁移到 `workflows/archive/` 目录
- 归档文件保留原始文件名，不重命名