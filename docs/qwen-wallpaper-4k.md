# Qwen-Image 2.1 横版 4K 壁纸工作流 v1.7

> 返回项目主页：[README](../README.md) · 更新日志：[CHANGELOG](../CHANGELOG.md)

从一条中文提示词出发，用 Qwen-Image 2.1 直出 16:9 2K 底图，经自研节点 **壁纸通透校正（`WQ_TransparencyGrade`）**温和校正光影层与颜色层，再由 **Kandinsky ImageSR 2.0** 单步扩散模型以 **原生 1.5×** 直接超分到 **3840×2160 PNG**。不再把 2K 放大 4× 后再缩小，也不叠加高 alpha 锐化，避免细节被重采样平均或皮肤发硬。

<p align="center">
  <img src="../assets/examples/wallpaper_4k/hero_v1.7.jpg" alt="Qwen-Image 2.1 横版 4K 壁纸工作流 v1.7 成图：暮色海景公寓·黑色缎面裙" width="100%">
</p>

| 输入 | 输出 | 起稿尺寸 | 默认耗时口径 |
|---|---|---|---|
| 中文提示词（内置 1 组 v1.7 当前提示词 + 3 组 v1.3 参考提示词） | 3840×2160 PNG | 2560×1440（16:9） | RTX 5060 8GB：v1.7 全链约 234.4 秒 |

- 当前工作流：[`workflows/qwen_wallpaper_4k_v1.7.json`](../workflows/qwen_wallpaper_4k_v1.7.json)
- 上一稳定版：[`workflows/qwen_wallpaper_4k_v1.3.json`](../workflows/qwen_wallpaper_4k_v1.3.json)
- 已归档：[`v1.2`](../workflows/archive/qwen_wallpaper_4k_v1.2.json) · [`v1.1`](../workflows/archive/qwen_wallpaper_4k_v1.1.json) · [`v1.0`](../workflows/archive/qwen_wallpaper_4k_v1.0.json)
- 公开示例预览：[`assets/examples/wallpaper_4k`](../assets/examples/wallpaper_4k)
- 依赖环境：ComfyUI **0.50.0+**（需原生支持 `KandinskyImageSRScheduler`、`SplitImageToTileList`、`ImageMergeTileList`、`ColorTransfer`）

---

## 一、v1.7 改了什么

v1.3 的超分链路是 `RealESRGAN_x4plus 4× → 10240×5760 → Lanczos 缩回 3840×2160`。4× 放大产生的高频在约 2.67× 的缩小重采样中被平均，倍率与目标 1.5× 不匹配；通透校正是 LAB 亮度层融合，不能凭空生成细节。若再额外叠加高 alpha 锐化，容易把底图瑕疵和皮肤纹理一起放大，出现“指标高但发硬”，因此 v1.7 不采用强锐化后处理。

v1.7 改用 **Kandinsky ImageSR 2.0 INT8 ConvRot** 单步扩散超分：2K 底图先 bicubic 预放大 1.5×，再以 `scale 1.5 / creativity 6` 分块重建 4K，最后用 `ColorTransfer` 对齐输入色彩。模型侧直接输出 3840×2160，不再经历 4× 后再缩小。

| 环节 | v1.3（上一稳定） | v1.7（当前主推） |
|---|---|---|
| 2K 起稿 | Qwen-Image 2.1 · 2560×1440 · 40 步 · CFG 1 | 同左，seed 更新为 `2027010311` |
| 通透校正 | `WQ_TransparencyGrade` 0.55 / 0.55 | 同左，不抠图、无人物蒙版 |
| 超分 | RealESRGAN 4× → Lanczos 3840×2160 | **Kandinsky ImageSR 2.0 原生 1.5× → 3840×2160** |
| 超分模型 | `RealESRGAN_x4plus.safetensors` | `Kandinsky-ImageSR-2.0-INT8-ConvRot.safetensors` + `ae.safetensors` |
| 细节后处理 | 无 | `ColorTransfer`（wavelet / per_frame / 1.0） |
| 实测耗时 | 258.5s（案例 01） | 234.4s |
| 成图观感 | 通透干净，但 4K 细节增益有限 | 眼神光 / 睫毛 / 唇纹 / 发丝 / 皮肤毛孔 / 缎面织纹明显更清楚，肤质自然 |

**底图同步重写**：v1.7 案例改为蓝调暮色海景公寓客厅。人物双臂自然垂放裙侧，肩颈左右对称平展；左前方落地窗冷调漫射主光均匀照亮面部、颈侧与双肩，右侧暖灯与浅色墙面反射补光托亮右肩与锁骨；负向追加锁骨凹陷、锁骨阴影、肩部凹陷、肩颈不对称、手臂扭转、缺手 / 手指融合等约束。底图阶段先把锁骨与手部结构做干净，避免超分放大先天瑕疵。

**为什么保留 2K 底图**：1080p 像素比 2K 少约 44%，脸、锁骨、双手的真实信息更少，超分会更依赖模型补造，AI 感风险更高。v1.7 保留 2K 底图并只做 1.5× 原生超分，倍率与目标尺寸匹配。

---

## 二、处理链路

