﻿# 历史版本归档

本目录保存所有历史版本工作流，仅供参考和回退使用。

## 当前可用版本

### 长视频导演台

| 版本 | 文件 | 状态 | 说明 |
|------|------|------|------|
| v2.16.0 | `../minimax_h3_r2v_longvideo_v2.16.0.json` | 当前主推 | 节点拆分与画布治理：全局提示词 / 分镜头列表拆为独立节点，修复重复输入槽红标与 `output_megapixels` 连线槽位，6 分组重排；参考图使用前在 `LoadImage` 节点自选 |
| v2.15.0 | `../minimax_h3_r2v_longvideo_v2.15.0.json` | 上一稳定版 | 背景低频闪烁修复：新增 `deflicker` 开关（默认开），窗区相邻帧亮度 std 2.05→0.74；同时包含 v2.14 按钮修复与 v2.13 远景小脸修复 |

### 动作迁移

| 版本 | 文件 | 状态 | 说明 |
|------|------|------|------|
| v1.21 基片动作迁移 | `../minimax_h3_r2v_action_transfer_base_v1.21.json` | 当前主推 | 只出 24fps 基片；新增 `SW_COLOR_REF` 参考帧类型开关（深度白模 / 原色参考帧）；参考图使用前在 `LoadImage` 节点自选 |
| v1.21 基片超分插帧 | `../minimax_h3_r2v_action_transfer_post_v1.21.json` | 当前主推 | 基片原路径直读不复制，SeedVR2 + RIFE ×5 动态分段，60fps 成片；随三件套同步版本号，无功能改动 |
| v1.21 全链路动作迁移 | `../minimax_h3_r2v_action_transfer_full_v1.21.json` | 当前主推 | 基片段 + 后期段合并，含 `SW_COLOR_REF` 开关；一步跑通与子工作流验收结果汇总 |
| v1.20 基片动作迁移 | `../minimax_h3_r2v_action_transfer_base_v1.20.json` | 上一稳定版 | 只出 24fps 基片，自动深度白模、人脸分档；v1.21 回退版 |
| v1.20 基片超分插帧 | `../minimax_h3_r2v_action_transfer_post_v1.20.json` | 上一稳定版 | 基片原路径直读不复制，SeedVR2 + RIFE ×5 动态分段，60fps 成片；保留原声 |
| v1.20 全链路动作迁移 | `../minimax_h3_r2v_action_transfer_full_v1.20.json` | 上一稳定版 | 基片段 + 后期段合并，一步跑通与子工作流验收结果汇总 |
| v1.19 | `../minimax_h3_r2v_action_transfer_v1.19.json` | 回退分支 | 直出动作迁移主链：末帧补齐到 17n+5 与固定后期循环；v1.20 拆分前的单链完整版 |
| v1.16 | `../minimax_h3_r2v_action_transfer_v1.16.json` | 回退分支 | 新增 `SW_FACE_FIX` 人脸质检 / 自动分档总开关（默认关）；39 帧小样自动选平衡档 / 1MP 档 |
| v1.13 | `minimax_h3_r2v_action_transfer_v1.13.json` | 已归档（2026-12-28） | 原始视频自动生成深度白模 → 人物动作迁移，2× 超分 + 60fps 补帧 |
| v1.11 | `minimax_h3_r2v_action_transfer_v1.11.json` | 已归档（2026-12-28） | 手工深度白模输入的动作迁移基线，2× 超分 + 60fps 补帧 |

### 人物参考图 · 锁五官换装换景

| 版本 | 文件 | 状态 | 说明 |
|------|------|------|------|
| v1.0 | `../qwen_character_ref_identity_swap_v1.0.json` | 当前主推 | Qwen-Image 2.1 只锁五官、换装换景双方案；15 节点 / 4 分组，A/B 同 seed 输出 768×1344 双图；双路实测 88.4–113.0s |

### 人像后期

| 版本 | 文件 | 状态 | 说明 |
|------|------|------|------|
| v0.12 | `../portrait_photo_enhance_v0.12.json` | 当前主推 | 氛围感水光妆、自适应亮度、全图 4K 真实细节 |

### 横版 4K 壁纸

| 版本 | 文件 | 状态 | 说明 |
|------|------|------|------|
| v1.7 | `../qwen_wallpaper_4k_v1.7.json` | 当前主推 | 新底图（肩颈均匀受光 + 双臂自然垂放）+ `WQ_TransparencyGrade` 0.55/0.55 + **Kandinsky ImageSR 2.0 原生 1.5× / creativity 6** 单步扩散超分 + `ColorTransfer`；29 节点 / 27 连线 / 5 分组 |
| v1.3 | `../qwen_wallpaper_4k_v1.3.json` | 上一稳定版 | 模型直出 + `WQ_TransparencyGrade` 通透校正；不抠图、无人物蒙版；Qwen 2K → RealESRGAN 4× → Lanczos 4K |

## 已归档版本

### 长视频导演台

