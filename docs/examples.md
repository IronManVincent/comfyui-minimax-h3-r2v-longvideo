# 示例产出详细说明

本文档记录项目示例产出的详细信息，包括参考图生成参数、提示词、视频工作流配置等，供社区用户参考复现。人物参考图 v1.0（锁五官换装换景）示例见本文第七节「人物参考图示例（v1.0）」。

| 分类 | 快速跳转 |
|---|---|
| 长视频导演台 | [最新 v2.16 示例](#latest-longvideo-example) · [输入参考图](#一输入参考图) · [输出视频](#二输出视频) · [测试环境](#三测试环境) · [版本对比](#四版本对比) |
| 动作迁移 | [v1.20 三工作流示例](#五动作迁移工作流示例v120-三工作流) · [v1.13 历史示例](#历史示例动作迁移-v113归档版原文保留) |
| 人像后期 | [v0.12 示例](#六人像后期示例v012) |
| 人物参考图 | [v1.0 示例](#七人物参考图示例v10--锁五官换装换景) |
| 关联文档 | [长视频详细文档](minimax-longvideo.md) · [动作迁移详细文档](action-transfer.md) · [README](../README.md) |

---

<a id="latest-longvideo-example"></a>

## 最新版本示例：长视频导演台 v2.16.0（生成参数沿用 v2.15.0 实测）

> v2.16.0 为节点拆分与画布治理迭代，生成参数与本示例一致；v2.16 预览见 [longvideo-v216-preview.html](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v216-preview.html)。
>
> 下方“一、输入参考图”起为早期 v2.0.0 教程示例，保留用于复现历史配置；当前版本请以本节和 [minimax-longvideo.md](minimax-longvideo.md) 为准。

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html" target="_blank">
    <img src="../assets/examples/longvideo_v215_deflicker_compare.jpg" alt="长视频 v2.15.0 背景闪烁修复对比" width="680" style="border-radius: 8px; border: 1px solid #e1e4e8;">
  </a>
  <br>
  <i>👆 点击进入 v2.15.0 在线预览页（实测成片 + 受控 A/B 对比）</i>
</p>

### 基本信息

| 项目 | 内容 |
|------|------|
| 当前工作流 | `workflows/minimax_h3_r2v_longvideo_v2.16.0.json`（52 节点 / 72 连线 / 6 分组；结构 / 画布迭代，生成参数同下） |
| 实测工作流 | `workflows/minimax_h3_r2v_longvideo_v2.15.0.json`（50 节点 / 70 连线 / 6 分组） |
| 测试设备 | RTX 5060 8GB / RAM 16GB |
| 环境 | ComfyUI 0.50.0 / frontend 1.62.3 / Python 3.12.10 / torch 2.9.1+cu130 |
| 测试参数 | 单镜 39 帧 / 1.625s / 480×848 / 24fps，4 步 turbo，seed 2026122701 |
| 开关 | `deflicker=true`、`stabilize=true`、`SW_FACE_FIX=false`、`SW_HD=false`、`porcelain_prompt/grade=false` |
| 输出 | `assets/examples/longvideo_v215_deflicker_demo.mp4`（带 AAC 对白与配乐）；对比图 `longvideo_v215_deflicker_compare.jpg`；封面 `longvideo_v215_deflicker_poster.jpg` |
| 在线预览 | [v2.15.0 背景闪烁修复演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v215-preview.html) |

### 关键提示词（正面向量约束）

全局提示词（节选）：

```
整体为写实真人电影质感，浅景深，自然采光的教室环境；主光为窗外柔和自然日光，室内保留自然明暗层次，画面不过曝、不发白，肤色自然红润有层次。背景光照均匀稳定，窗景与窗帘低对比柔和虚化，整段画面亮度平稳。
```

分镜提示词（节选）：

```
固定机位，胸部以上中近景，40mm中焦平视……镜头完全固定，三脚架机位，不推拉、不摇移、不变焦。年轻东亚少女在自然采光的教室课桌前，窗光柔和、背景保留明暗层次，背景光照均匀稳定，窗景与窗帘低对比柔和虚化，画面不过曝不过白；轻轻眨眼，嘴角带自然浅笑，轻声开口说：<d>[中文] 今天的阳光真舒服。</d> 说完自然合唇微笑。
```

> 经验：不要在 H3 提示词中写“无闪烁/无频闪”等负向词（CFG=1 下可能被反向放大），改用正向的“背景光照均匀稳定、窗景低对比柔和虚化”。实测窗区相邻帧亮度 std 2.05→0.74，受控 A/B 2.05→0.48；脸部无副作用。

---

## 一、输入参考图

<p align="center">
  <img src="../assets/examples/reference_input.png" alt="输入参考图" width="300">
</p>

### 基本信息

| 项目 | 内容 |
|------|------|
| 文件 | `assets/examples/reference_input.png` |
| 分辨率 | 720×1280（9:16竖屏） |
| 生成模型 | Z-Image Turbo（ComfyUI 官方文生图模板） |
| 生成耗时 | 约40秒（模型预热后） |

### 模型配置

| 组件 | 模型文件 |
|------|----------|
| 扩散模型 | `z_image_turbo_bf16.safetensors` |
| 文本编码器 | `qwen_3_4b.safetensors` (lumina2) |
| VAE | `ae.safetensors` |

### 生成参数（官方/社区推荐）

| 参数 | 值 | 说明 |
|------|-----|------|
| 采样步数 | 8步 | Z-Image Turbo 官方推荐，增加步数会导致过拟合 |
| CFG | 1.5 | 官方推荐 1.0-2.0，1.5 细节更好 |
| 采样器 | euler | 官方推荐 |
| 调度器 | sgm_uniform | 官方推荐 |
| Shift | 3.0 | 调整噪声调度，后期细化细节 |
| 分辨率 | 720×1280 | 9:16竖屏，720P直接生成效果优于1080P |

### 正向提示词

```
电影感人像写真，18岁亚洲甜妹，青春靓丽，双马尾蝴蝶结发型，精致妆容，
choker叠戴项链，紧身露腰针织衫，高腰百褶短裙，纯白色过膝轻薄丝袜，厚底运动鞋，
摄影棚深灰色纯色背景，伦勃朗光打亮面部，轮廓光勾勒发丝边缘，发丝飞扬，
单腿抬起倚靠，手撩头发，眨眼甜笑，动态姿势，生动自然不死板，
高清细节，皮肤质感真实，8k画质，专业人像摄影
```

### 负向提示词（防过拟合关键）

```
低质量，模糊，变形，畸形，多余手指，缺失手指，坏手，坏脚，
水印，文字，签名，边框，
silhouette, double image, ghosting, overexposed, blown highlights,
chromatic aberration, oversaturated, unnatural skin, plastic skin
```

> **经验总结**：Z-Image Turbo 是蒸馏模型，8步是绝对甜点。高步数(16/24)+高CFG(2.5)会导致过拟合，出现虚假剪影、过曝虚化、色差等问题。720P直接生成效果优于1080P直接生成，需要1080P时建议先生成720P再超分放大。

---

## 二、输出视频

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/longvideo-v2-demo-preview.html" target="_blank">
    <img src="../assets/examples/reference_input.png" alt="点击播放演示视频" width="300" style="border-radius: 8px; border: 2px solid #e1e4e8;">
  </a>
  <br>
  <i>👆 点击图片进入在线预览页播放演示视频（早期 v2.0.0 示例，纯乐器配乐，2 段分镜头，5 步采样）</i>
</p>

### 基本信息

| 项目 | 内容 |
|------|------|
| 文件 | `assets/examples/demo_output.mp4` |
| 总时长 | 15秒（5段×3秒） |
| 分辨率 | 0.3MP（9:16竖屏） |
| 工作流 | minimax_h3_r2v_longvideo_v2.0.0（导演台） |
| 生成耗时 | ~30分钟（RTX 5060 8GB，5步采样） |
| 文件大小 | 约3.5MB |

### 工作流配置

| 参数 | 值 |
|------|-----|
| 分镜头数量 | 5段（动态增删，默认1段） |
| 每段时长 | 3秒 |
| 全局分辨率 | 0.3MP |
| 采样步数 | 5步（Larry Turbo v4） |
| 采样器 | euler |
| 调度器 | simple |
| LoRA | `minimax_h3_turbo_v4_step600_ema.safetensors` |
| LoRA strength | 1.0 |
| CFG | 1.0 |
| context_length | 5帧 |
| audio_context_length | 24帧 |
| 显存模式 | bypass（最锐利，8GB显存可用） |
| 音频衔接 | trim首尾静音 + 100ms等功率交叉淡入淡出 |
| 画面衔接 | 硬切（分镜头本质就是硬切） |

> **当前版本说明**：本示例成片由 v2.0.0 导演台生成；长视频导演台当前最新稳定版为 v2.15.0（[`workflows/minimax_h3_r2v_longvideo_v2.15.0.json`](../workflows/minimax_h3_r2v_longvideo_v2.15.0.json)），版本差异见 [docs/minimax-longvideo.md](minimax-longvideo.md)。

> **v2.0.0 导演台说明**：采用自定义节点实现真正的动态分镜头增删，默认1段分镜头，用户可点击"添加分镜头"按钮动态增加。larry Turbo LoRA必须使用v4版本（`minimax_h3_turbo_v4_step600_ema.safetensors`），旧版4step LoRA质量不佳。

### 通用提示词（六段式结构，中文）

```
subject_definitions:
<Subject 1>是参考图中的青春少女，双马尾发型，白色蝴蝶结发饰，白色无袖针织上衣，深色百褶短裙，白色过膝袜，黑色颈链。
<Picture 1>是参考图，作为人物外貌、服饰和场景的参考依据。

summary:
[reference generation] 目标视频是一段15秒的青春少女写真长视频，由5段分镜头组成，采用头→肩颈胸→腰臀→腿→上半身ending pose的镜头调度，每段3秒，画面绝对稳定，纯乐器配乐。

retention_analysis:
<Subject 1> (appears in all shots): fully_preserved - 人物外貌、服饰、发型完全保留参考图特征。
<Picture 1> (reference for all shots): fully_preserved - 作为人物身份和场景的参考锚点。

overall_soundscape:
安静的摄影棚环境，无明显环境噪音，人物动作带来的轻微衣物摩擦声。

non_diegetic_music:
纯乐器配乐，钢琴为主旋律，弦乐铺垫，木吉他点缀，BPM约90，青春治愈风格，节奏明快有朝气，旋律自然连贯。无人声，无歌唱，无歌词，无伪语言吟唱，无旁白。
```

### 分镜头设计（五段人像写真模板，极特写避免人脸崩坏）

| 分镜头 | 景别 | 取景范围 | 内容 | 禁止项 |
|--------|------|----------|------|--------|
| 1 | 极端大特写 | 额头至下巴 | 面部表情，眨眼微笑，眼神明亮 | 颈部、肩膀、胸部、腰部、腿部 |
| 2 | 近景特写 | 下巴至胸部上方 | 肩颈胸部曲线，姿态生动 | 面部完整显示、腰部、臀部、腿部 |
| 3 | 特写 | 腰部至大腿根部 | 腰臀曲线，侧身动态 | 面部、上半身、头部、肩膀 |
| 4 | 特写 | 大腿中部至脚踝 | 腿部线条，自然交叉动作 | 面部、上半身、头部、腰部、臀部 |
| 5 | 近景 | 头部至腰部 | 上半身ending pose，活力收尾 | 全身、中远景、拉远镜头、腿部完整显示 |

### 各分镜头完整提示词

**第1段 - 头部脸部极端大特写**
```
极端大特写，仅显示人物面部，取景范围从额头至下巴，绝对不显示颈部以下。画面绝对稳定，镜头完全固定，无任何抖动，无运动模糊。人物面带微笑，轻轻眨眼，眼神明亮有光，嘴角微微上扬，发丝静止，柔光侧光打亮面部，皮肤质感细腻，青春活力感。禁止颈部，禁止肩膀，禁止胸部，禁止腰部，禁止腿部，禁止全身镜头，禁止中远景，禁止人脸崩坏，禁止画面抖动，禁止人声歌唱。
```

**第2段 - 肩颈胸部近景特写**
```
近景特写，显示人物肩颈和胸部上方，取景范围从下巴至胸部上方，绝对不显示腰部及以下，仅显示下巴和嘴唇不显示完整面部。画面绝对稳定，镜头完全固定，无任何抖动。肩颈线条优美，颈部修长，锁骨清晰，胸部上方轮廓自然，呼吸带来的微妙起伏，轮廓光勾勒发丝边缘，柔光侧光，青春活力感。禁止面部完整显示，禁止腰部，禁止臀部，禁止腿部，禁止全身镜头，禁止中远景，禁止人脸崩坏，禁止画面抖动，禁止人声歌唱。
```

**第3段 - 腰臀部特写**
```
特写，显示人物腰臀部，取景范围从腰部至大腿根部，绝对不显示面部和上半身（胸部以上）。画面绝对稳定，镜头完全固定，无任何抖动。腰部曲线优美，百褶裙裙摆自然垂落，姿态生动有张力，侧身动态，自然摆动，侧光雕刻身体曲线，服装面料贴身流动，青春活力感。禁止面部，禁止上半身，禁止头部，禁止肩膀，禁止全身镜头，禁止中远景，禁止画面抖动，禁止人声歌唱。
```

**第4段 - 腿部特写**
```
特写，显示人物腿部，取景范围从大腿中部至脚踝，绝对不显示面部和上半身，不显示腰部。画面绝对稳定，镜头完全固定，无任何抖动。腿部线条修长优美，白色过膝袜纹理清晰，自然交叉动作，重心在双腿间切换，细腻的腿部动作，阳光捕捉服装面料质感，浅景深背景虚化，青春活力感。禁止面部，禁止上半身，禁止头部，禁止腰部，禁止臀部，禁止全身镜头，禁止中远景，禁止画面抖动，禁止人声歌唱。
```

**第5段 - 上半身ending pose近景**
```
近景，显示人物上半身，取景范围从头部至腰部，ending pose。画面绝对稳定，镜头完全固定，无任何抖动。人物姿态生动有张力，双手自然轻撩发丝，表情自信微笑，眼神明亮，发丝飞扬，明亮主光打在脸上，青春洋溢的ending pose，柔光侧光，皮肤质感细腻。禁止全身，禁止中远景，禁止拉远镜头，禁止腿部完整显示，禁止画面抖动，禁止人声歌唱。
```

---

## 三、测试环境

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

> **版本兼容性说明**：ComfyUI-H3-Motion-Context v0.4.0 要求 ComfyUI v0.34.0+；如使用 v0.33.2 等旧版本，请将 Motion-Context 降级到 v0.3.1（兼容新旧两种 H3 布局）。导演台自定义节点要求 ComfyUI v0.34.0+。

---

## 四、版本对比

| 指标 | v1.4.2（静态工作流，4步） | v2.0.0（导演台，5步） | v2.1.0（多节点工作流，4步） |
|------|--------------------------|----------------------|---------------------------|
| 架构 | 静态工作流，固定5段 | 自定义节点，动态增删 | 静态工作流，固定5段 |
| 分镜头数量 | 固定5段 | 最少1段，无上限 | 固定5段 |
| 安装方式 | 手动加载JSON | git clone即装即用 | 手动加载JSON |
| 分镜头编辑 | 5个独立提示词节点 | 节点内统一编辑界面 | 5个独立提示词节点 |
| 音频衔接 | 链式参考（有衰减） | trim+100ms交叉淡入淡出 | context_audio上下文传递（无衰减） |
| 画面衔接 | 硬切 | 硬切 | 硬切 |
| 采样步数 | 4步 | 5步 | 4步 |
| context_length | 22帧 | 5帧 | 5帧（可调） |
| audio_context_length | 24帧 | 24帧 | 12帧（可调） |
| 15秒视频耗时 | ~20-24分钟 | ~30分钟 | ~41分钟 |
| 画质模式 | - | bypass（最锐利） | - |
| LoRA版本 | 旧版4step | v4 step600 | v4 step600 |
| 提示词结构 | 简单自然语言 | h3-prompt-writing六段式（中文） | 六段式中文结构 |
| 镜头语言 | 身体部位扫描 | 五段模板 | 景别层次化+时间分段+多样化运镜 |

### v2.1.0 多节点工作流配置

| 参数 | 值 | 说明 |
|------|-----|------|
| 工作流文件 | `minimax_h3_r2v_longvideo_v2.1.0.json` | 根目录 |
| 分镜头数量 | 5段（固定） | sg_a + 4个sg_b子图 |
| 每段时长 | 3秒 | 可在子图输入端口调整 |
| 采样步数 | 4步 | Larry LoRA最低推荐 |
| context_length | 5帧 | 子图输入端口，可调 |
| audio_context_length | 12帧 | 子图输入端口，可调 |
| 音频连续性 | context_audio上下文传递 | 各段振幅稳定无衰减 |
| 镜头语言 | 景别层次化+时间分段 | 大特写→中近景→侧面特写→中景→中近景 |

> **v2.1.0 说明**：在v1.4.2基础上修复音频连续性问题，通过sg_b子图新增context_audio输入端口，主图建立4条段间audio连接实现视频+音频双上下文传递。context_length和audio_context_length提升为子图输入端口，用户可根据硬件条件灵活调整。

---

## 五、动作迁移工作流示例（v1.20 三工作流）

动作迁移 v1.20 拆成三套独立工作流：**基片动作迁移**只出 24fps 基片，**基片超分插帧**把基片做成 SeedVR2 超分 + RIFE ×5 60fps 成片，**全链路动作迁移**则是两者合并版。日常先跑基片抽卡验收，再把选中的基片原路径交给后期，不复制、不改名中间文件。

### 基本信息

| 项目 | 内容 |
|------|------|
| 基片动作迁移 | `workflows/minimax_h3_r2v_action_transfer_base_v1.20.json`（61 节点 / 3 分组） |
| 基片超分插帧 | `workflows/minimax_h3_r2v_action_transfer_post_v1.20.json`（52 节点 / 6 分组） |
| 全链路动作迁移 | `workflows/minimax_h3_r2v_action_transfer_full_v1.20.json`（108 节点 / 7 分组） |
| 人物参考图 | 768×1344 竖版人像图，使用前在 `LoadImage` 节点自选（仓库不分发参考原图） |
| 动作参考视频 | 原始 MP4 或外部白模视频；参考视频分支自动归一化 24fps 并生成深度白模 |
| 基片输出 | 768×1344（平衡档）或 1088×1920 等原始生成分辨率，24fps，无超分补帧 |
| 成片输出 | 1088×1920 / 60fps；311 帧基片经 SeedVR2 ×2 与 RIFE ×5 输出 765 帧 / 12.741s（1088×1904 为 1MP 档 ×1.4167 路径） |
| 音频 | 基片保留原声开关（有音轨取原声，无音轨由模型生成）；后期直接沿用基片音轨 |

### 演示素材

| 素材 | 文件 | 规格 |
|---|---|---|
| v1.20 后期回归成片 | `assets/examples/action_transfer_v120_demo.mp4` | 1088×1920 / 60fps / 765 帧 / 12.741s / H.264 + AAC |
| 成片关键帧海报 | `assets/examples/action_transfer_v120_poster.jpg` | 12.55s 关键帧，1080×1920 |
| 成片 1fps 联系表 | `assets/examples/action_transfer_v120_frames.jpg` | 4×3 共 12 格 |
| 历史 v1.13 演示（备查） | `assets/examples/action_transfer_v113_demo.mp4` | 1088×1920 / 60fps / 594 帧 / 9.89s |

在线预览：[动作迁移 v1.20 三工作流预览页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-v1.20-preview.html)（回归成片 + 联系表 + 分段/测试数据）。

### 三工作流分工

| 工作流 | 输入 | 核心链路 | 输出 |
|------|------|----------|------|
| ① 基片动作迁移 | 参考图 + 参考视频/白模 + 提示词 | DA3 自动深度白模（或外部白模）→ H3 动作迁移 → 原声/自生成音轨 → SaveVideo 基片 | `output/action_transfer/base/` 24fps 基片 |
| ② 基片超分插帧 | 基片原路径（`VHS_LoadVideoPath`） | SeedVR2 动态分段 `ceil(N/81)` → RIFE ×5 动态分段 `ceil(N/39)` → 2 帧取 1 → 60fps | `output/action_transfer/final/` 成片，保留原声 |
| ③ 全链路动作迁移 | 同基片 | ① + ② 合并（108 节点 / 175 连线） | 基片段 24fps 预览 + 最终 60fps 成片 |

### 关键参数与开关

| 项目 | 设置 |
|------|------|
| 基片分辨档 | 基片工作流内人脸分档开关（平衡档 768×1344 / 1MP 档）按生成源分辨率人脸框宽度自动选择 |
| 原声开关 | 基片 `SW_AUD` 默认开启；无音轨时回退模型生成音频；后期不重编码音轨 |
| SeedVR2 倍率 | 基片宽/高 > 1024 → ×1.4167（1088×1904）；否则 ×2.0（1088×1920） |
| SeedVR2 分段 | 每段 81 帧，段数 `ceil(实际帧数 / 81)`；311 帧 → 4 段；末段 `frame_load_cap` 自动收窄 |
| RIFE 分段 | 每段 39 帧、×5 后 2 帧取 1；段数 `ceil(实际帧数 / 39)`；311 帧 → 8 段；末段自动收窄 |
| 循环缓存 | 两个 `StartLoop` 开启 `cache_iterations=true`，重复迭代复用未变化节点 |
| 基片目录约定 | 基片 `base/`；全链路基片预览 `preview/`；最终成片 `final/`；`LoadVideoPath` 只读原路径 |

### 实测耗时（RTX 5060 8GB / 16GB 内存）

| 测试 | 输入 | 耗时 | 输出 | 结论 |
|---|---|---|---|---|
| 基片超分插帧短测 | 311 帧基片前 48 帧（`frame_load_cap=48`） | 225.27s | 1088×1920 / 60fps / 117 帧 / 1.947s | 成功；临时输出已清理 |
| 基片超分插帧完整回归 | 311 帧基片原路径 | 1473s（24m33s） | 1088×1920 / 60fps / 765 帧 / 12.741s / H.264 + AAC 44.1kHz | 与已验收 311 帧成片同帧数/时长，SSIM 0.9874，原声相关性 0.9979 |
| 三套工作流校验 | `validate_workflow.py` | — | base / post / full | 0 项问题；ComfyUI UI 加载无缺失节点 |

> 本次发版未重跑基片 H3 全流程（已先行验收）；基片版与全链路版复用已验证主链，完成结构校验与 UI 加载检查。历史 v1.13 全链（243 帧 / 10s）耗时 41m28s 仅作性能参照。

### 提示词（有参考视频版，节选结构）

动作迁移工作流的提示词按六段式写，且必须与实际接线一致：启用参考视频时提示词里同时出现 `<Picture 1>` / `<Video 1>` / `<Audio 1>`；关闭参考视频时使用无参考视频版本，只写 `<Picture 1>`。

结构要点：

1. **主体**：只声明「外观以 `<Picture 1>` 为准」，不写死发型、服饰、配饰，便于换参考图通配。
2. **参考与约束**：`<Video 1>` 决定身体节拍与重心起落；`<Audio 1>` 决定拍点，脸部表演与鼓点对齐。
3. **镜头**：85mm 中近景、固定机位、浅景深、轻微手持呼吸感。
4. **光线与质感**：柔和侧逆光 + 皮肤细微纹理，明确要求真人实拍质感，写清毛孔、绒毛、肤色不均等真实细节。
5. **表演时间轴**：按秒写帧级编排（睁眼基线、快速眨眼、眉峰与嘴角变化、呼吸与气声），避免长时间闭眼或固定口型。
6. **技术与排除**：9:16 竖版、24fps、无水印无字幕，明确排除塑料感、蜡像感、磨皮过度。

完整提示词随工作流文件内的「有参考视频提示词」/「无参考视频提示词」两个节点提供，直接读取即可。

### 经验总结

1. v1.13 输入原始视频即可，工作流会自动完成 24fps/243 帧归一化 → DA3 深度估计 → 0.22MP 降采样，无需手工制作深度白模；`SW_REF=false` 时深度上游仍会求值。
2. 参考视频的动作轨迹优先级高于提示词：素材里的低头、闭眼、手挡脸会被忠实复现，提示词无法覆写。
3. v1.20 后期子工作流按基片实际帧数动态分段（SeedVR2 `ceil(N/81)`，RIFE `ceil(N/39)`），末段自动收窄，不再手工改段数；改动基片段后只需确认 `LoadVideoPath` 指向最新基片。
4. 超分 denoise 低于 0.2 会明显软化，0.25 是画质与保真的平衡点；提高会增加皮肤细节但可能改变脸部特征。
5. 补帧倍数与段长要保持「段长 × 倍数」整除关系；动态分段节点已处理末段收窄，手改参数时仍需遵守，否则末段会报 `Failed to slice video`。
6. 8GB 显存 + 16GB 内存环境保持 Dynamic VRAM 开启，并保留节点 `VRAM_Debug` 的 `unload_all_models=true`，避免补帧阶段 16GB 内存打满。
7. 基片工作流与后期工作流通过磁盘原路径衔接：基片出在 `output/action_transfer/base/`，后期只读、不复制；不要用“复制一份基片”来并行测试，避免占盘和误读旧版。

### 历史示例：动作迁移 v1.13（归档版，原文保留）

动作迁移工作流与导演台工作流相互独立，输入是「一张人物参考图 + 一段原始动作参考视频」，工作流内部自动生成深度白模并完成动作迁移，输出 10 秒 9:16 竖版短片。上一稳定版 v1.11（手工白模链路）保留在仓库中供回退。

#### 基本信息

| 项目 | 内容 |
|------|------|
| 工作流 | `workflows/archive/minimax_h3_r2v_action_transfer_v1.13.json`（上一稳定版：`workflows/archive/minimax_h3_r2v_action_transfer_v1.11.json`） |
| 人物参考图 | 720×1280 竖版人像（与上方参考图同规格即可） |
| 动作参考视频 | 原始 MP4 即可；工作流自动归一化为 24fps / 243 帧 / 10.125 秒并生成深度白模 |
| 输出 | 1088×1920 · 60fps · 594 帧 · 约 9.89 秒 |
| 音频 | 参考音轨覆盖（`SW_AUD=true`）或模型自生成（`SW_REF=false`） |

#### 演示素材

| 素材 | 文件 | 规格 |
|---|---|---|
| v1.13 成片 | `assets/examples/action_transfer_v113_demo.mp4` | 1088×1920 / 60fps / 594 帧 / 9.89s / AAC |
| 自动深度白模（中间产物） | `assets/examples/action_transfer_v113_depth.mp4` | 368×640 / 24fps / 240 帧 / 10s / 无音轨 |
| 人物参考图 | `assets/examples/action_transfer_v113_reference.jpg` | 720×1280 |
| 三方同帧对比图 | `assets/examples/action_transfer_v113_compare.jpg` | 参考图 / 深度白模 / 成片（8.0s） |
| v1.11 旧演示成片（备查） | `assets/examples/action_transfer_demo.mp4` | 1088×1920 / 60fps / 594 帧 / 9.9s |
| v1.11 手工深度白模（备查） | `assets/examples/reference_motion.mp4` | 352×640 / 24fps / 230 帧 / 纯深度灰度 |

在线预览：[深度白模 ↔ 成片同步播放](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/action-transfer-preview.html)（支持同步播放/暂停、共享时间轴、倍速与循环）

#### 四段链路配置

| 段 | 节点 | 关键参数 |
|------|------|----------|
| ① 自动深度白模 + 一采 | VHS_LoadVideo → DA3 深度子图 → ImageScaleToTotalPixels → MiniMax-H3 Turbo Sampler | 原始视频 24fps/243 帧 → DA3 Metric Large（10.125s / 728 / lower_bound_resize / v2_style）→ 0.22MP 深度 → H3 544×960 · 8 步 · 稀疏注意力末 4 步 |
| ② 超分 | SeedVR2 3B Upscaler | ×2 → 1088×1920 · denoise 0.25 · chunk 25 · overlap 1 · adain · int8 |
| ③ 补帧 | RIFE 4.26 heavy | ×5 · 9 段 × 27 帧 → 594 帧 / 60fps；超分输出与 RIFE 之间由 VRAM_Debug 释放模型显存/RAM |
| ④ 合流 | ConcatenateVideo + SaveVideo | 叠加原音轨，输出前缀 `video/MiniMax_H3_ActionTransfer_v1.13` |

#### 开关矩阵

| `SW_REF` | `SW_SUP` | `SW_INT` | `SW_AUD` | 结果 |
|---|---|---|---|---|
| true | true | true | true | 全链：动作迁移 + 超分 + 60fps + 原声 |
| true | false | false | true | 动作迁移直出 544×960 / 24fps |
| true | true | false | true | 动作迁移 + 超分 1088×1920 / 24fps |
| true | false | true | true | 动作迁移 + 补帧 544×960 / 60fps |
| false | false | false | — | 提示词直出（模型自生成音轨） |

> `SW_REF=false` 只切换送入 H3 的输入；图中自动深度上游分支仍会被 ComfyUI 求值，不会自动跳过 DA3。

#### 实测耗时（RTX 5060 8GB / 16GB 内存 / 243 帧 / 10 秒）

| 组合 | 耗时 | 备注 |
|---|---|---|
| v1.13 全链（四开关全开） | 41m28s（2488s） | 自动白模约 2m；H3 一采及解码 20m08s（采样 16m06s）；SeedVR2 15m25s；RIFE 2m36s |
| v1.11 全链（手工白模基线） | 34m13s（2053.5s） | 冷启动；v1.13 因新增白模链路与模型卸载增加约 7m15s |
| v1.11 动作迁移直出 | 1065s | 一采 869s + VAE 116s |
| v1.11 动作迁移 + 超分 | 1023s | 一采命中缓存，超分 953s |
| v1.11 动作迁移 + 补帧 | 1085s | 一采 870s + RIFE 112s |
| v1.11 提示词直出 | 675s | 无参考视频，token 更少 |

#### 提示词（有参考视频版，节选结构）

动作迁移工作流的提示词按六段式写，且必须与实际接线一致：启用参考视频时提示词里同时出现 `<Picture 1>` / `<Video 1>` / `<Audio 1>`；关闭参考视频（`SW_REF=false`）时使用节点 210 的版本，只写 `<Picture 1>`。

结构要点：

1. **主体**：只声明「外观以 `<Picture 1>` 为准」，不写死发型、服饰、配饰，便于换参考图通配。
2. **参考与约束**：`<Video 1>` 决定身体节拍与重心起落；`<Audio 1>` 决定拍点，脸部表演与鼓点对齐。
3. **镜头**：85mm 中近景、固定机位、浅景深、轻微手持呼吸感。
4. **光线与质感**：柔和侧逆光 + 皮肤细微纹理，明确要求真人实拍质感，写清毛孔、绒毛、肤色不均等真实细节。
5. **表演时间轴**：按秒写帧级编排（睁眼基线、快速眨眼、眉峰与嘴角变化、呼吸与气声），避免长时间闭眼或固定口型。
6. **技术与排除**：9:16 竖版、24fps、无水印无字幕，明确排除塑料感、蜡像感、磨皮过度。

完整提示词随工作流文件内的「有参考视频提示词」/「无参考视频提示词」两个节点提供，直接读取即可。

#### 经验总结

1. v1.13 输入原始视频即可，工作流会自动完成 24fps/243 帧归一化 → DA3 深度估计 → 0.22MP 降采样，无需手工制作深度白模；`SW_REF=false` 时深度上游仍会求值。
2. 参考视频的动作轨迹优先级高于提示词：素材里的低头、闭眼、手挡脸会被忠实复现，提示词无法覆写。
3. 后处理循环必须用 ComfyUI 原生 Loop 节点，段数与段长要在节点参数里同步改，只改一处会静默截断。
4. 超分 denoise 低于 0.2 会明显软化，0.25 是画质与保真的平衡点；提高会增加皮肤细节但可能改变脸部特征。
5. 补帧倍数与段长要满足「段长 ÷ 倍数 = 整数」，否则末段会报 `Failed to slice video`。
6. 8GB 显存 + 16GB 内存环境保持 Dynamic VRAM 开启，并保留节点 304 `VRAM_Debug` 的 `unload_all_models=true`，避免补帧阶段 16GB 内存打满。

---

## 六、人像后期示例（v0.12）

### 测试输入

两张测试原图均由 Qwen-Image 2.1 文生图生成（成人女性、日常着装、非真实人物），1088×1920 竖版：

| 场景 | 内容 | 原图平均亮度 L |
|---|---|---:|
| 明亮场景 | 高层公寓窗边、米白针织开衫、白瓷杯、木桌与绿植书架 | 145.8（裁切后测值） |
| 暗光场景 | 深夜街角咖啡馆外、黑色羊毛大衣、暖灯侧光与街灯夜景 | 20.5（裁切后测值） |

### 处理结果

| 场景 | 输出 | 全链耗时 | 峰值显存 |
|---|---|---:|---:|
| 明亮场景 | 2160×3840 PNG，7.75 MB | 105.3s | 7395 MiB / 8151 MiB |
| 暗光场景 | 2160×3840 PNG，6.45 MB | 101.0s | 7437 MiB / 8151 MiB |

完整前后对比与 1:1 细节图见 `assets/examples/photo_enhance/`，4K 原图见 GitHub Release `portrait-v0.12`：

<p align="center">
  <img src="../assets/examples/photo_enhance/bright_before_after.jpg" alt="明亮场景处理前后对比" width="420">
  &nbsp;&nbsp;
  <img src="../assets/examples/photo_enhance/dark_before_after.jpg" alt="暗光场景处理前后对比" width="420">
</p>

详细链路、参数与调优说明见 [docs/portrait-photo-enhance.md](portrait-photo-enhance.md)。

---

## 七、人物参考图示例（v1.0 · 锁五官换装换景）

<p align="center">
  <a href="https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html" target="_blank">
    <img src="../assets/examples/character_ref_identity_swap/identity_swap_hero.jpg" alt="人物参考图 v1.0：原始身份参考图与换装后方案 A / 方案 B 并排对比" width="760" style="border-radius: 8px; border: 1px solid #e1e4e8;">
  </a>
  <br>
  <i>👆 原始身份参考图 → 换装后方案 A / 方案 B；点击进入 v1.0 在线预览页</i>
</p>

### 基本信息

| 项目 | 内容 |
|---|---|
| 工作流 | [`workflows/qwen_character_ref_identity_swap_v1.0.json`](../workflows/qwen_character_ref_identity_swap_v1.0.json)（15 节点 / 20 连线 / 4 分组；13 个执行节点 + 2 张 MarkdownNote） |
| 模型 | UNET `qwen_image_2.1_int8_convrot.safetensors`；CLIP `qwen3vl_8b_int8_convrot.safetensors`（type `qwen_image`）；VAE `qwen_image_2.1_vae_bf16.safetensors` |
| 测试设备 | RTX 5060 8GB / RAM 16GB / ComfyUI 0.50.0 / Python 3.12.10 / PyTorch 2.9.1+cu130 |
| 测试参数 | 768×1344（9:16）· 40 steps · CFG 1.0 · euler / simple · denoise 1.0 · seed 2026122903（A/B 共用） |
| 输入 | 人物身份参考图 `identity_ref.png`（720×1280 公开示例）+ 方案 A / B 两段中文造型提示词 |
| 输出 | `assets/examples/character_ref_identity_swap/identity_swap_A.jpg`、`identity_swap_B.jpg`（768×1344 PNG 转 JPG） |
| 在线预览 | [人物参考图 v1.0 原理、工作流设计与实测](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html) |
| 详细文档 | [docs/character-ref-identity-swap.md](character-ref-identity-swap.md) |

### 原理与工作流设计

工作流用本地 Qwen-Image 2.1 的参考条件生成能力：`LoadImage #4` 的参考图同时送入两路 `TextEncodeQwenImage21`（#7 / #8）的 `images.image_1`；两段提示词分别描述方案 A / B 的新服饰、妆容、配饰与场景，并保留开头的五官身份锚点；两路 `KSampler`（#9 / #10）以相同 seed `2026122903` 独立采样，再经 `VAEDecode`（#11 / #12）与 `SaveImage`（#13 / #14）分别输出。

- **只锁五官**：身份锚点句只约束脸型、五官比例、眼型、鼻型、唇形与面部骨相；美瞳、眉形、眼影、腮红、高光、唇妆与服饰配饰都放在可重设计区。发型可保留或调整。
- **同 seed 双路对照**：A/B 共用参考图、画幅、模型与 seed，只改提示词与输出前缀；两路互不连接，可分别改提示词或 seed。
- **CFG=1 正向护栏**：负向文本不参与引导，所有身份、造型、构图与禁止项约束写入中文正向提示词；固定 seed 便于同条件复盘。
- **为什么没有模式开关**：定位是「一次出两套方案对比挑选」，两路默认都执行；只想跑一路时，在 ComfyUI 中静音 / 移除另一路 `SaveImage` 输出节点即可让上游惰性跳过。

### 提示词结构（六段式）

1. **身份锚点**：以参考图 1 为唯一五官身份锚点，严格保留她的脸型、五官比例、眼型、鼻型、唇形与面部骨相特征，保持同一人物辨识度，不换脸。
2. **可替换范围**：发型按本任务需要适当保留或重新设计；除五官外的服饰、妆容、配饰、场景、光线、镜头景别与姿势全部重新设计。
3. **画面任务**：画幅比例、景别、人物占画面比例与留白要求（例如 9:16 竖版半身近景，脸部占画面比例充足）。
4. **服饰与配饰**：颜色、材质、剪裁、领口、露肤程度、蕾丝 / 蝴蝶结 / 铃铛等点缀；写清「露肤克制」避免过度暴露。
5. **妆容与肌肤**：美瞳颜色、眉形、眼影、眼线、睫毛、卧蚕 / 鼻梁 / 鼻尖高光、腮红、唇妆；真实肌肤保留毛孔、绒毛与轻微肤色不均，避免塑料假脸。
6. **场景、光线、镜头与正向护栏**：原创场景元素、主光 / 轮廓光、镜头焦段、光圈、机位高度、景深与胶片颗粒；无文字、Logo、水印、多余手指、手部畸形、换脸、过度磨皮、塑料皮肤、蜡像感、发黄。

> 默认方案 A 为奶白毛绒短披肩 + 蜜桃粉竖罗纹针织裙；方案 B 为奶白竖罗纹针织裙 + 樱花粉泡泡袖；完整提示词见工作流 JSON 节点 #7 / #8，可直接替换为其他主题。

### 实测（RTX 5060 8GB，热启动，服务端执行耗时）

| 测试 | 服务端耗时 | 输出 | 结果 |
|---|---:|---|---|
| 正式测试 #1（768×1344 / 40 steps / CFG 1 / seed 2026122903 / 双路） | 88.4s | A/B 各 1 张 768×1344 PNG | 成功；两路输出齐全 |
| 正式测试 #2（最终提示词复测） | 113.0s | A/B 各 1 张 768×1344 PNG | 成功；两路输出齐全 |

| 产出 | 尺寸 / 大小 | 灰度均值 / p1 / p99 | 高光裁切（≥254） |
|---|---|---|---:|
| 原始身份参考图 | 720×1280 / 1.08 MB | 75.5 / 10 / 251 | 0.74% |
| 方案 A | 768×1344 / 1.67 MB | 193.1 / 10 / 250 | 0.07% |
| 方案 B | 768×1344 / 1.58 MB | 199.7 / 10 / 250 | 0.08% |

### 质检与限制

- **身份一致性（人工目检）**：A/B 两路在脸型、眉眼间距、眼型、鼻梁鼻头、唇形与整体辨识度上与原参考图一致；未见明显换脸、五官错位或塑料假脸。
- **表情差异**：原参考图为单眼 wink；默认提示词要求「双眼直视镜头、羞涩甜美微笑」，因此 A/B 为睁眼状态，属于提示词预期的表情变化而非五官变化。
- **造型替换**：原图学院风短上衣 / 百褶裙 / 过膝袜 / 白球鞋与深灰棚拍，替换为两套针织裙造型与奶油粉白梦境舞台；妆面补齐美瞳、猫眼线、卧蚕 / 鼻梁 / 鼻尖高光、腮红与水光唇。
- **测试边界**：本次覆盖 1 张身份参考图 × 2 套提示词 × 2 次独立运行；未做多身份 / 多角度泛化测试，也未计算自动 FaceID 相似度分数；其他参考图仍需人工逐张验收。
- **其它限制**：原生输出 768×1344，未内置 4K 超分；CFG=1 时负向文本不生效；同 seed 在修改提示词后会改变采样轨迹。

---

## 相关链接

- [主文档 README](../README.md)
- [更新日志 CHANGELOG](../CHANGELOG.md)
- [GitHub Release](https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo/releases)
