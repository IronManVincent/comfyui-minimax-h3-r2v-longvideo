# 🎬 ComfyUI MiniMax-H3 长视频导演台

![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-ComfyUI-blue)
![Model](https://img.shields.io/badge/MiniMax--H3-orange)
![Version](https://img.shields.io/badge/Version-v2.1.0-purple)
![GPU](https://img.shields.io/badge/GPU-RTX%205060%208GB-red)
![Custom Node](https://img.shields.io/badge/Custom%20Node-✅%20即装即用-brightgreen)

基于 ComfyUI 的 MiniMax-H3 参考生视频（Reference-to-Video）**长视频工作流项目**。提供两种实现方式：**导演台自定义节点**（动态分镜头增删，v2.0.0）和**多节点工作流**（固定5段标准人像写真，v2.1.0），集成 Larry Turbo 加速，在 RTX 5060 8GB 入门级显卡上可稳定生成带音频的长视频。

> 🆕 **v2.1.0 更新**：多节点工作流版本，修复音频连续性问题（context_audio上下文传递），性能优化27%，镜头语言全面升级（景别层次化+时间分段+多样化运镜）。
>
> 📌 **v2.0.0 导演台版本**：自定义节点包，支持动态增删分镜头，git clone 即装即用。

## 🧭 本仓库包含两条工作流

| 工作流 | 文件 | 用途 | 文档 |
|---|---|---|---|
| **长视频导演台** v2.1.0 | [`minimax_h3_r2v_longvideo_v2.1.0.json`](minimax_h3_r2v_longvideo_v2.1.0.json) | 多分镜长视频、相机运镜、段间音频延续 | 本页下文 |
| **动作迁移** v1.11 | [`workflows/minimax_h3_r2v_action_transfer_v1.11.json`](workflows/minimax_h3_r2v_action_transfer_v1.11.json) | 动作参考视频驱动人物、2× 超分、60fps 补帧 | [docs/action-transfer.md](docs/action-transfer.md) |

两条工作流互不依赖，版本号各自演进（导演台 2.x / 动作迁移 1.x）。

---

---

## ⚡ 速度对比

以下数据为相同测试条件下的参考值，实际速度因机器配置、分辨率、分镜头数量、提示词复杂度而异。

| 方案 | 视频时长 | 耗时 | 采样步数 | 说明 |
|------|---------|------|----------|------|
| 社区导演台（默认配置） | 6秒 | ~50-60 分钟 | 25 步 | 无加速，官方默认配置 |
| 本项目 v1.4.2（静态工作流） | 15秒 | ~20-24 分钟 | 4 步 | 固定5段分镜头，性能优化版 |
| 本项目 v2.0.0（导演台） | 6秒 | ~13 分钟 | 5 步 | 动态分镜头增删，bypass模式 |
| **本项目 v2.1.0（多节点工作流）** | **15秒** | **~41 分钟** | **4 步** | **音频连续性修复，context_audio上下文传递，镜头语言优化** |

> 💡 **采样步数选择**：
> - **4步（快速测试）**：速度最快，约10分钟，适合快速验证提示词
> - **5步（默认，推荐）**：质量与性能平衡，约13分钟
> - **8步（最佳质量）**：音频质量最佳，约30分钟，适合正式产出
>
> Larry Turbo LoRA v4 支持 4-8 步采样，步数越多音频质量越好，但耗时增加。

### 🖥️ 测试环境

| 项目 | 配置 |
|------|------|
| CPU | Intel Core i5-14490F（10核） |
| 主板 | 技嘉 B760M POWER DDR4 |
| 内存 | 16GB DDR4 2400MHz |
| GPU | NVIDIA GeForce RTX 5060 8GB |
| 存储 | 致钛 Ti600 1TB NVMe SSD |
| 系统 | Windows 11 专业版 64位 |
| ComfyUI | v0.34.3（秋叶整合包） |
| PyTorch | 2.8.0+cu129 |
| Python | 3.12.10 |
| 测试参数 | 0.3MP 分辨率，2 段分镜头，每段 3 秒，共 6 秒 |

### 🖥️ 硬件要求

| 显存 | 代表显卡 | 支持能力 |
|------|----------|----------|
| 6GB | RTX 2060 | 可运行，速度较慢，需开启动态卸载 |
| **8GB** | RTX 3060 8G / 4060 / 5060 | 可运行（int8量化），0.3MP 分辨率推荐 |
| **12GB** | RTX 3060 12G / 4070 | 流畅运行，可尝试更高分辨率 |
| 16GB+ | 4060Ti / 4070Ti / 5070 | 流畅运行，支持多段分镜头 |
| 24GB+ | 4090 / 5090 | 效率最高，支持大分辨率长视频 |

---

## ✨ 功能特点

- **🎛️ 真正动态分镜头增删**：自定义节点实现，点击按钮即可添加/删除分镜头，最少1段，无上限
- **📝 分镜头独立编辑**：每个分镜头有独立的提示词编辑窗口、时长设置、随机种子
- **📋 五段模板一键加载**：内置人像写真模板（头→肩颈胸→腰臀→腿→上半身ending）
- **🎵 通用提示词**：人物/场景/音频风格统一编写，自动应用到所有分镜头
- **🚀 Larry Turbo 加速**：v4-600 LoRA + Turbo Sampler，5步采样，相比官方25步提速约2-3倍
- **🔗 音频无缝衔接**：v2.1.0多节点工作流采用context_audio上下文传递，各段振幅稳定无衰减；v2.0.0导演台采用trim首尾静音 + 100ms等功率交叉淡入淡出
- **🎞️ 画面硬切**：分镜头之间硬切（Cut），符合电影分镜头语言，无重影模糊
- **🎵 纯乐器配乐控制**：提示词中明确指定纯乐器配乐，避免人声歌唱
- **📐 全局分辨率控制**：统一调整所有分镜头的输出分辨率
- **🎥 画布内视频预览**：VHS_VideoCombine 节点支持生成后直接在画布上预览
- **📦 即装即用**：git clone 到 custom_nodes 目录即可使用，无需手动配置

---

## 🎬 示例产出

以下为导演台实际生成效果，参考图与产出视频均来自本地测试。

### 输入参考图

使用 Z-Image Turbo 官方文生图模板生成，仅作为视频工作流的输入演示。

<p align="center">
  <img src="assets/examples/reference_input.png" alt="输入参考图" width="300">
</p>

> 📋 参考图详细生成参数、模型配置、完整提示词与负向提示词见 [docs/examples.md](docs/examples.md)

### 输出视频（2段×3秒 = 6秒，0.3MP，9:16竖屏，v2.0.0 5步采样，bypass模式）

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/assets/examples/demo_output.mp4" target="_blank">
    <img src="assets/examples/reference_input.png" alt="点击播放演示视频" width="300" style="border-radius: 8px; border: 2px solid #e1e4e8;">
  </a>
  <br>
  <i>👆 点击图片在线播放演示视频（6秒，纯乐器配乐，2段分镜头，5步采样）</i>
</p>

**测试参数**：

| 参数 | 值 |
|------|-----|
| 工作流版本 | v2.0.0 导演台 |
| 分辨率 | 0.3MP（9:16竖屏） |
| 分镜头 | 2段，每段3秒 |
| 总时长 | 6秒 |
| 采样步数 | 5步（simple调度器） |
| Larry LoRA | v4 step600，bypass模式 |
| 耗时 | ~13分钟（RTX 5060 8GB） |
| 音频 | 纯乐器配乐（无人声） |

> 📋 输出视频完整工作流配置、六段式通用提示词、五段分镜头完整提示词、测试环境详细配置见 [docs/examples.md](docs/examples.md)

---

## 📦 安装方法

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

## 🔧 依赖安装

### 1. ComfyUI 版本要求

需要 **ComfyUI v0.34.0 及以上**（含原生 H3 AV-mask 支持和官方 MiniMax-H3 节点）。

推荐使用秋叶整合包，或从官方仓库更新到最新版。

### 2. 自定义节点（必装 3 个插件）

| 插件 | 用途 | 安装地址 |
|------|------|----------|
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
|------|--------|----------|
| UNET（r2v 参考生视频专用） | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | `ComfyUI/models/diffusion_models/` |
| Larry Turbo LoRA | `minimax_h3_turbo_v4_step600_ema.safetensors` | `ComfyUI/models/loras/` |
| CLIP 文本编码器 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | `ComfyUI/models/text_encoders/` |
| 视频 VAE | `minimax_h3_video_vae_fp16.safetensors` | `ComfyUI/models/vae/` |
| 音频 VAE | `minimax_h3_audio_vae_fp32.safetensors` | `ComfyUI/models/vae/` |

**模型下载地址**：
- 官方模型（UNET/CLIP/Video VAE/Audio VAE）：[Comfy-Org/MiniMax-H3 (Hugging Face)](https://huggingface.co/Comfy-Org/MiniMax-H3)
- Larry Turbo LoRA：[MiniMax-H3-Turbo-Lora (Hugging Face)](https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora)

> ⚠️ **注意**：r2v 模式必须使用 `ref2va` 版本的 UNET。Turbo LoRA 必须使用 v4-600 版本，支持 4-8 步采样。

---

## 🚀 快速开始

### 第一步：确认环境

1. 确认 ComfyUI 版本 ≥ v0.34.0
2. 确认已安装上述 3 个自定义节点插件
3. 确认 5 个模型文件已放入对应目录
4. 确认本节点包已安装到 custom_nodes
5. 启动 ComfyUI，无报错

### 第二步：加载工作流

1. 打开 ComfyUI 网页界面
2. 将 `workflows/minimax_h3_r2v_longvideo_v2.0.0.json` 拖入画布
3. 工作流自动加载，所有节点显示正常（无红色缺失节点）

### 第三步：加载参考图

1. 找到 **LoadImage** 节点
2. 点击上传按钮，选择一张人物参考图
3. 参考图建议：清晰的单人正面/半身照，720p分辨率最佳

### 第四步：使用导演台节点

找到 **MiniMaxH3LongVideoDirector** 节点：

1. **默认1个分镜头**：打开工作流默认只有1个分镜头
2. **添加分镜头**：点击 `➕ 添加分镜头` 按钮，增加新的分镜头编辑卡片
3. **删除分镜头**：点击分镜头卡片上的 `🗑️ 删除` 按钮，删除该分镜头（最少保留1个）
4. **加载五段模板**：点击 `📋 加载五段模板`，一键加载人像写真模板
5. **编辑提示词**：在每个分镜头卡片中编辑提示词、时长、随机种子

### 第五步：编写提示词

1. **通用提示词**：导演台节点顶部的大文本框，定义人物/场景/音频风格，自动应用到所有分镜头
2. **分镜头提示词**：每个分镜头卡片中的文本框，定义该段的景别、动作、运镜

### 第六步：调整参数

1. **采样步数**：BasicScheduler 节点，默认 5 步（推荐）
2. **全局分辨率**：默认 0.3MP（8GB显存推荐）
3. **Larry LoRA**：MiniMaxH3TurboLoRA 节点，low_vram=False（bypass模式，最锐利）

### 第七步：生成

1. 点击 **Queue Prompt**
2. 等待生成（2段×3秒约13分钟，RTX 5060 8GB，5步采样）
3. 生成完成后，视频在 VHS_VideoCombine 节点可直接预览

---

## 🎛️ 导演台节点使用说明

### 节点界面

<p align="center">
  <img src="assets/examples/director_ui.jpg" alt="导演台节点界面" width="800" style="border-radius: 8px; border: 2px solid #e1e4e8;">
</p>

导演台节点包含以下区域：

| 区域 | 说明 |
|------|------|
| 通用提示词 | 顶部大文本框，定义整体风格，应用到所有分镜头 |
| 分镜头卡片列表 | 每个分镜头一个卡片，包含提示词、时长、种子 |
| ➕ 添加分镜头按钮 | 点击添加新的分镜头卡片 |
| 📋 加载五段模板按钮 | 一键加载人像写真五段模板 |
| shots_data（隐藏） | 内部数据，用户无需关注 |

### 分镜头卡片

每个分镜头卡片包含：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| 提示词 | 该段分镜头的画面描述、动作、运镜 | 模板提示词 |
| 时长 | 该段视频时长（秒） | 3 |
| 随机种子 | 该段的随机种子 | randomize |
| 🗑️ 删除按钮 | 删除该分镜头（最少保留1个） | - |

### 五段模板说明

点击 `📋 加载五段模板` 后，自动加载5个分镜头，采用人像写真调度：

| 分镜头 | 景别 | 内容 |
|--------|------|------|
| 第1段 | 极端大特写 | 头部脸部，表情灵动，眨眼微笑 |
| 第2段 | 特写 | 肩颈胸部曲线，姿态生动 |
| 第3段 | 特写 | 腰臀部曲线，侧身动态 |
| 第4段 | 特写 | 腿部姿态，自然动作 |
| 第5段 | 近景 | 上半身 ending pose，活力收尾 |

> 💡 每段都是局部特写，避免中远景人脸崩坏。超过5段后，新增分镜头提示词留空，由用户自行编写。

---

## 🏗️ 工作流架构

```mermaid
graph LR
    A[参考图] --> B[LoadImage]
    C[UNETLoader] --> D[MiniMaxH3TurboLoRA]
    E[CLIPLoader] --> F[导演台节点]
    D --> F
    B --> F
    G[通用提示词] --> F
    H[分镜头1-N提示词] --> F
    F -->|逐段生成| I[MiniMaxH3TurboSampler]
    I --> J[VAE解码 画面+音频]
    J --> K[音频交叉淡入淡出拼接]
    J --> L[画面硬切拼接]
    K --> M[VHS_VideoCombine]
    L --> M
    M --> N[输出MP4]
```

### 导演节点内部流程

1. 接收 model、clip、参考图、通用提示词、分镜头数据
2. 逐段生成：每段独立 conditioning，独立采样
3. 音频处理：trim首尾静音 + 100ms等功率交叉淡入淡出
4. 画面处理：硬切拼接（无交叉淡入淡出，避免重影）
5. 输出：拼接后的图像序列 + 音频轨道

---

## ⚙️ 关键参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| 全局分辨率 | 0.3MP | 8GB显存推荐；12GB+可尝试0.4MP |
| 采样步数 | **5** | 默认5步（平衡）；4步快速测试；8步最佳质量 |
| 采样器 | euler | 新版ComfyUI中等同于Turbo Sampler |
| 调度器 | simple | Larry推荐，不建议修改 |
| LoRA strength | 1.0 | Larry调优值，不建议修改 |
| low_vram | False | bypass模式，最锐利，性能更好；8GB显存推荐 |
| 每段时长 | 3秒 | 1-10秒可调 |
| CFG | 1.0 | MiniMax-H3官方推荐固定值 |
| context_length | 5 | 上下文帧数，larry推荐 |
| 音频交叉淡入淡出 | 100ms | 衔接处音频平滑过渡 |

---

## 📏 帧数规则

MiniMax-H3 的视频帧数必须符合 `17×k+5` 网格，导演台节点自动计算，无需手动调整：

| 时长（秒） | 帧数 | 计算公式 |
|-----------|------|----------|
| 1 | 22 | 17×1+5 |
| 2 | 39 | 17×2+5 |
| 3 | 73 | 17×4+5 |
| 5 | 124 | 17×7+5 |
| 7 | 175 | 17×10+5 |
| 10 | 243 | 17×14+5 |

---

## ❓ 常见问题 FAQ

<details>
<summary><b>Q: 爆显存（CUDA OOM）怎么办？</b></summary>

按以下顺序尝试：
1. 降低全局分辨率到 0.2MP
2. 减少每段时长（如从5秒降到3秒）
3. 开启 Turbo LoRA 节点的 `low_vram=True`（merge模式）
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

在通用提示词中明确声明："纯乐器配乐，无人声，无唱歌，无对话，无旁白"。导演台模板已包含此约束。如仍出现人声，可尝试增加采样步数到8步。

</details>

<details>
<summary><b>Q: 分镜头衔接处音频有突变怎么办？</b></summary>

导演台节点已内置100ms等功率交叉淡入淡出，正常情况下衔接自然。如仍有问题：
1. 检查各分镜头提示词中的音频风格是否一致
2. 尝试增加采样步数
3. 确保通用提示词中定义了统一的配乐风格

</details>

<details>
<summary><b>Q: 如何添加/删除分镜头？</b></summary>

- **添加**：点击导演台节点上的 `➕ 添加分镜头` 按钮
- **删除**：点击分镜头卡片上的 `🗑️ 删除` 按钮
- **最少1个**：不允许删除到0个分镜头
- **超过5段**：第6段及以后提示词留空，由用户自行编写

</details>

<details>
<summary><b>Q: 导演台节点不显示分镜头编辑界面怎么办？</b></summary>

1. 确认ComfyUI版本 ≥ v0.34.0
2. 重启ComfyUI服务
3. 浏览器按 Ctrl+F5 强制刷新（清除JS缓存）
4. 确认节点包已正确安装到 custom_nodes 目录
5. 查看ComfyUI启动日志，确认无节点导入错误

</details>

---

## ⚠️ 已知限制

1. **分镜头画面硬切**：分镜头之间为硬切（Cut），无交叉淡入淡出，符合电影分镜头语言
2. **显存限制**：8GB显存建议 0.3MP 分辨率、单段 5 秒以内
3. **提示词语言**：推荐中文提示词，CLIP编码器（Qwen3-VL）对中文支持良好
4. **音频质量**：MiniMax-H3模型特性，后段音频可能存在轻微衰减，属模型层面限制

---

## 🎞️ 动作迁移工作流（v1.11）

一段**动作参考视频** + 一张**人物参考图** → **10 秒 9:16 竖版短片**（默认 1088×1920 / 60fps）。

动作来自实拍素材（节拍、惯性、重心都是真的），人物外观来自参考图（五官、发型、服饰、配饰 1:1 锁定），MiniMax-H3 Ref2VA 把两者合成后，再由 SeedVR2 放大 2 倍、RIFE 补到 60fps。

### 演示

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/assets/examples/action_transfer_demo.mp4" target="_blank">
    <img src="assets/examples/action_transfer_demo_poster.jpg" alt="点击播放动作迁移演示" width="300" style="border-radius: 8px; border: 2px solid #e1e4e8;">
  </a>
</p>

| 素材 | 文件 | 说明 |
|---|---|---|
| 演示成片 | [`assets/examples/action_transfer_demo.mp4`](assets/examples/action_transfer_demo.mp4) | 1088×1920 / 60fps / 594 帧 / 9.9s / 8.5MB，四开关全开产出 |
| 动作参考视频（白模） | [`assets/examples/reference_motion.mp4`](assets/examples/reference_motion.mp4) | 352×640 / 24fps / 230 帧 / 9.6s / 911KB，纯深度灰度图，无人物可识别信息，可直接下载复现 |
| 演示海报 | `assets/examples/action_transfer_demo_poster.jpg` | 演示首帧（半身裁剪） |

复现三步：白模视频是现成的 → 把 `reference_motion.mp4` 放进 `ComfyUI/input/`，节点 1 选中它；节点 3 选你自己的人像参考图（任意 720P–1080P 竖版）；节点 60 选一段带音乐的 10 秒视频作为节拍参考（也可关掉 `SW_AUD` 走模型自生成）。四个开关保持默认，点运行即可得到同规格成片。

```mermaid
flowchart LR
  A["人物参考图<br/>（任意 720P-1080P）"] --> D
  B["动作参考视频<br/>（建议 352×640 / 24fps）"] --> D
  C["参考音轨"] --> D
  D["① H3 Ref2VA 一采<br/>544×960 · 243 帧 · 24fps · 8 步"] --> E
  E["② SeedVR2 3B ×2<br/>1088×1920"] --> F
  F["③ RIFE 4.26 heavy ×5<br/>60fps · 594 帧"] --> G["④ 合音频<br/>输出 mp4"]
```

### 四段流水线

| 段 | 作用 | 关键参数 |
|---|---|---|
| ① 一采 | H3 Ref2VA 参考生视频 | 544×960 · 243 帧 · 24fps · 8 步 · Turbo LoRA v4 |
| ② 超分 | SeedVR2 3B ×2 → 1088×1920 | denoise 0.25 · chunk 25 · overlap 1 · adain |
| ③ 补帧 | RIFE 4.26 heavy ×5 → 60fps | 9 段 × 27 帧 → 594 帧 |
| ④ 音频 | 原声覆盖 / 模型自生成 | 有效开关 = `SW_REF AND SW_AUD` |

### 四个开关（默认全开，可任意拆分）

| 开关 | true | false |
|---|---|---|
| `SW_REF` 参考视频 | 参考视频锁动作 + 参考音轨 | 纯参考图 + 提示词生成 |
| `SW_SUP` 超分 | 1088×1920 | 544×960 |
| `SW_INT` 插帧 | 60fps | 24fps |
| `SW_AUD` 原声 | 参考音轨 | 模型自生成音轨 |

### 适用性与特点

- ✅ 动作复用 + 换人物：舞蹈、镜头表演、走位都能迁移，节拍与动线跟随参考视频
- ✅ 单图出片：关掉 `SW_REF` 就是一个「一张图 + 提示词」的竖版表演短片生成器
- ✅ 提示词通配：外观只写「以 `<Picture 1>` 为准」，不写死发型服饰，换参考图不用改提示词
- ✅ 提示词内置去 AI 感写法：真人实拍质感、解剖与惯性、按拍点的脸部表演
- ⚠️ 构图由参考视频决定（腰部以上中近景），全身动作需改景别与白模尺寸
- ❌ 不支持多人、多镜头、> 12 秒长视频（长视频请用导演台工作流）

### 快速开始

1. 参考图放 `input/`，在节点 3 选择（工作流默认留空）
2. 动作参考视频放 `input/`，节点 1 选择（仓库 `assets/examples/reference_motion.mp4` 就是本文档演示用的白模，可直接下载）；**建议先降到 352×640 / 24fps**，否则视觉编码器采帧会撑爆 8GB 显存：
   ```bash
   ffmpeg -i your_motion.mp4 -vf "fps=24,scale=352:640:flags=lanczos" -an -c:v libx264 -crf 16 reference_motion.mp4
   ```
3. 提示词二选一（节点 4 有参考版 / 节点 210 无参考版），标签必须与实际接线一致
4. 右上开关区按需切换，点运行

### 实测耗时（RTX 5060 8GB，243 帧 / 10 秒）

| 组合 | 耗时 | 输出 |
|---|---|---|
| 四开关全开（v1.11，当前版本） | 34m13s | 1088×1920 / 60fps |
| 四开关全开（v1.1） | 34m15s | 1088×1920 / 60fps |
| 动作迁移 + 超分 | 1023s | 1088×1920 / 24fps |
| 动作迁移 + 补帧 | 1085s | 544×960 / 60fps |
| 动作迁移直出 | 1065s | 544×960 / 24fps |
| 提示词直出 + 补帧 | 75s（一采命中缓存） | 544×960 / 60fps |

一采约占全链一半、超分约三分之一、补帧几分钟。完整数据与优化记录见 [docs/action-transfer.md](docs/action-transfer.md)。

### 与导演台工作流的区别

| | 动作迁移 v1.11 | 长视频导演台 v2.1.0 |
|---|---|---|
| 输入 | 参考图 + 动作参考视频 + 音轨 | 参考图 ×3 + 分镜提示词 |
| 时长 | 单镜 10 秒 | 多段拼接，可到 15 秒以上 |
| 动作来源 | 参考视频（真实动作） | 提示词描述 |
| 后处理 | 内建 2× 超分 + 60fps 补帧 | 无（可选另接） |
| 依赖 | Turbo LoRA + SeedVR2 + RIFE | 导演台自定义节点 |

### 常见问题

<details>
<summary>为什么一定要把参考视频降到 352×640？</summary>

H3 的视觉编码器会按 2fps 抽帧编码参考视频。1920 宽的原片在 10 秒里会编出约 2.4 万个 token，8GB 卡直接 OOM；降到 352×640 后约 5500 个 token，动作轨迹不变，显存占用降到可跑范围。
</details>

<details>
<summary>成片里人物的表情、闭眼、手挡脸跟参考视频一模一样，能改吗？</summary>

参考视频的动作轨迹优先级高于提示词。这类画面来自参考素材本身，提示词只能微调不能覆写。需要完全自由表演时关掉 `SW_REF`，用提示词直出。
</details>

<details>
<summary>为什么补帧后时长比设置短一点？</summary>

分块补帧在段边界不插值，594 帧 ÷ 60fps ≈ 9.89 秒，源片 10.125 秒，差约 0.23 秒。属正常损耗。
</details>

<details>
<summary>超分后脸部怎么反而比 544×960 直出略软？</summary>

SeedVR2 走 int8 + 25 帧分块，锐度会有约 10% 的损失。可以把超分段的 denoise 从 0.25 提到 0.3–0.35 做 A/B，或用后处理补锐化。
</details>

<details>
<summary>能不能做全身、多人、更长时长？</summary>

可以扩，但要改结构：全身需改白模尺寸与景别提示词（参考图留白要够）；多人属于 H3 单主体约束之外，需另做；超过 12 秒请改用导演台工作流做多段拼接。
</details>

---

---

## 🗺️ 开发路线图

### 已完成
- [x] 固定5段分镜头长视频生成（v1.x）
- [x] Larry Turbo 加速，性能比社区导演台快2-3倍
- [x] 纯乐器配乐提示词模板
- [x] 音频质量优化（8步采样解决衰减问题）
- [x] 性能与镜头优化（4步采样提速40%）
- [x] **自定义节点包架构（v2.0.0）**：git clone即装即用
- [x] **真正动态分镜头增删（v2.0.0）**：点击按钮添加/删除
- [x] **分镜头独立编辑界面（v2.0.0）**：提示词、时长、种子
- [x] **五段模板一键加载（v2.0.0）**：人像写真调度
- [x] **音频交叉淡入淡出（v2.0.0）**：100ms等功率，衔接自然

### 规划中
- [ ] 分镜头过渡效果选项：硬切/淡入淡出/溶解
- [ ] 更多分镜头模板：电影感、剧情、舞蹈等预设
- [ ] 分镜头拖拽排序
- [ ] 分镜头复制功能
- [ ] 批量导出分镜头提示词

---

## 📋 版本更新

### v2.1.0（当前版本，2026-09-25）

**多节点工作流版本**：在v1.4.2基础上持续优化，非导演台版本

核心改进：
- **音频连续性修复（重大）**：sg_b子图新增context_audio输入端口，主图建立4条段间audio连接，实现视频+音频双上下文传递，各段振幅稳定无衰减
- **性能优化**：context_length从22帧降到5帧，audio_context_length从24降到12，两参数提升为子图输入端口可灵活调整，耗时优化27%
- **镜头语言优化**：景别层次化（大特写→中近景→侧面特写→中景→中近景），时间分段设计（0-1s/1-2s/2-3s），运镜多样化
- **4步采样**：保持Larry LoRA最低推荐步数

测试效能（RTX 5060 8GB）：
- 5段×3秒=15秒视频，0.3MP分辨率，4步采样，总耗时约 41 分钟

### v2.0.0（导演台版本，2026-09-03）

**架构级更新**：从静态工作流升级为自定义节点包

核心改进：
- **自定义节点包**：git clone即装即用，无需手动配置
- **真正动态分镜头增删**：点击按钮添加/删除，最少1段，无上限
- **分镜头独立编辑界面**：每个分镜头有独立的提示词、时长、种子
- **五段模板一键加载**：人像写真调度（头→肩颈胸→腰臀→腿→上半身ending）
- **音频交叉淡入淡出**：100ms等功率，衔接自然无突变
- **画面硬切**：符合电影分镜头语言，无重影模糊
- **bypass模式**：low_vram=False，最锐利画质，性能提升35%
- **5步采样默认**：质量与性能平衡

测试效能（RTX 5060 8GB）：
- 2段×3秒=6秒视频，0.3MP分辨率，5步采样，总耗时约 13 分钟

### v1.4.2（归档版本，2026-09-02）

核心改进：
- 采样步数 8→4 步，性能提升约40%
- 镜头语言全面优化，青春活力版提示词
- 极特写构图，避免人脸崩坏

> 更早版本的详细变更记录请参阅 [CHANGELOG.md](CHANGELOG.md)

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

