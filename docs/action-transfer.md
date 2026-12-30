# 💃 MiniMax-H3 动作迁移工作流 v1.20（基片 / 超分插帧 / 全链路）

> 返回项目主页：[README](../README.md) · 在线预览：[v1.20 三工作流拆分与后期回归成片](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html) · 工作流文件：[基片](../workflows/minimax_h3_r2v_action_transfer_base_v1.20.json) · [超分插帧](../workflows/minimax_h3_r2v_action_transfer_post_v1.20.json) · [全链路](../workflows/minimax_h3_r2v_action_transfer_full_v1.20.json)

**先把动作做对，再把画质拉满。** v1.20 把原来的动作迁移长链拆成三套工作流：先生成 24fps 基片抽卡验收，再只对选中的基片做 SeedVR2 超分与 RIFE 60fps；三套作为一个整体迭代、质检和发版。

![动作迁移 v1.20 三工作流协作架构](../assets/examples/action_transfer_v120_architecture.png)

## 🎬 先看成片：311 帧基片超分插帧回归

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html"><img src="../assets/examples/action_transfer_v120_poster.jpg" alt="点击播放视频" width="300"></a>
</p>

- **输出**：1088×1920 · 60fps · 765 帧 · 12.741s · H.264 + AAC
- **输入**：311 帧基片（原路径直读，不复制）
- **对比已验收 311 帧成片**：画面 SSIM **0.9874** · 原声相关系数 **0.9979**
- **▶ 点击封面播放**：GitHub Markdown 不内嵌播放器；点击封面会打开 [v1.20 在线预览页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html)，在页面内播放完整视频。

![动作迁移 v1.20 成片 1fps 联系表](../assets/examples/action_transfer_v120_frames_wide.jpg)

## 🧭 三套工作流怎么选

| 工作流 | 输入 → 输出 | 什么时候用 | 文件 |
|---|---|---|---|
| **① 基片动作迁移** | 参考图 + 参考视频/白模 + 提示词 → 24fps 基片 MP4 | 日常第一步：抽卡验收手部动作、表情、镜头 | [base_v1.20](../workflows/minimax_h3_r2v_action_transfer_base_v1.20.json) |
| **② 基片超分插帧** | 基片 MP4 绝对路径 → 最终成片 MP4 | 日常第二步：只给选中的基片做超分 + 60fps | [post_v1.20](../workflows/minimax_h3_r2v_action_transfer_post_v1.20.json) |
| **③ 全链路动作迁移** | 同基片输入 → 基片预览 + 最终成片 | 需要一步跑通，或把两个子工作流验收结果合并 | [full_v1.20](../workflows/minimax_h3_r2v_action_transfer_full_v1.20.json) |

**推荐两步走**

1. **基片动作迁移** → 输出 `output/action_transfer/base/` → 抽帧验收动作、手部、表情与镜头；
2. **基片超分插帧** → 把基片绝对路径粘贴到节点 `① 基片 MP4 路径` → 输出 `output/action_transfer/final/`。

> 为什么不默认全链路：H3 基片通常需要多次抽卡；每次失败都跟着跑超分插帧会显著拉长迭代时间。先验收基片，再后期，迭代路径更短。

## ⏱ 动态分段：311 帧基片怎么切

![基片超分插帧 v1.20 动态分段时间轴](../assets/examples/action_transfer_v120_segmentation.png)

- **SeedVR2**：`ceil(N / 81)` 段，每段 81 帧；311 帧 → 4 段（81 + 81 + 81 + 68），末段自动收窄。
- **RIFE**：`ceil(N / 39)` 段，每段 39 源帧 ×5 插值 → 96 帧 @60fps；311 帧 → 8 段（末段 38→93 帧）。
- **自动倍率**：基片宽或高 `> 1024` → ×1.4167（1088×1904）；否则 ×2.0（1088×1920）。
- **原路径直读**：`VHS_LoadVideoPath` 读取基片原文件，不复制、不改名；`StartLoop` 开启 `cache_iterations=true`。

## 📊 实测与质检

| 项目 | 结果 |
|---|---|
| 三套结构校验 + UI 加载 | `validate_workflow.py` 0 问题；ComfyUI 加载无缺失节点 |
| 48 帧短片段冒烟 | 225.27s → 1088×1920 / 60fps / 117 帧 / 1.947s |
| **311 帧完整回归** | **1473s（24m33s）** → 1088×1920 / 60fps / 765 帧 / 12.741s / H.264 + AAC |
| 画面一致性 | 与已验收 311 帧成片 SSIM **0.9874** |
| 音轨一致性 | 原声相关系数 **0.9979**；44.1kHz 立体声 |
| 未重跑项 | 本次发版不重跑基片 H3 全流程；基片版与全链路版复用已验证主链节点 |

## 🎛 开关速查

| 开关 | 默认 | 作用 | 所在工作流 |
|---|---|---|---|
| `SW_REF` | `true` | 启用参考视频/深度白模、原声与有参考提示词；`false` 走参考图 + 提示词直出 | 基片 / 全链路 |
| `SW_AUD` | `true` | 有可用原声则沿用；否则使用 H3 生成音轨（`SW_REF=false` 时始终用生成音轨） | 基片 / 全链路 |
| `SW_FACE_FIX` | `false` | 开启后先跑 39 帧质检小样，按脸宽自动选平衡档 / 1MP 档 | 基片 / 全链路 |
| `SW_SUP` | `true` | SeedVR2 超分；关闭则基片直通 | 后期 / 全链路 |
| `SW_INT` | `true` | RIFE ×5 → 60fps；关闭保持 24fps | 后期 / 全链路 |

## 🔍 关键能力演示

### v1.16 远景小脸修复（回退版能力）

![动作迁移 v1.16 远景小脸糊脸修复前后对比](../assets/examples/action_transfer_v116_face_fix_compare.jpg)

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v116-far-preview.html"><img src="../assets/examples/action_transfer_v116_far_poster.jpg" alt="点击播放视频" width="300"></a>
</p>

### v1.13 参考图 → 自动深度白模 → 成片（归档）

![人物参考图、自动深度白模、v1.13 成片三方对比](../assets/examples/action_transfer_v113_compare.jpg)

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html"><img src="../assets/examples/action_transfer_v113_depth_poster.jpg" alt="点击播放视频" width="300"></a>
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html"><img src="../assets/examples/action_transfer_v113_demo_poster.jpg" alt="点击播放视频" width="300"></a>
</p>

## ⚠️ 已知限制（先看这 4 条）

1. **后期只提升画质与帧率**：不能修复严重手部穿帮或错误动作，基片阶段必须先验收。
2. **最终帧数有小幅偏差**：311 帧基片输出 765 帧（理论约 777/778），属 RIFE 分段端点边界，已记录为已知限制。
3. **后期按 24fps 基片设计**：输入非 24fps 会先按 `force_rate=24` 重采样。
4. **基片动作质量取决于 H3 与提示词**：提示词沿用逐帧分析标准，逐帧分析动作动线、表情、妆容、镜头调度与特效；不添加原视频没有的手部贴图。

---

<details>
<summary><b>📚 完整技术参考（点击展开：适用性 / 流水线 / 参数 / 实测细表 / FAQ / 版本演进 / 演示素材与复现）</b></summary>

# MiniMax-H3 动作迁移工作流 v1.20（三工作流拆分）

