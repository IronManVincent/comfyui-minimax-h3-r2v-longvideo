# 长视频导演台 v2.16.0（当前工作流：`workflows/minimax_h3_r2v_longvideo_v2.16.0.json`）

> **v2.16.0 节点拆分与画布治理（当前）**：将全局提示词、分镜头列表拆成独立节点 `MiniMaxH3GlobalPrompt` / `MiniMaxH3ShotList`，修复重复输入槽导致节点标红与 `output_megapixels` 连线槽位错位（link 767 → node 10 slot 15）；画布按 6 个功能分区分组重排，用户参数外露、内部参数收子图；参考图使用前在 `LoadImage` 节点自选。本版不改变生成算法与提示词直出、远景小脸修复能力。
>
> **v2.15.0 背景低频闪烁修复**：在逐镜 `stabilize` 防抖之后新增非生成式 `deflicker` 低频亮度稳定（默认开启，可在导演节点关闭），只校正背景环境照明的时域亮度波动，不重绘、不磨皮；`stabilize → deflicker → porcelain_grade` 依次执行。v2.14 最小回归窗区相邻帧亮度 std 2.05 / 最大跳变 5.91，v2.15 实测 0.74 / 1.54，同一底片受控 A/B 为 0.48 / 0.87，新增耗时约 2.4s。保留 v2.14 按钮修复与 v2.13 远景小脸自动修复能力。
>
> **v2.14.0 界面与兼容性迭代**：修复 ComfyUI Nodes 2.0（Vue 节点）下分镜编辑器挂载失败、功能区按钮无响应的问题；功能区只保留「➕ 添加分镜头」「➖ 删除最后一段」，移除重置与五段模板；清理重复扩展路由；分镜卡片暗色 UI 与节点尺寸自适应。默认仍为 `SW_FACE_FIX=false`、`SW_HD=false` 的 0.4MP 直出路径，不改变原有提示词直出与远景修复能力。
>
> **v2.13.0 远景小脸修复 + 曝光修正**（延续）：开启 `SW_FACE_FIX` 或 `SW_HD` 时导演台输出原生 1MP（32 对齐 **768×1344**，配合远景 `summary` 硬约束）→ SeedVR2 ×1.4167 → **1088×1904**；关闭时保持 0.4MP 480×848 原路径。`porcelain_prompt / porcelain_grade` 默认关闭。
>
> **门控口径**：`MiniMaxH3FaceTierGate` 使用 480×848 代理图保持阈值不变（<80px 强制 1MP）；开启修复时导演台已按 1MP 采样，SeedVR2 倍率自动切到 ×1.4167。
>
> ▶ **当前版在线预览**：[v2.16.0 画布布局与节点拆分预览](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v216-preview.html)（v2.16.0 画布截图 + 节点/连线变更说明）。
> ▶ **v2.15.0 实测演示**：[v2.15.0 背景闪烁修复演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html)（实测成片 + OFF/ON 受控对比 + 数据表）。
> ▶ **早期稳定版在线预览**：[v2.13.0 远景修复与曝光对比演示](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v213-preview.html)（OFF / ON 实测成片 + 第19帧对比图）。对比图：[`assets/examples/longvideo_v213_face_fix_compare.jpg`](../assets/examples/longvideo_v213_face_fix_compare.jpg)。

<p align="center">
  <img src="../assets/examples/longvideo_v216_canvas.jpg" alt="长视频导演台 v2.16.0 节点拆分与画布布局总览" width="100%">
</p>
<p align="center"><sub>v2.16.0 画布总览：全局提示词 / 分镜列表独立节点，6 个功能分区分组重排。</sub></p>

基于 ComfyUI 的 MiniMax-H3 参考生视频（Reference-to-Video）长视频工作流。项目提供两种实现方式：**导演台自定义节点**（动态增删分镜头，v2.0.0）与**多节点工作流**（固定 5 段标准人像写真，v2.1.0），集成 Larry Turbo 加速，在 RTX 5060 8GB 上可稳定生成带音频的长视频。

- 工作流文件（v2.1.0 多节点版）：[`minimax_h3_r2v_longvideo_v2.1.0.json`](../minimax_h3_r2v_longvideo_v2.1.0.json)
- 工作流文件（v2.0.0 导演台版）：[`workflows/archive/minimax_h3_r2v_longvideo_v2.0.0.json`](../workflows/archive/minimax_h3_r2v_longvideo_v2.0.0.json)（已归档）
- 返回项目主页：[README](../README.md)

> **v2.1.0 更新**：多节点工作流版本，修复音频连续性问题（`context_audio` 上下文传递），性能优化 27%，镜头语言升级（景别层次化 + 时间分段 + 多样化运镜）。
>
> **v2.0.0 导演台版本**：自定义节点包，支持动态增删分镜头，`git clone` 即装即用。

---

## 速度对比

以下数据为相同测试条件下的参考值，实际速度因机器配置、分辨率、分镜头数量与提示词复杂度而异。

