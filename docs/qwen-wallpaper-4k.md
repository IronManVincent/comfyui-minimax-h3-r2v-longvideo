# Qwen-Image 2.1 横版 4K 壁纸工作流 v1.1

> 返回项目主页：[README](../README.md)

从一条中文提示词出发，用 Qwen-Image 2.1 直出 16:9 2K 底图，先做**局部测光调色**（只压背景、保护人物），再用 RealESRGAN 4× 细节超分 + Lanczos 缩到 **3840×2160 PNG**。整套流程 22 个节点、6 个清晰分区，默认参数已在本机 8GB 显存实测跑通。

<p align="center">
  <img src="../assets/examples/wallpaper_4k/hero.jpg" alt="Qwen-Image 2.1 横版 4K 壁纸工作流 v1.1 三张案例" width="100%">
</p>

| 输入 | 输出 | 起稿尺寸 | 默认耗时口径 |
|---|---|---|---|
| 中文提示词（工作流内置 3 个完整案例） | 3840×2160 PNG | 2560×1440（16:9） | RTX 5060 8GB：案例 01 全链约 233.6 秒 |

- 当前工作流：[`workflows/qwen_wallpaper_4k_v1.1.json`](../workflows/qwen_wallpaper_4k_v1.1.json)
- 上一稳定版：[`workflows/qwen_wallpaper_4k_v1.0.json`](../workflows/qwen_wallpaper_4k_v1.0.json)
- 本地 ComfyUI 文件名：`Qwen2.1壁纸_16x9_2K到4K全流程_v1.1.json`
- 公开示例预览：[`assets/examples/wallpaper_4k`](../assets/examples/wallpaper_4k)
- 局部测光质检脚本：[`scripts/wallpaper_local_metering_qc.py`](../scripts/wallpaper_local_metering_qc.py)

---

## 一、v1.1 改了什么

v1.0 用全图平均亮度判断偏亮，再对整张图压暗；天空和海面亮时容易误判，人物脸和身体细节一起变暗。v1.1 改为**局部测光 + 人物保护**：只压背景高光，人物保持 2K 原图亮度。

| 检查项 | v1.0 全图压暗 4K | v1.1 局部压暗 4K | 说明 |
|---|---:|---:|---|
| 背景平均亮度 | 140.0 | 139.1 | 背景高光同样受控 |
| 脸部皮肤平均亮度 | 86.9 | 141.3 | 回到 2K 原图 141.3 |
| 身体皮肤平均亮度 | 96.0 | 148.4 | 接近 2K 原图 151.2 |
| 人物整体平均亮度 | 84.8 | 134.9 | 人物不再被连带压暗 |
| 衣服平均亮度 | 93.4 | 147.0 | 布料亮部细节保留 |

> 数值口径：BT.709 luma（0–255）+ MediaPipe 分区掩码，样本为案例 01。

---

## 二、处理链路

```mermaid
flowchart LR
    A[UNET / CLIP / VAE 加载] --> B[TextEncodeQwenImage21<br/>中文提示词 / 分辨率 1024]
    B --> C[EmptyLatentImage<br/>2560×1440 · batch 1]
    C --> D[KSampler<br/>40 步 · CFG 1 · euler · simple]
    D --> E[VAEDecode 2K 位图]
    E --> F[SplitImageWithAlpha<br/>分离 RGB]
    F --> G[ColorsCorrectNode<br/>背景压暗候选]
    F --> H[easy humanSegmentation<br/>人物保护蒙版]
    H --> I[GrowMaskWithBlur<br/>扩边 4px + 羽化 4px]
    G --> J[ImageCompositeMasked<br/>背景=压暗结果 / 人物=原图]
    I -->|反相背景蒙版| J
    J --> K[RealESRGAN_x4plus 4×]
    K --> L[ImageScale Lanczos<br/>3840×2160 · 不裁切]
    L --> M[SaveImage<br/>4K PNG]
```

| 分区 | 节点 | 作用 |
|---|---|---|
| ① 模型加载 | 节点 1–3 `UNETLoader` / `CLIPLoader` / `VAELoader` | 加载 Qwen-Image 2.1 int8、Qwen3VL 8B int8、Qwen2.1 VAE |
| ② 文生图 2K | 节点 4–7 `TextEncodeQwenImage21` → `EmptyLatentImage` → `KSampler` → `VAEDecode` | 2560×1440 起稿，40 步、CFG 1、`euler` + `simple` |
| ③ 局部测光调色 | 节点 17 `SplitImageWithAlpha` → 节点 8 `ColorsCorrectNode`；节点 18 `easy humanSegmentation` → 节点 19 `GrowMaskWithBlur` → 节点 21 `ImageCompositeMasked`；节点 22 `MaskPreview` | 人物分割生成保护蒙版；压暗结果只合成到背景，人物保持原亮度 |
| ④ 4K 超分与保存 | 节点 9–12 `UpscaleModelLoader` → `ImageUpscaleWithModel` → `ImageScale` → `SaveImage` | RealESRGAN 4× → Lanczos 3840×2160 → 保存 4K PNG |
| ⑤ 案例提示词库 | 节点 13–16 `MarkdownNote` | 流程说明 + 3 条完整提示词（案例 01/02/03） |