> 返回项目主页：[README](../README.md) · 当前在线预览：[v1.20 三工作流拆分与后期回归成片](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html) · 历史分支归档：[v1.17 工作流](../workflows/archive/minimax_h3_r2v_action_transfer_v1.17.json)
>
> 当前工作流文件：
> - 基片动作迁移：[`workflows/minimax_h3_r2v_action_transfer_base_v1.20.json`](../workflows/minimax_h3_r2v_action_transfer_base_v1.20.json)
> - 基片超分插帧：[`workflows/minimax_h3_r2v_action_transfer_post_v1.20.json`](../workflows/minimax_h3_r2v_action_transfer_post_v1.20.json)
> - 全链路动作迁移：[`workflows/minimax_h3_r2v_action_transfer_full_v1.20.json`](../workflows/minimax_h3_r2v_action_transfer_full_v1.20.json)
>
> 回退版本：[`workflows/minimax_h3_r2v_action_transfer_v1.19.json`](../workflows/minimax_h3_r2v_action_transfer_v1.19.json) · [`workflows/minimax_h3_r2v_action_transfer_v1.16.json`](../workflows/minimax_h3_r2v_action_transfer_v1.16.json)
>
> **v1.16 新增 `SW_FACE_FIX` 远景小脸糊脸处理总开关（默认 false）**：关闭时不跑质检，固定走 544×960 平衡档原流程；开启后先跑 39 帧 / 544×960 人脸质检小样，由 `MiniMaxH3FaceTierGate` 按脸宽自动选择：
> - **平衡档**：544×960 → SeedVR2 ×2.0 → 1088×1920（日常近 / 中景，省时）
> - **1MP 档**：768×1344 → SeedVR2 ×1.4167 → 1088×1904（超远景 / 小脸 / 多人关键镜头）
>
> 适用模型：Depth Anything 3（自动深度白模）+ MiniMax-H3 Ref2VA（参考图生视频）+ SeedVR2 3B（超分）+ RIFE 4.26（补帧）
> 与导演台（`minimax_h3_r2v_longvideo_v2.x`）是**两条独立工作流**，互不依赖、版本号各自演进。

---

## 一、这是什么

v1.20 将原来的动作迁移长链拆成 **基片动作迁移 / 基片超分插帧 / 全链路动作迁移** 三套工作流。日常动作迁移分两步执行：先生成低分辨率基片并验收手部动作、表情与镜头，再用基片跑 SeedVR2 超分与 RIFE 60fps，避免废片占用后期算力。三套工作流作为一套整体迭代、质检和发版。

| 项 | v1.20 |
|---|---|
| 工作流数量 | 3 套：基片动作迁移 / 基片超分插帧 / 全链路动作迁移 |
| 基片输出 | 24fps MP4，保留有效音轨（原声或 H3 音轨） |
| 最终成片 | 平衡档 1088×1920（或 1MP 档 1088×1904）/ 60fps / H.264 + AAC |
| 参考图输入 | 使用前在 `LoadImage #3` 选择自己的 768×1344 竖版人像图（仓库不分发参考原图） |
| 后期分段 | SeedVR2 `ceil(帧数/81)` 段；RIFE `ceil(帧数/39)` 段，末段自动收窄 |
| 文件存储 | 基片 `output/action_transfer/base/`；后期成片 `output/action_transfer/final/`；全链路基片预览 `output/action_transfer/preview/` |

### v1.13 / v1.16 版本定位（原文保留）

输入 **一张人物参考图 + 一段原始动作参考视频**，工作流会先在内部把原始视频转换成深度白模，再由 MiniMax-H3 参考生视频模型重演同一套动作，最后经 SeedVR2 放大 2 倍、RIFE 补到 60fps，输出 10 秒 9:16 竖版短片。

v1.13 的核心变化是**不再要求用户手工制作深度白模**：工作流会自动完成「24fps / 243 帧归一化 → DA3 Metric Large 深度估计 → 0.22MP 深度降采样」，再把白模与参考图、原音轨送入 MiniMax-H3。

v1.16 的核心变化是**远景小脸糊脸修复：人脸质检 + 自动分档**：超远景 / 全身镜头里小脸只占画面约 4%–5% 时，旧平衡档 544×960 一采后再超分仍容易脸部发糊。`SW_FACE_FIX=true` 时先跑 39 帧 / 544×960 质检小样，用 `face_yolov8m.pt` 检测脸部框宽度，再决定走平衡档（544×960 → SeedVR2 ×2 → 1088×1920）还是 1MP 档（768×1344 → SeedVR2 ×1.4167 → 1088×1904）。`SW_FACE_FIX=false`（默认）时惰性绕过质检与 1MP 分支，只跑原平衡档流程，不增加质检开销。

它解决的是「**动作能复用、人物能换脸换装**」这件事：动作来自实拍素材（节拍、惯性和重心都是真的），人物外观来自参考图（1:1 锁定五官、发型、服饰、配饰），最后由模型把两者合成。

关掉参考视频开关后，它也可以退化成**单图 + 提示词**的竖版表演短片生成器；注意 `SW_REF=false` 只切换送入 H3 的输入，图中的自动深度上游分支仍会被 ComfyUI 求值。

### v1.20 演示：后期子工作流回归成片

> ▶ **在线预览**：[打开 v1.20 三工作流拆分与后期回归成片页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html)（含回归成片、6×2 联系表、三工作流分工与实测数据）

![动作迁移 v1.20 回归成片 6×2 联系表](../assets/examples/action_transfer_v120_frames_wide.jpg)

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html"><img src="../assets/examples/action_transfer_v120_poster.jpg" alt="点击播放视频" width="300"></a>
</p>

- 回归成片视频：[v1.20 在线预览页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html) 内播放（`../assets/examples/action_transfer_v120_demo.mp4` · 1088×1920 / 60fps / 765 帧 / 12.741s / H.264 + AAC）
- 海报：[`../assets/examples/action_transfer_v120_poster.jpg`](../assets/examples/action_transfer_v120_poster.jpg)（12.55s 关键帧）
- 联系表：[`../assets/examples/action_transfer_v120_frames_wide.jpg`](../assets/examples/action_transfer_v120_frames_wide.jpg)（6×2 共 12 格，1fps）· [`../assets/examples/action_transfer_v120_frames.jpg`](../assets/examples/action_transfer_v120_frames.jpg)（4×3 共 12 格）

### 演示：参考图 → 自动深度白模 → 成片对比（v1.13）

> ▶ **在线预览**：[打开「深度白模 ↔ 成片」同步播放页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html)（推荐；支持同步播放/暂停、共享时间轴、倍速与循环）

![人物参考图、自动深度白模、v1.13 成片三方对比（8.0s）](../assets/examples/action_transfer_v113_compare.jpg)

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html"><img src="../assets/examples/action_transfer_v113_depth_poster.jpg" alt="点击播放视频" width="300"></a>
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html"><img src="../assets/examples/action_transfer_v113_demo_poster.jpg" alt="点击播放视频" width="300"></a>
</p>

- 自动深度白模视频（中间产物）：[v1.13 在线预览页同步播放](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html)（`../assets/examples/action_transfer_v113_depth.mp4` · 368×640 / 24fps / 10s / 无音轨，仅保留轮廓与动作深度）
- v1.13 成片视频：[v1.13 在线预览页同步播放](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html)（`../assets/examples/action_transfer_v113_demo.mp4` · 1088×1920 / 60fps / 594 帧 / 9.89s）
- 人物参考图：[`../assets/examples/action_transfer_v113_reference.jpg`](../assets/examples/action_transfer_v113_reference.jpg)（720×1280）

> 出于隐私保护，仓库**不提供原始动作参考视频与原始音轨**；公开素材只包含参考图、去除人物细节的深度白模，以及最终成片。

### v1.16 核心演示：远景小脸糊脸修复（修复前 vs 修复后）

先看同一远景镜头的直接对照：

![v1.16 远景小脸糊脸修复前后对比](../assets/examples/action_transfer_v116_face_fix_compare.jpg)

- **修复前（平衡档）**：544×960 一采 → SeedVR2 ×2.0；39 帧对照中 544 小样脸宽仅约 74px，超分到 1088 后约 147px，但五官边缘仍偏软、发糊。
- **修复后（自动 1MP）**：39 帧小样质检判定 `< 80px` → 768×1344 一采（原生脸宽约 100px）→ SeedVR2 ×1.4167；1088 成片脸宽约 142px，五官、睫毛与发丝明显更清晰，全身构图保持不变。
- **证据边界**：对照图为同参考图 / 同提示词 / 同 seed 2026122699 的 **39 帧机制验证**关键帧；v1.16 生产链路 10 秒结果见下方测试 C2。

> ▶ **在线预览**：[打开 v1.16 远景糊脸修复预览页](action-transfer-v116-far-preview.html)（含修复前后对比、10 秒测试 C2 成片、6 帧人脸放大与回归摘要）

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v116-far-preview.html"><img src="../assets/examples/action_transfer_v116_far_poster.jpg" alt="点击播放视频" width="300"></a>
</p>