| 方案 | 视频时长 | 耗时 | 采样步数 | 说明 |
|---|---|---|---|---|
| 社区导演台（默认配置） | 6 秒 | ~50–60 分钟 | 25 步 | 无加速，官方默认配置 |
| 本项目 v1.4.2（静态工作流） | 15 秒 | ~20–24 分钟 | 4 步 | 固定 5 段分镜头，性能优化版 |
| 本项目 v2.0.0（导演台） | 6 秒 | ~13 分钟 | 5 步 | 动态分镜头增删，bypass 模式 |
| **本项目 v2.1.0（多节点工作流）** | **15 秒** | **~41 分钟** | **4 步** | **音频连续性修复，`context_audio` 上下文传递，镜头语言优化** |

> **采样步数选择**
> - **4 步（快速测试）**：速度最快，约 10 分钟，适合快速验证提示词
> - **5 步（默认，推荐）**：质量与性能平衡，约 13 分钟
> - **8 步（最佳质量）**：音频质量最佳，约 30 分钟，适合正式产出
>
> Larry Turbo LoRA v4 支持 4–8 步采样，步数越多音频质量越好，但耗时增加。

### 测试环境

| 项目 | 配置 |
|---|---|
| CPU | Intel Core i5-14490F（10 核） |
| 主板 | 技嘉 B760M POWER DDR4 |
| 内存 | 16GB DDR4 2400MHz |
| GPU | NVIDIA GeForce RTX 5060 8GB |
| 存储 | 致钛 Ti600 1TB NVMe SSD |
| 系统 | Windows 11 专业版 64 位 |
| ComfyUI | v0.34.3（秋叶整合包） |
| PyTorch | 2.8.0+cu129 |
| Python | 3.12.10 |
| 测试参数 | 0.3MP 分辨率，2 段分镜头，每段 3 秒，共 6 秒 |

### 硬件要求

| 显存 | 代表显卡 | 支持能力 |
|---|---|---|
| 6GB | RTX 2060 | 可运行，速度较慢，需开启动态卸载 |
| **8GB** | RTX 3060 8G / 4060 / 5060 | 可运行（int8 量化），0.3MP 分辨率推荐 |
| **12GB** | RTX 3060 12G / 4070 | 流畅运行，可尝试更高分辨率 |
| 16GB+ | 4060Ti / 4070Ti / 5070 | 流畅运行，支持多段分镜头 |
| 24GB+ | 4090 / 5090 | 效率最高，支持大分辨率长视频 |

---

## 功能特点

- **真正动态分镜头增删**：自定义节点实现，点击按钮即可添加/删除分镜头，最少 1 段，无上限
- **分镜头独立编辑**：每个分镜头有独立的提示词编辑窗口、时长设置、随机种子
- **五段模板一键加载**：内置人像写真模板（头 → 肩颈胸 → 腰臀 → 腿 → 上半身 ending）
- **通用提示词**：人物/场景/音频风格统一编写，自动应用到所有分镜头
- **Larry Turbo 加速**：v4-600 LoRA + Turbo Sampler，5 步采样，相比官方 25 步提速约 2–3 倍
- **音频无缝衔接**：v2.1.0 多节点工作流采用 `context_audio` 上下文传递，各段振幅稳定无衰减；v2.0.0 导演台采用 trim 首尾静音 + 100ms 等功率交叉淡入淡出
- **画面硬切**：分镜头之间硬切（Cut），符合电影分镜头语言，无重影模糊
- **纯乐器配乐控制**：提示词中明确指定纯乐器配乐，避免人声歌唱
- **全局分辨率控制**：统一调整所有分镜头的输出分辨率
- **画布内视频预览**：`VHS_VideoCombine` 节点支持生成后直接在画布上预览
- **即装即用**：`git clone` 到 `custom_nodes` 目录即可使用，无需手动配置

---

## 示例产出

以下为导演台实际生成效果与测试产出。

### 输入参考图

使用 Z-Image Turbo 官方文生图模板生成，仅作为视频工作流的输入演示。

<p align="center">
  <img src="../assets/examples/reference_input.png" alt="输入参考图" width="300">
</p>

> 参考图详细生成参数、模型配置、完整提示词与负向提示词见 [docs/examples.md](examples.md)。

### 输出视频（2 段 × 3 秒 = 6 秒，0.3MP，9:16 竖屏，v2.0.0 5 步采样，bypass 模式）

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v2-demo-preview.html" target="_blank">
    <img src="../assets/examples/reference_input.png" alt="点击播放演示视频" width="300" style="border-radius: 8px; border: 2px solid #e1e4e8;">
  </a>
  <br>
  <i>点击图片进入在线预览页播放演示视频（6 秒，纯乐器配乐，2 段分镜头，5 步采样）</i>
</p>

**测试参数**