```mermaid
flowchart LR
    A[UNET / CLIP / VAE 加载] --> B[TextEncodeQwenImage21<br/>中文提示词 / 分辨率 1024]
    B --> C[EmptyLatentImage<br/>2560×1440 · batch 1]
    C --> D[KSampler<br/>40 步 · CFG 1 · euler · simple]
    D --> E[VAEDecode 2K 位图]
    E --> F[SplitImageWithAlpha<br/>分离 RGB]
    F --> G[WQ_TransparencyGrade<br/>通透校正 0.55 / 0.55]
    G --> H[SaveImage 2K 底图<br/>质检对照]
    G --> I[ImageScaleBy<br/>bicubic 1.5× → 3840×2160]
    I --> J[SplitImageToTileList<br/>1024×1024 / overlap 256]
    J --> K[VAEEncode<br/>FLUX ae VAE]
    K --> L[KandinskyImageSRScheduler<br/>scale 1.5 / creativity 6]
    L --> M[SamplerCustomAdvanced<br/>euler + ConditioningEmpty + BasicGuider + DisableNoise]
    M --> N[VAEDecode → ImageMergeTileList<br/>3840×2160 / overlap 256]
    N --> O[ColorTransfer<br/>wavelet / per_frame / 1.0]
    O --> P[SaveImage 4K PNG]
```

| 分区 | 节点 | 作用 |
|---|---|---|
| ① 模型加载 | 节点 1–3 `UNETLoader` / `CLIPLoader` / `VAELoader` | 加载 Qwen-Image 2.1 int8、Qwen3VL 8B int8、Qwen2.1 VAE |
| ② 文生图 2K | 节点 4–7 `TextEncodeQwenImage21` → `EmptyLatentImage` → `KSampler` → `VAEDecode` | 2560×1440 起稿，40 步、CFG 1、`euler` + `simple` |
| ③ 通透校正与 2K 保存 | 节点 17–18、34 `SplitImageWithAlpha` → `WQ_TransparencyGrade` → `SaveImage` | 分离 RGB；校正光影层与颜色层；保存 2K 底图供质检对照 |
| ④ Kandinsky 1.5× 超分 | 节点 20–31 | bicubic 预放大 1.5× → 切块 1024 / overlap 256 → VAE 编码 → 单步 diffusion 超分 → VAE 解码 |
| ⑤ 合并、色彩对齐与保存 | 节点 32–33、12 `ImageMergeTileList` → `ColorTransfer` → `SaveImage` | 合并为 3840×2160；以 1.5× bicubic 输入为参考对齐色彩；保存 4K PNG |
| ⑥ 说明与案例提示词 | 节点 13–16 `MarkdownNote` | 流程说明 + v1.7 案例与 v1.3 旧案例提示词 |

---

## 三、关键参数与实测

### 3.1 默认参数

| 阶段 | 参数 | 默认值 |
|---|---|---|
| 2K 文生图 | 尺寸 / 步数 / CFG / 采样器 / 调度器 / seed | 2560×1440 / 40 / 1.0 / `euler` / `simple` / `2027010311` |
| 通透校正 | `tone_strength` / `cast_strength` / `soft_fill` / `protect_skin` | 0.55 / 0.55 / 0 / `true` |
| 预放大 | `ImageScaleBy` | `bicubic` · 1.5× → 3840×2160 |
| 分块 | `SplitImageToTileList` / `ImageMergeTileList` | 1024×1024 / overlap 256；合并 3840×2160 |
| Kandinsky | UNet / VAE | `Kandinsky-ImageSR-2.0-INT8-ConvRot.safetensors` / `ae.safetensors` |
| Kandinsky | `scale` / `creativity` / sampler | 1.5 / 6 / `euler` |
| 色彩对齐 | `ColorTransfer` | `wavelet` / `per_frame` / 1.0（参考为 1.5× bicubic 输入） |

### 3.2 固定底图 A/B（Kandinsky 参数选择）

同一张 2K 底图、同一台 RTX 5060 8GB，仅改变超分参数：

| 配置 | 耗时 | 拉普拉斯 / 2K Lanczos 基线 | 观感结论 |
|---|---:|---:|---|
| 1.5× / creativity 4 | 33.1s | 4.79× | 自然、较 2K 明显清楚，略保守 |
| **1.5× / creativity 6** | **33.1s** | **8.37×** | 细节明显、发丝 / 眼神 / 皮肤微纹理自然，选定 |
| 1.5× / creativity 8 | 30.1s | 13.75× | 肩颈 / 锁骨纹理开始发硬，脑补感上升，不采用 |
| 2.0× / creativity 4 → Lanczos 缩 4K | 51.1s | 4.91× | 与 1.5× c4 接近且更慢，不采用 |

> 拉普拉斯不是越高越好。creativity 0–4 更忠实，5–6 是细节与脑补的平衡区，7–8 容易发硬；必须结合 100% 肤质与结构检查。

### 3.3 v1.7 正式全流程实测

RTX 5060 8GB，单任务运行，全流程一次成功，总耗时 **234.4s（3m54s）**：

| 输出 | 文件 | 尺寸 |
|---|---|---|
| 4K 成片 | `Qwen2.1壁纸_16x9_4K_v1.7_00001_.png` | 3840×2160 |
| 2K 底图 | `Qwen2.1壁纸_16x9_2K_v1.7_base_00001_.png` | 2560×1440 |

以同一 2K 底图 Lanczos 放到 4K 为基线：

| 指标 | 2K Lanczos 基线 | v1.7 Kandinsky 1.5× c6 | 倍数 |
|---|---:|---:|---:|
| 拉普拉斯方差 | 14.652 | 117.607 | **8.027×** |
| 平均梯度 | 8.4645 | 12.5477 | **1.482×** |
| 高通 std | 2.0686 | 3.5474 | **1.715×** |
| ≥250 高光溢出 | 0.0% | 0.0005% | 无新增溢出 |

