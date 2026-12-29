# Qwen-Image 2.1 人物参考图 · 锁五官换装换景 · 双方案 v1.0

> 返回项目主页：[README](../README.md) · 在线预览：[v1.0 演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html)

一条可复用的本地工作流：输入一张清晰、正面的人物身份参考图，**只锁定五官样貌**（脸型、五官比例、眼型、鼻型、唇形与面部骨相），发型可保留或调整；服饰、妆容、配饰、场景、光线与构图全部按任务重新设计。一次运行同时输出 **方案 A / 方案 B** 两张不同造型的参考图，共用参考图、画幅与 seed，便于对比挑选。

<p align="center">
  <img src="../assets/examples/character_ref_identity_swap/identity_swap_hero.jpg" alt="人物参考图 v1.0：原始身份参考图与换装后方案 A / 方案 B 并排对比" width="100%">
</p>

| 项 | v1.0 |
|---|---|
| 输入 | 1 张人物身份参考图 + 2 段中文造型提示词（A / B） |
| 输出 | 方案 A / 方案 B 各 1 张 768×1344 PNG（9:16） |
| 原生采样 | 768×1344，40 steps / CFG 1 / euler / simple / denoise 1 |
| 参考条件 | `LoadImage` → `TextEncodeQwenImage21.images.image_1` |
| 实测耗时（服务端） | 两次双路实测 88.4s / 113.0s（均值 100.7s，约 50s/图；RTX 5060 8GB 热启动） |
| 工作流结构 | 15 节点（13 个执行节点 + 2 张 MarkdownNote）/ 20 连线 / 4 分组，仅用 ComfyUI 原生节点 |
| 依赖 | Qwen-Image 2.1 UNET + Qwen3-VL 8B CLIP + Qwen2.1 VAE；无需云端服务或自定义节点 |

