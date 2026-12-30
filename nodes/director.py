"""MiniMax-H3 长视频导演节点
动态分镜头管理，循环生成多段视频，自动latent传递和拼接
"""

import json
import gc
import math
import logging
import torch
import comfy.utils
import comfy.model_management

from .utils import (
    call_node, seconds_to_frames, resize_image,
    parse_shots_data, concat_audio, mix_music_track, FPS, AUDIO_SAMPLE_RATE,
    stabilize_video_frames, deflicker_video_frames, ceramic_grade_video_frames,
)

_LOG = logging.getLogger("minimax_h3_longvideo")

# 自然真人肤质与光线提示词（替代旧版冷白瓷釉肌口径，避免高光过曝发白）
PORCELAIN_SKIN_PROMPT = (
    "肤质与光影（全镜头统一）：自然通透的健康肤色，保留红润血色，不过度漂白；"
    "T区、额头与面颊干爽柔雾，无成片油亮；仅在颧骨、鼻梁、唇峰保留小面积克制柔光；"
    "阴影有自然层次；保留细小毛孔、细软绒毛与轻微肤色不均，低磨皮不假面；"
    "柔和自然窗光，避免暖橙、暖黄环境光把皮肤染黄，同时控制高光不过曝、暗部不死黑。"
)


def _unbind_streams(value):
    """拆分 H3 AV latent 的 video/audio 双流（nested tensor 或 list/tuple）。"""
    if value is None:
        return None
    if hasattr(value, "unbind"):
        try:
            return list(value.unbind())
        except Exception:
            return None
    if isinstance(value, (list, tuple)):
        return list(value)
    return None


def _strip_audio_keyframes(conditioning):
    """移除 Motion Context 注入的音频参考 keyframe，保留视频 keyframes。"""
    if not conditioning:
        return conditioning
    cleaned = []
    for emb, extra in conditioning:
        d = dict(extra)
        kfs = d.get("minimax_keyframes")
        if kfs:
            d["minimax_keyframes"] = [
                kf for kf in kfs
                if not ("audio_latent" in kf and "latent" not in kf)
            ]
        cleaned.append([emb, d])
    return cleaned


def _restore_fresh_audio(motion_latent, original_latent):
    """保留 Motion Context 的视频 masked-hold，但恢复本镜独立音频流与全 1 音频 mask。

    根因：Motion Context 的 masked hold 会把上一镜真实音频尾部写入本镜前若干
    音频 latent 步并 mask=0 锁定，后续镜头再继承本镜音频 latent，导致逐镜高频
    与立体声质感衰减。恢复原始音频流 + 全 1 mask 后，每镜独立生成完整音频。
    """
    try:
        import comfy.nested_tensor
        res = dict(motion_latent)
        mc_streams = _unbind_streams(motion_latent.get("samples"))
        orig_streams = _unbind_streams(original_latent.get("samples"))
        if not mc_streams or not orig_streams or len(mc_streams) < 2 or len(orig_streams) < 2:
            return res
        new_samples = (mc_streams[0], orig_streams[1])
        if hasattr(motion_latent["samples"], "unbind"):
            res["samples"] = comfy.nested_tensor.NestedTensor(new_samples)
        else:
            res["samples"] = list(new_samples)
        mask = motion_latent.get("noise_mask")
        if mask is not None:
            mstreams = _unbind_streams(mask)
            if mstreams and len(mstreams) >= 2:
                amask = torch.ones_like(orig_streams[1], dtype=torch.float32)
                new_mask = (mstreams[0], amask)
                if hasattr(mask, "unbind"):
                    res["noise_mask"] = comfy.nested_tensor.NestedTensor(new_mask)
                else:
                    res["noise_mask"] = list(new_mask)
        return res
    except Exception as e:
        _LOG.warning(f"[LongVideoDirector] 独立音频流恢复失败，沿用Motion Context音频: {e}")
        return motion_latent