![测试 C2 远景人脸 6 帧放大质检](../assets/examples/action_transfer_v116_far_faces.jpg)

- 测试 C2 成片：[v1.16 在线预览页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v116-far-preview.html) 内播放（`../assets/examples/action_transfer_v116_far_demo.mp4` · 1088×1904 / 24fps / 243 帧 / 10.12s；`SW_FACE_FIX=true`、提示词直出、关闭插帧）
- 远景人脸放大图：[`../assets/examples/action_transfer_v116_far_faces.jpg`](../assets/examples/action_transfer_v116_far_faces.jpg)（6 帧，实测脸宽 140.4–145.9px）
- 近中景平衡档质检图：[`../assets/examples/action_transfer_v116_balance_faces.jpg`](../assets/examples/action_transfer_v116_balance_faces.jpg)（测试 E 6 帧，实测脸宽 311.8–363.2px）

### v1.20 推荐执行流程

1. **基片阶段**：在「基片动作迁移工作流」中设置参考图、参考视频和提示词，生成基片。基片保存到 `output/action_transfer/base/MiniMax_H3_ActionTransfer_v1.20_base_*.mp4`，先在 ComfyUI 中播放或抽帧检查手部动线、穿帮、表情和镜头。
2. **后期阶段**：把选中的基片绝对路径粘贴到「基片超分插帧工作流」节点 `① 基片 MP4 路径`，运行得到最终成片。工作流直接读取原文件，不复制、不改名、不产生中间副本。
3. **全链路阶段**：需要一条任务跑完，或需要把两个子工作流的最新验收结果合并时，使用「全链路动作迁移工作流」。

> 为什么不默认使用全链路：H3 基片通常需要多次抽卡；如果每次失败都跟着跑超分插帧，会显著拉长单次迭代时间。先验收基片再后期，迭代路径更短。

---

## 二、适用性判断

| 场景 | 是否适合 | 说明 |
|---|---|---|
| 舞蹈、走位、镜头表演的动作复用到指定人物 | ✅ 推荐 | 本工作流的主用法，节拍与动线跟随原始参考视频 |
| 只有一张人物图，要出带节拍的表演短片 | ✅ 推荐 | 关 `SW_REF`，用无参考提示词，模型自生成配乐 |
| 需要 1088×1920 / 60fps 交付素材 | ✅ 推荐 | 超分 + 补帧开关常开 |
| 超远景 / 全身小脸镜头，担心远景脸部糊 | ✅ 推荐（v1.16） | 打开 `SW_FACE_FIX`，39 帧质检小样自动升 1MP 档；提示词需写清远景景别 |
| 只有原始动作视频，不想手工做深度白模 | ✅ 推荐（v1.13+） | 工作流内自动深度白模，支持直接输入原始 MP4 |
| 全身动作、腿部走位、大幅度位移 | ⚠️ 需改构图 | 默认构图是腰部以上中近景，腿不入画；要改需同时改白模尺寸与提示词景别 |
| 多人同框、群像 | ❌ 不适合 | 单参考图单主体设计 |
| 长镜头或分镜拼接（> 10.125 秒、多镜头） | ❌ 不适合 | 单镜最长约 10 秒；要长视频请用导演台工作流 |
| 带超分 / 插帧的 5 秒短素材 | ✅ 支持（v1.20） | v1.16 及更早固定循环不支持；v1.20 后期按基片帧数动态分段，短素材可用 |
| 8GB 以下显存 / 16GB 以下内存 | ⚠️ 未验证 | 本版在 RTX 5060 8GB + 16GB 内存 + Dynamic VRAM 环境下实测通过；更小配置需降分辨率或关超分 |

---

## 三、流水线

### 3.1 v1.20 三工作流分工

| 工作流 | 文件 | 输入 → 输出 | 负责什么 |
|---|---|---|---|
| **基片动作迁移 v1.20** | [`workflows/minimax_h3_r2v_action_transfer_base_v1.20.json`](../workflows/minimax_h3_r2v_action_transfer_base_v1.20.json) | 参考图 + 参考视频/白模 + 提示词 → 24fps 基片 MP4 | 自动深度白模、17n+5 末帧补齐、H3 平衡档 / 1MP 档、人脸自动分档、原声 / H3 音轨选择；**不做超分与插帧** |
| **基片超分插帧 v1.20** | [`workflows/minimax_h3_r2v_action_transfer_post_v1.20.json`](../workflows/minimax_h3_r2v_action_transfer_post_v1.20.json) | 基片 MP4 原路径 → 超分插帧成片 MP4 | `VHS_LoadVideoPath` 原路径直读不复制；按基片帧数动态分段；SeedVR2 超分 + RIFE ×5 60fps；保留基片原声 |
| **全链路动作迁移 v1.20** | [`workflows/minimax_h3_r2v_action_transfer_full_v1.20.json`](../workflows/minimax_h3_r2v_action_transfer_full_v1.20.json) | 同基片输入 → 基片预览 + 最终成片 | 基片段与后期段合并版；用于一步跑通，以及两个子工作流迭代验收后的能力汇总 |

### 3.2 基片动作迁移主链

`人物参考图 + 参考视频/白模 + 提示词` → `VHS_LoadVideo 24fps 归一化` → `DA3 深度白模` → `末帧补齐到 17n+5` → `MiniMax-H3 动作迁移` → `平衡档 / 1MP 档自动分档` → `基片合成（24fps + 有效音轨）` → `SaveVideo 基片输出`。

基片是 24fps 视频，保留节点 #206 选出的有效音轨；后续超分插帧只处理画面帧，不重复生成音频。

### 3.3 基片超分插帧主链

节点 `① 基片 MP4 路径` 使用 `VHS_LoadVideoPath`，粘贴基片绝对路径后直接读取原文件。默认值为空，不预设任何任务路径；`force_rate=24`，`frame_load_cap=0` 表示读取全部帧。

设基片实际帧数为 `N`（24fps）：

| 计算项 | 表达式 | 311 帧算例 |
|---|---|---|
| 总时长 | `N / 24` | 12.958333s |
| SeedVR2 段数 | `ceil(N / 81)` | 4 段 |
| SeedVR2 起始时间 | `i × 3.375s` | 0 / 3.375 / 6.75 / 10.125 |
| SeedVR2 段时长 | 非末段 `3.3541667s`；末段 `总时长 − i×3.375` | 末段 2.833333s |
| RIFE 段数 | `ceil(N / 39)` | 8 段 |
| RIFE 起始时间 | `i × 1.625s` | 0 / 1.625 / … / 11.375 |
| RIFE 段时长 | 非末段 `1.625s`；末段 `总时长 − i×1.625` | 末段 1.583333s |

- SeedVR2 每段切 81 帧进入 Resize → SeedVR2 Preprocess / Encode / 采样 / Decode / PostProcess，再重建为 24fps 段视频。
- RIFE 每段切 39 源帧，×5 插值后每 2 帧取 1，单段裁前 96 帧 @60fps；末段按剩余帧自动收窄，`ImageFromBatch` 自动取剩余。
- 自动倍率：读取基片尺寸，宽或高 `> 1024` 判定为 1MP 档，使用 ×1.4167（1088×1904）；否则使用 ×2.0（1088×1920）。
- 循环缓存：两个 `StartLoop` 开启 `cache_iterations=true`；迭代索引与切片仍按段变化，重复运行同一输入时可复用未变化的节点结果。

### 3.4 全链路动作迁移工作流

全链路版复用基片段的全部节点与开关，并在 `#2200` 基片预览后接入同一套动态后期段：

- 基片预览保存到 `output/action_transfer/preview/MiniMax_H3_ActionTransfer_v1.20_base_*.mp4`；
- 后期段直接以 `#2200` 输出的基片作为输入，帧数来源为节点 `#6` 的 `17n+5` 合法帧数输出；
- SeedVR2 / RIFE 动态公式与独立后期工作流完全一致；
- 最终成片保存到 `output/action_transfer/final/MiniMax_H3_ActionTransfer_v1.20_final_*.mp4`；
- 子工作流验收通过后，将对应改动同步到全链路版，三套工作流一起发版。

