﻿# 🎬 ComfyUI MiniMax-H3 影像工作流

六条互不依赖的 ComfyUI 工作流，覆盖**长视频生成**、**动作迁移**、**人物资产四视图**、**人物参考图（锁五官换装换景）**、**人像后期**与**横版 4K 壁纸生成**。每个工作流独立演进版本，按需取用。

> **仓库命名说明**：仓库名 `comfyui-minimax-h3-r2v-longvideo` 沿用了最初的 MiniMax-H3 长视频导演台名称；当前仓库已扩展为六条互不依赖的影像工作流统一代码仓（长视频导演台 / 动作迁移 / 人物资产四视图 / 人物参考图 / 人像后期 / 4K 壁纸），各工作流独立版本、独立文档、按需取用。

![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-ComfyUI-blue)
![LongVideo](https://img.shields.io/badge/LongVideo-v2.15.0-orange)
![ActionTransfer](https://img.shields.io/badge/Action%20Transfer-v1.16-purple)
![CharacterAsset](https://img.shields.io/badge/Character%20Asset-v0.3-pink)
![CharacterRef](https://img.shields.io/badge/Character%20Ref%20Identity%20Swap-v1.0-ff69b4)
![Portrait](https://img.shields.io/badge/Portrait%20Photo%20Enhance-v0.12-brightgreen)
![Wallpaper](https://img.shields.io/badge/Wallpaper%204K-v1.3-amber)
![GPU](https://img.shields.io/badge/GPU-RTX%205060%208GB-red)

<table>
<tr>
<td align="center" width="16%">
  <a href="docs/minimax-longvideo.md"><img src="assets/examples/longvideo_v215_deflicker_compare.jpg" alt="长视频导演台 v2.15.0 背景低频闪烁修复对比" height="220"></a><br>
  <b>长视频导演台 v2.15.0</b><br>
  <sub>背景闪烁修复 · 按钮修复 · 远景小脸修复</sub>
</td>
<td align="center" width="16%">
  <a href="docs/action-transfer.md"><img src="assets/examples/action_transfer_v116_face_fix_compare.jpg" alt="动作迁移 v1.16 远景糊脸修复前后对比" height="220"></a><br>
  <b>动作迁移 v1.16</b><br>
  <sub>远景糊脸修复 · 自动分档 · 2× 超分 · 60fps</sub>
</td>
<td align="center" width="16%">
  <a href="docs/character-asset-sheet.md"><img src="assets/examples/character_asset/character_asset_v03_hero.jpg" alt="人物资产四视图 v0.3 文生 / 参考图二合一" height="220"></a><br>
  <b>人物资产四视图 v0.3</b><br>
  <sub>文生 / 参考图二合一 · 2K→4K</sub>
</td>
<td align="center" width="16%">
  <a href="docs/portrait-photo-enhance.md"><img src="assets/examples/photo_enhance/bright_after.jpg" alt="人像后期" height="220"></a><br>
  <b>人像后期 v0.12</b><br>
  <sub>氛围感水光妆 · 自适应亮度 · 4K</sub>
</td>
<td align="center" width="16%">
  <a href="docs/qwen-wallpaper-4k.md"><img src="assets/examples/wallpaper_4k/01_terrace_night.jpg" alt="横版 4K 壁纸" height="220"></a><br>
  <b>横版 4K 壁纸 v1.3</b><br>
  <sub>通透校正 · 真人质感 · 4K 超分</sub>
</td>
<td align="center" width="16%">
  <a href="docs/character-ref-identity-swap-v10-preview.html"><img src="assets/examples/character_ref_identity_swap/identity_swap_hero.jpg" alt="人物参考图 v1.0 锁五官换装换景双方案对比" height="220"></a><br>
  <b>人物参考图 v1.0</b><br>
  <sub>锁五官 · 换装换景 · A/B 双方案</sub>
</td>
</tr>
</table>

---

## 🧭 六条工作流

| 工作流 | 版本 | 输入 → 输出 | 核心能力 | 文档 |
|---|---|---|---|---|
| **长视频导演台** | v2.15.0 | 参考图 + 分镜提示词 → 带音频长视频 | 多段分镜、镜头与运镜、段间 audio 上下文延续、Larry Turbo 加速、远景小脸自动修复（`SW_FACE_FIX` 默认关，开启后原生 1MP 768×1344 → SeedVR2 ×1.4167）、自然曝光修正；v2.15 新增 `deflicker` 背景低频闪烁抑制（默认开，可关） | [minimax-longvideo.md](docs/minimax-longvideo.md) · [▶ 在线预览](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html) |
| **动作迁移** | v1.16 | 人物参考图 + 动作参考视频 → 10 秒竖版短片 | **远景小脸糊脸修复**：可选 `SW_FACE_FIX` 自动质检分档（默认关，39 帧小样 → 1MP 档）；保留自动深度白模、动作与节拍迁移、SeedVR2 超分、RIFE 60fps | [文档](docs/action-transfer.md) · [▶ 在线预览](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v116-far-preview.html) |
| **人物资产四视图** | v0.3 | 中文提示词 / 人物参考图 → 3840×2160 四视图 PNG | **文生 / 参考图二合一**：19 节点 / 5 分组，1 个布尔开关驱动正负向双 SwitchNode（默认文生，开启后保留参考图人物与原始场景）；2K 原生 2560×1440 → RealESRGAN 4× → Lanczos 4K；服务端实测 103.3–317.0s | [character-asset-sheet.md](docs/character-asset-sheet.md) · [▶ 在线预览](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html) |
| **人物参考图 · 锁五官换装换景** | v1.0 | 人物身份参考图 + A/B 造型提示词 → 768×1344 PNG × 2 | **只锁五官、不锁造型**：保留脸型、五官比例、眼型、鼻型、唇形与面部骨相；发型可保留，服饰 / 妆容 / 配饰 / 场景 / 构图全部重设计；A/B 同 seed 双路并行；15 节点 / 4 分组，实测 88.4–113.0s | [character-ref-identity-swap.md](docs/character-ref-identity-swap.md) · [▶ 在线预览](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html) |
| **人像后期** | v0.12 | 单张人像照片 → 4K 竖版 PNG | 原有元素优先、参考图亮度自适应、氛围感水光妆、单反浅景深、全图 4K 细节 | [portrait-photo-enhance.md](docs/portrait-photo-enhance.md) |
| **横版 4K 壁纸** | v1.3 | 中文提示词 → 3840×2160 PNG | Qwen-Image 2.1 2K 直出、分位数通透校正（补黑白场 + 去黄/去绿）、不抠图、RealESRGAN 4× + Lanczos 4K、内置 3 条完整提示词 | [qwen-wallpaper-4k.md](docs/qwen-wallpaper-4k.md) |

> ▶ **长视频导演台 v2.15.0 在线预览**：[背景闪烁修复演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html)（实测成片 + OFF/ON 受控对比 + 数据表）
> ▶ **长视频导演台 v2.15.0**：新增逐镜 `deflicker` 低频亮度稳定，抑制 H3 背景亮窗/墙面间歇性闪烁（窗区相邻帧亮度 std 2.05→0.74，受控 A/B 2.05→0.48），默认开启、可关闭；同时包含 v2.14 按钮修复与 v2.13 远景小脸修复。
> ▶ **长视频导演台 v2.13.0 在线预览（早期稳定版 · 已归档）**：[远景小脸修复 + 曝光修正演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v213-preview.html)（含 OFF / ON 实测成片与第19帧对比）
> ▶ **动作迁移 v1.16 在线预览**：[远景小脸糊脸修复演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v116-far-preview.html)（含修复前后对比、10 秒实测成片与 6 帧人脸放大）
> ▶ **动作迁移 v1.13 同步预览**：[深度白模 ↔ 成片同步播放](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html)（支持同步播放/暂停、共享时间轴、倍速与循环）
> ▶ **人物参考图 v1.0 在线预览**：[锁五官换装换景双方案演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html)（原始参考图 → 换装后 A/B 对比、架构图、节点连线图、实测数据）

**工作流文件**

- 长视频导演台：[`workflows/minimax_h3_r2v_longvideo_v2.15.0.json`](workflows/minimax_h3_r2v_longvideo_v2.15.0.json)（上一稳定版：[`workflows/minimax_h3_r2v_longvideo_v2.14.0.json`](workflows/minimax_h3_r2v_longvideo_v2.14.0.json)；已归档：[`v2.13.0`](workflows/archive/minimax_h3_r2v_longvideo_v2.13.0.json)、[`v2.11.0`](workflows/archive/minimax_h3_r2v_longvideo_v2.11.0.json)、[`v2.0.0`](workflows/archive/minimax_h3_r2v_longvideo_v2.0.0.json)）
- 动作迁移：[`workflows/minimax_h3_r2v_action_transfer_v1.16.json`](workflows/minimax_h3_r2v_action_transfer_v1.16.json)（上一稳定版：[`workflows/minimax_h3_r2v_action_transfer_v1.13.json`](workflows/minimax_h3_r2v_action_transfer_v1.13.json)；早期稳定版：[`workflows/minimax_h3_r2v_action_transfer_v1.11.json`](workflows/minimax_h3_r2v_action_transfer_v1.11.json)）
- 人物资产四视图：[`workflows/qwen_character_asset_sheet_v0.3.json`](workflows/qwen_character_asset_sheet_v0.3.json)（当前稳定版；本地历史版 v0.1 / v0.2 保留在同目录）
- 人物参考图（锁五官换装换景）：[`workflows/qwen_character_ref_identity_swap_v1.0.json`](workflows/qwen_character_ref_identity_swap_v1.0.json)（当前稳定版；详细文档 [docs/character-ref-identity-swap.md](docs/character-ref-identity-swap.md)）
- 人像后期：[`workflows/portrait_photo_enhance_v0.12.json`](workflows/portrait_photo_enhance_v0.12.json)
- 横版 4K 壁纸：[`workflows/qwen_wallpaper_4k_v1.3.json`](workflows/qwen_wallpaper_4k_v1.3.json)（上一稳定版：[`workflows/qwen_wallpaper_4k_v1.2.json`](workflows/qwen_wallpaper_4k_v1.2.json)；已归档：[`v1.1`](workflows/archive/qwen_wallpaper_4k_v1.1.json)、[`v1.0`](workflows/archive/qwen_wallpaper_4k_v1.0.json)）


### 人物参考图 · 锁五官换装换景 v1.0（双方案）

一条本地 Qwen-Image 2.1 参考条件工作流：输入一张人物身份参考图，只锁定脸型、五官比例、眼型、鼻型、唇形与面部骨相；发型可适当保留，服饰、妆容（美瞳 / 眉形 / 眼影 / 腮红 / 高光 / 唇妆）、配饰、场景、光线与构图全部按任务重新设计。方案 A / B 共用参考图、画幅与 seed，一次运行同时输出两套 768×1344 造型，便于对比挑选。

![人物参考图 v1.0：原始身份参考图与换装后方案 A / 方案 B 并排对比](assets/examples/character_ref_identity_swap/identity_swap_hero.jpg)

- **原理与工作流设计**：15 节点（13 个执行节点 + 2 张 MarkdownNote）/ 20 连线 / 4 分组，仅用 ComfyUI 原生节点；`LoadImage #4` 同时送入两路 `TextEncodeQwenImage21.images.image_1`，两路 40 steps / CFG 1 / euler / simple 独立采样。
- **实测（RTX 5060 8GB 热启动，服务端执行耗时）**：两次双路测试 88.4s / 113.0s（约 50s/图），A/B 各 1 张 768×1344 PNG；人工目检五官一致、妆造替换完整、无文字水印；高光裁切 0.07% / 0.08%。
- **已知限制**：属于参考条件生成而非 FaceID，身份一致性需人工验收；原图 wink 按提示词改为睁眼甜笑；本次仅覆盖 1 张参考图 × 2 套提示词 × 2 次运行。
- ▶ **在线预览**：[v1.0 原理、工作流设计与实测](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html)。
- 详细说明、提示词结构与质检清单见 [docs/character-ref-identity-swap.md](docs/character-ref-identity-swap.md)。

---

### 人物资产四视图 v0.3 · 文生 / 参考图二合一

一条工作流同时覆盖「中文提示词从零生成角色四视图」与「按参考图保留人物和原始场景」：默认 `PrimitiveBoolean=false` 走文生分支，打开开关后两个 `ComfySwitchNode` 同步切到参考图分支，未选中的分支由 ComfyUI 惰性绕过；两种模式共用同一套 2K 原生采样（2560×1440，40 步 / CFG 1）→ RealESRGAN 4× → Lanczos 3840×2160 链路。整体 19 节点 / 22 连线 / 5 分组，仅用 ComfyUI 原生节点。

![人物资产四视图 v0.3：文生 / 参考图二合一](assets/examples/character_asset/character_asset_v03_hero.jpg)

- **原理与工作流设计**：条件层分流，采样与超分完全共用；参考图分支经 `LoadImage` → `images.image_1` 进入 Qwen3-VL 编码器；CFG=1 时约束写进中文正向提示词。
- **实测（RTX 5060 8GB 热启动，服务端执行耗时）**：新参考图生成 103.3s；文生 4K 251.7s；旧参考图回归 4K 316.8s；v0.3 参考图 4K 317.0s；两套 4K 成品高光裁切 0.006% / 0.002%，严格四视图（左近景 + 右正 / 90°侧 / 背三全身）。
- **参考图升级**：同一工作流与 4K 链路仅更换参考图与 seed，人物气场、妆发、服饰与场景同步升级。
- **文档口径**：早期 325s / 124s / 323s 为含约 1 分钟轮询与下载的墙钟时间，现统一为服务端耗时。
- ▶ **在线预览**：[v0.3 原理、工作流设计与实测演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html)（架构图、分组连线图、开关真值、性能质量表、双模式成图、升级对比与 4K 细节）。
- 详细说明、节点职责、参数与限制见 [docs/character-asset-sheet.md](docs/character-asset-sheet.md)。

---

### 长视频导演台 v2.15.0 · 背景低频闪烁修复

在逐镜防抖后加入非生成式 `deflicker` 低频亮度稳定，只校正背景环境照明的时域亮度波动，保留五官、发丝与纹理；节点新增 `deflicker` 开关（默认开启），关闭即回到原路径。v2.14 单镜最小回归中窗区相邻帧亮度 std 2.05 / 最大跳变 5.91，v2.15 实测降到 **0.74 / 1.54**，同一底片受控 A/B 为 **0.48 / 0.87**，新增处理耗时约 **2.4s**。

![长视频导演台 v2.15.0 背景闪烁修复受控对比](assets/examples/longvideo_v215_deflicker_compare.jpg)

- **对照条件**：同一 v2.14 原始帧序列（39 帧 / 1.625s / 480×848），上为 OFF，下为 ON；窗区逐帧条带见图中标注。
- **音轨**：实测成片带 AAC 配乐与对白，峰值 -2.52 dBFS、RMS -13.8 dBFS。
- ▶ **在线预览**：[v2.15.0 背景闪烁修复演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html)（实测成片、受控 A/B 与数据表）。
- 本版同时包含 v2.14.0 按钮修复（v2.14 未单独发版，随 v2.15.0 一并发布）。
- 详细说明与参数见 [docs/minimax-longvideo.md](docs/minimax-longvideo.md)。

---

### 长视频导演台 v2.14.0 · 按钮修复与 Nodes 2.0 兼容（上一稳定版）

修复 ComfyUI Nodes 2.0（Vue 节点）下点击「添加/删除分镜头」无响应的问题：编辑器改为节点内挂载，不再依赖 `.dom-widget` 父链；功能区只保留「➕ 添加分镜头」「➖ 删除最后一段」，分镜卡片采用暗色 UI、时长/种子双列输入与节点高度自适应；删除重复扩展脚本并修正 `pyproject.toml` 项目名，重启后仅保留一条扩展路由。

- **本地验证**：新标签显示 4 张分镜卡 / 2 个按钮；添加 4→5→6、编辑 4.2s 保留、删除 6→5；磁盘主工作流 4 个分镜未被污染。
- **最小回归**：单镜 39 帧 / 1.625s，480×848，带 AAC 配乐；冷启动总耗时 366.09s，输出 1 段、39 帧、音频=有。
- 详细说明与验证记录见 [docs/minimax-longvideo.md](docs/minimax-longvideo.md)。

---

### 长视频导演台 v2.13.0 · 远景小脸修复与曝光修正（早期稳定版 · 已归档）

开启 `SW_FACE_FIX`（默认关闭）后，导演台输出原生 1MP（32 对齐 **768×1344**，配合远景 `summary` 硬约束）→ SeedVR2 ×1.4167 → **1088×1904**；关闭时保持 0.4MP 480×848 原路径。新增人脸质检代理图 480×848 保持阈值不变，同时默认关闭瓷白提示词与自动提亮，修复画面偏亮发白。

![长视频导演台 v2.13.0 远景小脸修复与曝光修正对比](assets/examples/longvideo_v213_face_fix_compare.jpg)

- **对照条件**：同一参考图 / 同一分镜 / seed 2026122701；第19帧对比，左为 v2.12 问题版，中为 v2.13 OFF，右为 v2.13 ON（底部为人脸放大）。
- **实测**：OFF 远景 136.83s / 480×848（亮度 p95 0.844，高光裁切 0.07%）；ON 远景 489.79s / 1088×1904，代理脸 66.4px <80px 强制 1MP + SeedVR2，亮度 p95 0.825、高光裁切 0.01%、脸宽 163px，五官清晰。
- ▶ **在线预览**：[v2.13.0 对比演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v213-preview.html)（含 OFF / ON 成片与数据表）。

---

### 动作迁移 v1.16 · 远景小脸糊脸修复

超远景全身镜头里，小脸只占画面约 4%–5%；旧平衡档 544×960 一采后再超分，脸部细节容易发糊。v1.16 新增 `SW_FACE_FIX` 总开关（**默认关闭，不改变原流程**）：开启后先跑 39 帧 / 544×960 质检小样，按 `face_yolov8m.pt` 人脸框宽度自动选档；`< 80px` 自动升 **1MP 档**（768×1344 → SeedVR2 ×1.4167），五官、睫毛与发丝更清晰，全身构图保持不变。

![动作迁移 v1.16 远景小脸糊脸修复前后对比](assets/examples/action_transfer_v116_face_fix_compare.jpg)

- **对照条件**：同一参考图 / 同一提示词 / 同一 seed 2026122699；左为旧平衡档路径，右为 1MP 档路径（39 帧机制对照关键帧）。
- **10 秒实测**：测试 C2 自动判 1MP，输出 1088×1904 / 24fps / 10.12s，人脸 6 帧检测宽 **140.4–145.9px**，无糊脸、五官崩塌或棋盘伪影。
- **日常开销**：`SW_FACE_FIX=false` 时惰性绕过质检与 1MP 分支，不增加开销；动作迁移全链回归（测试 E）自动判平衡档，47m39s 正常出片。

---

## 🚀 快速开始

1. 准备 ComfyUI（推荐秋叶整合包），按对应工作流文档安装插件、模型与自定义节点；
2. 选择工作流，拖入 ComfyUI 画布；
3. 按文档填入参考素材与提示词，点击 Queue 运行。

**最简安装（人像后期、壁纸通透校正等需要内置自定义节点的工作流）**

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo.git ComfyUI-MiniMaxH3-LongVideo
# 重启 ComfyUI：长视频导演节点、动作迁移节点、内置人像后期 PE_* 与壁纸通透校正节点自动加载
# 无需单独复制或安装 ComfyUI-PhotoEnhancePost
```

---

## 📚 项目文档

| 文档 | 内容 |
|---|---|
| [长视频导演台详细文档](docs/minimax-longvideo.md) | 功能特点、速度与硬件、安装依赖、模型清单、导演台界面、架构、参数、FAQ |
| [动作迁移详细文档](docs/action-transfer.md) | 素材区、自动深度白模、自动分档超分、五个开关、快速开始、实测耗时、FAQ |
| [人物资产四视图详细文档](docs/character-asset-sheet.md) | 定位场景、工作原理、5 分组 / 19 节点职责、双 SwitchNode 开关真值、关键参数、实测性能与质量、成果展示、安装与限制 |
| [人物参考图详细文档](docs/character-ref-identity-swap.md) | 定位场景、锁五官原理、4 分组 / 15 节点职责、双路数据流、参数与提示词结构、实测性能与质量、安装与限制 |
| [人像后期详细文档](docs/portrait-photo-enhance.md) | 处理链路、明暗效果对比、1:1 细节、实测指标、安装使用、调参速查、性能 |
| [横版 4K 壁纸详细文档](docs/qwen-wallpaper-4k.md) | 通透校正链路、3 条完整提示词、安装使用、调参速查、实测与限制、v1.0/v1.1 归档说明 |
| [提示词与示例](docs/examples.md) | 长视频 / 人物参考图等完整提示词、模型配置、测试参数 |
| [更新日志](CHANGELOG.md) | 历史版本与详细变更记录 |

---

## ✨ 最新版本

| 工作流 | 当前版本 | 本次重点 |
|---|---|---|
| 长视频导演台 | **v2.15.0** | 新增 `deflicker` 背景低频闪烁抑制（默认开、可关）；保留 v2.14 按钮修复与 Nodes 2.0 兼容、v2.13 远景小脸自动修复与自然曝光 |
| 动作迁移 | **v1.16** | **远景小脸糊脸修复**：新增 `SW_FACE_FIX` 总开关（默认关）；39 帧小样按脸宽自动升 1MP 档，C2 成片实测脸宽 140–146px、无糊脸；D / C2 / E 回归通过 |
| 人物资产四视图 | **v0.3** | **文生 / 参考图二合一**：19 节点 / 5 分组、单开关双 SwitchNode、2K 原生 → 4K 超分；实测 103.3–317.0s；新参考图升级为港风红唇 + 绿缎面会客厅；文档补全原理、工作流设计与完整实测 |
| 人物参考图 · 锁五官换装换景 | **v1.0** | 只锁五官、不锁造型；15 节点 / 4 分组，A/B 同 seed 双路并行输出 768×1344；RTX 5060 8GB 双路 88.4–113.0s；详细文档、在线预览与原始图对比素材齐全 |
| 人像后期 | **v0.12** | 参考图亮度自适应、亮图高光保护、氛围感水光妆、全图 4K 真实细节 |
| 横版 4K 壁纸 | **v1.3** | 新增 `WQ_TransparencyGrade` 通透校正：分位数补黑白场 + 中性高光去黄/暗部去绿，不抠图、无人物蒙版；提示词同步写入通透法与真人感约束 |

---

## 🗺️ 路线图

- [ ] 长视频：分镜过渡效果与更多镜头模板
- [ ] 动作迁移：更多身体构图与动作模板
- [ ] 人物资产四视图：更多版式与批量 seed
- [ ] 人物参考图：多身份 / 多角度泛化与自动 FaceID 一致性评估
- [ ] 人像后期：批量处理与性能优化
- [ ] 横版 4K 壁纸：批量 seed 与多画幅模板

---

## 🙏 致谢

- [Larryvrh/ComfyUI-MiniMax-H3-Turbo](https://github.com/larryvrh/ComfyUI-MiniMax-H3-Turbo) — Turbo 加速节点和 LoRA 权重
- [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3) — 官方模型权重
- [pythongosssss/ComfyUI-Custom-Scripts](https://github.com/pythongosssss/ComfyUI-Custom-Scripts) — 工具节点
- [Kosinkadink/ComfyUI-VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite) — VHS 视频拼接节点
- [numz/ComfyUI-SeedVR2_VideoUpscaler](https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler) — SeedVR2 视频超分节点
- [Fannovel16/ComfyUI-Frame-Interpolation](https://github.com/Fannovel16/ComfyUI-Frame-Interpolation) — RIFE 补帧节点
- [yolain/ComfyUI-Easy-Use](https://github.com/yolain/ComfyUI-Easy-Use) — Loop 内索引换算节点

---

## ☕ 支持作者

这个项目完全免费开源，没有任何付费功能。如果它帮你节省了时间，或者你觉得好用，欢迎请作者喝杯咖啡 ☕

<p align="center">
  <img src="assets/wechat_reward_qrcode.png" alt="微信赞赏码" width="280">
</p>

<p align="center">
  <i>微信扫码赞赏，金额随意，感谢支持！</i>
</p>

---

## 📄 License

