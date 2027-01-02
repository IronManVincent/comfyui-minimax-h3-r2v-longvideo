# 🎬 ComfyUI MiniMax-H3 影像工作流

六条互不依赖的 ComfyUI 工作流，覆盖**长视频生成**、**动作迁移**、**人物资产四视图**、**人物参考图（锁五官换装换景）**、**人像后期**与**横版 4K 壁纸生成**。每个工作流独立演进版本，按需取用；动作迁移自 v1.20 起拆为「基片动作迁移 / 基片超分插帧 / 全链路」三套子工作流，作为一套整体发版；v1.21 新增 `SW_COLOR_REF` 参考帧类型开关（深度白模 / 原色参考帧）。

> **仓库命名说明**：仓库名 `comfyui-minimax-h3-r2v-longvideo` 沿用了最初的 MiniMax-H3 长视频导演台名称；当前仓库已扩展为六条互不依赖的影像工作流统一代码仓（长视频导演台 / 动作迁移 / 人物资产四视图 / 人物参考图 / 人像后期 / 4K 壁纸），各工作流独立版本、独立文档、按需取用。

![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-ComfyUI-blue)
![LongVideo](https://img.shields.io/badge/LongVideo-v2.16.0-orange)
![ActionTransfer](https://img.shields.io/badge/Action%20Transfer-v1.21-purple)
![CharacterAsset](https://img.shields.io/badge/Character%20Asset-v0.3-pink)
![CharacterRef](https://img.shields.io/badge/Character%20Ref%20Identity%20Swap-v1.0-ff69b4)
![Portrait](https://img.shields.io/badge/Portrait%20Photo%20Enhance-v0.12-brightgreen)
![Wallpaper](https://img.shields.io/badge/Wallpaper%204K-v1.7-amber)
![GPU](https://img.shields.io/badge/GPU-RTX%205060%208GB-red)

---

## 🗂️ 六条工作流总览

> 每个工作流独占一行，左图右文；点击配图或按钮可进入在线预览 / 文档 / 工作流。

<table>
<tr>
<td width="58%" valign="middle">
  <a href="docs/longvideo-v216-preview.html"><img src="assets/examples/longvideo_v216_canvas.jpg" alt="长视频导演台 v2.16.0 节点拆分与画布布局总览" width="100%"></a>
</td>
<td width="42%" valign="middle">
  <h3>🎬 长视频导演台 <code>v2.16.0</code></h3>
  <p><b>多分镜带音频长视频生成</b>：参考图 + 分镜提示词，一次生成带配乐 / 对白的多镜头长视频。</p>
  <p>• 全局提示词 / 分镜列表独立节点，6 分组画布，无标红<br>
  • 节点拆分 / 画布治理，兼容 ComfyUI Nodes 2.0<br>
  • 背景低频闪烁修复（v2.15）· 远景小脸自动分档（v2.13）</p>
  <p><a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v216-preview.html">▶ 在线预览</a> · <a href="docs/minimax-longvideo.md">📖 详细文档</a> · <a href="workflows/minimax_h3_r2v_longvideo_v2.16.0.json">⬇ 工作流</a></p>
</td>
</tr>
<tr>
<td width="58%" valign="middle">
  <a href="docs/action-transfer-v1.54-preview.html"><img src="assets/examples/action_transfer_v154_frames_wide.jpg" alt="动作迁移 v1.21 厚漆生长 12s 参考案例成片联系表" width="100%"></a>
</td>
<td width="42%" valign="middle">
  <h3>💃 动作迁移 <code>v1.21</code>（三件套）</h3>
  <p><b>先把动作做对，再把画质拉满</b>：基片动作迁移只管生成 24fps 基片，基片超分插帧只管 SeedVR2 超分 + RIFE 60fps，全链路是两者合并版。</p>
  <p>• 新增 <code>SW_COLOR_REF</code>：深度白模 / 原色参考帧一键切换，支持厚漆生长等材质特效迁移<br>
  • 两步走：先抽基片验收手部 / 表情 / 镜头，再只对选中基片超分插帧；原路径直读、动态分段<br>
  • 附 12s 厚漆生长参考案例（v1.54）完整提示词与参数；311 帧回归 1473s，SSIM 0.9874</p>
  <p><a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.54-preview.html">▶ 在线预览</a> · <a href="docs/action-transfer.md">📖 详细文档</a> · <a href="workflows/minimax_h3_r2v_action_transfer_base_v1.21.json">⬇ 基片</a> / <a href="workflows/minimax_h3_r2v_action_transfer_post_v1.21.json">后期</a> / <a href="workflows/minimax_h3_r2v_action_transfer_full_v1.21.json">全链路</a></p>
</td>
</tr>
<tr>
<td width="58%" valign="middle">
  <a href="docs/character-asset-v03-preview.html"><img src="assets/examples/character_asset/character_asset_v03_hero.jpg" alt="人物资产四视图 v0.3 文生 / 参考图二合一" width="100%"></a>
</td>
<td width="42%" valign="middle">
  <h3>🧍 人物资产四视图 <code>v0.3</code></h3>
  <p><b>文生 / 参考图二合一</b>：中文提示词从零设计角色，或按参考图保留人物与原始场景，输出统一 16:9 四视图。</p>
  <p>• 左头肩近景 + 右正面 / 90°侧面 / 背面全身<br>
  • 2K 原生 2560×1440 → RealESRGAN 4× → 3840×2160<br>
  • 19 节点 / 5 分组，单开关同步切换正负向条件</p>
  <p><a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html">▶ 在线预览</a> · <a href="docs/character-asset-sheet.md">📖 详细文档</a> · <a href="workflows/qwen_character_asset_sheet_v0.3.json">⬇ 工作流</a></p>
</td>
</tr>
<tr>
<td width="58%" valign="middle">
  <a href="docs/character-ref-identity-swap-v10-preview.html"><img src="assets/examples/character_ref_identity_swap/identity_swap_hero.jpg" alt="人物参考图 v1.0 锁五官换装换景双方案对比" width="100%"></a>
</td>
<td width="42%" valign="middle">
  <h3>🪞 人物参考图 · 锁五官换装换景 <code>v1.0</code></h3>
  <p><b>只锁五官，不锁造型</b>：保留脸型、五官比例与面部骨相，发型可保留；服饰、妆容、配饰、场景与构图全部重新设计。</p>
  <p>• 同参考图 / 同 seed 一次输出 A / B 双方案<br>
  • 768×1344 竖版，适合作为动作迁移 / 视频参考图<br>
  • 15 节点 / 4 分组，RTX 5060 8GB 双路 88.4–113.0s</p>
  <p><a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html">▶ 在线预览</a> · <a href="docs/character-ref-identity-swap.md">📖 详细文档</a> · <a href="workflows/qwen_character_ref_identity_swap_v1.0.json">⬇ 工作流</a></p>
</td>
</tr>
<tr>
<td width="58%" valign="middle">
  <a href="docs/portrait-photo-enhance.md"><img src="assets/examples/photo_enhance/portrait_hero.jpg" alt="人像后期 v0.12 氛围感水光妆与 4K 细节" width="100%"></a>
</td>
<td width="42%" valign="middle">
  <h3>💄 人像后期 <code>v0.12</code></h3>
  <p><b>单张人像 → 4K 竖版成片</b>：原有元素优先，按参考图亮度自适应调整，保持真人质感。</p>
  <p>• 氛围感水光妆 · 单反浅景深 · 全图 4K 细节<br>
  • 亮图高光保护，不因提亮而发白<br>
  • 内置 PE_* 自定义节点，克隆仓库即装即用</p>
  <p><a href="docs/portrait-photo-enhance.md">📖 详细文档</a> · <a href="workflows/portrait_photo_enhance_v0.12.json">⬇ 工作流</a></p>
</td>
</tr>
<tr>
<td width="58%" valign="middle">
  <a href="docs/qwen-wallpaper-4k.md"><img src="assets/examples/wallpaper_4k/hero_v1.7.jpg" alt="横版 4K 壁纸 v1.7 Kandinsky ImageSR 2.0 超分与真人质感" width="100%"></a>
</td>
<td width="42%" valign="middle">
  <h3>🖼️ 横版 4K 壁纸 <code>v1.7</code></h3>
  <p><b>中文提示词 → 3840×2160 壁纸</b>：Qwen-Image 2.1 2K 直出，通透校正，Kandinsky ImageSR 2.0 原生 1.5× 单步扩散超分。</p>
  <p>• 2K→4K 不再 4× 放大再缩小，细节更清楚且肤质自然<br>
  • 眼神光 / 睫毛 / 发丝 / 毛孔 / 缎面织纹 100% 可辨<br>
  • 先修底图锁骨与双手，无高 alpha 锐化；全流程 234.4s</p>
  <p><a href="docs/qwen-wallpaper-4k.md">📖 详细文档</a> · <a href="workflows/qwen_wallpaper_4k_v1.7.json">⬇ 工作流</a></p>
</td>
</tr>
</table>

---

## 🚀 快速入口

### 在线预览与详细文档

| 工作流 | 当前版本 | 在线预览 / 演示 | 详细文档 |
|---|---|---|---|
| 长视频导演台 | v2.16.0 | [v2.16 画布与节点拆分](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v216-preview.html) · [v2.15 背景闪烁修复演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html) · [v2.13 远景修复演示（归档）](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v213-preview.html) | [minimax-longvideo.md](docs/minimax-longvideo.md) |
| 动作迁移 | v1.21（三件套） | [v1.54 厚漆生长 12s 参考案例](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.54-preview.html) · [v1.20 三工作流回归](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html) · [v1.16 远景小脸修复（回退版）](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v116-far-preview.html) · [v1.13 深度白模同步播放（归档）](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html) | [action-transfer.md](docs/action-transfer.md) |
| 人物资产四视图 | v0.3 | [v0.3 原理、工作流设计与实测演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-asset-v03-preview.html) | [character-asset-sheet.md](docs/character-asset-sheet.md) |
| 人物参考图 · 锁五官换装换景 | v1.0 | [v1.0 双方案演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html) | [character-ref-identity-swap.md](docs/character-ref-identity-swap.md) |
| 人像后期 | v0.12 | [查看明暗对比、1:1 细节与实测](docs/portrait-photo-enhance.md) | [portrait-photo-enhance.md](docs/portrait-photo-enhance.md) |
| 横版 4K 壁纸 | v1.7 | [查看 v1.7 超分链路、提示词与成图](docs/qwen-wallpaper-4k.md) | [qwen-wallpaper-4k.md](docs/qwen-wallpaper-4k.md) |

### 工作流文件

| 工作流 | 当前主推 | 上一稳定 / 回退 | 已归档版本 |
|---|---|---|---|
| 长视频导演台 | [v2.16.0](workflows/minimax_h3_r2v_longvideo_v2.16.0.json) | [v2.15.0](workflows/minimax_h3_r2v_longvideo_v2.15.0.json) | [v2.14.0](workflows/archive/minimax_h3_r2v_longvideo_v2.14.0.json) · [v2.13.0](workflows/archive/minimax_h3_r2v_longvideo_v2.13.0.json) · [v2.11.0](workflows/archive/minimax_h3_r2v_longvideo_v2.11.0.json) · [v2.0.0](workflows/archive/minimax_h3_r2v_longvideo_v2.0.0.json) |
| 动作迁移 | [基片 v1.21](workflows/minimax_h3_r2v_action_transfer_base_v1.21.json) · [基片超分插帧 v1.21](workflows/minimax_h3_r2v_action_transfer_post_v1.21.json) · [全链路 v1.21](workflows/minimax_h3_r2v_action_transfer_full_v1.21.json) | [基片 v1.20](workflows/minimax_h3_r2v_action_transfer_base_v1.20.json) · [post v1.20](workflows/minimax_h3_r2v_action_transfer_post_v1.20.json) · [full v1.20](workflows/minimax_h3_r2v_action_transfer_full_v1.20.json) | [v1.18](workflows/archive/minimax_h3_r2v_action_transfer_v1.18.json) · [v1.17](workflows/archive/minimax_h3_r2v_action_transfer_v1.17.json) · [v1.13](workflows/archive/minimax_h3_r2v_action_transfer_v1.13.json) · [v1.11](workflows/archive/minimax_h3_r2v_action_transfer_v1.11.json) |
| 人物资产四视图 | [v0.3](workflows/qwen_character_asset_sheet_v0.3.json) | — | — |
| 人物参考图（锁五官换装换景） | [v1.0](workflows/qwen_character_ref_identity_swap_v1.0.json) | — | — |
| 人像后期 | [v0.12](workflows/portrait_photo_enhance_v0.12.json) | — | — |
| 横版 4K 壁纸 | [v1.7](workflows/qwen_wallpaper_4k_v1.7.json) | [v1.3](workflows/qwen_wallpaper_4k_v1.3.json) | [v1.2](workflows/archive/qwen_wallpaper_4k_v1.2.json) · [v1.1](workflows/archive/qwen_wallpaper_4k_v1.1.json) · [v1.0](workflows/archive/qwen_wallpaper_4k_v1.0.json) |

> **排版约定**：每个工作流独占一行（左图右文），图片保持原始比例并给足宽度；图片、视频、联系表、流程图与对比图优先于大段文字，短句 / 表格呈现，手机端与桌面端都能看清。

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
| [动作迁移详细文档](docs/action-transfer.md) | v1.21 `SW_COLOR_REF` 参考帧类型开关、三工作流拆分、厚漆生长 12s 参考案例（v1.54）、动态分段、原路径直读、开关与参数、实测性能质量与限制 |
| [人物资产四视图详细文档](docs/character-asset-sheet.md) | 定位场景、工作原理、5 分组 / 19 节点职责、双 SwitchNode 开关真值、关键参数、实测性能与质量、成果展示、安装与限制 |
| [人物参考图详细文档](docs/character-ref-identity-swap.md) | 定位场景、锁五官原理、4 分组 / 15 节点职责、双路数据流、参数与提示词结构、实测性能与质量、安装与限制 |
| [人像后期详细文档](docs/portrait-photo-enhance.md) | 处理链路、明暗效果对比、1:1 细节、实测指标、安装使用、调参速查、性能 |
| [横版 4K 壁纸详细文档](docs/qwen-wallpaper-4k.md) | Kandinsky ImageSR 2.0 原生 1.5× 超分链路、v1.7 完整提示词与 100% 对照、安装使用、调参速查、实测与限制、v1.3 历史文档 |
| [提示词与示例](docs/examples.md) | 长视频 / 人物参考图等完整提示词、模型配置、测试参数 |
| [更新日志](CHANGELOG.md) | 历史版本与详细变更记录 |

---

## ✨ 最新版本

| 工作流 | 当前版本 | 本次重点 |
|---|---|---|
| 长视频导演台 | **v2.16.0** | 全局提示词 / 分镜列表拆为独立节点，修复重复输入槽红标与 `output_megapixels` 槽位，6 分组画布重排；生成能力延续 v2.15 `deflicker` 与 v2.13 远景小脸修复 |
| 动作迁移 | **v1.21** | **新增 `SW_COLOR_REF` 参考帧类型开关**：`false` 保持 DA3 深度白模，`true` 使用原色参考视频帧，支持厚漆 / 颜料 / 材质生长类参考迁移；补充 12s 厚漆生长案例（v1.54）完整提示词与参数。三工作流拆分与后期回归数据沿用 v1.20：311 帧基片 1473s、SSIM 0.9874、原声相关 0.9979 |
| 人物资产四视图 | **v0.3** | **文生 / 参考图二合一**：19 节点 / 5 分组、单开关双 SwitchNode、2K 原生 → 4K 超分；实测 103.3–317.0s；新参考图升级为港风红唇 + 绿缎面会客厅；文档补全原理、工作流设计与完整实测 |
| 人物参考图 · 锁五官换装换景 | **v1.0** | 只锁五官、不锁造型；15 节点 / 4 分组，A/B 同 seed 双路并行输出 768×1344；RTX 5060 8GB 双路 88.4–113.0s；详细文档、在线预览与原始图对比素材齐全 |
| 人像后期 | **v0.12** | 参考图亮度自适应、亮图高光保护、氛围感水光妆、全图 4K 真实细节 |
| 横版 4K 壁纸 | **v1.7** | **Kandinsky ImageSR 2.0 原生 1.5× 单步扩散超分**：2K→4K 不再 4× 放大再缩小；新底图重写肩颈均匀受光与双臂自然垂放；全流程 234.4s，拉普拉斯/梯度/高通为 2K Lanczos 基线的 8.03× / 1.48× / 1.72×，100% 肤质自然 |

---

<details>
<summary><b>📌 各工作流发版说明与历史版本（点击展开）</b></summary>

### 横版 4K 壁纸 v1.7 · Kandinsky ImageSR 2.0 原生 1.5× 超分

一条中文提示词生成 16:9 2K 底图，经 `WQ_TransparencyGrade` 通透校正后，用 **Kandinsky ImageSR 2.0 INT8 ConvRot** 单步扩散模型原生 1.5× 直接超分到 3840×2160。相比 v1.3 的 `RealESRGAN 4× → Lanczos 缩小`，不再经历 4× 生成后再重采样平均；v1.7 也不叠加高 alpha 锐化，避免“指标高但皮肤发硬”。

![横版 4K 壁纸 v1.7 成图：暮色海景公寓·黑色缎面裙](assets/examples/wallpaper_4k/hero_v1.7.jpg)

| 对照项 | v1.3（上一稳定） | v1.7（当前主推） |
|---|---|---|
| 超分 | RealESRGAN 4× → Lanczos 3840×2160 | Kandinsky ImageSR 2.0 原生 1.5× → 3840×2160 |
| 超分模型 | `RealESRGAN_x4plus` | `Kandinsky-ImageSR-2.0-INT8-ConvRot` + FLUX `ae.safetensors` |
| 细节后处理 | 无 | `ColorTransfer`（wavelet / per_frame / 1.0） |
| 实测耗时 | 258.5s | 234.4s |

**100% 细节对照**（左 2K Lanczos 4K / 右 v1.7 Kandinsky 4K）

![面部 100% 对照](assets/examples/wallpaper_4k/wallpaper_v1.7_cmp_face.jpg)

![右锁骨 100% 对照](assets/examples/wallpaper_4k/wallpaper_v1.7_cmp_clavicle.jpg)

- **结构**：29 节点 / 27 连线 / 5 分组；ComfyUI 0.50.0+ 原生 Kandinsky 节点，无第三方超分节点。
- **实测（RTX 5060 8GB）**：全流程 234.4s；4K 输出 3840×2160 PNG；相对 2K Lanczos 基线，拉普拉斯 8.027×、梯度 1.482×、高通 1.715×，≥250 高光溢出 0.0005%。
- **底图与质检**：v1.7 案例重写肩颈均匀漫射光 + 右侧暖灯反射补光 + 双臂自然垂放；底图右锁骨 / 肩颈干净，4K 未放大瑕疵；眼 / 唇 / 发丝 / 皮肤毛孔 / 缎面细织纹自然增强，双手五指正常，无硬边光晕或塑料感。
- **已知限制**：仅验证 1 组提示词 × 1 个 seed × 1 次完整流程；扩散超分 creativity 建议不超过 6，需 100% 肤质与锁骨检查；8GB 显存单任务运行。
- **工作流文件**：[qwen_wallpaper_4k_v1.7.json](workflows/qwen_wallpaper_4k_v1.7.json) · 上一稳定版 [v1.3](workflows/qwen_wallpaper_4k_v1.3.json)。
- 详细说明、参数与完整提示词见 [docs/qwen-wallpaper-4k.md](docs/qwen-wallpaper-4k.md)。

---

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

### 长视频导演台 v2.16.0 · 节点拆分与画布治理

全局提示词与分镜列表拆成独立节点（`MiniMaxH3GlobalPrompt` / `MiniMaxH3ShotList`），清理导演台重复输入槽修复节点标红，修复 `output_megapixels` 连线槽位不一致；画布按 6 个功能分区重排，用户参数外露、内部节点收进子图。参考图使用前在 `LoadImage` 节点自选；生成能力与 v2.15 保持一致。

![长视频导演台 v2.16.0 画布分组总览](assets/examples/longvideo_v216_canvas.jpg)

- **结构校验**：52 节点 / 72 连线 / 6 分组；v2.14.0 / v2.15.0 / v2.16.0 均修复 `link 767` 槽位，`tools/validate_workflow.py` 链接一致性 FAIL = 0。
- **页面加载**：ComfyUI 页面加载 v2.16.0 无缺失节点弹窗，参考图输入节点显示正常；未保存 UI 修改、未改动生成链。
- **验证范围**：本版为结构与画布迭代，未重跑视频生成；成片质量以 v2.15.0 实测为准。
- ▶ **在线预览**：[v2.16.0 画布与节点治理](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v216-preview.html)（全宽画布总览、改动与校验表）。

---

### 长视频导演台 v2.15.0 · 背景低频闪烁修复（上一稳定版）

在逐镜防抖后加入非生成式 `deflicker` 低频亮度稳定，只校正背景环境照明的时域亮度波动，保留五官、发丝与纹理；节点新增 `deflicker` 开关（默认开启），关闭即回到原路径。v2.14 单镜最小回归中窗区相邻帧亮度 std 2.05 / 最大跳变 5.91，v2.15 实测降到 **0.74 / 1.54**，同一底片受控 A/B 为 **0.48 / 0.87**，新增处理耗时约 **2.4s**。

![长视频导演台 v2.15.0 背景闪烁修复受控对比](assets/examples/longvideo_v215_deflicker_compare.jpg)

- **对照条件**：同一 v2.14 原始帧序列（39 帧 / 1.625s / 480×848），上为 OFF，下为 ON；窗区逐帧条带见图中标注。
- **音轨**：实测成片带 AAC 配乐与对白，峰值 -2.52 dBFS、RMS -13.8 dBFS。
- ▶ **在线预览**：[v2.15.0 背景闪烁修复演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html)（实测成片、受控 A/B 与数据表）。
- 本版同时包含 v2.14.0 按钮修复（v2.14 未单独发版，随 v2.15.0 一并发布）。
- 详细说明与参数见 [docs/minimax-longvideo.md](docs/minimax-longvideo.md)。

---

### 长视频导演台 v2.14.0 · 按钮修复与 Nodes 2.0 兼容（已归档）

修复 ComfyUI Nodes 2.0（Vue 节点）下点击「添加/删除分镜头」无响应的问题：编辑器改为节点内挂载，不再依赖 `.dom-widget` 父链；功能区只保留「➕ 添加分镜头」「➖ 删除最后一段」，分镜卡片采用暗色 UI、时长/种子双列输入与节点高度自适应；删除重复扩展脚本并修正 `pyproject.toml` 项目名，重启后仅保留一条扩展路由。

- **本地验证**：新标签显示 4 张分镜卡 / 2 个按钮；添加 4→5→6、编辑 4.2s 保留、删除 6→5；磁盘主工作流 4 个分镜未被污染。
- **最小回归**：单镜 39 帧 / 1.625s，480×848，带 AAC 配乐；冷启动总耗时 366.09s，输出 1 段、39 帧、音频=有。
- 详细说明与验证记录见 [docs/minimax-longvideo.md](docs/minimax-longvideo.md)。

---

### 长视频导演台 v2.13.0 · 远景小脸修复与曝光修正（早期稳定版 · 已归档）

开启 `SW_FACE_FIX`（默认关闭）后，导演台输出原生 1MP（32 对齐 **768×1344**，配合远景 `summary` 硬约束）→ SeedVR2 ×1.4167 → **1088×1904**；关闭时保持 0.4MP 480×848 原路径。新增人脸质检代理图 480×848 保持阈值不变，同时默认关闭瓷白提示词与自动提亮，修复画面偏亮发白。

![长视频导演台 v2.13.0 远景小脸修复与曝光修正对比](assets/examples/longvideo_v213_face_fix_compare.jpg)

- **对照条件**：同一参考图 / 同一参考分镜 / seed 2026122701；第19帧对比，左为 v2.12 问题版，中为 v2.13 OFF，右为 v2.13 ON（底部为人脸放大）。
- **实测**：OFF 远景 136.83s / 480×848（亮度 p95 0.844，高光裁切 0.07%）；ON 远景 489.79s / 1088×1904，代理脸 66.4px <80px 强制 1MP + SeedVR2，亮度 p95 0.825、高光裁切 0.01%、脸宽 163px，五官清晰。
- ▶ **在线预览**：[v2.13.0 对比演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v213-preview.html)（含 OFF / ON 成片与数据表）。

---

### 动作迁移 v1.21 · 参考帧类型开关与厚漆生长参考案例

在 v1.20 三工作流基础上做最小功能升级：

- **新增 `SW_COLOR_REF` 开关**（基片 / 全链路，节点 2401 `PrimitiveBoolean` + 2402 `ComfySwitchNode`）：`false`（默认）= DA3 深度白模，保持 v1.20 行为；`true` = 直接使用原色参考视频帧，保留原片色彩与材质层次。
- **节点连线**：节点 303 参考帧输入由固定 `302:0` 改为 `2402:0`；`on_false ← 302:0`、`on_true ← 300:0`；未选中分支由 `ComfySwitchNode` 惰性跳过。
- **三件套同步**：`base v1.21`（63 节点 / 111 连线）· `post v1.21`（52 节点 / 69 连线，无功能改动）· `full v1.21`（110 节点 / 178 连线）。
- **参考案例**：12s 厚漆生长（v1.54）演示 `SW_COLOR_REF=true`：参考视频提供镜头与动作节拍，头肩身份图锁角色，厚涂颜料自下而上构建人物与服饰；成片 1088×1920 / 60fps / 723 帧 / 12.042s。
- **完整提示词 / 参数 / 素材**：[docs/action-transfer.md](docs/action-transfer.md) 与 [docs/examples.md](docs/examples.md) 已收录脱敏提示词全文与复现步骤。
- **校验**：三套 v1.21 通过 `tools/validate_workflow.py`（0 项问题）；短片段开关冒烟验证 `SW_COLOR_REF=true` 与 `false` 两条通路（各 209s，544×960 / 24fps / 39 帧 / 1.63s）。
- **在线预览**：[v1.54 厚漆生长 12s 参考案例](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.54-preview.html)。
- **工作流文件**：[base v1.21](workflows/minimax_h3_r2v_action_transfer_base_v1.21.json) · [post v1.21](workflows/minimax_h3_r2v_action_transfer_post_v1.21.json) · [full v1.21](workflows/minimax_h3_r2v_action_transfer_full_v1.21.json)。

---

### 动作迁移 v1.20 · 基片 / 超分插帧 / 全链路三工作流拆分（上一稳定版，原文保留）

将原来「动作迁移 + 超分插帧」一条长链拆成三套独立工作流：**基片动作迁移**只负责出低分辨率基片；**基片超分插帧**只读取基片路径做 SeedVR2 超分与 RIFE 60fps；**全链路**是两者合并版。日常每次动作迁移分两步执行，先在基片上抽卡确认手部动作、表情与镜头，再把选中的基片交给后期，避免废片占用超分插帧耗时。

![动作迁移 v1.20 三工作流协作架构](assets/examples/action_transfer_v120_architecture.png)

| 工作流 | 输入 → 输出 | 关键能力 |
|---|---|---|
| 基片动作迁移 v1.20 | 参考图 + 参考视频/白模 + 提示词 → 24fps 基片 MP4 | 自动深度白模、17n+5 末帧补齐、平衡档 / 1MP 档人脸分档、原声 / H3 音轨选择；不跑超分插帧 |
| 基片超分插帧 v1.20 | 基片 MP4 原路径 → 最终成片 MP4 | `VHS_LoadVideoPath` 原路径直读不复制；按基片帧数动态计算 SeedVR2 `ceil(帧数/81)` 与 RIFE `ceil(帧数/39)` 段数；末段自动收窄；自动按基片尺寸选择 ×2.0 / ×1.4167；`StartLoop` 开启 `cache_iterations=true` |
| 全链路动作迁移 v1.20 | 同基片输入 → 基片预览 + 最终成片 | 基片段与后期段合并，供一步跑通及子工作流验收后能力汇总；发版时三套作为一套整体质检 |

- **参考图准备**：仓库不分发人物参考原图；使用前在 `LoadImage` 节点选择自己的 768×1344 竖版人像图。
- **文件存储**：基片保存到 `output/action_transfer/base/`，全链路预览保存到 `output/action_transfer/preview/`，最终成片保存到 `output/action_transfer/final/`；后期工作流只读基片原路径。
- **实测（RTX 5060 8GB，服务端耗时）**：基片超分插帧子工作流以 311 帧基片原路径完整回归 **1473s（24m33s）**，输出 1088×1920 / 60fps / 765 帧 / 12.741s / H.264+AAC；与已验收 311 帧参考成片对比 SSIM **0.9874**、原声相关系数 **0.9979**。48 帧短片段冒烟 225.27s。
- **验证范围**：三套均通过 `tools/validate_workflow.py` 结构校验并在 ComfyUI 页面加载无缺失节点；本次发版未重跑基片 H3 全流程，基片版与全链路版复用已验证主链节点。
- **详细说明**：[docs/action-transfer.md](docs/action-transfer.md)。
- ▶ **在线预览**：[v1.20 三工作流拆分与后期回归成片](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html)。

---

### 动作迁移 v1.17 · 三模式输入 + 动态时长 + 原声兜底（历史分支 · 已归档）

一条动作迁移链路同时支持三种输入：**Mode A** 只有参考图 + 提示词（`SW_REF=false`）；**Mode B** 参考图 + 原始视频，工作流自动跑 DA3 深度白模（`SW_REF=true, SW_WHITE=false`）；**Mode C** 参考图 + 别人做好的外部白模，DA3 分支惰性跳过（`SW_REF=true, SW_WHITE=true`）。不再固定 10 秒：自定义节点 `MiniMaxH3ActionPlan` 按当前生效视频帧数动态计算 H3 合法长度（`17n+5`）、SeedVR2 段数、RIFE 段数与最终裁帧，并自动判横竖屏；节点 5 的 10 秒只作为 Mode A 回退值。

- **原理与工作流设计**：三模式只在入口分流（提示词 / 视频 / 音频三路惰性 Switch），后段共用 H3 → SeedVR2 → RIFE → 合轨；111 节点 / 178 连线 / 8 分组。
- **原声真值**：`SW_AUD` 默认开；原声有效条件 = `SW_REF && SW_AUD && has_audio`（峰值 > 1e-4）；无音轨或关闭时自动回退 H3 生成音轨。
- **实测（RTX 5060 8GB，服务端执行耗时）**：Mode C 8s 全链 2825s（47m05s），1920×1088 / 60fps / 478 帧 / 7.965s，原声相关系数 0.9983；Mode A / B / 无音轨 2s 冒烟通过（详见文档第十一节）。
- **已知限制**：28s 超长白模需后续 H3 分段循环，当前稳定范围约 2–15s；动作是参考重编而非逐帧骨骼复刻；8s 成片实测 478/480 帧待排查。
- **归档工作流**：[`workflows/archive/minimax_h3_r2v_action_transfer_v1.17.json`](workflows/archive/minimax_h3_r2v_action_transfer_v1.17.json)。
- 详细说明见 [docs/action-transfer.md](docs/action-transfer.md)。

---

### 动作迁移 v1.16 · 远景小脸糊脸修复（上一正式稳定版）

超远景全身镜头里，小脸只占画面约 4%–5%；旧平衡档 544×960 一采后再超分，脸部细节容易发糊。v1.16 新增 `SW_FACE_FIX` 总开关（**默认关闭，不改变原流程**）：开启后先跑 39 帧 / 544×960 质检小样，按 `face_yolov8m.pt` 人脸框宽度自动选档；`< 80px` 自动升 **1MP 档**（768×1344 → SeedVR2 ×1.4167），五官、睫毛与发丝更清晰，全身构图保持不变。

![动作迁移 v1.16 远景小脸糊脸修复前后对比](assets/examples/action_transfer_v116_face_fix_compare.jpg)

- **对照条件**：同一参考图 / 同一提示词 / 同一 seed 2026122699；左为旧平衡档路径，右为 1MP 档路径（39 帧机制对照关键帧）。
- **10 秒实测**：测试 C2 自动判 1MP，输出 1088×1904 / 24fps / 10.12s，人脸 6 帧检测宽 **140.4–145.9px**，无糊脸、五官崩塌或棋盘伪影。
- **日常开销**：`SW_FACE_FIX=false` 时惰性绕过质检与 1MP 分支，不增加开销；动作迁移全链回归（测试 E）自动判平衡档，47m39s 正常出片。

</details>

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

MIT License — 详见 [LICENSE](LICENSE) 文件。