### 3.5 历史单链流水线（v1.13–v1.16，原文保留）

```
人物参考图 ──────────────┐
原始动作参考视频 ─→ ① 归一化 24fps/243帧 → ①b 自动 DA3 深度白模 → 0.22MP 降采样
                              │
                              ├→ ①c 一采/质检（SW_FACE_FIX=false：固定 544×960 平衡档）
                              │        └─ SW_FACE_FIX=true：39 帧小样 → FaceTierGate 自动分档
                              │              ├─ 平衡档 544×960
                              │              └─ 1MP 档 768×1344
                              │
                              ├→ ② SeedVR2 超分 [SW_SUP]
                              │      · 平衡档 ×2.0（3 段×81 帧 → 1088×1920）
                              │      · 1MP 档 ×1.4167（3 段×81 帧 → 1088×1904）
                              │        │
                              │        └→ 304 VRAM_Debug 释放模型/内存
                              │                 │
                              │                 └→ ③ RIFE ×5 补帧（9 段×27 帧 → 60fps）[SW_INT]
                              │                          │
                              └──────────────────────────┴→ ④ 合音频 → 保存 [SW_AUD]
```

| 段 | 主要节点 | 作用 | 关键参数 |
|---|---|---|---|
| 📥 素材区 | 3 LoadImage（左）/ 300 VHS_LoadVideo（右） | 独立素材分区：只放人物参考图与原始动作参考视频两个节点，横向对齐、互不遮挡 | 节点 3 默认留空；节点 300 默认留空 · force_rate=24 · frame_load_cap=243 |
| ① 输入归一化 | 300 VHS_LoadVideo → 301 CreateVideo | 读取原始 MP4 与原音轨，统一为 24fps、最多 243 帧 | force_rate=24 · frame_load_cap=243 · 10.125s |
| ①b 自动深度白模 | 302 DA3 深度子图（Metric Large） | 自动把原始视频转成逐帧深度白模 | DA3 Metric Large · 728 · lower_bound_resize · 0.88MP 内置降采样 · v2_style |
| ①c 深度降采样 | 303 ImageScaleToTotalPixels | 白模降到约 352×640 再送 H3，防 8GB OOM | lanczos · 0.22MP · steps 16 |
| ①d 一采 | UNETLoader → TurboLoRA → 显存补丁链 → MiniMax H3 采样 | 参考图锁人物，自动深度白模锁动作，直出 10 秒视频与音轨 | 平衡档 544×960 · 1MP 档 768×1344 · 243 帧 · 24fps · 8 步 simple · Turbo LoRA v4 step600 |
| ①e 质检 / 自动分档 | 1213→1214→1218→1219（39 帧小样）→ 1300 `MiniMaxH3FaceTierGate` | 仅在 `SW_FACE_FIX=true` 时执行；按脸宽输出 `use_1mp` | 39 帧 / 544×960 · 抽 5 帧 · `face_yolov8m.pt` · confidence 0.35 · `face_px_high=110` / `face_px_low=80` |
| ② 超分 `SW_SUP` | SeedVR2 3B int8 + 原生 Loop 3 段 | 平衡档 ×2.0 → 1088×1920；1MP 档 ×1.4167 → 1088×1904 | denoise 0.25 · steps 1 · chunk 25 · overlap 1 · tile 512/128/64 · adain；倍率由节点 223 同步切换 |
| ③ 补帧 `SW_INT` | 304 VRAM_Debug + RIFE 4.26 heavy + 原生 Loop 9 段 | 释放模型后 ×5 插帧 + 每 2 帧取 1 → 60fps | unload_all_models=true · multiplier 5 · select_every_nth 2 · 9×27 源帧 → 594 帧 |
| ④ 音频 `SW_AUD` | 音频开关 + ConcatenateVideo | 参考视频原声覆盖 / 使用模型自生成音轨 | 有效开关 = `SW_REF AND SW_AUD` |

> 304 `VRAM_Debug`（ComfyUI-KJNodes）位于超分输出与 RIFE 循环之间；在 16GB 内存 + 8GB 显存环境里先卸载 H3 / SeedVR2 / DA3 模型，可避免补帧阶段内存打满卡死。

### 3.6 工作流分区

**v1.20 三套工作流**：基片版 61 节点 / 108 连线 / 3 分组；后期版 52 节点 / 69 连线 / 6 分组；全链路版 108 节点 / 175 连线 / 7 分组。后期版分区为说明区、功能开关（超分 / 插帧）、基片输入与自适应尺寸判断、SeedVR2 超分循环、RIFE ×5 补帧循环、音频与最终输出。

**v1.16 分区（历史，原文保留）**：工作流按 7 个独立分区排布，节点不重叠、分区不交叉；每个分区标题都写明主要工作内容：

| 分区 | 位置 | 内容 |
|---|---|---|
| 说明区（先读这里） | 左上 | 3 张 Markdown 说明卡：用途 / 参数速查 / 循环说明 |
| 🎛 功能开关区 | 右上 | 5 个开关 + 分档 / 分支切换节点（含 `SW_FACE_FIX`） |
| 📥 素材区 | 说明区下方独立一行 | **只放 2 个输入素材节点**：左 = 人物参考图 `<Picture 1>`，右 = 原始动作参考视频（自带预览）；同一 y 横向对齐、各自隔开，视频预览不会遮挡参考图 |
| ① 自动深度白模 + MiniMax H3 生成 | 素材区下方 | 24fps / 243 帧归一化 → DA3 深度白模 → 0.22MP 降采样 → 人脸质检小样 → 平衡档 / 1MP 档一采 + 提示词 |
| ② SeedVR2 3B 超分循环 | ① 下方 | 3 段 × 81 帧 → 平衡档 1088×1920 / 1MP 档 1088×1904 |
| ③ RIFE ×5 补帧循环 | ② 下方 | 304 释放模型 → 9 段 × 27 帧 → 60fps（594 帧） |
| ④ 音频 + 输出 | 最底部 | 原声 / H3 音轨切换 → ConcatenateVideo → SaveVideo |

---

## 四、五个开关

| 开关 | 默认 | true | false | v1.20 所在工作流 |
|---|---|---|---|---|
| `SW_REF` 参考视频 | true | 自动深度白模 + 参考音轨 + 有参考提示词（节点 4） | 只用参考图 + 无参考提示词（节点 210），音轨改由模型直出 | 基片 / 全链路 |
| `SW_SUP` 超分 | true | SeedVR2 超分（平衡档 ×2.0 → 1088×1920；1MP 档 ×1.4167 → 1088×1904） | 一采直通（平衡档 544×960 / 1MP 档 768×1344） | 后期 / 全链路 |
| `SW_INT` 插帧 | true | RIFE ×5 → 60fps | 保持 24fps | 后期 / 全链路 |
| `SW_AUD` 原声覆盖 | true | 用参考视频音轨（仅 `SW_REF=true` 时生效） | 用模型自生成音轨（配乐 + 呼吸声） | 基片 / 全链路 |
| `SW_FACE_FIX` 远景糊脸处理 | **false** | 执行 39 帧质检小样 + `FaceTierGate`，自动选择平衡档 / 1MP 档 | 不跑质检与 1MP 分支，直接走原平衡档 544×960 流程 | 基片 / 全链路 |

v1.20 的后期工作流只有 `SW_SUP` 与 `SW_INT` 两个画面开关；基片阶段保留 `SW_REF`、`SW_AUD`、`SW_FACE_FIX`。组合逻辑：`SW_REF=false` 时音频恒为模型自生成（无论 `SW_AUD` 取值）；`SW_SUP` / `SW_INT` 相互独立。

`SW_FACE_FIX=true` 时节点 1300 `MiniMaxH3FaceTierGate` 的判定口径：

| 质检结果（544 口径脸宽） | 自动档位 | 输出路径 |
|---|---|---|
| `≥ 110px` | 平衡档 | 544×960 → SeedVR2 ×2.0 → 1088×1920 |
| `80–110px` | 普通镜头：平衡档；`shot_priority=主角关键镜头`：1MP | 按 `shot_priority` 切换 |
| `< 80px` | 1MP 档 | 768×1344 → SeedVR2 ×1.4167 → 1088×1904 |
| 检测不到正脸 | 按提示词景别兜底（远景/全身/多人/超远景 → 1MP） | 兜底判定 |
| 多人小脸 | 第二张脸也小于 110px → 1MP | 多人关键镜头兜底 |