| 参数 | 值 |
|---|---|
| 工作流版本 | v2.0.0 导演台 |
| 分辨率 | 0.3MP（9:16 竖屏） |
| 分镜头 | 2 段，每段 3 秒 |
| 总时长 | 6 秒 |
| 采样步数 | 5 步（simple 调度器） |
| Larry LoRA | v4 step600，bypass 模式 |
| 耗时 | ~13 分钟（RTX 5060 8GB） |
| 音频 | 纯乐器配乐（无人声） |

> 输出视频完整工作流配置、六段式通用提示词、五段分镜头完整提示词、测试环境详细配置见 [docs/examples.md](examples.md)。

---

## 安装方法

### 方法一：git clone（推荐，即装即用）

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo.git ComfyUI-MiniMaxH3-LongVideo
```

重启 ComfyUI，节点自动加载。

### 方法二：ComfyUI Manager

1. 打开 ComfyUI Manager
2. 搜索 `MiniMaxH3 LongVideo`
3. 点击安装
4. 重启 ComfyUI

### 方法三：手动下载

1. 下载本仓库 ZIP
2. 解压到 `ComfyUI/custom_nodes/ComfyUI-MiniMaxH3-LongVideo/`
3. 重启 ComfyUI

---

## 依赖安装

### 1. ComfyUI 版本要求

需要 **ComfyUI v0.34.0 及以上**（含原生 H3 AV-mask 支持和官方 MiniMax-H3 节点）。推荐使用秋叶整合包，或从官方仓库更新到最新版。

### 2. 自定义节点（必装 3 个插件）

| 插件 | 用途 | 安装地址 |
|---|---|---|
| ComfyUI-MiniMax-H3-Turbo | Larry Turbo 加速节点（Turbo LoRA + Turbo Sampler） | `https://github.com/larryvrh/ComfyUI-MiniMax-H3-Turbo.git` |
| ComfyUI-VideoHelperSuite | 视频拼接节点（VHS：VHS_VideoCombine） | `https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git` |
| ComfyUI-Custom-Scripts | 字符串拼接等工具节点 | `https://github.com/pythongosssss/ComfyUI-Custom-Scripts.git` |