---

## 三、三张案例与完整提示词

以下 3 张均由本工作流同款默认参数生成，输出 3840×2160 PNG。**整段复制**提示词到节点 4；按表填 seed，其他采样参数保持默认。

| 案例 | seed | 调色 | 预览 |
|---|---:|---|---|
| 01 清晨海岸·元气笑容 | `2026122651` | 局部背景压暗（节点 8 填 brightness `0.85` / gamma `0.70`） | ![01](../assets/examples/wallpaper_4k/01_coast.jpg) |
| 02 未来科幻·蓝调海上都市 | `2026122652` | 不调色（节点 8 亮度/伽马设 1.0 或 Bypass） | ![02](../assets/examples/wallpaper_4k/02_city.jpg) |
| 03 夕阳草地·金毛幼犬 | `2026122653` | 不调色（节点 8 亮度/伽马设 1.0 或 Bypass） | ![03](../assets/examples/wallpaper_4k/03_puppy.jpg) |

### 案例 01 清晨海岸·元气笑容

- seed：`2026122651`
- 调色：局部背景压暗；节点 8 填 `brightness 0.85 / gamma 0.70`（等效先伽马 1.45、再亮度 ×0.80，只作用于背景）
- 实测：背景 194.0 → 139.1；脸部皮肤 141.3 → 141.3（保持不变）

```text
一张 16:9 横版 4K 电影感写实人像壁纸，近景半身构图，人物位于画面右侧约三分之二。18 岁成年东亚女性侧身倚在清晨海滨观景台的白色栏杆旁，上身在画面中占据约 60% 高度，画框下缘裁切在腰胯至大腿上段，不露脚部；身体微侧，肩膀转向镜头，头轻轻偏转，一只手抬起轻撩被海风吹起的鬓发，另一只手自然垂在身侧画框外。镜头 85mm f/2.0、距离约 1.6 米、平视略低约 3°。她有一张甜美鹅蛋脸：圆润明亮的小鹿眼，自然野生眉，小巧鼻头，饱满苹果肌，脸颊有浅浅酒窝，珊瑚橘粉唇色；黑茶色长发扎成高马尾，额前与脸侧几缕碎发被海风吹起，发丝在逆光里发亮；冷白瓷感肌肤，水润光泽细腻紧致有胶原蛋白感，半哑光柔雾底，保留细小毛孔、细软绒毛与轻微自然肤色不均，低磨皮未精修，肩颈与手臂肤色统一。她身材火辣、曲线饱满：腰肢纤细，胸部丰满挺拔，臀部圆润上翘，腿部线条修长紧实。她身穿奶白色短款深 V 针织上衣，罗纹清晰贴合饱满胸线，衣长到腰上方，露出一截纤细腰线；下穿高腰浅蓝牛仔热裤，金属纽扣与裤腰线清晰；外搭一件淡蓝色亚麻长袖衬衫，自然敞开披在双肩，衣袖和海风一起轻轻扬起。她嘴角大幅上扬，露出整齐洁白的牙齿，眼睛笑得弯成月牙，眼神明亮有神地直视镜头，神态阳光、有朝气、甜美可爱，像正在和喜欢的人打招呼。场景是清晨的海滨观景台：白色栏杆、木栈道、盛开的三角梅和远处碧蓝海面与海岸线清晰可见，天空有柔和的淡金色薄云，海面泛着细碎晨光；主光是日出后低角度的暖金色逆光，勾出飞扬的发丝与肩线，前方一块柔白反光板轻托面部阴影；整体明亮通透但曝光克制、不刺眼，肤色自然红润，高光柔和不过曝，暗部保留针织、牛仔与亚麻纹理。真实摄影，自然传感器噪点与细腻胶片颗粒，画面中仅出现这位女性与海滨环境。
```

### 案例 02 未来科幻·蓝调海上都市

- seed：`2026122652`
- 调色：不调色（节点 8 亮度 1.0 / 伽马 1.0）