> `mode` 可手动改为 `强制平衡档` 或 `强制1MP`；关闭 `SW_FACE_FIX` 时节点 1330 直接选固定 false，1320 / 1321 / 223 走平衡档，且 `ComfySwitchNode` 惰性求值会绕过节点 1300 及其 39 帧质检小样上游。
>
> 说明：`SW_REF=false` 只切换送入 H3 的输入，深度子图仍可能被 ComfyUI 求值；`SW_FACE_FIX=false` 走惰性开关，不会执行质检小样。

---

## 五、实测耗时与开销（RTX 5060 8GB / 16GB 内存）

### 5.1 v1.20 验证与回归

- 三套 v1.20 工作流已通过 `tools/validate_workflow.py` 结构校验（节点注册、连线双向一致、无 None 残留值）。校验脚本已补充对当前 ComfyUI 动态输入、带空格节点名和原生子图 GUID 的支持。
- 本次发版未重跑基片的 H3 全流程回归；基片段沿用 v1.19 已验证主链，只做结构校验。
- **后期短片段冒烟（48 帧）**：以 311 帧基片原路径 + `frame_load_cap=48` 提交，服务端耗时 225.27s；SeedVR2 1 段、RIFE 2 段；输出 1088×1920 / 60fps / 117 帧 / 1.947s，音轨存在；临时输出已清理。
- **后期完整回归（311 帧基片，原路径不复制）**：服务端耗时 **1473s（24m33s）**；SeedVR2 4 段（约 19m42s）+ RIFE 8 段（约 3m11s）+ 初始化/落盘（约 1m40s）；输出 `output/action_transfer/final/MiniMax_H3_ActionTransfer_v1.20_final_00001_.mp4`，1088×1920 / 60fps / 765 帧 / 12.741s / H.264 + AAC（44.1kHz 立体声）。与已验收 311 帧参考成片对比：同为 1088×1920 / 60fps / 765 帧 / 12.741s，画面 SSIM 0.9874，原声相关性 0.9979。
- **UI 加载检查**：三套 v1.20 已在 ComfyUI 界面逐一加载，节点与分组正常显示、无缺失节点弹窗；基片版参考图输入节点显示正常。
- **未执行项**：基片动作迁移与全链路未单独跑 GPU 全流程；全链路复用已验证的基片段与后期段节点。

### 5.2 全链（四开关全开，历史 v1.13 / v1.11）

| 版本 | 总耗时 | 输入 | 自动深度白模 | H3 一采及相关 | SeedVR2 超分 | RIFE 补帧 | 输出规格 |
|---|---|---|---|---|---|---|---|
| v1.13 | **41m28s** | 原始 MP4（自动深度） | 约 2m | 约 20m08s（含加载/解码，采样 16m06s） | 15m25s | 2m36s | 1088×1920 / 60fps / 594 帧 / 9.89s / 15.32MB |
| v1.11 | 34m13s | 手工深度白模 | — | 约 14m15s（采样 855s） | 15m00s | 2m12s | 1088×1920 / 60fps / 594 帧 / 9.89s / 12.7MB |
| v1.1 | 34m15s | 手工深度白模 | — | 870.6s | 953.5s | 112.1s | 1088×1920 / 60fps |

> v1.13 数据为 2026-12-26 全链测试（约 00:21:13—01:02:17）：DA3 模型加载/推理至 00:23:10；H3 采样 00:24:51—00:40:57；VAE 解码至 00:43:51；SeedVR2 3 段至 00:59:16；304 释放模型后 RIFE 9 段至 01:02:17。阶段耗时按 ComfyUI 日志时间戳统计，包含各阶段模型加载/解码等开销。
>
> v1.13 相比 v1.11 总耗时增加约 7m15s，主要来自新增的自动深度白模链路（模型加载 + 深度推理）以及相应的显存/内存释放步骤；超分和补帧段耗时与 v1.11 基本持平。重跑请以同冷热条件对比（模型首次加载会额外增加时间）。

### 5.3 v1.16 自动分档回归（历史）

| 测试 | 开关与模式 | 总耗时 | 门控结果 | 输出规格 | 结论 |
|---|---|---|---|---|---|
| D 冒烟 | `SW_FACE_FIX=false`，`SW_REF=false`，超分/插帧/音频全关，39 帧 | 2m41s | 未执行（惰性绕过） | 544×960 / 24fps / 39 帧 / 1.62s | 仅节点 70 输出，确认未跑质检与 1MP 分支 |
| C2 远景 | `SW_FACE_FIX=true`，提示词直出，10 秒，不插帧 | 44m41s | median 72px（544 口径）< 80px → 1MP 档 | 1088×1904 / 24.01fps / 243 帧 / 10.12s / AAC | 实测脸宽 140.4–145.9px；全身超远景构图保持，无糊脸 / 五官崩塌 / 棋盘伪影 |
| E 全链 | `SW_FACE_FIX=true`，动作迁移 + 超分 + 插帧 + 原声，10 秒 | 47m39s | median 165px（544 口径）≥ 110px → 平衡档 | 1088×1920 / 60.06fps / 594 帧 / 9.89s / AAC 44.1kHz stereo | 实测脸宽 311.8–363.2px；动作迁移、变装、超分、60fps 插帧、原声合流正常 |

> 补充测试 C（5 秒、开启开关 + 超分 + 插帧）在 v1.16 失败：SeedVR2 固定 3 段×81 帧、RIFE 固定 9 段×1.125s，均按约 10.125 秒切片，5 秒素材在第三段报 `Failed to slice video`；**v1.16 及更早版本带超分/插帧请使用 10 秒标准时长（243 帧）**。v1.20 后期工作流已改为按基片帧数动态分段，5 秒短素材可直接使用。
>
> **修复前后量化对照（39 帧机制验证）**：旧平衡档 544×960 小样脸宽约 74px → SeedVR2 ×2.0 后约 147px，远景五官仍偏糊；1MP 档 768×1344 一采原生脸宽约 100px → SeedVR2 ×1.4167 后约 142px，五官、睫毛与发丝明显更清晰。完整对比图见上文「v1.16 核心演示」。

### 5.4 局部能力组合（v1.11 手工白模基线）

v1.13 / v1.16 未重复跑局部组合；下表保留 v1.11 基线数据供拆分链路时参考，新增自动深度白模后耗时会相应增加。

| 组合 | 开关 | 耗时 | 输出规格 |
|---|---|---|---|
| 提示词直出 | REF ✗ / SUP ✗ / INT ✗ | 675s | 544×960 / 24fps / 10.1s |
| 提示词直出 + 补帧 | REF ✗ / SUP ✗ / INT ✓ | 75s¹ | 544×960 / 60fps / 594 帧 |
| 提示词直出 + 超分 | REF ✗ / SUP ✓ / INT ✗ | 1023s¹ | 1088×1920 / 24fps |
| 动作迁移直出 | REF ✓ / SUP ✗ / INT ✗ | 1065s | 544×960 / 24fps / 10.1s |
| 动作迁移 + 补帧 | REF ✓ / SUP ✗ / INT ✓ | 1085s | 544×960 / 60fps / 594 帧 |
| 动作迁移 + 超分 | REF ✓ / SUP ✓ / INT ✗ | 1023s¹ | 1088×1920 / 24fps |

¹ 一采命中缓存后，只计时后续段。

### 5.5 性能与质量的分界

- **8 步是质量门槛**：6 步会明显掉细节与音频稳定性，4 步参考条件变弱、易拖影。
- **写厘米/倍数到提示词不会加大动作幅度**——实测会把动作退化成「小幅度高频抖动」。动作幅度靠参考视频本身，提示词只负责节奏与方向。
- **超分 denoise 0.25 + adain** 是 8GB 上的稳定档；调高 denoise 会更锐但可能出现塑料感。
- **深度模型必须用 Metric Large**：mono 会把近景人物糊成纯白剪影。
- **深度帧必须先降到约 0.22MP**：720p 深度帧直接喂 H3 会让视觉 token 暴涨，8GB 显存易 OOM。
- **8GB 显存 / 16GB 内存建议保留节点 304**：补帧前释放 H3/SeedVR2/DA3 模型；并保持 Dynamic VRAM 开启（本机验证为 `--disable-smart-memory` + Dynamic VRAM，关闭启动器「智能显存优化」）。禁用 Dynamic VRAM 时，Qwen3-VL 32B 文本编码器加载可能出现长时间等待。