<details>
<summary><b>手动安装方法（点击展开）</b></summary>

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/larryvrh/ComfyUI-MiniMax-H3-Turbo.git
git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git
git clone https://github.com/pythongosssss/ComfyUI-Custom-Scripts.git
```

重启 ComfyUI。

</details>

### 3. 模型文件（共 5 个）

| 用途 | 文件名 | 存放目录 |
|---|---|---|
| UNET（r2v 参考生视频专用） | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | `ComfyUI/models/diffusion_models/` |
| Larry Turbo LoRA | `minimax_h3_turbo_v4_step600_ema.safetensors` | `ComfyUI/models/loras/` |
| CLIP 文本编码器 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | `ComfyUI/models/text_encoders/` |
| 视频 VAE | `minimax_h3_video_vae_fp16.safetensors` | `ComfyUI/models/vae/` |
| 音频 VAE | `minimax_h3_audio_vae_fp32.safetensors` | `ComfyUI/models/vae/` |

**模型下载地址**

- 官方模型（UNET / CLIP / Video VAE / Audio VAE）：[Comfy-Org/MiniMax-H3 (Hugging Face)](https://huggingface.co/Comfy-Org/MiniMax-H3)
- Larry Turbo LoRA：[MiniMax-H3-Turbo-Lora (Hugging Face)](https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora)

> **注意**：r2v 模式必须使用 `ref2va` 版本的 UNET。Turbo LoRA 必须使用 v4-600 版本，支持 4–8 步采样。

---

## 快速开始

### 第一步：确认环境

1. 确认 ComfyUI 版本 ≥ v0.34.0
2. 确认已安装上述 3 个自定义节点插件
3. 确认 5 个模型文件已放入对应目录
4. 确认本节点包已安装到 `custom_nodes`
5. 启动 ComfyUI，无报错

### 第二步：加载工作流

1. 打开 ComfyUI 网页界面
2. 将 `workflows/archive/minimax_h3_r2v_longvideo_v2.0.0.json` 拖入画布（已归档）
3. 工作流自动加载，所有节点显示正常（无红色缺失节点）

### 第三步：加载参考图

1. 找到 **LoadImage** 节点
2. 点击上传按钮，选择一张人物参考图
   > 参考图使用前在 LoadImage 节点选择自己的 768×1344 竖版人像图；仓库不分发人物参考原图。
3. 参考图建议：清晰的单人正面/半身照，720p 分辨率最佳

### 第四步：使用导演台节点

找到 **MiniMaxH3LongVideoDirector** 节点：

1. **默认 1 个分镜头**：打开工作流默认只有 1 个分镜头
2. **添加分镜头**：点击 `➕ 添加分镜头` 按钮，增加新的分镜头编辑卡片
3. **删除分镜头**：点击分镜头卡片上的 `🗑️ 删除` 按钮，删除该分镜头（最少保留 1 个）
4. **加载五段模板**：点击 `📋 加载五段模板`，一键加载人像写真模板
5. **编辑提示词**：在每个分镜头卡片中编辑提示词、时长、随机种子

### 第五步：编写提示词

1. **通用提示词**：导演台节点顶部的大文本框，定义人物/场景/音频风格，自动应用到所有分镜头
2. **分镜头提示词**：每个分镜头卡片中的文本框，定义该段的景别、动作、运镜

### 第六步：调整参数

1. **采样步数**：BasicScheduler 节点，默认 5 步（推荐）
2. **全局分辨率**：默认 0.3MP（8GB 显存推荐）
3. **Larry LoRA**：MiniMaxH3TurboLoRA 节点，`low_vram=False`（bypass 模式，最锐利）

### 第七步：生成

1. 点击 **Queue Prompt**
2. 等待生成（2 段 × 3 秒约 13 分钟，RTX 5060 8GB，5 步采样）
3. 生成完成后，视频在 VHS_VideoCombine 节点可直接预览

---

## 导演台节点使用说明

### 节点界面

<p align="center">
  <img src="../assets/examples/director_ui.jpg" alt="导演台节点界面" width="800" style="border-radius: 8px; border: 2px solid #e1e4e8;">
</p>

导演台节点包含以下区域：

| 区域 | 说明 |
|---|---|
| 通用提示词 | 顶部大文本框，定义整体风格，应用到所有分镜头 |
| 分镜头卡片列表 | 每个分镜头一个卡片，包含提示词、时长、种子 |
| ➕ 添加分镜头按钮 | 点击添加新的分镜头卡片 |
| 📋 加载五段模板按钮 | 一键加载人像写真五段模板 |
| shots_data（隐藏） | 内部数据，用户无需关注 |

### 分镜头卡片

| 参数 | 说明 | 默认值 |
|---|---|---|
| 提示词 | 该段分镜头的画面描述、动作、运镜 | 模板提示词 |
| 时长 | 该段视频时长（秒） | 3 |
| 随机种子 | 该段的随机种子 | randomize |
| 🗑️ 删除按钮 | 删除该分镜头（最少保留 1 个） | - |

### 五段模板说明

点击 `📋 加载五段模板` 后，自动加载 5 个分镜头，采用人像写真调度：

| 分镜头 | 景别 | 内容 |
|---|---|---|
| 第 1 段 | 极端大特写 | 头部脸部，表情灵动，眨眼微笑 |
| 第 2 段 | 特写 | 肩颈胸部曲线，姿态生动 |
| 第 3 段 | 特写 | 腰臀部曲线，侧身动态 |
| 第 4 段 | 特写 | 腿部姿态，自然动作 |
| 第 5 段 | 近景 | 上半身 ending pose，活力收尾 |

> 每段都是局部特写，避免中远景人脸崩坏。超过 5 段后，新增分镜头提示词留空，由用户自行编写。

---

## 工作流架构

```mermaid
flowchart LR
    A["参考图"] --> B["LoadImage"]
    C["UNETLoader"] --> D["MiniMaxH3TurboLoRA"]
    E["CLIPLoader"] --> F["导演台节点"]
    D --> F
    B --> F
    G["通用提示词"] --> F
    H["分镜头 1-N 提示词"] --> F
    F -->|逐段生成| I["MiniMaxH3TurboSampler"]
    I --> J["VAE 解码（画面与音频）"]
    J --> K["音频交叉淡入淡出拼接"]
    J --> L["画面硬切拼接"]
    K --> M["VHS_VideoCombine"]
    L --> M
    M --> N["输出 MP4"]
```

### 背景低频闪烁修复（v2.15.0）

```mermaid
flowchart LR
    A["分镜图像序列"] --> B["stabilize 防抖<br/>smoothing=20 / zoom=3.0"]
    B --> C["deflicker 低频亮度稳定<br/>8× 降采样 + 高斯低通"]
    C --> D["时间对称高斯平滑<br/>sigma=2.0"]
    D --> E["低频增益 clamp ±6%<br/>空间平滑乘回 RGB"]
    E --> F["porcelain_grade（默认关）→ 拼接输出"]