- 当前工作流：[`workflows/qwen_character_ref_identity_swap_v1.0.json`](../workflows/qwen_character_ref_identity_swap_v1.0.json)
- 在线预览：[v1.0 演示页](https://ironmanvincent.github.io/comfyui-minimax-h3-r2v-longvideo/docs/character-ref-identity-swap-v10-preview.html)
- GitHub Release：[`character-ref-identity-swap-v1.0`](https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo/releases/tag/character-ref-identity-swap-v1.0)
- 本地 ComfyUI 文件名：`Qwen2.1_人物参考图_锁五官换装换景_双方案_v1.0.json`
- 公开示例素材：[`assets/examples/character_ref_identity_swap`](../assets/examples/character_ref_identity_swap)

---

## 一、项目定位与适用场景

**它解决什么问题**：给人物换服饰、换妆容、换场景时，每次重新用临时脚本或手工描述人物，既重复又容易把脸换掉。本工作流把「身份参考图 + 锁五官提示词 + 双方案并行生成」固化为一条本地工作流：**五官样貌锁定，造型元素全部可替换，一次出两套方案供挑选。**

| 场景 | 是否适合 | 说明 |
|---|---|---|
| 固定角色，按主题换装 / 换妆 / 换场景 | ✅ 推荐 | 角色定妆、写真、视频参考图、分镜人物素材 |
| 同一角色一次出两套造型对比 | ✅ 推荐 | A / B 两路同时运行，共用参考图、画幅与 seed |
| 动作迁移 / 视频工作流前制作人物参考图 | ✅ 推荐 | 输出 768×1344 竖版，可按镜头景别修改提示词与构图 |
| 需要逐像素复刻原图 | ⚠️ 不保证 | 这是参考条件生成，不是像素级合成；服饰、背景会由模型重绘 |
| 需要 100% 身份一致（如换脸级） | ⚠️ 需人工验收 | 不是专用 FaceID / 身份嵌入网络，依赖参考图质量与提示词；必须人工对比五官 |
| 极端侧脸、遮挡、低清参考图 | ⚠️ 成功率下降 | 建议使用清晰、正面、无遮挡、脸部占比足够的人物参考图 |

---

## 二、工作原理与设计取舍

### 2.1 锁五官、换其它是怎么实现的

工作流使用本地 ComfyUI 的 **Qwen-Image 2.1 参考条件生成 / 指令编辑** 能力：

1. `LoadImage #4` 读取人物身份参考图；
2. `TextEncodeQwenImage21 #7 / #8` 通过 `images.image_1` 接收参考图，结合 Qwen3-VL 8B 对人物身份的理解与 VAE 图像条件；
3. 提示词以「以参考图1为唯一五官身份锚点，严格保留脸型、五官比例、眼型、鼻型、唇形与面部骨相特征，不换脸」开头，把身份约束写在条件里；
4. 同一段提示词继续描述新的服饰、妆容、配饰、场景、光线与构图，引导模型保留五官、重绘其它元素；
5. `KSampler #9 / #10` 在相同 seed 下采样，`VAEDecode #11 / #12` 解码，`SaveImage #13 / #14` 分别保存 A / B。

> 这是参考条件生成，不是 FaceID 人脸嵌入或换脸网络。五官稳定性由参考图质量、提示词写法和 seed 共同决定；发布前与正式使用前都应人工对比原图与产出图。

### 2.2 三项关键设计取舍

1. **只锁五官，不锁造型**：硬约束只有脸型、五官比例、眼型、鼻型、唇形与面部骨相；发型可保留或调整，服饰、妆容（美瞳、眉形、眼影、腮红、高光、唇妆）、项链耳环等配饰、背景、光线、构图与姿态都可按任务重新设计。虹膜外观可由美瞳描述覆盖。
2. **双方案同 seed 并行**：A / B 两路共用 `LoadImage #4`、`EmptyLatentImage #5`、模型 #1–#3 与 seed `2026122903`，一次运行同时输出两套服饰造型，方便直接对比挑选；两路互不连接，可分别修改提示词或 seed。
3. **CFG=1 + 正向护栏**：遵循 Qwen-Image 2.1 的推荐设置，CFG=1 时负向文本不参与引导；所有身份、造型、构图与禁止项约束都写进中文正向提示词（例如无文字、Logo、水印、塑料皮肤、多余手指）。

<p align="center">
  <img src="../assets/examples/character_ref_identity_swap/identity_swap_v10_architecture.png" alt="人物参考图 v1.0 工作流总览架构图：模型与输入、方案 A 分支、方案 B 分支、双方案输出" width="100%">
</p>

---

## 三、工作流设计与节点职责

### 3.1 分组与连线总览

工作流共 **4 个分组、15 个节点、20 条连线**。其中 13 个节点参与执行，顶部 2 个 `MarkdownNote`（#15 使用说明、#16 核心机制与质检）仅作画布说明，不参与采样。节点编号与工作流 JSON 一致。

<p align="center">
  <img src="../assets/examples/character_ref_identity_swap/identity_swap_v10_workflow_map.png" alt="人物参考图 v1.0 工作流分组与节点连线图：4 个分组、15 个节点、20 条按数据类型着色的连线" width="100%">
</p>

| 分组 | 节点 | 职责 |
|---|---|---|
| 01 模型加载 | `UNETLoader` #1 / `CLIPLoader` #2 / `VAELoader` #3 | 加载 Qwen-Image 2.1 int8、Qwen3-VL 8B int8（type `qwen_image`）、Qwen2.1 VAE bf16 |
| 02 身份参考图与输出画幅 | `LoadImage` #4 / `EmptyLatentImage` #5 | 读取身份参考图；输出 768×1344 竖版 latent（batch 1） |
| 03 方案 A · 提示词 → 采样 → 解码 → 保存 | `TextEncodeQwenImage21` #7 → `KSampler` #9 → `VAEDecode` #11 → `SaveImage` #13 | 方案 A 提示词编码、采样、解码与输出 |
| 04 方案 B · 提示词 → 采样 → 解码 → 保存 | `TextEncodeQwenImage21` #8 → `KSampler` #10 → `VAEDecode` #12 → `SaveImage` #14 | 方案 B 提示词编码、采样、解码与输出 |

### 3.2 数据流与关键连线

| 数据流 | 连线 | 说明 |
|---|---|---|
| 模型底座 | #1 → #9 / #10（MODEL）；#2 → #7 / #8（CLIP）；#3 → #7 / #8 / #11 / #12（VAE） | 两套方案共用同一组模型 |
| 身份参考图 | #4 → #7 / #8（`images.image_1`） | 一张参考图同时送入 A / B 两路条件编码 |
| 输出画幅 | #5 → #9 / #10（LATENT） | A / B 共用同一 768×1344 latent |
| 条件编码 | #7 → #9（positive + negative）；#8 → #10（positive + negative） | 每路提示词同时提供正 / 负条件，CFG=1 时负向不参与引导 |
| 采样与解码 | #9 → #11 → #13；#10 → #12 → #14 | 两路完全独立，分别输出 A / B |
| 无开关、双路常开 | 无 `PrimitiveBoolean` / `ComfySwitchNode` | 两路输出都连接 `SaveImage`，运行一次即同时执行两路 |

> **为什么不是开关式二选一？** 本工作流的目标是「一次出两套方案对比挑选」，两路同时执行更省操作；如果只想跑一路，可在 ComfyUI 中静音 / 移除另一路的 `SaveImage` 输出节点（或直接删除该分支），让 ComfyUI 惰性跳过其上游计算。常规使用保持默认双路即可。

### 3.3 节点参数与默认值

| 节点 | 类型 | 默认值 / 关键参数 |
|---|---|---|
| #1 | `UNETLoader` | `qwen_image_2.1_int8_convrot.safetensors`，`weight_dtype=default` |
| #2 | `CLIPLoader` | `qwen3vl_8b_int8_convrot.safetensors`，`type=qwen_image`，`device=default` |
| #3 | `VAELoader` | `qwen_image_2.1_vae_bf16.safetensors` |
| #4 | `LoadImage` | 默认 `identity_ref.png`（需放入 ComfyUI `input/`，或改成自己的参考图文件名） |
| #5 | `EmptyLatentImage` | `width=768`，`height=1344`，`batch_size=1` |
| #7 / #8 | `TextEncodeQwenImage21` | 中文正向 / 负向提示词；`resolution=1024`；`images.image_1` 接 #4 |
| #9 / #10 | `KSampler` | `seed=2026122903`，`steps=40`，`cfg=1.0`，`sampler_name=euler`，`scheduler=simple`，`denoise=1.0`；两路同 seed |
| #11 / #12 | `VAEDecode` | 接对应 KSampler 与 VAE #3 |
| #13 | `SaveImage` | 前缀 `character_refs/identity_swap_A` |
| #14 | `SaveImage` | 前缀 `character_refs/identity_swap_B` |

---

## 四、模型、参数与提示词

### 4.1 模型与硬件

| 项 | v1.0 值 | 说明 |
|---|---|---|
| UNET | `qwen_image_2.1_int8_convrot.safetensors` | Qwen-Image 2.1 主模型，int8 量化，适配 8GB 显存 |
| CLIP / 视觉编码器 | `qwen3vl_8b_int8_convrot.safetensors`（type `qwen_image`） | 同时处理中文提示词与参考图多模态条件 |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | Qwen-Image 2.1 匹配的 bf16 VAE |
| 采样尺寸 | 768×1344（9:16，约 1.03MP） | 竖版人物参考图；脸部细节与耗时平衡，适配视频参考图任务 |
| 采样 | 40 steps / CFG 1.0 / `euler` / `simple` / denoise 1.0 | 与 Qwen-Image 2.1 推荐设置一致 |
| 输出 | 768×1344 PNG × 2 | 不做额外超分，后续可按需自行放大 |
| 实测环境 | RTX 5060 8GB（8151 MiB）/ 驱动 621.47；ComfyUI 0.50.0；Python 3.12.10；PyTorch 2.9.1+cu130；16GB 内存 | 模型命中缓存的热启动口径 |

### 4.2 提示词结构

每路提示词建议按以下顺序编写，避免「锁五官」与「换造型」互相冲突：

1. **身份锚点**：以参考图1为唯一五官身份锚点，严格保留她的脸型、五官比例、眼型、鼻型、唇形与面部骨相特征，保持同一人物辨识度，不换脸。
2. **可替换范围**：发型按本任务需要适当保留或重新设计；除五官外的服饰、妆容、配饰、场景、光线、镜头景别与姿势全部重新设计。
3. **画面任务**：画幅比例、景别、人物占画面比例、留白要求（例如 9:16 竖版半身近景，脸部占画面比例充足）。
4. **服饰与配饰**：颜色、材质、剪裁、领口、露肤程度、蕾丝 / 蝴蝶结 / 铃铛等点缀；写清「露肤克制」可避免过度暴露。
5. **妆容与肌肤**：美瞳颜色、眉形、眼影、眼线、睫毛、卧蚕 / 鼻梁 / 鼻尖高光、腮红、唇妆；真实肌肤保留毛孔、绒毛与轻微肤色不均，避免塑料假脸。
6. **场景、光线与镜头**：原创场景元素、主光 / 轮廓光、镜头焦段、光圈、机位高度、景深与胶片颗粒。
7. **正向护栏**：无文字、Logo、水印、多余手指、手部畸形、换脸、过度磨皮、塑料皮肤、蜡像感、发黄。

> 本工作流默认 A / B 两段提示词为完整示例：方案 A「奶白毛绒短披肩 + 蜜桃粉竖罗纹针织裙」；方案 B「奶白竖罗纹针织裙 + 樱花粉泡泡袖」。完整文案见工作流 JSON 节点 #7 / #8，可直接替换为其他主题。

---

## 五、安装与运行步骤

### 5.1 环境与模型准备

1. ComfyUI 版本建议 ≥ 0.50.0（需包含原生 `TextEncodeQwenImage21` 节点）。
2. 将以下模型放入对应目录（文件名需一致，或在工作流节点中改成自己的文件名）：
   - `models/diffusion_models/qwen_image_2.1_int8_convrot.safetensors`
   - `models/text_encoders/qwen3vl_8b_int8_convrot.safetensors`
   - `models/vae/qwen_image_2.1_vae_bf16.safetensors`
3. 准备一张清晰、正面、无遮挡的人物身份参考图，复制到 `ComfyUI/input/identity_ref.png`（或直接选择自己的图片）。
4. 本工作流只使用 ComfyUI 原生节点，无需额外安装自定义节点或云端 API。

### 5.2 运行

1. 将 [`workflows/qwen_character_ref_identity_swap_v1.0.json`](../workflows/qwen_character_ref_identity_swap_v1.0.json) 拖入 ComfyUI 画布（或复制到 `ComfyUI/user/default/workflows/` 后刷新）。
2. 在 `LoadImage #4` 选择 `identity_ref.png`（或自己的参考图）。
3. 分别编辑 `TextEncodeQwenImage21 #7`（方案 A）与 `#8`（方案 B）的中文提示词；保持开头的五官锚点句不变，其余按主题改写。
4. 如需调整画幅：修改 `EmptyLatentImage #5` 的宽高（建议保持 32 对齐；竖版 768×1344 为测试值）。
5. 点击运行；两路采样完成后到 `ComfyUI/output/character_refs/` 查看 `identity_swap_A_*.png` 与 `identity_swap_B_*.png`。
6. 如要换任务或归档，修改两个 `SaveImage` 的 `filename_prefix`（例如 `character_refs/<任务名>_A` / `_B`）。

### 5.3 快速质检清单

- [ ] 原图与产出逐张对比：脸型、眼型、鼻型、唇形、五官比例一致，无换脸感；
- [ ] 发型、服饰、妆容、配饰、背景确实按新提示词变化，且不互相串味；
- [ ] 构图景别符合任务目标，头顶、肩部、手部未被错误裁切；
- [ ] 皮肤有自然纹理，不是塑料假脸 / 过度磨皮；
- [ ] 无文字、Logo、水印、多余手指或明显肢体结构问题；
- [ ] 如原图是 wink / 闭眼 / 遮挡，确认产出表情变化是提示词预期的结果（参考图表情不保证原样继承）。

---

## 六、实测数据（2026-12-29，RTX 5060 8GB）

**测试环境**：RTX 5060 8GB（8151 MiB，驱动 621.47）/ ComfyUI 0.50.0 / Python 3.12.10 / PyTorch 2.9.1+cu130 / 系统内存 16GB。

**测试输入**：公开示例身份参考图（720×1280，黑双马尾白蝴蝶结齐刘海、白短上衣黑百褶裙白过膝袜白鞋、深灰棚拍；测试时复制为 `identity_ref.png`，见下方素材目录）。

**耗时口径**：ComfyUI 服务端执行时间（`execution_start → execution_success`），包含 A / B 两路 40 步采样与解码；模型加载节点命中缓存，属热启动口径。

| 测试 | 节点 / 参数 | 服务端耗时 | 输出 | 结果 |
|---|---|---:|---|---|
| 正式测试 #1 | 768×1344 / 40 steps / CFG 1 / seed 2026122903 / 双路 | **88.4s** | A / B 各 1 张 768×1344 PNG | 成功；两路输出齐全 |
| 正式测试 #2（最终提示词复测） | 同上 | **113.0s** | A / B 各 1 张 768×1344 PNG | 成功；两路输出齐全 |
| 结构校验 | 画布 / 连线 / 参数 | — | 15 节点 / 20 连线 / 4 分组，2 张 MarkdownNote | 无悬空连线，节点类型与模型文件解析正常 |
| 早期结构冒烟（非正式指标） | 384×672 / 4 steps / 双路 | — | 两路成功输出 | 仅验证图可执行；输出已清理，不计入正式耗时与质量结论 |

### 6.1 产出文件与画面指标

| 产出 | 尺寸 / 大小 | 灰度均值 / p1 / p99 | 高光裁切（≥254） | 内容 |
|---|---|---|---|---|
| 原始身份参考图 | 720×1280 / 1.08 MB | 75.5 / 10 / 251 | 0.74% | 黑双马尾、学院造型、深灰棚拍 |
| 方案 A | 768×1344 / 1.67 MB | 193.1 / 10 / 250 | 0.07% | 奶白毛绒披肩 + 蜜桃粉竖罗纹针织裙；灰茶美瞳、猫眼线、水光唇；奶油粉白纱幔气球舞台 |
| 方案 B | 768×1344 / 1.58 MB | 199.7 / 10 / 250 | 0.08% | 奶白竖罗纹针织裙 + 樱花粉泡泡袖、水滴镂空、珍珠扣与蝴蝶结；同主题舞台 |

> 画面指标对 8-bit 灰度直方图计算；`高光裁切` 为灰度 ≥254 的像素占比。数值用于说明曝光与高光控制，不等同于美学评分。

### 6.2 身份与造型质检结论

- **五官一致性（人工目检）**：A / B 两路在脸型、眉眼间距、眼型、鼻梁鼻头、唇形与整体辨识度上与原参考图一致；未出现明显换脸、五官错位或塑料假脸。
- **表情差异说明**：原参考图为单眼 wink 的俏皮表情；默认提示词明确要求「双眼直视镜头、羞涩甜美微笑」，因此 A / B 为睁眼状态。这是提示词驱动的表情重设，不属于五官变化；如需保留 wink 或特定表情，应在正向提示词中写明。
- **造型替换**：原图的学院风短上衣 / 百褶裙 / 过膝袜 / 白球鞋与深灰棚拍，被替换为两套针织裙造型与奶油粉白梦境舞台；妆面补齐灰茶色美瞳、猫眼眼线、卧蚕 / 鼻梁 / 鼻尖高光、眼下与鼻尖腮红、珊瑚蜜桃水光唇。
- **构图**：768×1344 竖版臀部以上近景，头顶与两侧留白收紧，脸部占画面比例充足；头顶、双肩未被错误裁切。
- **画面洁净度**：未见文字、Logo、水印或明显多余手指；A / B 手臂自然置于身后或体侧，手部未大面积入镜。
- **测试范围边界**：本次正式测试覆盖 **1 张身份参考图 × 2 套提示词 × 2 次独立运行**；未做多身份、多角度、批量随机 seed 的泛化测试，也未计算自动人脸相似度指标。身份一致性结论仅适用于本次测试样本，其他参考图仍需按 5.3 清单人工验收。

---

## 七、成果展示

**原始身份参考图 → 换装后方案 A / 方案 B（同 seed 双路输出）**

![原始参考图与换装后 A / B 对比](../assets/examples/character_ref_identity_swap/identity_swap_hero.jpg)

**脸部近景对比：同一张脸，不同妆容与造型**

![身份一致性脸部近景对比](../assets/examples/character_ref_identity_swap/identity_swap_face_compare.jpg)

| 方案 | 完整输出 | 造型要点 |
|---|---|---|
| 方案 A | ![方案 A](../assets/examples/character_ref_identity_swap/identity_swap_A.jpg) | 奶白蓬松毛绒短款露肩小披肩 + 蜜桃粉竖罗纹修身针织短裙、心形领、白蕾丝边、白色小蝴蝶结、腰侧金色猫铃铛 |
| 方案 B | ![方案 B](../assets/examples/character_ref_identity_swap/identity_swap_B.jpg) | 奶白竖罗纹修身针织短裙 + 浅樱花粉泡泡短袖、法式方领小水滴镂空、白蕾丝滚边、三颗珍珠扣、腰间细缎带蝴蝶结与金色猫铃铛 |

---

## 八、已知限制与常见问题

1. **不是 FaceID，不保证 100% 复刻**：这是 Qwen-Image 2.1 的参考条件生成；身份锁定依赖参考图清晰度、角度、提示词与 seed。参考图越清晰、越正面、脸部占比越大，一致性越稳。
2. **表情不随参考图硬锁**：原图的 wink、闭眼、遮挡等表情不会被单独锁定；如需特定表情，请写入正向提示词并在质检时确认。
3. **CFG=1 的负向文本不生效**：`negative_prompt` 仅作记录/对照；禁止项需写进正向提示词，或按需提高 CFG（可能改变风格，需自行测试）。
4. **同 seed 并非像素级锁定构图**：修改提示词会改变采样轨迹，构图与背景可能有差异；同 seed 主要用于让 A / B 两路在相同起点上对比。
5. **768×1344 为原生输出**：未内置 4K 超分；如需要更高分辨率，可在本工作流后自行接 RealESRGAN / SeedVR2 等超分链路，但需重新验收细节。
6. **提示词较长**：Qwen-Image 2.1 对细粒度中文描述响应较好；若同时塞入过多服装细节或相互冲突的光线，可能出现元素遗漏或互相污染，建议每路聚焦一套主造型。
7. **输出前缀与参考图**：默认 `LoadImage` 为 `identity_ref.png`，首次使用需把参考图放入 `ComfyUI/input/`；默认输出在 `output/character_refs/`。
8. **合规与隐私**：请使用拥有合法使用权的参考图与提示词；本地运行不上传图片，如后续要公开分享产出，请自行确认肖像与内容合规。

---

## 九、版本记录与文件清单

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.0 | 2026-12-29 | 首个正式版：15 节点 / 20 连线 / 4 分组；锁五官换装换景双方案；768×1344 / 40 步；公开实测与对比素材 |

**仓库文件**

- 工作流：[`workflows/qwen_character_ref_identity_swap_v1.0.json`](../workflows/qwen_character_ref_identity_swap_v1.0.json)
- 详细文档：[`docs/character-ref-identity-swap.md`](character-ref-identity-swap.md)（本页）
- 在线预览：[`docs/character-ref-identity-swap-v10-preview.html`](character-ref-identity-swap-v10-preview.html)
- 素材目录：[`assets/examples/character_ref_identity_swap/`](../assets/examples/character_ref_identity_swap)
  - `original_identity_ref.jpg`（720×1280 原始身份参考图）
  - `identity_swap_A.jpg` / `identity_swap_B.jpg`（768×1344 双方案产出）
  - `identity_swap_hero.jpg`（原始参考图 → 换装后对比）
  - `identity_swap_face_compare.jpg`（五官一致性脸部近景对比）
  - `identity_swap_v10_architecture.png`（工作流总览架构图）
  - `identity_swap_v10_workflow_map.png`（分组与节点连线图）
- 素材生成脚本：[`tools/build_identity_swap_v10_assets.py`](../tools/build_identity_swap_v10_assets.py)
- GitHub Release：[`character-ref-identity-swap-v1.0`](https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo/releases/tag/character-ref-identity-swap-v1.0)