---

## 六、使用步骤

### v1.20 两步执行（当前推荐）

1. 打开「基片动作迁移工作流」，在节点 `#3` 选择自己的 768×1344 竖版人物参考图（仓库不分发参考原图），节点 `#300` 选择原始动作参考视频或白模视频（放 `ComfyUI/input/`）。
2. 在节点 `#4` 填入有参考提示词，按需切换 `SW_REF` / `SW_AUD` / `SW_FACE_FIX`；运行后基片保存到 `output/action_transfer/base/`。
3. 播放或抽帧验收基片的手部动线、穿帮、表情与镜头；不合格就调整提示词或种子重抽基片。
4. 把选中的基片**绝对路径**粘贴到「基片超分插帧工作流」节点 `① 基片 MP4 路径`，按需切换 `SW_SUP` / `SW_INT`，运行得到最终成片（`output/action_transfer/final/`）。
5. 需要一步跑通时改用「全链路动作迁移工作流」，输入与基片版一致，同时输出基片预览和最终成片。

### 历史单链使用步骤（v1.16，原文保留）

1. 在「📥 素材区」左侧节点 3 选择人物参考图（参考图放 `ComfyUI/input/`，工作流默认留空，请自行指定）。
2. 在「📥 素材区」右侧节点 300 选择原始动作参考视频（视频放 `ComfyUI/input/`，默认留空）。**v1.13 直接选原始 MP4 即可，无需手工做深度白模**；工作流会自动取前 243 帧、按 24fps 归一化（10.125 秒）。建议原始视频 ≤1080p；素材超过 10.125 秒时只会使用前段。参考图与参考视频在独立素材区横向隔开，视频节点自带预览，放大预览不会遮挡参考图。
3. 提示词：节点 4 = 有参考视频版（含 `<Video 1>` / `<Audio 1>`），节点 210 = 无参考视频版（只含 `<Picture 1>`）。**标签必须与实际送进去的输入一致**，否则模型会读到空参考。
4. 时长默认 10s（243 帧，H3 需 17n+5 帧）；带超分 / 插帧时请保持 10 秒标准时长，5 秒素材会在固定循环切片越界。改时长请同步改节点 5 的浮点值，数学表达式会自动取整。
5. 右上「🎛 功能开关区」按需切换五个开关：日常近 / 中景保持默认即可；超远景 / 全身小脸镜头打开 `SW_FACE_FIX`（默认 false），工作流会先跑 39 帧质检小样再自动选档。
6. 点运行。产物在 `ComfyUI/output/video/`，v1.16 默认前缀 `video/MiniMax_H3_ActionTransfer_v1.16`。

---

## 七、提示词写法（这套工作流真正的价值所在）

正文中文，六段式：主体定义 → 概述 → 保留分析 → 详细描述 → 整体音景 → 非剧情音乐。H3 没有 negative prompt（cfg=1），所有约束都要写成正向描述。

四条经实测验证的经验：

1. **外观只写「以 `<Picture 1>` 为准」，不写具体发型服饰**。写死「白色针织背心/双马尾」会把参考图特征覆盖掉，换图就崩。通配写法让同一套提示词适配不同参考图。
2. **脸部表演按拍点写，不写静态形容词**。写「闭唇浅笑 / 半垂眼 / 缓慢眨眼」会整段锁成面瘫或长闭眼；改成「明亮睁眼为基线 + 每 2–2.5 秒快速眨眼 + 按拍点的眉峰与嘴角变化」才动得起来。
3. **节奏写成可数的次数与秒数**（「全片 7–8 次完整起伏、每次 1.2–1.4 秒」），不要写「每拍/双连弹」这类含糊词，后者会变成高频抖动。
4. **避免圆唇类词**（小圆、圆唇、轻拢、撮口、嘟唇），会诱发 O 型嘴；口型要写成「唇形扁平的轻呼气」。

v1.20 动作迁移提示词沿用逐帧分析标准：逐帧分析参考视频的动作逻辑与动线、手部交叉/握拳/舒展、顶胯节拍与力量、脸部微表情与眼神、妆容、布料与身体曲线、镜头调度/景别/运镜、镜头与光影特效；不添加原视频没有的手部猫爪贴图，舞蹈/画面/镜头/光影特效可适当添加且保持协调自然。

---

## 八、已知限制

### v1.20

1. 超分插帧子工作流按 24fps 基片设计；如果输入不是 24fps，会先按 `force_rate=24` 重采样，可能与原片时基不一致。
2. RIFE 末段输出帧数受单段插值端点影响，实际成片帧数可能与 `N × 2.5` 有少量偏差；这是当前 RIFE 分段方案的已知边界（311 帧基片输出 765 帧，而非理论 777/778 帧）。
3. 基片动作质量仍取决于 H3 生成与提示词编排；后期只提升分辨率与帧率，不能修复严重手部穿帮或错误动作。
4. v1.17 的三模式（Mode A/B/C）与外部白模直入分支保留在历史工作流与预览页中；v1.20 当前基于 v1.19 的自动深度白模主链拆分。
5. 基片动作迁移与全链路版未单独跑 GPU 全流程；全链路复用已验证的基片段与后期段节点。

### 历史版本限制（v1.16，原文保留）

1. **参考视频的轨迹优先级高于提示词**：白模里若有低头、闭眼、手抬到脸部，成片大概率复现。要完全自由表演，请关 `SW_REF` 用提示词直出。
2. **构图由白模决定**：原素材肩宽贴边，成片左右也会偏紧；要留白需在输入端给白模加边或缩放（牺牲脸部有效像素）。
3. **单镜最长 10.125 秒**：工作流固定取前 243 帧；更长的原始视频会被截断，不会自动拼接。
4. **补帧后时长略短**：RIFE 分块边界不插值，9 段 × 27 帧 → 594 帧 ≈ 9.89s（源 10.125s，少约 0.23s）。
5. **超分细节略柔**：SeedVR2 在 8GB 上是 int8 + 分块计算，脸部锐度比一采原图低约 10%，属可接受范围；追求锐度可提高 denoise 或用 `lanczos` 后处理做 A/B。
6. **`SW_REF=false` 不会省掉深度计算**：开关只切换送入 H3 的输入；深度子图仍作为上游节点被求值，需要更快出图时请手动禁用/绕过深度分支。
7. **不支持多人、多镜头、长时长**：单参考图单主体单镜 10 秒；长视频请使用导演台工作流。
8. **画风与人物质感**：自动深度白模只负责动作与构图，成片的皮肤质感、手指稳定性和表情自然度仍依赖模型采样；强瓷感人像参数与「去 AI 味」写实目标需要按素材在提示词中取舍。
9. **5 秒短素材 + 超分/插帧不支持（v1.16 及更早）**：SeedVR2 为 3 段×81 帧、RIFE 为 9 段×1.125 秒，均按约 10.125 秒固定切片；5 秒素材进行到第三段会报切片越界。v1.20 后期已改为动态分段，可正常使用。
10. **开启 `SW_FACE_FIX` 会增加一次质检开销**：39 帧 / 544×960 小样会先跑一遍生成与解码；若判定为 1MP 档，10 秒正片在 8GB 显存上的耗时明显高于平衡档（测试 C2 关插帧 44m41s，测试 E 全链 47m39s），日常可用默认关闭或自动平衡档。
11. **1MP 档依赖远景提示词约束**：提示词需明确写清「超远景全身 / 镜头离人物约 5 米 / 人物占画面高度 70%–75% / 脸宽占画面宽度 4%–5% / 左右各留 1/5」，否则 1MP 容易自行改成中近景。
12. **人脸质检依赖检测模型**：需安装 `ultralytics` 并在 `models/ultralytics/bbox/` 放置 `face_yolov8m.pt`；检测不到正脸时会按提示词景别兜底，极暗、遮挡或过小人脸可能漏检，可用节点 1300 的 `mode` 手动强制档位。