### 3.4 100% 分区质检

左为 2K Lanczos 4K，右为 v1.7 Kandinsky 4K；全部为 100% 裁剪对照。

**面部 / 眼部**

![v1.7 面部 100% 对照](../assets/examples/wallpaper_4k/wallpaper_v1.7_cmp_face.jpg)

**右锁骨 / 肩颈**

![v1.7 右锁骨 100% 对照](../assets/examples/wallpaper_4k/wallpaper_v1.7_cmp_clavicle.jpg)

**胸线 / 黑色缎面**

![v1.7 胸线与缎面 100% 对照](../assets/examples/wallpaper_4k/wallpaper_v1.7_cmp_chest.jpg)

- **面部 / 眼部**：眼神光、虹膜纹理、睫毛、唇纹、眉毛明显更清楚；皮肤毛孔与细绒毛增强，无脆硬颗粒或塑料感。
- **右锁骨 / 肩颈**：底图无凹痕，4K 锁骨平缓干净，无瑕疵放大；肩头暖反射自然。
- **发丝**：飞丝更清晰，边缘无白边光晕。
- **胸线 / 黑缎**：细肩带对称、胸型饱满；缎面细织纹与褶皱更清楚，暗部未压死。
- **双手**：五指、指甲、关节自然，无多指 / 断指 / 融合。
- **环境**：海面、城市灯火与暖灯保持柔和虚化，无过度锐化或结构改变。

---

## 四、安装与模型

| 组件 | 文件 | 类型 | 放置目录 |
|---|---|---|---|
| 扩散模型 UNet | `qwen_image_2.1_int8_convrot.safetensors` | Qwen-Image 2.1 int8 | `models/diffusion_models` |
| 文本编码器 CLIP | `qwen3vl_8b_int8_convrot.safetensors` | Qwen3VL 8B int8 | `models/text_encoders` |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | bf16 | `models/vae` |
| 超分模型 | `Kandinsky-ImageSR-2.0-INT8-ConvRot.safetensors` | Kandinsky ImageSR 2.0 INT8 | `models/diffusion_models` |
| 超分 VAE | `ae.safetensors` | FLUX VAE | `models/vae` |