```

- **参数**：`deflicker=true`（默认，可关）、`strength=1.0`、`temporal_sigma=2.0`、`max_gain=0.06`；残差 `<0.35` 时自动跳过，异常安全回退原帧。
- **作用范围**：只调整低频亮度场（窗区、墙面等大块环境照明）；脸部、衣物高频与细节通过增益乘回原帧，不做生成式重绘。对慢速推拉漂移不做几何锁定。
- **提示词配合**：全局与分镜提示词追加正向描述“背景光照均匀稳定，窗景与窗帘低对比柔和虚化……”，避免“无闪烁/无频闪”等负向词。

**v2.15.0 实测**（RTX 5060 8GB，单镜 39 帧 / 1.625s，480×848，24fps，seed 2026122701，含对白与配乐）：

| 指标 | v2.14.0 基线 | v2.15.0 实测 | v2.14 同底片受控 A/B（ON） |
|---|---:|---:|---:|
| 窗区相邻帧亮度 std（0–255） | 2.05 | **0.74** | **0.48** |
| 窗区最大单帧亮度跳变 | 5.91 | **1.54** | **0.87** |
| `deflicker` 日志残差 / 耗时 | — | 1.99 / 2.4s | — |
| 总耗时（含模型加载） | 366.09s（冷启动） | **273.56s**（热启动/缓存命中） | — |

- 对比图：[`assets/examples/longvideo_v215_deflicker_compare.jpg`](../assets/examples/longvideo_v215_deflicker_compare.jpg)（v2.14 同一底片 OFF/ON 窗区条带）。
- 实测成片：[v2.15.0 在线预览页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html) 内播放（`assets/examples/longvideo_v215_deflicker_demo.mp4`，含 AAC 32kHz stereo 对白与配乐，峰值 -2.52 dBFS、RMS -13.8 dBFS）；封面：[`longvideo_v215_deflicker_poster.jpg`](../assets/examples/longvideo_v215_deflicker_poster.jpg)。
- ▶ **在线预览**：[v2.15.0 背景闪烁修复演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html)。
- **验证边界**：覆盖默认 0.4MP 单镜直出路径与 `deflicker` 默认开启；未重跑多镜长链、`SW_FACE_FIX=true` 的 1MP + SeedVR2 分支；大幅移动/遮挡背景场景尚未单独验证。

---

### 分镜编辑界面与 Nodes 2.0 兼容（v2.14.0）

- **适配 Vue 节点**：前端不再依赖 `.dom-widget` 父链，按 `node.editorContainer` → 节点 id 对应的 `.minimax-shot-editor` → 首个编辑器容器顺序查找；使用 `nodeCreated` / `loadedGraphNode` 钩子加 40×150ms 重试，确保按钮与编辑器挂载成功后才置 `_editorInitialized=true`。
- **功能区**：只保留「➕ 添加分镜头」「➖ 删除最后一段」；新增分镜默认空提示词、时长 3 秒、随机 seed、`enabled=true`。不再提供重置为 1 段与五段模板。
- **界面**：`shots_data` 为隐藏字段，不再出现在节点控件区；分镜卡片含编号、时长徽章、深色提示词框、时长/种子双列输入与聚焦蓝边；节点宽度最小 560，高度随分镜数量在 716–980 间自适应，分镜多时编辑器内部滚动。
- **扩展路由**：删除重复的 `web/js/director_ui.js`；`pyproject.toml` 项目名统一为 `comfyui-minimax-h3-r2v-longvideo`，避免旧项目名重复注册第二条扩展路由。

**v2.14.0 本地验证**（ComfyUI 0.50.0 / frontend 1.62.3 / Vue 节点启用）：

| 项目 | 结果 |
|---|---|
| `/extensions` | 仅 1 条：`/extensions/comfyui-minimax-h3-r2v-longvideo/director_ui.js` |
| 新标签加载 | 1 个编辑器、4 张分镜卡、2 个按钮；`global_prompt` 275 字；LoadAudio 18 秒配乐预览正常 |
| 按钮交互 | 添加 4→5→6；新卡空提示词 / 3 秒 / 随机 seed；编辑第 5 张为 4.2 秒后保留；删除最后一段 6→5 |
| 主工作流保护 | 交互在临时副本上进行；磁盘 v2.14 工作流仍为 4 个 4.8 秒分镜 |
| 最小回归 | 单镜 39 帧 / 1.625s，480×848，seed 2026122701；冷启动总耗时 366.09s；输出 1 段、39 帧、带 AAC 配乐音轨 |

> 最小回归关闭 `SW_FACE_FIX` / `SW_HD`，覆盖默认直出、配乐混音、硬切与输出链路；未重复执行多镜长链和 1MP + SeedVR2 分支，后者沿用 v2.13.0 实测结论。

### 远景小脸自动修复与高清分支（v2.13.0）

```mermaid
flowchart LR
    A["分镜 summary / 提示词"] --> B["10 导演台"]
    C["SW_HD / SW_FACE_FIX"] --> D["614 有效高清 = a or b"]
    D -->|"false"| E["0.4MP 480×848"]
    D -->|"true"| F["1.0MP 768×1344<br/>32 对齐原生采样"]
    E --> G["622 门控代理图 480×848"]
    F --> G
    G --> H["603 人脸质检<br/>9 帧 / face_yolov8m"]
    H -->|"<80px 小脸 → use_1mp"| I["618/621 切 1MP + ×1.4167"]
    H -->|">110px 近景"| J["不触发 SeedVR2"]
    I --> K["SeedVR2 动态分段超分"]
    K --> L["1088×1904 成片"]
    E --> M["480×848 直出"]