---

## 九、依赖

| 类型 | 名称 | 说明 |
|---|---|---|
| 模型 | MiniMax-H3 Ref2VA（pruned int8 convrot）+ Qwen3-VL 文本编码 + H3 Video/Audio VAE | 一采 |
| LoRA | `minimax_h3_turbo_v4_step600_ema.safetensors` | 8 步加速，必须用 Turbo 专用节点 |
| 模型 | `depth_anything_3_metric_large.safetensors`（DA3 Metric Large） | v1.13 自动深度白模 |
| 模型 | SeedVR2 3B int8 convrot | 超分 |
| 模型 | RIFE 4.26 heavy | 补帧 |
| 模型 | `face_yolov8m.pt`（放 `models/ultralytics/bbox/`） | v1.16 人脸质检（仅 `SW_FACE_FIX=true` 使用） |
| Python 包 | `ultralytics` | v1.16 人脸检测依赖 |
| 节点 | ComfyUI-MiniMax-H3-Turbo（Larryvrh） | Turbo LoRA / Sampler |
| 节点 | ComfyUI-SeedVR2_VideoUpscaler | 超分节点与分块 |
| 节点 | ComfyUI-Frame-Interpolation | RIFE |
| 节点 | ComfyUI-VideoHelperSuite | 视频读写与取帧（含 `VHS_LoadVideoPath`） |
| 节点 | ComfyUI-Easy-Use（easy simpleMath） | Loop 内索引换算 |
| 节点 | Depth Anything 3 节点（DA3Inference / DA3Render / LoadDA3Model） | 自动深度白模子图 |
| 节点 | ComfyUI-KJNodes（VRAM_Debug） | 补帧前释放模型/显存/内存 |

ComfyUI 需支持原生 Loop 节点（StartLoop / EndLoop）与子图（Nodes 2.0）。

---

## 十、FAQ

**Q：为什么 v1.20 要拆成三套工作流？**
H3 基片通常需要多次抽卡，若每次失败都跟着跑超分插帧会浪费时间。拆开后可以先在基片上验收动作、表情与镜头，只对选中的基片做 SeedVR2 + RIFE；全链路版保留一步跑通的能力。

**Q：后期工作流会复制基片吗？**
不会。后期节点 `① 基片 MP4 路径` 使用 `VHS_LoadVideoPath` 原路径直读，不复制、不改名、不产生中间副本；请填写基片的绝对路径。

**Q：打开工作流为什么没有自带人物参考图？**
仓库不分发人物参考原图，工作流中的参考图默认值仅作占位；使用前在 `LoadImage` 节点选择自己的 768×1344 竖版人像参考图即可。动作迁移 v1.20 与长视频 v2.16 均按此方式使用。

**Q：v1.13 还需要自己先把参考视频做成深度白模吗？**
不需要。把原始动作参考视频直接放到 `input/`，节点 300 选中即可；工作流内会自动做 24fps/243 帧归一化 → DA3 Metric Large 深度 → 0.22MP 降采样 → H3。手工白模链路（v1.11 及更早）仍保留在历史版本中。

**Q：为什么参考视频不强制降到 352×640 了？**
v1.13 在内部先把原始视频归一化为 24fps/243 帧，再由 DA3 生成深度白模，并把深度帧降到 0.22MP（约 352×640）后才送入 H3；因此 H3 的参考 token 仍受控。原始视频建议 ≤1080p，过长视频只取前 10.125 秒。

**Q：为什么 v1.13 比 v1.11 慢了约 7 分钟？**
主要是新增自动深度白模链路（模型加载 + 深度推理）以及补帧前的模型卸载/内存清理步骤；超分与补帧本身耗时基本持平。如果不需要参考视频动作，可切 `SW_REF=false` 并手动绕过深度分支。

**Q：`SW_FACE_FIX` 要一直开着吗？**
不必。默认 false 与 v1.13 原平衡档流程等价；只有超远景、全身小脸、多人或关键镜头才建议打开。开启后会先跑 39 帧质检小样，判定为 1MP 档时正片耗时明显增加；也可把节点 1300 的 `mode` 设为 `强制平衡档` / `强制1MP` 手动接管。

**Q：为什么 5 秒素材开超分 / 插帧报 `Failed to slice video`？**
这是 v1.16 及更早固定循环的限制：SeedVR2 超分是 3 段×81 帧、RIFE 补帧是 9 段×1.125 秒，均按约 10.125 秒切片；5 秒（124 帧）素材在第三段就会越界。v1.20 后期改为按基片帧数动态分段，5 秒素材可直接使用；若仍使用旧版，请使用 10 秒 / 243 帧标准时长，或关闭 `SW_SUP` / `SW_INT`。

**Q：为什么补帧阶段会卡住 / 内存打满？**
16GB 内存 + 8GB 显存在 H3、SeedVR2、DA3 模型同时驻留时余量很小。v1.13 在超分输出与 RIFE 循环之间加入节点 304 `VRAM_Debug`（`unload_all_models=true`），先释放模型再补帧；请保留该节点及其开关设置。另请确认 ComfyUI 使用 Dynamic VRAM 运行，不要禁用。

**Q：能出 15 秒以上吗？**
单次一采建议 ≤ 10 秒，工作流固定取前 243 帧。更长请用导演台工作流做多分镜，或在外部拼接多个 10 秒片段。v1.20 后期支持按基片帧数动态分段，但基片本身的 H3 生成长度仍受模型与显存限制。

**Q：动作幅度不够大怎么办？**
先看参考视频本身幅度；提示词能改节奏和方向，改不了位移量。真要加大，需要几何层处理（对上半身 ROI 做位移与缩放的周期驱动）或换幅度更大的白模素材。

**Q：显存不够怎么办？**
保持节点 304 的模型卸载；把显存补丁链的 `head_chunks` 8→16、`chunks` 4→8；仍不够则一采降到 480×864 并关超分。

---

## 十一、版本演进

| 版本 | 主要变化 |
|---|---|
| **v1.20** | 拆分为基片动作迁移 / 基片超分插帧 / 全链路三套；后期按帧数自适应分段、原路径直读不复制 |
| v1.19 | 直出动作迁移主链：末帧补齐到 17n+5 与固定后期循环 |
| v1.18 | 过渡版（v1.17 三模式基础上的人脸/画布微调），未单独发版，已归档 |
| v1.17 | 历史分支：三模式输入、动态时长、原声兜底；详见 [v1.17 归档工作流](../workflows/archive/minimax_h3_r2v_action_transfer_v1.17.json) |
| v1.16 | 远景小脸糊脸修复正式版：新增 `SW_FACE_FIX` 总开关（默认 false，关闭时惰性绕过质检与 1MP 分支）；开启后按 39 帧人脸质检自动分档，C2 远景实测脸部清晰；D / C2 / E 回归通过，10 秒标准链路可用 |
| v1.15 | 新增 `MiniMaxH3FaceTierGate` 节点：39 帧小样质检 → 自动输出平衡档 / 1MP 档（内部迭代） |
| v1.14 | 手动 `SW_1MP` 过渡版：true 时 768×1344 一采 + SeedVR2 ×1.4167 → 1088×1904；未单独发版，工作流归档 |
| v1.13 | 稳定全链版：补帧前加入 304 VRAM_Debug 释放模型；修正 RIFE 为 9×27 源帧、每段裁 66 帧 → 594 帧@60fps；重排为 7 个功能分区（含独立素材区：左参考图 / 右原始参考视频）；全链实测 41m28s 通过 |
| v1.12 | 集成自动深度白模子图（DA3 Metric Large）、24fps/243 帧归一化、原音轨直通；全链验证中发现补帧前内存与加载问题 |
| v1.9–v1.11 | 律动节奏量化对齐参考视频（7–8 次完整起伏 / 每次 1.2–1.4 秒），口型与手位修正 |
| v1.8 | 提示词精简 42% + 通配参考图（外观只写「以 `<Picture 1>` 为准」） |
| v1.5–v1.7 | 脸部表演编排（四拍时间轴、睁眼基线、快速眨眼），按拍点改写表情 |
| v1.2–v1.4 | 人物质感与光影统一，冷粉白瓷感肌、去黄提亮 |
| v1.1 | 性能：H3 内置 sol-attn 稀疏注意力 + SeedVR2 overlap 3→1，42m05s → 34m15s |
| v1.0 | 链路成型：一采 + SeedVR2 超分 + RIFE 补帧 + 原声覆盖，四开关可拆 |