- **自定义节点**：需安装主仓库节点包（含 `nodes/wallpaper_tone.py` 的 `WQ_TransparencyGrade`），并重启 ComfyUI。安装方式：

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo.git ComfyUI-MiniMaxH3-LongVideo
# 重启 ComfyUI 后自动加载壁纸通透校正节点
```

- 其余节点均为 ComfyUI **0.50.0+** 原生节点；不需要 RealESRGAN，也不需要 MediaPipe 人物分割模型。
- 若 ComfyUI 版本较旧、缺少 `KandinskyImageSRScheduler` / `SplitImageToTileList` / `ImageMergeTileList` / `ColorTransfer`，请先升级 ComfyUI 到 0.50.0 或更高版本。
- 模型文件请从官方或合规渠道获取，按上表目录规范放置。

---

## 五、使用步骤与调参

1. 把 [`workflows/qwen_wallpaper_4k_v1.7.json`](../workflows/qwen_wallpaper_4k_v1.7.json) 拖入 ComfyUI 画布；
2. 默认已选中 v1.7 案例（提示词、seed `2027010311` 已填好），可直接 Queue；
3. 运行完成后在 ComfyUI `output/` 查看 3840×2160 4K PNG 与 2560×1440 2K 底图；
4. 需要重跑旧案例：从画布下方 `旧案例（v1.3 参考）` 备注复制对应提示词到节点 4，并按备注修改节点 6 的 seed；v1.7 仍走 Kandinsky 1.5× 超分，若需完全复现 v1.3 效果请直接使用 v1.3 工作流。

### 调参速查

| 现象 | 调整 |
|---|---|
| 超分后细节仍偏保守 | `KandinskyImageSRScheduler.creativity` 从 6 试到 7（先看 100% 皮肤与锁骨，发硬即回退） |
| 皮肤出现硬颗粒 / 脑补纹理 | 把 `creativity` 降到 5 或 4；不要额外叠加锐化 |
| 肩颈 / 锁骨出现凹陷或深阴影 | 先改底图提示词与 seed，确认 2K 底图干净后再超分；超分不会修复底图瑕疵 |
| 手部结构异常 | 在 2K 阶段重抽；必要时改姿势为双手不在画面内或自然垂放 |
| 画面发灰、暗部不够沉 | 保持节点 18 默认 `tone_strength 0.55`；逆光可少量加 `soft_fill 0.15~0.3` |
| 高光偏黄 / 暗部偏绿 | 保持节点 18 默认 `cast_strength 0.55`，或提高到 0.65（上限内温和校正） |
| 肤色被调冷 / 发紫 | 确认 `protect_skin true`；必要时把 `cast_strength` 降到 0.35 或设 0 |
| 运行 OOM | 8GB 显存单任务运行，关闭其他占显存任务；保持 2K 起稿，不要同时跑视频工作流 |
| 打开工作流提示缺少节点 | 更新主仓库节点包并升级 ComfyUI 到 0.50.0+，重启后确认 `WQ_TransparencyGrade` 与 Kandinsky 原生节点已加载 |

---

## 六、实测与已知限制

- **结构**：29 节点 / 27 连线 / 5 分组；节点与分组按画布网格排布，无重叠。
- **v1.7 实测**：RTX 5060 8GB 全流程 234.4s；4K 输出 3840×2160 PNG（约 10.2 MB），2K 底图 2560×1440。
- **质量**：相对 2K Lanczos 基线，拉普拉斯 8.027×、梯度 1.482×、高通 1.715×；100% 面部 / 锁骨 / 胸线 / 双手 / 发丝 / 环境质检通过。
- **适用**：16:9 横版写实人像壁纸；也可用于同类静帧 2K→4K 超分。
- **已知限制**：
  - 本次仅验证 1 组提示词 × 1 个 seed × 1 次完整流程；批量 seed 与多画幅模板仍属路线图。
  - 扩散超分对光滑皮肤仍有轻微脑补风险；`creativity` 建议不超过 6，并逐张做 100% 肤质与锁骨检查。
  - 旧 v1.3 案例 02/03 的画面为 v1.2/v1.3 历史示例，v1.7 默认链路使用 Kandinsky 1.5×，未对其重新出图。
  - 未对 RealESRGAN_x2plus 做完整本地对照；本次选型基于官方模板、社区反馈与实际 A/B。
  - 8GB 显存建议单任务运行；若同时运行视频工作流可能 OOM。
  - 提示词包含成年角色设定与日常穿搭；请自行确保使用场景合规，仅生成合法授权内容。

---

## 七、v1.7 完整提示词（案例：暮色海景公寓）

<details>
<summary><b>点击展开：正向提示词与负向提示词全文</b></summary>

**正向提示词**

```text
一张 16:9 横版 4K 电影感写实人像壁纸，七分身构图；人物位于画面右侧约 40% 区域，左侧留出大面积落地窗暮色海景与天空负空间。18 岁成年东亚少女站在傍晚蓝调时刻的高层海景公寓客厅落地窗前，身体侧向画面左侧约 30°，肩线舒展开阔并自然转向镜头，头轻轻回转向镜头，双眼安静直视镜头，眼神清澈有光，嘴角带着松弛克制的极浅微笑，像被朋友随手抓拍到的一瞬，不刻意摆拍，气质清冷自信、带一点都市夜归的慵懒感。她有一张清冷柔和的鹅蛋脸：细长杏眼、自然野生眉、小巧挺直鼻梁、饱满唇形、淡玫瑰裸色唇釉；乌黑长直发自然披散，一侧发丝别在耳后，几缕细碎发被窗缝微风轻轻吹起，发丝边缘有干净冷暖轮廓光。冷白肌肤通透有血色，水润紧致有胶原蛋白感；真实人像抓拍而非商业精修：五官保留自然轻微不对称，鼻梁与左脸颊有几颗极淡的小痣，面颊有轻微自然血色与肤色不均，唇纹清晰，皮肤保留细小毛孔、细软绒毛和极轻的纹理起伏，眼下有很淡的自然卧蚕与细纹，整体半哑光柔雾底、T 区与额头干爽不油亮，低磨皮未精修，绝无美颜滤镜与塑料感，脸颈肩胸与手臂肤色统一。肩颈线条修长舒展，左右肩对称平展，锁骨平缓自然、肩头与锁骨窝受柔和漫射光照亮，没有凹陷、没有深色阴影或多余折痕；超模身材比例，约八头身，肩线平展，腰肢纤细，胸部饱满圆润挺拔，臀部线条流畅；站姿自然舒展，双腿并排站直、不交叉不交叠，骨盆略向一侧轻顶形成自然 S 曲线，画面下缘裁切在大腿中段、膝盖以下不在画面内。双臂自然垂放在身体两侧、手肘微弯，双手自然放松轻贴裙侧；左右手各一只、五指清楚、互不遮挡；手臂线条纤细流畅，不遮住胸口与腰线。她身穿黑色真丝缎面深 V 吊带修身长裙：左右两条细肩带对称落在双肩、不滑落；深 V 领口开到胸下，胸下立体收腰剪裁与内置半杯束胸托出饱满圆润挺拔的胸型与清晰乳沟，腰部收紧，裙身贴合腰臀曲线自然垂落；缎面高光柔和流动、黑色沉实不发灰。场景是蓝调时刻的高层海景公寓客厅：右侧整面落地窗外是深蓝海面、远处海湾城市的细小灯火与暮色云层；室内右侧一盏暖色落地灯发出柔和琥珀光，地面与玻璃有极淡反光，背景浅景深自然虚化、简洁不杂乱。光影：主光为左前方落地窗透入的柔和暮色天光，中性偏冷、大面积漫反射，均匀照亮面部、颈侧、双肩与锁骨，肩颈转折处保留浅而柔和的立体感；右侧暖色落地灯与室内浅色墙面形成温暖反射补光，轻轻托亮画面右侧肩头与锁骨，不给皮肤染黄；前方极弱中性补光，暗部保留层次；整体略暗调、人物与真实室内环境融为一体，不把脸打平、不像棚拍打光；高光清透克制不过曝，背景海面干净偏蓝灰、暖灯高光干净偏琥珀，肤色冷白通透不灰不青。真实相机定焦手持抓拍，50mm f/2.0、距离约 2.2 米、平视略高约 3°，焦平面在眼睛，背景自然奶油虚化；发丝清晰有自然飞丝与轻微毛躁，真实肤质与面料纹理清楚，自然传感器噪点与极细微 35mm 胶片颗粒，轻微自然暗角；不是商业棚拍、不是美颜滤镜、非塑料肤、非蜡像、非3D渲染、非CG、非油画、非过度锐化；画面中只出现这一位女性，无文字无水印。
```

**负向提示词（CFG=1 时以正向护栏为主，负向仅作兼容保留）**

```text
worst quality, low quality, blurry, deformed, bad anatomy, bad hands, extra fingers, missing fingers, extra arms, extra limbs, extra people, watermark, text, logo, signature, border, frame, anime, cartoon, illustration, 3d render, cg, plastic skin, wax skin, doll face, over-retouched, over-smoothed, over-sharpened, oversaturated, blown highlights, crushed shadows, flat lighting, hazy, milky highlights, yellow cast, green cast, dull eyes, blank expression, stiff pose, crossed legs, bare feet, single shoulder strap, slip strap, flat chest, small chest, covered chest, bulky clothing, robe covering chest, mature woman, aged skin, wrinkles, eye bags, tanned skin, beauty filter, airbrushed, perfectly symmetrical face, studio lighting, over-polished, mannequin, waxy skin, synthetic texture, smooth plastic skin, clavicle hollow, sunken collarbone, clavicle shadow, shoulder indentation, deformed clavicle, asymmetrical shoulders, neck strain, harsh shadow on chest, anatomical anomaly, twisted arm, missing hand, fused fingers
```

</details>

---

## 八、版本与许可

- 当前版本：**v1.7**
- 版本摘要：Qwen-Image 2.1 2K 底图重写（肩颈均匀受光 + 双臂自然垂放 + 右肩暖灯反射补光）+ `WQ_TransparencyGrade` 通透校正 + **Kandinsky ImageSR 2.0 INT8 原生 1.5× / creativity 6** 分块单步扩散超分 + `ColorTransfer` 色彩对齐，直接输出 3840×2160。
- 上一稳定版：**v1.3**（[`workflows/qwen_wallpaper_4k_v1.3.json`](../workflows/qwen_wallpaper_4k_v1.3.json)）
- 已归档：**v1.2**（[`workflows/archive/qwen_wallpaper_4k_v1.2.json`](../workflows/archive/qwen_wallpaper_4k_v1.2.json)）、**v1.1**（[`workflows/archive/qwen_wallpaper_4k_v1.1.json`](../workflows/archive/qwen_wallpaper_4k_v1.1.json)）、**v1.0**（[`workflows/archive/qwen_wallpaper_4k_v1.0.json`](../workflows/archive/qwen_wallpaper_4k_v1.0.json)）
- 许可：MIT（与主仓库一致）。

---

<details>
<summary><b>历史版本 v1.3 文档（原文保留，链接随归档更新）</b></summary>

### Qwen-Image 2.1 横版 4K 壁纸工作流 v1.3

> 返回项目主页：[README](../README.md)

从一条中文提示词出发，用 Qwen-Image 2.1 直出 16:9 2K 底图，经自研节点 **壁纸通透校正（`WQ_TransparencyGrade`）**温和校正光影层与颜色层，再由 RealESRGAN 4× 细节超分 + Lanczos 缩到 **3840×2160 PNG**。不做人物分割、不抠图、不做全图平均亮度压暗，避免发丝/肩部光圈；默认参数已在本机 8GB 显存实测跑通。

<p align="center">
  <img src="../assets/examples/wallpaper_4k/hero.jpg" alt="Qwen-Image 2.1 横版 4K 壁纸工作流 v1.3 案例 01：蓝调露台·夜色通透" width="100%">
</p>

| 输入 | 输出 | 起稿尺寸 | 默认耗时口径 |
|---|---|---|---|
| 中文提示词（工作流内置 3 个完整案例） | 3840×2160 PNG | 2560×1440（16:9） | RTX 5060 8GB：案例 01 全链约 258.5 秒 |

- 当前工作流：[`workflows/qwen_wallpaper_4k_v1.3.json`](../workflows/qwen_wallpaper_4k_v1.3.json)
- 上一稳定版：[`workflows/qwen_wallpaper_4k_v1.2.json`](../workflows/archive/qwen_wallpaper_4k_v1.2.json)
- 已归档（不推荐）：[`v1.1`](../workflows/archive/qwen_wallpaper_4k_v1.1.json)、[`v1.0`](../workflows/archive/qwen_wallpaper_4k_v1.0.json)
- 本地 ComfyUI 文件名：`Qwen2.1壁纸_16x9_2K到4K全流程_v1.3.json`
- 公开示例预览：[`assets/examples/wallpaper_4k`](../assets/examples/wallpaper_4k)

---

#### 一、v1.3 改了什么

v1.2 用模型直出解决了 v1.1 的发丝/肩部光圈，但高光偏黄、暗部偏绿和灰雾只能靠提示词约束。v1.3 在 **2K 出图后、4K 超分前**加入自适应通透校正节点：不抠图、不做人物蒙版，按画面亮度分位数与中性色偏移做温和校正，把「照片通透法」同时写进提示词和像素处理链路。

| 检查项 | v1.1 局部测光（已归档） | v1.2 模型直出 | v1.3 通透校正 |
|---|---|---|---|
| 人物边界 | 256×256 分割 + 扩边/羽化，发丝/肩部有光圈 | 不抠图、无蒙版 | 不抠图、无蒙版 |
| 明暗/色彩 | 局部平均亮度压暗背景 | 仅提示词控光 | 分位数补黑白场 + 中性高光去黄 / 暗部去绿 |
| 额外依赖 | Easy-Use / KJNodes / MediaPipe | 无 | 主仓库节点包（`WQ_TransparencyGrade`） |
| 默认案例 | 清晨海岸 | 清晨海岸 | 蓝调露台·夜色通透 |

**节点 18 · `WQ_TransparencyGrade` 的约束**

- **光影层**：最长边抽样到 ≤512px，按亮度分位数判断黑白两端缺失与灰雾程度；黑场起点最多前移 0.05，白场起点最多后移 0.035 且不超过 0.995，避免死黑死白；`tone_strength` 默认 0.55。
- **颜色层**：只统计低彩度中性像素（chroma ≤0.06 权重 1，≥0.16 归零），`protect_skin` 默认开启并排除肤色；中性高光偏黄时加蓝（上限 0.035），中性暗部偏绿时减绿（上限 0.03）；`cast_strength` 默认 0.55。
- **可选柔光补光**：`soft_fill` 默认 0 关闭（对应邪修柔光补光），仅在逆光/大光比时可试 0.15~0.3；明亮低反差图不建议开启。
- **提示词层**：同步写入「光影层黑白分明 + 颜色层纯净无杂色」，以及低磨皮、保留毛孔与细软绒毛的真人感约束。

---

#### 二、处理链路

```mermaid
flowchart LR
    A[UNET / CLIP / VAE 加载] --> B[TextEncodeQwenImage21<br/>中文提示词 / 分辨率 1024]
    B --> C[EmptyLatentImage<br/>2560×1440 · batch 1]
    C --> D[KSampler<br/>40 步 · CFG 1 · euler · simple]
    D --> E[VAEDecode 2K 位图]
    E --> F[SplitImageWithAlpha<br/>分离 RGB]
    F --> G[WQ_TransparencyGrade<br/>通透校正 · 0.55 / 0.55]
    G --> H[RealESRGAN_x4plus 4×]
    H --> I[ImageScale Lanczos<br/>3840×2160]
    I --> J[SaveImage<br/>4K PNG]