```text
一张 16:9 横版 4K 电影感科幻概念设计壁纸，未来 2180 年的海上超级都市全景，蓝调时刻的高空俯拍广角构图，镜头 24mm、f/8。画面中央与右侧是层叠起伏的弧形玻璃摩天楼、生态穹顶、空中花园栈桥与环形观景塔，高架磁悬浮列车穿过楼群，几架流线型飞行器拖着柔和光尾划过天空；城市窗灯、航道灯与抽象全息光牌点缀其间，光牌上没有任何可读文字；海面占画面下三分之一，倒映着城市霓虹与航道灯，海浪纹理细腻；远处海平线留着一抹橙粉色晚霞和薄雾，天空从深青蓝渐变到暖金。深青蓝与琥珀金电影感配色，层次分明，整体中低调、暗部约五成但建筑、海面和雾气细节清晰可辨，高光克制不过曝，不是纯黑背景。精细科幻建筑概念艺术，真实光学镜头质感，薄雾空气感，无人物，无车辆主体，无文字、无 Logo、无水印。
```

### 案例 03 夕阳草地·金毛幼犬

- seed：`2026122653`
- 调色：不调色（节点 8 亮度 1.0 / 伽马 1.0）
- 备注：提示词保留“四爪腾空”的抓拍意图；实测成片前爪一只抬起、一只靠近草地，属于模型表现差异。若要严格四爪离地，可换 seed 多试。

```text
一张 16:9 横版 4K 电影感宠物写真壁纸，黄昏逆光草地上的抓拍，低机位平视，镜头 85mm f/2.0。画面中只有一只毛茸茸的金毛幼犬，位于画面偏右侧，占画面约一半高度，正朝镜头欢快奔跑，四爪腾空，耳朵向后飞起，尾巴扬起，嘴角上扬张开、露出粉色小舌头，眼睛圆亮有神，神态开心、有活力、治愈可爱。幼犬的毛发根根分明、蓬松柔软，逆光在绒毛边缘勾出金色轮廓光。背景是浅景深虚化的金色夕阳光斑、野花、远处深绿色树林和一片暖橙色天空，草地细节真实自然。整体暖金与深绿色调，曝光克制、不刺眼，暗部保留草地与毛发纹理，高光柔和不过曝。真实宠物摄影，自然传感器噪点与细腻胶片颗粒，画面中只有这只幼犬，无人物，无文字、无 Logo、无水印。
```

---

## 四、调色口径与局部测光（重要）

### 1. 节点参数怎么填

`ColorsCorrectNode`（AlekPet 节点包）内部顺序是：**先乘 `brightness`，再套 `pow(x, 1/gamma)` LUT**。

- 成图口径“先伽马 1.45，再亮度 ×0.80”对应节点填 `brightness = 0.85`、`gamma = 0.70`；
- 直接填 `brightness = 0.80`、`gamma = 1.45` 会先把图提亮，不是成图效果；
- 案例 02、03 把节点 8 的 `brightness`、`gamma` 都设为 `1.0`，或右键该节点 Bypass；无人像壁纸同样不要启用压暗，避免把整张图当背景压暗。

### 2. 蒙版怎么读

- **白色 = 背景**：套用节点 8 的压暗结果；
- **黑色 = 人物保护区**：脸、皮肤、头发、衣服保持 2K 原图亮度；
- 边缘做 `expand=4 / blur_radius=4 / fill_holes=true`，避免硬切白边和光晕。

### 3. 先用局部测光判断，再决定调不调

不要只看全图平均亮度。推荐顺序：

1. 用 `scripts/wallpaper_local_metering_qc.py` 分别统计**背景 / 人物 / 脸部皮肤 / 身体皮肤**亮度；
2. 只有“背景偏亮，但脸和身体皮肤仍在正常中间调”时才启用背景压暗；
3. 人物皮肤本身过曝或偏暗时，分别只处理人物高光或提亮人物，不要全局一刀切。

```bash
python scripts/wallpaper_local_metering_qc.py \
  --image original_2k.png \
  --toned final_4k.png \
  --out qc_report.json
```

> 脚本使用与工作流相同的 `selfie_multiclass_256x256.tflite`；模型可放在 `ComfyUI/models/mediapipe/` 或通过 `--model PATH` 指定。

---

## 五、安装与模型

| 组件 | 文件 | 类型 |
|---|---|---|
| 扩散模型 UNet | `qwen_image_2.1_int8_convrot.safetensors` | Qwen-Image 2.1 int8 |
| 文本编码器 CLIP | `qwen3vl_8b_int8_convrot.safetensors` | Qwen3VL 8B int8 |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | bf16 |
| 超分模型 | `RealESRGAN_x4plus.safetensors` | RealESRGAN 4× |
| 人像分割模型 | `models/mediapipe/selfie_multiclass_256x256.tflite` | MediaPipe Selfie Multiclass |

- 自定义节点：
  - `ComfyUI-Easy-Use`：提供 `easy humanSegmentation`；
  - `ComfyUI-KJNodes`：提供 `GrowMaskWithBlur`、`MaskPreview`；
  - `ComfyUI_Custom_Nodes_AlekPet`：提供 `ColorsCorrectNode`（秋叶整合包通常自带）。