| 版本 | 文件 | 归档日期 | 核心特点 |
|------|------|---------|---------|
| v2.14.0 | `minimax_h3_r2v_longvideo_v2.14.0.json` | 2026-12-30 | 修复 Vue 节点下分镜按钮无响应、分镜卡片界面与扩展路由；清理重复输入槽；v2.16 发版后归档 |
| v2.13.0 | `minimax_h3_r2v_longvideo_v2.13.0.json` | 2026-12-28 | 远景小脸自动修复 + 曝光修正：SW_FACE_FIX 原生 1MP → SeedVR2 ×1.4167；v2.15 发版后归档 |
| v2.12.0 | `minimax_h3_r2v_longvideo_v2.12.0.json` | 2026-12-27 | 草稿版（已撤回）：SW_FACE_FIX 自动小脸触发 SeedVR2 ×2.25；存在远景仍糊、画面偏亮发白问题，由 v2.13.0 取代 |
| v2.11.0 | `minimax_h3_r2v_longvideo_v2.11.0.json` | 2026-12-28 | 默认关闭的 SW_HD 与 SeedVR2 高清循环回退基线 |
| v2.10.0 | `minimax_h3_r2v_longvideo_v2.10.0.json` | 2026-12-27 | 4 镜剧情分镜与连续配乐混音基线 |
| v2.9.1 | `minimax_h3_r2v_longvideo_v2.9.1.json` | 2026-12-27 | 音频解耦与分镜精简过渡版 |
| v2.9.0 | `minimax_h3_r2v_longvideo_v2.9.0.json` | 2026-12-27 | 接入 MiniMax Music3 连续配乐分支 |
| v2.8.0 | `minimax_h3_r2v_longvideo_v2.8.0.json` | 2026-12-27 | 剧情对话与长视频导演台演进版 |
| v2.0.0 | `minimax_h3_r2v_longvideo_v2.0.0.json` | 2026-12-28 | 早期导演台动态分镜基线 |
| v1.4.2 | `minimax_h3_r2v_longvideo_v1.4.2.json` | 2026-09-25 | 4步采样性能优化版，青春活力镜头语言 |
| v1.4.1 | `minimax_h3_r2v_longvideo_v1.4.1.json` | 2026-09-03 | 8步采样，音频质量显著提升 |
| v1.4.0 | `minimax_h3_r2v_longvideo_v1.4.0.json` | 2026-09-03 | H3 Motion Context，latent上下文传递 |
| v1.3.1 | `minimax_h3_r2v_longvideo_v1.3.1.json` | 2026-09-03 | 音频星形参考 + CrossFade视频过渡 |
| v1.2.0 | `minimax_h3_r2v_longvideo_v1.2.0.json` | 2026-09-03 | 5段分镜头长视频，larry加速 |

### 动作迁移

| 版本 | 文件 | 归档日期 | 核心特点 |
|------|------|---------|---------|
| v1.18 | `minimax_h3_r2v_action_transfer_v1.18.json` | 2026-12-30 | 过渡版（v1.17 三模式基础上的人脸/画布微调）；v1.20 拆分后归档 |
| v1.17 | `minimax_h3_r2v_action_transfer_v1.17.json` | 2026-12-30 | 三模式输入 + 动态时长 + 原声兜底（历史分支，未单独发版）；v1.20 拆分后归档 |
| v1.14 | `minimax_h3_r2v_action_transfer_v1.14.json` | 2026-12-27 | 手动 `SW_1MP` 过渡版（768×1344 + SeedVR2 ×1.4167 → 1088×1904）；已被 v1.16 自动分档取代，未单独发版 |
| v1.13 | `minimax_h3_r2v_action_transfer_v1.13.json` | 2026-12-28 | 原视频自动 DA3 深度白模基线（2× 超分 + 60fps）；v1.17 发版后归档 |
| v1.12 | `minimax_h3_r2v_action_transfer_v1.12.json` | 2026-12-26 | 首次集成 DA3 自动深度白模（开发迭代版；补帧稳定性问题由 v1.13 修复） |
| v1.11 | `minimax_h3_r2v_action_transfer_v1.11.json` | 2026-12-28 | 手工外部白模输入动作迁移基线（2× 超分 + 60fps）；v1.17 发版后归档 |

### 人像后期

| 版本 | 文件 | 归档日期 | 核心特点 |
|------|------|---------|---------|
| — | — | — | 暂无归档版本（v0.12 为当前主推） |

### 横版 4K 壁纸

| 版本 | 文件 | 归档日期 | 核心特点 |
|------|------|---------|---------|
| v1.2 | `qwen_wallpaper_4k_v1.2.json` | 2027-01-03 | 模型直出，无自动抠图/调色；Qwen 2K → RealESRGAN 4× → Lanczos 4K；v1.7 发版后归档 |
| v1.1 | `qwen_wallpaper_4k_v1.1.json` | 2026-12-26 | 自动局部测光 + 人物保护；发丝/肩部光晕问题，已被 v1.2 直出版取代 |
| v1.0 | `qwen_wallpaper_4k_v1.0.json` | 2026-12-26 | 初始 2K → 4K 链路，含可选手动调色节点；已由后续直出与自适应校正链路取代 |

## 使用说明

- 长视频导演台推荐使用最新版本 v2.16.0（节点拆分与画布治理）；需要回退时使用 v2.15.0（背景低频闪烁修复），更早的 v2.14.0 已归档
- 动作迁移推荐使用 v1.20 三工作流（基片动作迁移 / 基片超分插帧 / 全链路）；需要回退时使用 v1.19 单链完整版，正式稳定基线 v1.16 仍保留，更早的 v1.18 / v1.17 / v1.13 / v1.11 已归档
- 人像后期推荐使用 v0.12（当前主推，氛围感水光妆 + 自适应亮度 + 全图 4K 细节）
- 横版 4K 壁纸推荐使用 v1.7（当前主推，Kandinsky ImageSR 2.0 原生 1.5× 超分 + 新底图）；需要回退时使用 v1.3（通透校正 + RealESRGAN 4× → Lanczos）；v1.2 / v1.1 / v1.0 已归档
- 人物参考图推荐使用 v1.0（当前主推，锁五官换装换景双方案）；暂无历史归档版本
- 如遇兼容性问题，可回退到归档版本