```

| 分区 | 节点 | 作用 |
|---|---|---|
| ① 模型加载 | 节点 1–3 `UNETLoader` / `CLIPLoader` / `VAELoader` | 加载 Qwen-Image 2.1 int8、Qwen3VL 8B int8、Qwen2.1 VAE |
| ② 文生图 2K | 节点 4–7 `TextEncodeQwenImage21` → `EmptyLatentImage` → `KSampler` → `VAEDecode` | 2560×1440 起稿，40 步、CFG 1、`euler` + `simple` |
| ③ 通透校正 | 节点 17–18 `SplitImageWithAlpha` → `WQ_TransparencyGrade` | 分离 RGB；按亮度分位数补黑白场，清理中性高光偏黄/暗部偏绿 |
| ④ 4K 超分与保存 | 节点 9–12 `UpscaleModelLoader` → `ImageUpscaleWithModel` → `ImageScale` → `SaveImage` | RealESRGAN 4× → Lanczos 3840×2160 → 保存 4K PNG |
| ⑤ 说明与案例提示词库 | 节点 13–16 `MarkdownNote` | 流程说明 + 3 条完整正向提示词（案例 01/02/03） |

---

#### 三、三张案例与完整提示词

案例 01 为 v1.3 实测成图；案例 02/03 继承 v1.2 提示词与 seed，**本版未重新出图复测**，如需验证可按同参数运行。

| 案例 | seed | 明暗处理 | 预览 |
|---|---:|---|---|
| 01 蓝调露台·夜色通透（v1.3 测试） | `2026122661` | 通透校正 0.55 / 0.55 / soft_fill 0 | ![01](../assets/examples/wallpaper_4k/01_terrace_night.jpg) |
| 02 未来科幻·蓝调海上都市（v1.2 出图） | `2026122652` | 继承提示词，v1.3 可设节点 18 为 0 关闭 | ![02](../assets/examples/wallpaper_4k/02_city.jpg) |
| 03 夕阳草地·金毛幼犬（v1.2 出图） | `2026122653` | 继承提示词，v1.3 可设节点 18 为 0 关闭 | ![03](../assets/examples/wallpaper_4k/03_puppy.jpg) |

##### 案例 01 蓝调露台·夜色通透

- seed：`2026122661`
- 明暗处理：节点 18 通透校正 `tone_strength 0.55 / cast_strength 0.55 / soft_fill 0 / protect_skin true`

```text
一张 16:9 横版 4K 电影感写实人像壁纸，近景半身构图，人物位于画面右侧三分之二，左侧留出深蓝城市夜色虚化留白。18 岁成年东亚女性侧身站在雨后高层天台露台的玻璃栏杆旁，上身在画面中占约 58% 高度，画框下缘裁切在腰胯位置，双手自然垂落在画框外、不露出手指与脚部；身体微侧，肩线转向镜头，头轻轻转向画面左侧，望向远处城市灯火，不看镜头，像被朋友随手抓拍到的一瞬。镜头 85mm f/1.8、距离约 1.8 米、平视略低约 2°。她有一张清冷又柔和的鹅蛋脸：细长杏眼、自然野生眉、小巧挺直鼻梁、唇形饱满，低饱和豆沙红唇；乌黑长直发自然披散，发尾与脸侧几缕碎发被夜风轻轻吹起，发丝边缘有干净的冷暖轮廓光；冷白肌肤在蓝调环境光下仍有健康血色，不灰不青，水润紧致有胶原蛋白感，保留细小毛孔、细软绒毛与轻微自然肤色不均，低磨皮未精修，肩颈、锁骨与手臂肤色统一。她身材火辣、曲线饱满：腰肢纤细，胸部丰满挺拔，肩颈线条舒展，侧身轮廓清晰。她身穿黑色缎面深 V 吊带长裙，修身剪裁勾勒饱满曲线与纤细腰线，缎面在冷暖光下呈现干净高光与沉实深黑褶皱；肩上松松搭一件黑色薄纱衬衫，衣襟敞开、衣角被夜风吹起，材质轻盈有层次。她嘴角微微上扬，眼神安静有光，神态松弛自信，不刻意摆拍。场景是蓝调时刻的高层天台露台，刚下过雨，玻璃栏杆与地面有细碎水光；远处城市天际线与高楼窗灯虚化成干净的青蓝夜色和少量暖琥珀色光斑，背景大面积深蓝暗调、简洁不杂乱。主光是天空落下的冷蓝环境光，左后方一盏暖琥珀色露台灯勾出肩线与发丝轮廓，前方用柔和中性反光板轻托面部阴影，面部与黑色缎面层次清晰。照片通透感：先保住光影层黑白分明——深黑沉实干净、不死黑不糊成灰，亮部清透克制、不过曝不泛白，整体暗调但明暗层次分明；再保住颜色层纯净无杂色——蓝色阴影干净偏青蓝、不混绿，暖灯高光干净偏琥珀、不泛黄，中性高光保持中性，肤色红润通透不发灰不发脏；曝光克制，不靠拉高曝光制造通透。真实摄影，candid 纪实抓拍感，自然定焦虚化与轻微暗角，自然传感器噪点与细腻胶片颗粒，非塑料肤、非蜡像、非3D渲染、非过度锐化；画面中只出现这一位女性与天台城市夜景。
```

##### 案例 02 未来科幻·蓝调海上都市

- seed：`2026122652`
- 说明：继承 v1.2 提示词；v1.3 默认节点 18 可设 0 关闭后再试

```text
一张 16:9 横版 4K 电影感科幻概念设计壁纸，未来 2180 年的海上超级都市全景，蓝调时刻的高空俯拍广角构图，镜头 24mm、f/8。画面中央与右侧是层叠起伏的弧形玻璃摩天楼、生态穹顶、空中花园栈桥与环形观景塔，高架磁悬浮列车穿过楼群，几架流线型飞行器拖着柔和光尾划过天空；城市窗灯、航道灯与抽象全息光牌点缀其间，光牌上没有任何可读文字；海面占画面下三分之一，倒映着城市霓虹与航道灯，海浪纹理细腻；远处海平线留着一抹橙粉色晚霞和薄雾，天空从深青蓝渐变到暖金。深青蓝与琥珀金电影感配色，层次分明，整体中低调、暗部约五成但建筑、海面和雾气细节清晰可辨，高光克制不过曝，不是纯黑背景。精细科幻建筑概念艺术，真实光学镜头质感，薄雾空气感，无人物，无车辆主体，无文字、无 Logo、无水印。
```

##### 案例 03 夕阳草地·金毛幼犬

- seed：`2026122653`
- 说明：继承 v1.2 提示词，实测前爪姿态存在采样波动；v1.3 默认节点 18 可设 0 关闭后再试

```text
一张 16:9 横版 4K 电影感宠物写真壁纸，黄昏逆光草地上的抓拍，低机位平视，镜头 85mm f/2.0。画面中只有一只毛茸茸的金毛幼犬，位于画面偏右侧，占画面约一半高度，正朝镜头欢快奔跑，四爪腾空，耳朵向后飞起，尾巴扬起，嘴角上扬张开、露出粉色小舌头，眼睛圆亮有神，神态开心、有活力、治愈可爱。幼犬的毛发根根分明、蓬松柔软，逆光在绒毛边缘勾出金色轮廓光。背景是浅景深虚化的金色夕阳光斑、野花、远处深绿色树林和一片暖橙色天空，草地细节真实自然。整体暖金与深绿色调，曝光克制、不刺眼，暗部保留草地与毛发纹理，高光柔和不过曝。真实宠物摄影，自然传感器噪点与细腻胶片颗粒，画面中只有这只幼犬，无人物，无文字、无 Logo、无水印。
```

---

#### 四、明暗、通透与曝光怎么处理

v1.3 只做**温和自适应校正**，不做人物分割，不做全图平均亮度压暗。

- **优先在提示词里控光**：写明主光方向、软硬、曝光倾向与高光/暗部要求，例如「深黑沉实干净、亮部清透克制」「曝光克制，不靠拉高曝光制造通透」。
- **节点 18 默认即可**：`tone_strength 0.55 / cast_strength 0.55 / soft_fill 0 / protect_skin true`；觉得校正过强可降为 0.35~0.45，或把某一项设 0 单独关闭。
- **柔光补光谨慎开**：只在逆光/大光比时试 `soft_fill 0.15~0.3`；正常光比保持 0，避免画面发灰。
- **不要把节点当作万能调色**：需要大幅改明暗时，优先改提示词或换 seed；节点只负责温和补黑白场与中性色偏清理。

---

#### 五、安装与模型

| 组件 | 文件 | 类型 |
|---|---|---|
| 扩散模型 UNet | `qwen_image_2.1_int8_convrot.safetensors` | Qwen-Image 2.1 int8 |
| 文本编码器 CLIP | `qwen3vl_8b_int8_convrot.safetensors` | Qwen3VL 8B int8 |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | bf16 |
| 超分模型 | `RealESRGAN_x4plus.safetensors` | RealESRGAN 4× |

- **自定义节点**：需安装主仓库节点包（含 `nodes/wallpaper_tone.py` 的 `WQ_TransparencyGrade`），并重启 ComfyUI。安装方式：

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/IronManVincent/comfyui-minimax-h3-r2v-longvideo.git ComfyUI-MiniMaxH3-LongVideo
### 重启 ComfyUI 后自动加载壁纸通透校正节点
```