```

| 开关 | 导演采样 | 人脸质检 | SeedVR2 | 输出 |
|---|---|---|---|---|
| `SW_FACE_FIX=false`、`SW_HD=false` | 0.4MP 480×848 | 不执行（惰性绕过） | 否 | 480×848 |
| `SW_FACE_FIX=true`、`SW_HD=false` | 原生 1MP 768×1344 | 480×848 代理图，9 帧 | 命中远/小脸则触发 | 1088×1904 或 768×1344 |
| `SW_HD=true` | 原生 1MP 768×1344 | 按需 | 是（×1.4167） | 1088×1904 |

- 1MP 尺寸必须按 32 的倍数对齐（实测 752×1328 会导致模型偏离远景构图，自动拉成中近景）；导演台对 1MP 目标自动对齐为 **768×1344**。
- 远景/全身镜头需在分镜 JSON 的 `summary` 中写清远景景别硬约束（如“全身远景、头顶到鞋完整、人物占画面高度 70%–75%、脸宽 4%–5%”），`build_prompt` 会用分镜 `summary` / `retention_analysis` 覆盖默认 summary；未提供时沿用原默认逻辑。
- 曝光：默认关闭瓷白提示词与瓷白调色；`ceramic_grade_video_frames` 默认 `wb_r=0.97, wb_b=1.06, exposure_ev=0.0, glow_strength=0.0`，自动曝光按镜头亮度补偿，高调镜头不再继续提亮。

**v2.13.0 实测**（RTX 5060 8GB / 16GB，单镜 39 帧 / 1.625s，seed 2026122701，最小链路不插帧）：

| 测试 | 开关 | 耗时 | 门控 / 输出 | 第19帧指标 |
|---|---|---|---|---|
| OFF 远景 | `SW_FACE_FIX=false` | 136.83s | 未执行 / 480×848 | 亮度 p95 0.844；高光裁切 0.07%；脸宽 71px |
| ON 远景 | `SW_FACE_FIX=true` | 489.79s | 代理脸 66.4px <80px，强制 1MP + SeedVR2 / 1088×1904 | 亮度 p95 0.825；高光裁切 0.01%；脸宽 163px，五官清晰 |

- 对比图：[`assets/examples/longvideo_v213_face_fix_compare.jpg`](../assets/examples/longvideo_v213_face_fix_compare.jpg)。
- 实测成片：[v2.13.0 在线预览页对比播放](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v213-preview.html)（`assets/examples/longvideo_v213_off_demo.mp4` / `longvideo_v213_face_fix_demo.mp4`）。

### 导演节点内部流程

1. 接收 model、clip、参考图、通用提示词、分镜头数据
2. 逐段生成：每段独立 conditioning，独立采样
3. 音频处理：trim 首尾静音 + 100ms 等功率交叉淡入淡出
4. 画面处理：硬切拼接（无交叉淡入淡出，避免重影）
5. 输出：拼接后的图像序列 + 音频轨道

---

## 关键参数说明

| 参数 | 默认值 | 说明 |
|---|---|---|
| 全局分辨率 | 0.3MP | 8GB 显存推荐；12GB+ 可尝试 0.4MP |
| 采样步数 | **5** | 默认 5 步（平衡）；4 步快速测试；8 步最佳质量 |
| 采样器 | euler | 新版 ComfyUI 中等同于 Turbo Sampler |
| 调度器 | simple | Larry 推荐，不建议修改 |
| LoRA strength | 1.0 | Larry 调优值，不建议修改 |
| low_vram | False | bypass 模式，最锐利，性能更好；8GB 显存推荐 |
| 每段时长 | 3 秒 | 1–10 秒可调 |
| CFG | 1.0 | MiniMax-H3 官方推荐固定值 |
| context_length | 5 | 上下文帧数，Larry 推荐 |
| 音频交叉淡入淡出 | 100ms | 衔接处音频平滑过渡 |
| `deflicker` | True | v2.15.0 逐镜低频亮度稳定，抑制背景间歇性闪烁；关闭回到原防抖路径 |

---

## 帧数规则

MiniMax-H3 的视频帧数必须符合 `17×k+5` 网格，导演台节点自动计算，无需手动调整：

| 时长（秒） | 帧数 | 计算公式 |
|---|---|---|
| 1 | 22 | 17×1+5 |
| 2 | 39 | 17×2+5 |
| 3 | 73 | 17×4+5 |
| 5 | 124 | 17×7+5 |
| 7 | 175 | 17×10+5 |
| 10 | 243 | 17×14+5 |

---

## 常见问题 FAQ

<details>
<summary><b>Q: 爆显存（CUDA OOM）怎么办？</b></summary>

按以下顺序尝试：

1. 降低全局分辨率到 0.2MP
2. 减少每段时长（如从 5 秒降到 3 秒）
3. 开启 Turbo LoRA 节点的 `low_vram=True`（merge 模式）
4. 减少分镜头数量
5. 关闭其他占用显存的程序

</details>

<details>
<summary><b>Q: 人物不一致/变脸怎么办？</b></summary>

1. 确保通用提示词中明确声明人物参考
2. 参考图选择清晰的正面照，避免遮挡
3. 分镜头提示词避免描述与参考图矛盾的外貌特征
4. 使用局部特写（头/肩/胸/臀/腿），避免中远景

</details>

<details>
<summary><b>Q: 音频有人声旁白/说话声怎么办？</b></summary>

在通用提示词中明确声明：“纯乐器配乐，无人声，无唱歌，无对话，无旁白”。导演台模板已包含此约束。如仍出现人声，可尝试增加采样步数到 8 步。

</details>

<details>
<summary><b>Q: 分镜头衔接处音频有突变怎么办？</b></summary>

导演台节点已内置 100ms 等功率交叉淡入淡出，正常情况下衔接自然。如仍有问题：

1. 检查各分镜头提示词中的音频风格是否一致
2. 尝试增加采样步数
3. 确保通用提示词中定义了统一的配乐风格

</details>

<details>
<summary><b>Q: 如何添加/删除分镜头？</b></summary>

- **添加**：点击导演台节点上的 `➕ 添加分镜头` 按钮
- **删除**：点击分镜头卡片上的 `🗑️ 删除` 按钮
- **最少 1 个**：不允许删除到 0 个分镜头
- **超过 5 段**：第 6 段及以后提示词留空，由用户自行编写

</details>

<details>
<summary><b>Q: 导演台节点不显示分镜头编辑界面怎么办？</b></summary>

1. 确认 ComfyUI 版本 ≥ v0.34.0
2. 重启 ComfyUI 服务
3. 浏览器按 Ctrl+F5 强制刷新（清除 JS 缓存）
4. 确认节点包已正确安装到 `custom_nodes` 目录
5. 查看 ComfyUI 启动日志，确认无节点导入错误

</details>

---

## 已知限制

1. **分镜头画面硬切**：分镜头之间为硬切（Cut），无交叉淡入淡出，符合电影分镜头语言
2. **显存限制**：8GB 显存建议 0.3MP 分辨率、单段 5 秒以内
3. **提示词语言**：推荐中文提示词，CLIP 编码器（Qwen3-VL）对中文支持良好
4. **音频质量**：MiniMax-H3 模型特性，后段音频可能存在轻微衰减，属模型层面限制

---

## 版本更新

### v2.16.0（2026-12-28）

**节点拆分与画布治理**：修复重复输入槽导致导演节点标红，将全局提示词与分镜头列表拆为独立节点，并重排画布分组。

- 新增 `MiniMaxH3GlobalPrompt`（全局提示词）与 `MiniMaxH3ShotList`（分镜头列表），通过 STRING 连线接入导演节点。
- 清理 `output_megapixels` 重复输入槽，修复 link 767 槽位不一致。
- 6 个功能分区重排，用户参数外露、内部节点收进子图；分镜数量变化时节点高度自适应。
- 本版为结构 / 画布迭代，生成算法与 v2.15.0 一致；成片质量与耗时以 v2.15.0 实测为准。

### v2.15.0（2026-12-27）

**背景低频闪烁修复**：在逐镜防抖后加入非生成式 `deflicker_video_frames`，抑制 H3 背景亮窗与墙面间歇性亮度闪烁。

- 导演节点新增可选 `deflicker` 开关（默认 `true`），逐镜后期顺序 `stabilize → deflicker → porcelain_grade`；耗时统计与 `shots_info` 同步记录。
- 低频亮度场 8× 降采样 + 高斯模糊 → 时间对称高斯平滑 → ±6% 增益限幅 → 空间平滑后乘回 RGB；稳定镜头自动跳过。
- 实测窗区相邻帧亮度 std 2.05→0.74、最大跳变 5.91→1.54；同一底片受控 A/B 为 2.05→0.48、5.91→0.87；`deflicker` 耗时约 2.4s。
- 新增对比图 `assets/examples/longvideo_v215_deflicker_compare.jpg` 与实测成片 `assets/examples/longvideo_v215_deflicker_demo.mp4`；工作流 `workflows/minimax_h3_r2v_longvideo_v2.15.0.json`。

### v2.14.0（2026-12-27）

**功能区按钮修复 + Nodes 2.0 兼容 + 界面整理**：不改变原有提示词直出与远景修复分支，修复 Vue 节点下分镜编辑器挂载失败的问题。

- 重写 `web/director_ui.js`：容器查找不依赖 `.dom-widget`；`nodeCreated` / `loadedGraphNode` 钩子 + 40×150ms 重试；仅在按钮与编辑器创建完成后置初始化标志。
- 功能区仅保留「➕ 添加分镜头」「➖ 删除最后一段」，移除重置与五段模板；新增分镜默认空提示词、3 秒、随机 seed。
- `shots_data` 改为隐藏字段；分镜卡片暗色样式与节点尺寸自适应；删除重复 `web/js/director_ui.js`；`pyproject.toml` 项目名修正，消除重复扩展路由。
- 本地验证：新标签 4 张分镜卡 / 2 个按钮，添加、编辑、删除与 `shots_data` 同步正常；单镜 39 帧 / 1.625s 最小回归成功，480×848，带 AAC 配乐，冷启动总耗时 366.09s。

### v2.13.0（2026-12-27）

**远景小脸自动修复 + 曝光修正**：修复 v2.12 草稿中远景小脸仍偏糊、画面偏亮发白的问题。

- `output_megapixels` 上限提升到 1.0MP；1MP 输出按 32 对齐得到 768×1344（修复 752×1328 拉近构图）。
- 新增 614 有效 1MP 合并、616–618 像素档位切换、619–621 SeedVR2 倍率切换（0.4MP ×2.25 / 1MP ×1.4167 → 1088×1904）、622 门控代理图。
- 导演台支持分镜 `summary` / `retention_analysis` 覆盖默认 summary；瓷白开关默认改 False，提示词与调色默认值改为自然肤色与自然曝光。
- 实测 OFF 远景 136.83s / 480×848；ON 远景 489.79s / 1088×1904，代理脸 66.4px 触发，亮度 p95 0.825、高光裁切 0.01%、脸宽 163px。
- 新增对比图 `longvideo_v213_face_fix_compare.jpg`、成片 `longvideo_v213_off_demo.mp4` / `longvideo_v213_face_fix_demo.mp4` 与在线预览页。

### v2.12.0（草稿版，已撤回，2026-12-27）



**远景小脸自动修复版**：复用动作迁移 v1.16 `MiniMaxH3FaceTierGate`，新增默认关闭的 `SW_FACE_FIX` 开关；开启且检测到小脸时自动触发既有 SeedVR2 ×2.25 高清链路。

- 新增 602 `SW_FACE_FIX`、603 人脸质检、604/605/607 惰性合并逻辑；关闭时不执行质检与 SeedVR2。
- 修复 HD 循环固定分段越界：610–613 按总帧数动态计算循环次数与每段时长，短镜头/末段不再报 `Failed to slice video`。
- 实测 OFF 远景 219.83s / 480×848；ON 远景自动触发 1080×1908（冷启动 514.19s，脸宽 67.1 → 150.7px）；ON 近景 122.88s / 480×848（未触发）。
- 新增对比图 `assets/examples/longvideo_v212_face_fix_compare.jpg`。

### v2.11.0（2026-12-27）

新增默认关闭的 `SW_HD` 与 ⑤ SeedVR2 高清后处理循环（480×848 → ×2.25 → 1080×1908）；默认路径与 v2.10 一致。

### v2.1.0（2026-09-25）

**多节点工作流版本**：在 v1.4.2 基础上持续优化，非导演台版本。

- **音频连续性修复（重大）**：`sg_b` 子图新增 `context_audio` 输入端口，主图建立 4 条段间 audio 连接，实现视频 + 音频双上下文传递，各段振幅稳定无衰减
- **性能优化**：`context_length` 从 22 帧降到 5 帧，`audio_context_length` 从 24 降到 12，两参数提升为子图输入端口可灵活调整，耗时优化 27%
- **镜头语言优化**：景别层次化（大特写 → 中近景 → 侧面特写 → 中景 → 中近景），时间分段设计（0-1s / 1-2s / 2-3s），运镜多样化
- **4 步采样**：保持 Larry LoRA 最低推荐步数

测试效能（RTX 5060 8GB）：5 段 × 3 秒 = 15 秒视频，0.3MP 分辨率，4 步采样，总耗时约 41 分钟。

### v2.0.0（2026-09-03）

**架构级更新**：从静态工作流升级为自定义节点包。

- **自定义节点包**：`git clone` 即装即用，无需手动配置
- **真正动态分镜头增删**：点击按钮添加/删除，最少 1 段，无上限
- **分镜头独立编辑界面**：每个分镜头有独立的提示词、时长、种子
- **五段模板一键加载**：人像写真调度（头 → 肩颈胸 → 腰臀 → 腿 → 上半身 ending）
- **音频交叉淡入淡出**：100ms 等功率，衔接自然无突变
- **画面硬切**：符合电影分镜头语言，无重影模糊
- **bypass 模式**：`low_vram=False`，最锐利画质，性能提升 35%
- **5 步采样默认**：质量与性能平衡

测试效能（RTX 5060 8GB）：2 段 × 3 秒 = 6 秒视频，0.3MP 分辨率，5 步采样，总耗时约 13 分钟。

### v1.4.2（归档版本，2026-09-02）

- 采样步数 8 → 4 步，性能提升约 40%
- 镜头语言全面优化，青春活力版提示词
- 极特写构图，避免人脸崩坏

> 更早版本的详细变更记录请参阅 [CHANGELOG.md](../CHANGELOG.md)。