- 如缺少 `selfie_multiclass_256x256.tflite`，可下载 MediaPipe 官方 Selfie Multiclass 模型并放到 `ComfyUI/models/mediapipe/`（国内网络可使用 ComfyUI-Easy-Use 日志提示的镜像源）。
- 模型文件请从官方或合规渠道获取，按 ComfyUI 目录规范放入 `models/diffusion_models`、`models/text_encoders`、`models/vae`、`models/upscale_models`、`models/mediapipe`。

---

## 六、使用步骤

1. 把 [`workflows/qwen_wallpaper_4k_v1.1.json`](../workflows/qwen_wallpaper_4k_v1.1.json) 拖入 ComfyUI 画布；
2. 默认已选中案例 01（提示词、seed `2026122651`、局部背景压暗参数已填好），可直接 Queue；
3. 换案例：从画布下方「案例提示词库」整段复制对应提示词到节点 4，把节点 6 的 seed 改成该案例 seed；案例 02/03 把节点 8 亮度、伽马都设为 1.0 或 Bypass；
4. 想确认蒙版是否正确：运行后看节点 22 `MaskPreview`（白=受调色背景，黑=人物保护区）；
5. 按需修改节点 12 的保存前缀和 `SaveImage` 输出目录；
6. 运行完成后在 ComfyUI `output/` 查看 3840×2160 PNG。

### 调参速查

| 现象 | 调整 |
|---|---|
| 案例 01 背景偏亮 | 保持节点 8 `brightness 0.85 / gamma 0.70`，只作用于背景 |
| 人脸或身体被压暗 | 检查节点 19 是否接到节点 21 的 mask；确认节点 22 蒙版里人物为黑色 |
| 案例 02/03 被误压暗 | 节点 8 亮度、伽马设为 1.0 或 Bypass |
| 人物边缘有白边/硬切 | 适当增大节点 19 的 `expand`（如 4→6）或 `blur_radius`（4→6） |
| 画面偏灰、不通透 | 小幅提高 `gamma`（例如 0.70→0.75），不要一步拉太高 |
| 角色/动物数量不对 | 正向词里把数量写死（“画面中只有一只”），并补“无人物/无额外主体”；换 seed 再试 |
| 手脚/动作崩 | 用近景半身、画框裁掉手或脚，或少写复杂肢体动作；先把动作写成可见状态再迭代 |
| 画面文字乱码 | 直接写“没有任何可读文字、无文字、无 Logo、无水印”，不要只靠负向提示 |
| 4K 细节不够 | 确认 `RealESRGAN_x4plus` 已加载且 `ImageScale` 为 `lanczos` 3840×2160；可先提高 2K 阶段步数再比较 |

---

## 七、实测与已知限制

- **结构**：22 节点 / 19 连线 / 6 分区，节点与分组无重叠。
- **案例 01 全链实测（RTX 5060 8GB）**：约 233.6 秒完成 2K 生成 → 人物分割与背景压暗 → 4K，输出 3840×2160 PNG。
- **局部测光质检**：`verdict=background_bright_person_normal`、`action=background_only_darken_protect_person`、`local_tone_pass=true`。
- **案例 02/03 回归**：局部调色分支（节点 8 亮度/伽马=1.0）分别跑通，最大像素差 4–5，属于 LUT 8-bit 量化误差；QC 判定 `no_person / none`，不影响非人像壁纸。
- CFG=1 时负向提示基本不起作用，因此**画质护栏必须写进正向提示词**；工作流虽保留负向输入，但不要依赖它兜底。
- `easy humanSegmentation` 输入分辨率为 256×256，极细碎发、半透明发梢或极小人物可能有 1–3px 边界误差；当前用扩边 4px + 羽化 4px 缓冲。
- 无人像壁纸分割结果为空，若仍启用节点 8 压暗会把全图当背景处理；这类图片请把节点 8 设为 1.0/1.0 或 Bypass。
- 8GB 显存建议单任务运行；若同时运行视频工作流可能 OOM。
- 提示词包含成年角色设定与日常穿搭；请自行确保使用场景合规，仅生成合法授权内容。
- 实测成片与提示词的细微动作差异（如案例 03 前爪姿态）属于模型采样波动，可通过换 seed 或调整步数改善。

---

## 八、版本与许可

- 当前版本：**v1.1**
- 版本摘要：在 v1.0 的 2K 起稿 → 4K 超分链路上，新增人像分割与局部测光调色，仅压背景高光并保护人物；新增局部测光 QC 脚本。
- 上一稳定版：**v1.0**（[`workflows/qwen_wallpaper_4k_v1.0.json`](../workflows/qwen_wallpaper_4k_v1.0.json)）
- 许可：MIT（与主仓库一致）。