- 若未更新主仓库节点包，打开工作流会提示节点 18 `WQ_TransparencyGrade` 缺失。
- 其余节点均为 ComfyUI 原生节点；不需要 MediaPipe 人物分割模型。
- 模型文件请从官方或合规渠道获取，按 ComfyUI 目录规范放入 `models/diffusion_models`、`models/text_encoders`、`models/vae`、`models/upscale_models`。

---

#### 六、使用步骤

1. 把 [`workflows/qwen_wallpaper_4k_v1.3.json`](../workflows/qwen_wallpaper_4k_v1.3.json) 拖入 ComfyUI 画布；
2. 默认已选中案例 01（提示词、seed `2026122661` 已填好），可直接 Queue；
3. 换案例：从画布下方「案例提示词库」整段复制对应提示词到节点 4，把节点 6 的 seed 改成该案例 seed；
4. 按需调整节点 18 的 `tone_strength` / `cast_strength` / `soft_fill`，或设 0 关闭；
5. 运行完成后在 ComfyUI `output/` 查看 3840×2160 PNG。

##### 调参速查

| 现象 | 调整 |
|---|---|
| 画面发灰、暗部不够沉 | 保持节点 18 默认 `tone_strength 0.55`；逆光可少量加 `soft_fill 0.15~0.3` |
| 高光偏黄 / 暗部偏绿 | 保持节点 18 默认 `cast_strength 0.55`，或提高至 0.65（上限内温和校正） |
| 人物肤色被调冷/发紫 | 确认 `protect_skin true`；仍不满意可把 `cast_strength` 降为 0.35 或设 0 |
| 画面太亮/太暗 | 在提示词里写明曝光倾向与主光/暗部要求，或换 seed；不要靠节点大幅拉曝光 |
| 角色/动物数量不对 | 正向词里把数量写死（“画面中只有一位/一只”），并补“无额外主体”；换 seed 再试 |
| 手脚/动作崩 | 用近景半身、画框裁掉手或脚，或少写复杂肢体动作 |
| 画面文字乱码 | 直接写“没有任何可读文字、无文字、无 Logo、无水印”，不要只靠负向提示 |
| 4K 细节不够 | 确认 `RealESRGAN_x4plus` 已加载且 `ImageScale` 为 `lanczos` 3840×2160；可先提高 2K 阶段步数再比较 |
| 运行 OOM | 8GB 显存单任务运行，关闭其他占显存任务；降低 2K 起稿分辨率或步数 |
| 打开工作流提示缺少节点 18 | 更新主仓库节点包并重启 ComfyUI，确认 `WQ_TransparencyGrade` 已加载 |