def build_prompt(global_prompt, shot_prompt, shot_index, soundscape=None, music=None,
                 porcelain_prompt=False, unified_music=False,
                 shot_summary=None, retention_analysis=None):
    """组装MiniMax-H3官方六段式提示词格式

    1. subject_definitions - 主体定义（人物外观，每段逐字重复保证一致性）
    2. summary - 摘要
    3. retention_analysis - 参考保留分析
    4. detailed_description - 详细描述（镜头语言+动作）
    5. overall_soundscape - 整体音景
    6. non_diegetic_music - 非剧情音乐（明确无歌词人声）

    Args:
        global_prompt: 通用提示词（人物外观描述，每段逐字重复）
        shot_prompt: 该分镜头的详细描述（镜头语言+动作）
        shot_index: 分镜头索引（从0开始）
        soundscape: 可选，该分镜头的整体音景描述
        music: 可选，该分镜头的非剧情音乐描述
        porcelain_prompt: 是否自动追加瓷感肤质与中性偏冷光影模块
        unified_music: 是否由外部统一配乐轨混音；为 True 时关闭 H3 自身配乐字段，
            按官方格式写 N/A，且 summary 不出现配乐相关词汇，避免触发逐镜独立配乐

    Returns:
        组装后的完整提示词
    """
    subject = global_prompt.strip() if global_prompt else "青春活力的少女写真"
    if porcelain_prompt and "冷白瓷釉肌" not in subject:
        subject = f"{subject}\n{PORCELAIN_SKIN_PROMPT}"

    if unified_music:
        summary = (
            "[参考生成] 目标视频是基于参考图生成的连续剧情片段，"
            "保持<主体 1>的身份、服饰与场景氛围一致；"
            "现场声音仅包含人物对白与真实环境音。"
        )
    else:
        summary = (
            "[参考生成] 目标视频是基于参考图生成的连续剧情片段，"
            "保持<主体 1>的身份、服饰与场景氛围一致，"
            "无歌词人声、无旁白、无歌唱；配乐与场景音按分镜要求生成。"
        )

    retention = (
        retention_analysis.strip() if retention_analysis else
        "<主体 1>（出现在所有镜头）：完全保留 - 面部特征、发型、发色、服饰、配饰均严格按照 <Picture 1> 保留。"
    )
    if shot_summary and shot_summary.strip():
        # 允许分镜显式提供 summary（1MP 远景小脸必须在此重复景别硬约束，否则模型易自动拉近成中景）
        summary = shot_summary.strip()

    detailed = shot_prompt.strip() if shot_prompt else "人物自然姿态"

    overall_soundscape = (
        soundscape.strip() if soundscape else
        ("安静室内环境音，人物轻微呼吸声" if unified_music else
         "纯乐器背景音乐，节奏舒缓，氛围柔和，环境音自然")
    )

    if unified_music:
        # 配乐由外部统一连续音轨混音；H3 只生成对白与现场环境音。
        # 官方 Full-Reference 格式用 N/A 表示无 BGM，避免出现“配乐/旋律”等词诱发逐镜生成音乐。
        non_diegetic_music = "N/A"
    else:
        non_diegetic_music = (
            music.strip() if music else
            "无歌词人声，无旁白，无歌唱，纯乐器配乐贯穿始终"
        )

    full_prompt = (
        f"[subject_definitions]\n{subject}\n\n"
        f"[summary]\n{summary}\n\n"
        f"[retention_analysis]\n{retention}\n\n"
        f"[detailed_description]\n{detailed}\n\n"
        f"[overall_soundscape]\n{overall_soundscape}\n\n"
        f"[non_diegetic_music]\n{non_diegetic_music}"
    )

    return full_prompt