更细的改动记录见 `CHANGELOG.md`。

---

## 十二、演示素材与复现

### v1.20 回归素材

| 文件 | 规格 | 用途 |
|---|---|---|
| `action_transfer_v120_demo.mp4` | 1088×1920 · 60fps · 765 帧 · 12.741s · H.264 + AAC | 后期子工作流以 311 帧基片完整回归成片 |
| `action_transfer_v120_poster.jpg` | 1088×1920 | 12.55s 关键帧海报 |
| `action_transfer_v120_frames_wide.jpg` | 1536×904 | 6×2 横幅联系表（1fps，共 12 格） |
| `action_transfer_v120_frames.jpg` | 1108×1456 | 4×3 联系表（1fps，共 12 格） |

> ▶ **v1.20 在线预览页**：[`action-transfer-v1.20-preview.html`](action-transfer-v1.20-preview.html)

**v1.20 复现步骤**

1. 使用「基片动作迁移工作流」生成基片，或直接使用自己已验收的 24fps 基片 MP4（24fps、保留有效音轨）。
2. 打开「基片超分插帧工作流」，在节点 `① 基片 MP4 路径` 填入该基片的绝对路径；确认 `SW_SUP=true`、`SW_INT=true`。
3. 运行并等待完成；RTX 5060 8GB 上完整回归耗时 1473s（24m33s），输出 1088×1920 / 60fps / 765 帧 / 12.741s。

### v1.16 远景糊脸修复与自动分档素材

仓库 `assets/examples/` 提供 v1.16 远景糊脸修复与自动分档实测素材：

| 文件 | 规格 | 用途 |
|---|---|---|
| `action_transfer_v116_face_fix_compare.jpg` | 1680×1180 · 修复前 / 修复后双栏 + 全身构图小图 | **远景小脸糊脸修复前后对比**：同参考图 / 同提示词 / 同 seed 2026122699 的 39 帧机制对照 |
| `action_transfer_v116_far_demo.mp4` | 1088×1904 · 24fps · 243 帧 · 10.12s · AAC · 7.5MB | 测试 C2：提示词直出 + `SW_FACE_FIX=true` 远景小脸自动 1MP 档（不插帧） |
| `action_transfer_v116_far_faces.jpg` | 6 帧人脸放大拼图 | 测试 C2 远景人脸细节质检，实测脸宽 140.4–145.9px |
| `action_transfer_v116_far_poster.jpg` | 1088×1904 | 测试 C2 海报（2.0s 关键帧） |
| `action_transfer_v116_balance_faces.jpg` | 6 帧人脸放大拼图 | 测试 E 近中景平衡档人脸质检，实测脸宽 311.8–363.2px |

> ▶ **v1.16 在线预览页**：[`action-transfer-v116-far-preview.html`](action-transfer-v116-far-preview.html)

### v1.13 全链实测素材

仓库 `assets/examples/` 同时保留 v1.13 全链实测的三方对比素材（参考图 / 自动深度白模 / 成片）：

| 文件 | 规格 | 用途 |
|---|---|---|
| `action_transfer_v113_compare.jpg` | 1164×776 · 8.0s 同一时刻 | 左：参考图 / 中：自动深度白模 / 右：v1.13 成片 |
| `action_transfer_v113_reference.jpg` | 720×1280 · 117KB | 人物参考图，仅用于锁定人物与初始造型 |
| `action_transfer_v113_depth.mp4` | 368×640 · 24fps · 240 帧 · 10s · 无音轨 · 759KB | 自动深度白模，只保留轮廓与动作深度，无面部 / 服饰细节 |
| `action_transfer_v113_demo.mp4` | 1088×1920 · 60fps · 594 帧 · 9.89s · AAC · 11.0MB | v1.13 四开关全开成片 |
| `action_transfer_v113_demo_poster.jpg` | 540×960 | 成片 8.0s 海报 |
| `action_transfer_v113_depth_poster.jpg` | 368×640 | 深度白模 8.0s 海报 |

> 隐私说明：原始动作参考视频涉及真实人物与原有音轨，**不随仓库发布**；公开的深度白模视频已移除原声与源视频元数据，仅保留不含人物具体信息的深度轮廓。

### v1.11 手工白模历史素材

旧版 v1.11 手工白模链路素材仍保留在仓库中，供历史对比：

| 文件 | 规格 | 用途 |
|---|---|---|
| `action_transfer_demo.mp4` | 1088×1920 · 60fps · 594 帧 · 9.9s · 8.5MB | v1.11 手工白模链路示例成片 |
| `reference_motion.mp4` | 352×640 · 24fps · 230 帧 · 9.6s · 911KB · 无音轨 | v1.11 深度灰度动作参考视频（v1.13 直接使用原始动作视频） |
| `action_transfer_demo_poster.jpg` | 360 宽 | v1.11 演示缩略图 |

### 复现步骤（历史 v1.16，原文保留）

**v1.16 复现步骤（动作迁移全链）**

1. 在「📥 素材区」右侧节点 300 选择一段 10 秒（243 帧 / 24fps）的**原始动作参考视频**（含音乐/原声更便于对齐节拍；原始视频不随仓库分发）。
2. 在「📥 素材区」左侧节点 3 选择一张自己的竖版人像参考图（720P–1080P 即可；仓库示例参考图为 `action_transfer_v113_reference.jpg`）。
3. 节点 4 选择有参考视频提示词；如果不使用参考视频音轨，把 `SW_AUD` 关掉，让模型自生成音轨。
4. 五个开关按需设置：默认 `SW_REF / SW_SUP / SW_INT / SW_AUD = true`、`SW_FACE_FIX = false`；确认需要处理远景小脸时打开 `SW_FACE_FIX`。
5. 点运行。RTX 5060 8GB / 16GB 内存环境下，测试 E（五个相关开关全开，自动判平衡档）总耗时 47m39s，输出 1088×1920 / 60fps / 9.89s 成片。

**复现测试 C2（提示词直出远景小脸自动升 1MP）**

1. 节点 3 选择竖版人像参考图；`SW_REF=false`（纯参考图 + 无参考提示词节点 210），`SW_FACE_FIX=true`，`SW_SUP=true`，`SW_INT=false`。
2. 提示词写清「超远景全身 / 镜头离人物约 5 米 / 人物占画面高度 70%–75% / 脸宽占画面宽度 4%–5% / 左右各留 1/5」，时长保持 10 秒（243 帧）。质检小样命中 `< 80px` 后自动走 1MP 档；C2 成片人脸 6 帧检测宽 140.4–145.9px，无糊脸、五官崩塌或棋盘伪影。
3. 运行后节点 1300 应输出 `use_1mp=true`，产物规格为 1088×1904 / 24fps / 243 帧 / 约 10.1s；8GB 显存实测总耗时 44m41s。

---

## 十三、参考图准备

- 仓库不分发人物参考原图；工作流内的参考图默认值仅作占位。
- 使用前在 `LoadImage` 节点选择自己的 768×1344 竖版人像参考图；动作迁移 v1.20（`#3`）与长视频导演台 v2.16（`#7`）均按此方式使用。
- 归档工作流保留发布时的原始配置，便于复现历史版本。

---

## 十四、文档排版约定

- 主文档和发版页的图片与视频不压进过小的多列网格；采用单列全宽，或一行一个工作流的左图右文布局。
- 对比图保持同条件、同时间点并排，图片下方用短句说明对照条件。
- 版本演进表统一采用倒序：最新版本在最上方，最早版本在最下方。
- 视频同时提供在线预览页或 MP4 链接；GitHub Markdown 文档用可点击封面图，预览页使用原生 `<video>` 播放器。

</details>