---

#### 七、实测与已知限制

- **结构**：17 节点 / 13 连线 / 5 分区；节点与分组全部对齐 20px 网格，分组间距 ≥120px，无节点或分组重叠。
- **案例 01 全链实测（RTX 5060 8GB）**：约 **258.5 秒**完成 2K 生成 → 通透校正 → 4K 超分，输出 `Qwen2.1壁纸_16x9_4K_v1.3_00001_.png`，3840×2160 PNG（7.34 MB）。
- **通透质检（案例 01）**：低端裁剪 1.28%、高端裁剪 0.075%；面部平均亮度 0.404（8-bit 约 103/255）；中性暗部偏绿 -0.0032（无偏绿）、中性高光偏黄 +0.0271（温和去黄后）；发丝/肩部无光圈，皮肤纹理与细软绒毛可见，无文字水印。
- **已知小备注**：案例 01 双手落在画面底边被裁切，仅见部分手背/手指，无多指畸形；底部在桌面端常被任务栏遮挡。
- **案例 02/03**：本版继承 v1.2 提示词与预览图，未在 v1.3 链路重新出图；需要时可由用户按同参数自行验证。
- CFG=1 时负向提示基本不起作用，因此**画质护栏必须写进正向提示词**；工作流虽保留负向输入，但不要依赖它兜底。
- **v1.1 归档原因**：MediaPipe 分割输入仅 256×256，扩边/羽化仍会在细碎发丝、肩线处产生光圈；已由 v1.2 直出 + v1.3 通透校正取代。
- **v1.0 归档原因**：含旧版可选手动调色节点，已由后续直出与自适应校正链路取代。
- 8GB 显存建议单任务运行；若同时运行视频工作流可能 OOM。
- 提示词包含成年角色设定与日常穿搭；请自行确保使用场景合规，仅生成合法授权内容。

---

#### 八、版本与许可

- 当前版本：**v1.3**
- 版本摘要：在 v1.2 模型直出 2K → 4K 链路中新增 `WQ_TransparencyGrade` 通透校正（分位数补黑白场 + 中性高光去黄 / 暗部去绿，默认不抠图、无人物蒙版）；提示词同步加入光影层与颜色层约束；默认案例更新为「蓝调露台·夜色通透」。
- 上一稳定版：**v1.2**（[`workflows/qwen_wallpaper_4k_v1.2.json`](../workflows/archive/qwen_wallpaper_4k_v1.2.json)）
- 已归档：**v1.1**（[`workflows/archive/qwen_wallpaper_4k_v1.1.json`](../workflows/archive/qwen_wallpaper_4k_v1.1.json)）、**v1.0**（[`workflows/archive/qwen_wallpaper_4k_v1.0.json`](../workflows/archive/qwen_wallpaper_4k_v1.0.json)）
- 许可：MIT（与主仓库一致）。

</details>