class MiniMaxH3LongVideoDirector:
    """长视频导演节点：动态分镜头，循环生成，自动拼接"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("MODEL", {"tooltip": "MiniMax-H3 Ref2VA UNET模型"}),
                "clip": ("CLIP", {"tooltip": "Qwen3-VL文本编码器"}),
                "vae": ("VAE", {"tooltip": "MiniMax-H3视频VAE"}),
                "audio_vae": ("VAE", {"tooltip": "MiniMax-H3音频VAE"}),
                "sampler": ("SAMPLER", {"tooltip": "采样器（推荐MiniMax-H3 Turbo Sampler）"}),
                "sigmas": ("SIGMAS", {"tooltip": "Sigmas（BasicScheduler输出）"}),
                "reference_image": ("IMAGE", {"tooltip": "参考图，全部分镜共享"}),
                "global_prompt": ("STRING", {
                    "multiline": True,
                    "default": "青春活力的少女写真，纯乐器配乐，无人声，光影柔和",
                    "tooltip": "通用提示词；新建工作流由独立「全局提示词」节点连接，旧版仍可直接编辑"
                }),
                "shots_data": ("STRING", {
                    "multiline": False,
                    "default": "",
                    "hidden": True,
                    "tooltip": "分镜头数据JSON；新建工作流由独立「分镜头列表」节点连接，旧版自动兜底"
                }),
            },
            "optional": {
                "lora_name": (["None"] + __import__("folder_paths").get_filename_list("loras"), {
                    "tooltip": "Larry Turbo LoRA（可选）"
                }),
                "lora_strength": ("FLOAT", {
                    "default": 1.0, "min": 0.0, "max": 2.0, "step": 0.01,
                    "tooltip": "LoRA强度"
                }),
                "context_length": (["22", "5", "39", "56"], {
                    "default": "22",
                    "tooltip": "Motion Context帧数（上一段传递给下一段的帧数）"
                }),
                "audio_context_length": ("INT", {
                    "default": 24, "min": 0, "max": 240,
                    "tooltip": "音频Context帧数（0=跟随视频）"
                }),
                "seed": ("INT", {
                    "default": 42, "min": 0, "max": 0xffffffffffffffff,
                    "tooltip": "基础随机种子（每段自动偏移）"
                }),
                "clean_gpu_before_decode": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "全部镜头采样完成后、视频解码前卸载模型释放内存（8GB显存+16GB内存环境强烈建议开启，可避免VAE解码换页拖慢）"
                }),
                "output_megapixels": ("FLOAT", {
                    "default": 0.40, "min": 0.28, "max": 1.00, "step": 0.02,
                    "tooltip": "输出/参考图分辨率档位（MP）。0.3=原验证档416x736；0.4=480x848日常档；1.0=原生1MP（约752x1328，远景小脸必须原生1MP一采再由SeedVR2精修，不能靠0.4MP放大）"
                }),
                "ref_image_size": (["match", "max"], {
                    "default": "match",
                    "tooltip": "参考图 token 策略：match省显存；max身份锁定更强但更慢、更占内存"
                }),
                "porcelain_prompt": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "默认关闭：不追加瓷感/去黄/偏冷补光提示词（旧版开启会推高画面亮度导致发白过曝）"
                }),
                "porcelain_grade": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "默认关闭：不做提亮去黄瓷感调色（旧版开启会进一步提亮画面，叠加热高调提示词易发白过曝）"
                }),
                "stabilize": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "解码后逐镜做轻量 vidstab 防抖（逐镜检测/变换后再硬切，避免切点残影）"
                }),
                "fresh_audio_per_shot": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "每镜独立生成完整音频，不继承上一镜音频latent；解决首镜音质高、后续分镜逐镜衰减"
                }),
                "music_audio": ("AUDIO", {
                    "tooltip": "可选：全片统一的连续配乐音轨（如 MiniMax Music3 输出）。接入后逐镜只生成环境音/动作音，整条配乐后期统一混音，消除跨镜配乐风格跳变"
                }),
                "music_mix_db": ("FLOAT", {
                    "default": -12.0, "min": -30.0, "max": 0.0, "step": 0.5,
                    "tooltip": "统一配乐相对场景音 RMS 的电平（dB），默认 -12dB 作为背景铺垫"
                }),
                "music_duck_db": ("FLOAT", {
                    "default": -4.0, "min": -15.0, "max": 0.0, "step": 0.5,
                    "tooltip": "场景音活动度高时对统一配乐的额外侧链压低量（dB），默认 -4dB"
                }),
                "deflicker": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "逐镜低频亮度时域稳定：抑制 H3 背景间歇性亮度闪烁，只调整环境照明低频增益，不重绘五官、不磨皮；稳定镜头自动跳过"
                }),
            }
        }

    RETURN_TYPES = ("IMAGE", "AUDIO", "FLOAT", "INT", "STRING")
    RETURN_NAMES = ("images", "audio", "fps", "shot_count", "shots_info")
    FUNCTION = "generate"
    CATEGORY = "MiniMax H3/LongVideo"
    DESCRIPTION = (
        "长视频导演节点：动态管理分镜头，循环生成多段视频，"
        "自动latent传递实现画面延续，自动拼接画面和音频。"
        "配合前端UI可点击添加/删除分镜头。"
    )

    @torch.inference_mode()
    def generate(self, model, clip, vae, audio_vae, sampler, sigmas,
                 reference_image, global_prompt, shots_data,
                 lora_name="None", lora_strength=1.0,
                 context_length="22", audio_context_length=24, seed=42,
                 clean_gpu_before_decode=True, output_megapixels=0.40,
                 ref_image_size="match", porcelain_prompt=False,
                 porcelain_grade=False, stabilize=True,
                 fresh_audio_per_shot=True, music_audio=None,
                 music_mix_db=-12.0, music_duck_db=-4.0, deflicker=True):

        import time as _time
        total_t0 = _time.perf_counter()
        timings = {"conditioning": 0.0, "sampling": 0.0, "cleanup": 0.0,
                   "vae_decode": 0.0, "audio_decode": 0.0, "trim": 0.0,
                   "stabilize": 0.0, "deflicker": 0.0, "ceramic_grade": 0.0,
                   "concat": 0.0, "audio_concat": 0.0, "music_mix": 0.0}

        # 1. 解析分镜头数据
        shots = parse_shots_data(shots_data)
        shot_count = len(shots)
        _LOG.info(f"[LongVideoDirector] 开始生成 {shot_count} 个分镜头")

        # 2. 应用LoRA（如果指定）
        working_model = model
        if lora_name != "None" and lora_name:
            try:
                result = call_node("MiniMaxH3TurboLoRA",
                                   model=model, lora_name=lora_name,
                                   strength=lora_strength, low_vram=False)
                working_model = result[0]
                _LOG.info(f"[LongVideoDirector] 已应用LoRA: {lora_name}")
            except Exception as e:
                _LOG.warning(f"[LongVideoDirector] LoRA应用失败，使用原始模型: {e}")

        # 3. 按分辨率档位缩放参考图/输出画布（16的倍数，保持宽高比）
        ref_h, ref_w = reference_image.shape[1], reference_image.shape[2]
        target_pixels = int(round(float(output_megapixels) * 1_000_000))
        target_pixels = max(280000, min(1000000, target_pixels))
        scale = (target_pixels / (ref_w * ref_h)) ** 0.5
        if target_pixels >= 900000:
            # H3 1MP 必须对齐 32 的倍数（768x1344 为标准 9:16 1MP 原生画布）；
            # 752x1328 等非 32 对齐尺寸会导致模型偏离提示词构图（自动拉成中近景）
            align = 32
            new_w = max(align, int(math.ceil(ref_w * scale / align)) * align)
            new_h = max(align, int(math.ceil(ref_h * scale / align)) * align)
        else:
            new_w = int(round(ref_w * scale / 16) * 16)
            new_h = int(round(ref_h * scale / 16) * 16)
        new_w = max(16, new_w)
        new_h = max(16, new_h)
        _LOG.info(f"[LongVideoDirector] 输出档位: {output_megapixels:.2f}MP -> {new_w}x{new_h} "
                  f"(ref_image_size={ref_image_size}, porcelain_prompt={porcelain_prompt}, "
                  f"porcelain_grade={porcelain_grade}, stabilize={stabilize}, "
                  f"deflicker={deflicker}, fresh_audio_per_shot={fresh_audio_per_shot})")

        if new_w != ref_w or new_h != ref_h:
            reference_image = resize_image(reference_image, new_w, new_h)
            _LOG.info(f"[LongVideoDirector] 参考图已缩放: {ref_w}x{ref_h} -> {new_w}x{new_h}")
        else:
            _LOG.info(f"[LongVideoDirector] 参考图尺寸: {ref_w}x{ref_h} (无需缩放)")

        ref_h, ref_w = new_h, new_w

        pbar = comfy.utils.ProgressBar(shot_count * 2)

        # 预创建无状态节点实例，循环中复用（性能优化：避免重复初始化）
        import nodes as _nodes
        _noise_cls = _nodes.NODE_CLASS_MAPPINGS["RandomNoise"]
        _guider_cls = _nodes.NODE_CLASS_MAPPINGS["BasicGuider"]
        _noise_inst = _noise_cls()
        _guider_inst = _guider_cls()
        _noise_func = getattr(_noise_inst, _noise_cls.FUNCTION)
        _guider_func = getattr(_guider_inst, _guider_cls.FUNCTION)

        # 4. 第一遍：仅采样全部镜头（模型保持驻留，避免每镜重复加载Qwen3-VL/UNet）
        sampled_latents = []
        shot_meta = []
        prev_latent = None

        for idx, shot in enumerate(shots):
            comfy.model_management.throw_exception_if_processing_interrupted()

            shot_prompt = shot.get("prompt", "")
            duration = float(shot.get("duration", 3))
            shot_seed = int(shot.get("seed", seed + idx * 1000))
            shot_id = shot.get("id", f"shot_{idx+1}")

            # 使用六段式提示词格式（参考Multishot验证方案）
            full_prompt = build_prompt(
                global_prompt, shot_prompt, idx,
                soundscape=shot.get("soundscape"),
                music=shot.get("music"),
                porcelain_prompt=porcelain_prompt,
                unified_music=music_audio is not None,
                shot_summary=shot.get("summary"),
                retention_analysis=shot.get("retention_analysis"),
            )
            frame_count = seconds_to_frames(duration)

            _LOG.info(f"[LongVideoDirector] 分镜 {idx+1}/{shot_count} 采样: {shot_id}, "
                      f"{duration}s/{frame_count}f, seed={shot_seed}")

            # 4.1 生成conditioning和latent
            _t = _time.perf_counter()
            try:
                cond_result = call_node(
                    "MiniMaxH3ReferenceToVideo",
                    clip=clip,
                    vae=vae,
                    audio_vae=audio_vae,
                    prompt=full_prompt,
                    ref_images={"0": reference_image},
                    width=ref_w,
                    height=ref_h,
                    length=frame_count,
                    ref_image_size=ref_image_size,
                )
                positive = cond_result[0]
                latent = cond_result[1]
            except Exception as e:
                _LOG.error(f"[LongVideoDirector] 分镜{idx+1} conditioning生成失败: {e}")
                raise
            cond_s = _time.perf_counter() - _t
            timings["conditioning"] += cond_s

            # 4.2 应用Motion Context（第2段及以后）
            trim_frames = 0
            if idx > 0 and prev_latent is not None:
                try:
                    original_latent = latent
                    mc_audio_context = 0 if fresh_audio_per_shot else audio_context_length
                    mc_result = call_node(
                        "MiniMaxH3MotionContext",
                        conditioning=positive,
                        vae=vae,
                        latent=latent,
                        context_length=context_length,
                        audio_context_length=mc_audio_context,
                        context_latent=prev_latent,
                    )
                    positive = mc_result[0]
                    trim_frames = int(mc_result[1])
                    # 关键：masked hold 的 held frames 在 latent 输出里，必须接到采样器
                    latent = mc_result[2]
                    if fresh_audio_per_shot:
                        # 只保留视频 masked-hold，音频流恢复本镜独立生成，阻断逐镜音质衰减
                        positive = _strip_audio_keyframes(positive)
                        latent = _restore_fresh_audio(latent, original_latent)
                    _LOG.info(f"[LongVideoDirector] 分镜{idx+1} Motion Context已应用 "
                              f"(context_length={context_length}, audio_context_length={mc_audio_context}, "
                              f"fresh_audio={fresh_audio_per_shot}), trim={trim_frames}")
                except Exception as e:
                    _LOG.warning(f"[LongVideoDirector] 分镜{idx+1} Motion Context失败: {e}")

            # 4.2.5 采样前临时卸载VAE（ReferenceToVideo用VAE编码参考图后即不再需要，采样阶段释放约5GB内存）
            if clean_gpu_before_decode:
                try:
                    _mm = comfy.model_management
                    _vae_patchers = [getattr(v, "patcher", v) for v in (vae, audio_vae) if v is not None]
                    _keep = [lm for lm in _mm.current_loaded_models if all(lm.model is not p for p in _vae_patchers)]
                    _removed = len(_mm.current_loaded_models) - len(_keep)
                    if _removed > 0:
                        for _dev in _mm.get_all_torch_devices():
                            _mm.free_memory(1e30, _dev, keep_loaded=_keep)
                        _mm.soft_empty_cache()
                        _LOG.info(f"[LongVideoDirector] 分镜{idx+1} 采样期间已临时卸载VAE释放内存 ({_removed}个)")
                except Exception as e:
                    _LOG.warning(f"[LongVideoDirector] 分镜{idx+1} 临时卸载VAE失败（继续采样）: {e}")

            # 4.3 采样
            _t = _time.perf_counter()
            try:
                noise_result = _noise_func(noise_seed=shot_seed)
                noise = noise_result[0]

                guider_result = _guider_func(model=working_model, conditioning=positive)
                guider = guider_result[0]

                sample_result = call_node(
                    "SamplerCustomAdvanced",
                    noise=noise,
                    guider=guider,
                    sampler=sampler,
                    sigmas=sigmas,
                    latent_image=latent,
                )
                sampled_latent = sample_result[0]
            except Exception as e:
                _LOG.error(f"[LongVideoDirector] 分镜{idx+1} 采样失败: {e}")
                raise
            sample_s = _time.perf_counter() - _t
            timings["sampling"] += sample_s
            _LOG.info(f"[LongVideoDirector] 分镜{idx+1} 采样完成: conditioning={cond_s:.1f}s, sampling={sample_s:.1f}s")

            # 保存latent用于下一段Motion Context，以及第二遍解码
            prev_latent = sampled_latent
            sampled_latents.append(sampled_latent)
            shot_meta.append({
                "id": shot_id, "duration": duration, "seed": shot_seed,
                "trim_frames": trim_frames, "requested_frames": frame_count,
            })

            pbar.update_absolute(idx + 1, shot_count * 2)

            # 释放中间变量并清空CUDA缓存（保留模型驻留，不卸载）
            latent = None
            positive = None
            noise = None
            guider = None
            comfy.model_management.soft_empty_cache()

        # 4.4 全部采样完成后、视频解码前统一卸载模型，避免8GB显存+16GB内存下VAE解码换页
        if clean_gpu_before_decode:
            _t = _time.perf_counter()
            try:
                gc.collect()
                comfy.model_management.unload_all_models()
                comfy.model_management.soft_empty_cache()
            except Exception as e:
                _LOG.warning(f"[LongVideoDirector] 解码前清理显存失败（继续解码）: {e}")
            timings["cleanup"] += _time.perf_counter() - _t
            _LOG.info("[LongVideoDirector] 全部镜头采样完成，解码前已卸载模型释放内存")

        # 5. 第二遍：逐镜解码（VAE驻留复用；解码后立即转uint8释放内存）
        all_images = []
        all_audio = []
        all_audio_targets = []  # 每段音频对应的目标长度（samples）
        shots_info = []

        for idx, meta in enumerate(shot_meta):
            comfy.model_management.throw_exception_if_processing_interrupted()
            sampled_latent = sampled_latents[idx]
            shot_id = meta["id"]
            trim_frames = int(meta["trim_frames"])
            _LOG.info(f"[LongVideoDirector] 分镜{idx+1} 解码: {shot_id}")

            # 5.1 解码视频
            _t = _time.perf_counter()
            try:
                decode_result = call_node("VAEDecode", samples=sampled_latent, vae=vae)
                images = decode_result[0]
            except Exception as e:
                _LOG.error(f"[LongVideoDirector] 分镜{idx+1} 视频解码失败: {e}")
                raise
            timings["vae_decode"] += _time.perf_counter() - _t

            # 5.2 解码音频
            _t = _time.perf_counter()
            audio = None
            try:
                audio_decode_result = call_node(
                    "VAEDecodeAudio",
                    samples=sampled_latent,
                    vae=audio_vae,
                )
                audio = audio_decode_result[0]
            except Exception as e:
                _LOG.warning(f"[LongVideoDirector] 分镜{idx+1} 音频解码失败: {e}")
            timings["audio_decode"] += _time.perf_counter() - _t

            # 5.3 裁剪Motion Context的头部帧
            _t = _time.perf_counter()
            if trim_frames > 0:
                try:
                    trim_result = call_node(
                        "MiniMaxH3MotionContextTrim",
                        images=images,
                        trim_frames=trim_frames,
                        audio=audio,
                        fps=float(FPS),
                        match_tail=True,
                    )
                    images = trim_result[0]
                    audio = trim_result[1]
                    _LOG.info(f"[LongVideoDirector] 分镜{idx+1} 已裁剪{trim_frames}帧, "
                              f"剩余{images.shape[0]}帧")
                except Exception as e:
                    _LOG.warning(f"[LongVideoDirector] 分镜{idx+1} 裁剪失败: {e}")
            timings["trim"] += _time.perf_counter() - _t

            # 存为uint8压缩中间帧，避免4镜float32帧累积占满内存（最终输出前再还原float32）
            images_u8 = (images.clamp(0.0, 1.0) * 255.0).round().to(torch.uint8).detach().cpu()

            # 5.4 逐镜后期：先轻量防抖，再做低频亮度稳定，最后非生成式瓷感调色
            if stabilize:
                _t = _time.perf_counter()
                images_u8 = stabilize_video_frames(images_u8, fps=FPS)
                timings["stabilize"] += _time.perf_counter() - _t
            if deflicker:
                _t = _time.perf_counter()
                images_u8 = deflicker_video_frames(images_u8)
                timings["deflicker"] += _time.perf_counter() - _t
            if porcelain_grade:
                _t = _time.perf_counter()
                images_u8 = ceramic_grade_video_frames(images_u8)
                timings["ceramic_grade"] += _time.perf_counter() - _t

            all_images.append(images_u8)
            if audio is not None:
                all_audio.append(audio)
                audio_target_len = int(images_u8.shape[0] / FPS * AUDIO_SAMPLE_RATE)
                all_audio_targets.append(audio_target_len)

            shots_info.append({
                "id": shot_id,
                "index": idx + 1,
                "duration": meta["duration"],
                "frames": int(images_u8.shape[0]),
                "width": int(images_u8.shape[2]),
                "height": int(images_u8.shape[1]),
                "seed": meta["seed"],
                "trim_frames": trim_frames,
                "stabilized": bool(stabilize),
                "deflickered": bool(deflicker),
                "porcelain_graded": bool(porcelain_grade),
                "fresh_audio": bool(fresh_audio_per_shot),
            })

            sampled_latents[idx] = None
            images = None
            audio = None
            comfy.model_management.soft_empty_cache()
            pbar.update_absolute(shot_count + idx + 1, shot_count * 2)

        # 全部解码完成：卸载VAE，避免最终float32帧拼接时占用过多内存
        if clean_gpu_before_decode:
            try:
                gc.collect()
                comfy.model_management.unload_all_models()
                comfy.model_management.soft_empty_cache()
            except Exception as e:
                _LOG.warning(f"[LongVideoDirector] 拼接前清理显存失败（继续）: {e}")

        # 6. 硬切拼接所有视频帧（分镜头本质是独立叙事单元，禁止交叉淡入淡出）
        _t = _time.perf_counter()
        if len(all_images) > 1:
            final_images = torch.cat(all_images, dim=0).to(torch.float32) / 255.0
        else:
            final_images = all_images[0].to(torch.float32) / 255.0
        all_images = None
        timings["concat"] = _time.perf_counter() - _t
        _LOG.info(f"[LongVideoDirector] 视频硬切拼接完成: {final_images.shape[0]}帧 "
                  f"({final_images.shape[0]/FPS:.1f}s)")

        # 7. 拼接场景音（逐段响度归一化+峰值保护+100ms等功率交叉淡化）
        _t = _time.perf_counter()
        scene_audio = concat_audio(all_audio, target_lengths=all_audio_targets) if all_audio else None
        timings["audio_concat"] = _time.perf_counter() - _t
        final_audio = scene_audio
        music_mixed = False
        if music_audio is not None:
            _t = _time.perf_counter()
            try:
                final_audio = mix_music_track(
                    scene_audio, music_audio,
                    target_duration_s=float(final_images.shape[0]) / FPS,
                    music_mix_db=float(music_mix_db),
                    duck_db=float(music_duck_db),
                )
                music_mixed = final_audio is not None
            except Exception as e:
                _LOG.warning(f"[LongVideoDirector] 统一配乐混音失败，回退场景音: {e}")
                final_audio = scene_audio
            timings["music_mix"] = _time.perf_counter() - _t
        else:
            _LOG.info("[LongVideoDirector] 未连接统一配乐音轨，仅输出逐镜场景音")

        timings["total"] = _time.perf_counter() - total_t0
        _LOG.info("[LongVideoDirector] 耗时统计: " + ", ".join(
            f"{k}={v:.1f}s" for k, v in timings.items()))

        # 8. 生成分镜头信息JSON
        info_json = json.dumps({
            "shots": shots_info,
            "audio": {
                "fresh_audio_per_shot": bool(fresh_audio_per_shot),
                "unified_music_mixed": bool(music_mixed),
                "music_mix_db": float(music_mix_db),
                "music_duck_db": float(music_duck_db),
            },
        }, ensure_ascii=False, indent=2)

        _LOG.info(f"[LongVideoDirector] 全部完成: {shot_count}个分镜, "
                  f"{final_images.shape[0]}帧, 音频={'有' if final_audio else '无'}")

        return (final_images, final_audio, float(FPS), shot_count, info_json)


class MiniMaxH3GlobalPrompt:
    """全局提示词独立节点：与导演参数节点分离，便于在主图单独排版。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "global_prompt": ("STRING", {
                    "multiline": True,
                    "default": "青春活力的少女写真，纯乐器配乐，无人声，光影柔和",
                    "tooltip": "通用提示词，应用于所有分镜头",
                }),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("global_prompt",)
    FUNCTION = "render"
    CATEGORY = "MiniMax H3/LongVideo"
    DESCRIPTION = "长视频导演台的全局提示词输入，独立于参数与分镜列表节点。"

    def render(self, global_prompt):
        return (global_prompt,)


class MiniMaxH3ShotList:
    """分镜头列表独立节点：承载可动态增删/自适应高度的分镜编辑器。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "shots_data": ("STRING", {
                    "multiline": False,
                    "default": "",
                    "hidden": True,
                    "tooltip": "分镜头数据JSON（由前端分镜编辑器自动管理，无需手动编辑）",
                }),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("shots_data",)
    FUNCTION = "render"
    CATEGORY = "MiniMax H3/LongVideo"
    DESCRIPTION = "长视频导演台的分镜头列表，支持前端卡片编辑与动态增删。"

    def render(self, shots_data):
        return (shots_data,)


NODE_CLASS_MAPPINGS = {
    "MiniMaxH3LongVideoDirector": MiniMaxH3LongVideoDirector,
    "MiniMaxH3GlobalPrompt": MiniMaxH3GlobalPrompt,
    "MiniMaxH3ShotList": MiniMaxH3ShotList,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MiniMaxH3LongVideoDirector": "MiniMax-H3 长视频导演（参数）",
    "MiniMaxH3GlobalPrompt": "MiniMax-H3 全局提示词",
    "MiniMaxH3ShotList": "MiniMax-H3 分镜头列表",
}
