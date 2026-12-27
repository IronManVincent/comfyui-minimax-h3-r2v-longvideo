"""工具函数：帧数计算、图片处理、节点调用辅助"""

import torch
import math
import logging
import comfy.utils
import nodes

# H3 常量
FPS = 24
FRAME_PER_TOKEN = (1, 4, 4, 4, 4)
AUDIO_SAMPLE_RATE = 32000

_LOG = logging.getLogger("MiniMaxH3-LongVideo")


def get_node_class(class_name):
    """从ComfyUI节点映射中获取节点类"""
    if class_name in nodes.NODE_CLASS_MAPPINGS:
        return nodes.NODE_CLASS_MAPPINGS[class_name]
    raise ValueError(f"节点未找到: {class_name}")


def call_node(class_name, **kwargs):
    """调用ComfyUI节点，返回结果元组"""
    cls = get_node_class(class_name)
    instance = cls()
    func = getattr(instance, cls.FUNCTION)  # 绑定方法，self自动传递
    return func(**kwargs)


def seconds_to_frames(seconds, fps=FPS):
    """秒转帧数"""
    return int(round(seconds * fps))


def frames_to_latent_steps(frame_count):
    """计算H3视频VAE的latent步数
    H3视频VAE的下采样公式：max(1, (n - 5) // 17 * 5 + 2)
    """
    if frame_count <= 1:
        return 1
    return max(1, (frame_count - 5) // 17 * 5 + 2)


def resize_image(image_tensor, width, height):
    """调整图片尺寸 [B,H,W,C] -> [B,height,width,3]"""
    samples = image_tensor[..., :3].movedim(-1, 1)
    samples = comfy.utils.common_upscale(samples, width, height, "lanczos", "crop")
    return samples.movedim(1, -1)


def parse_shots_data(shots_json):
    """解析分镜头数据JSON
    格式: {"shots": [{"id": "shot_1", "prompt": "...", "duration": 3, "seed": 12345, "enabled": true}]}
    """
    import json
    if not shots_json or shots_json.strip() == "":
        # 默认1段（用户要求最少1段），提示词强化景别约束和画面稳定
        return [
            {"id": "shot_1", "prompt": "极特写，人物面部，取景至锁骨，画面稳定无抖动，镜头固定，灵动表情，眨眼微笑，发丝飞扬，眼神明亮，禁止全身禁止中远景", "duration": 3, "seed": 42, "enabled": True}
        ]
    try:
        data = json.loads(shots_json)
        shots = data.get("shots", [])
        # 过滤启用的分镜头
        enabled = [s for s in shots if s.get("enabled", True)]
        if not enabled:
            raise ValueError("至少需要一个启用的分镜头")
        return enabled
    except json.JSONDecodeError as e:
        raise ValueError(f"分镜头数据JSON解析失败: {e}")


def _extend_audio_tail(waveform, target_length, sample_rate=32000):
    """用音频末尾的微小片段循环延伸，填补音频与目标长度的间隙

    不补静音（会导致拼接处可感知的静音间隙），而是用末尾约50ms的片段
    做平滑循环延伸。延伸部分在交叉淡入淡出区域（40ms）内，人耳几乎
    感知不到重复。

    Args:
        waveform: [B,C,L] 音频张量
        target_length: 目标长度（samples）
        sample_rate: 采样率

    Returns:
        延伸后的waveform [B,C,target_length]
    """
    current_len = waveform.shape[-1]
    if current_len >= target_length:
        return waveform[..., :target_length]

    need_pad = target_length - current_len
    # 取末尾50ms作为循环片段（至少100 samples）
    loop_len = max(int(sample_rate * 0.05), 100)
    loop_len = min(loop_len, current_len)  # 不超过当前长度
    loop_segment = waveform[..., -loop_len:].clone()

    # 在循环片段的开头和结尾做5ms fade，避免循环点咔嗒声
    fade_len = min(int(sample_rate * 0.005), loop_len // 4)
    if fade_len > 0:
        fade_in = torch.linspace(0, 1, fade_len, device=waveform.device)
        fade_out = torch.linspace(1, 0, fade_len, device=waveform.device)
        loop_segment[..., :fade_len] *= fade_in
        loop_segment[..., -fade_len:] *= fade_out

    # 循环延伸
    padded = waveform.clone()
    remaining = need_pad
    while remaining > 0:
        take = min(remaining, loop_len)
        padded = torch.cat([padded, loop_segment[..., :take]], dim=-1)
        remaining -= take

    return padded[..., :target_length]


def _trim_silence(waveform, sample_rate=32000, threshold_db=-45, min_silence_ms=20):
    """trim掉音频开头和结尾的静音

    MiniMax-H3生成的音频开头和结尾可能有静音（淡入淡出），导致拼接时出现
    可感知的间隙。本函数检测并trim掉首尾低于阈值的静音。

    Args:
        waveform: [B,C,L] 音频张量
        sample_rate: 采样率
        threshold_db: 静音阈值（dB），低于此值视为静音
        min_silence_ms: 最小静音时长（毫秒），短于此的不trim

    Returns:
        trim后的waveform [B,C,L']
    """
    if waveform.shape[-1] == 0:
        return waveform

    # 计算每帧的RMS（10ms粒度）
    frame_size = max(int(sample_rate * 0.01), 1)  # 10ms
    n_frames = waveform.shape[-1] // frame_size
    if n_frames == 0:
        return waveform

    # 取第一个batch/channel的能量作为参考（多通道应该一致）
    mono = waveform[0, 0] if waveform.dim() >= 2 else waveform[0]
    rms_list = []
    for i in range(n_frames):
        frame = mono[i*frame_size:(i+1)*frame_size]
        rms = torch.sqrt(torch.mean(frame.float()**2))
        rms_db = 20 * torch.log10(rms + 1e-10)
        rms_list.append(rms_db.item())

    threshold = threshold_db
    min_silence_frames = max(int(min_silence_ms / 10), 1)

    # 找开头第一个非静音帧
    start_frame = 0
    silence_count = 0
    for i, db in enumerate(rms_list):
        if db < threshold:
            silence_count += 1
            if silence_count >= min_silence_frames:
                start_frame = i + 1
        else:
            break

    # 找结尾最后一个非静音帧
    end_frame = n_frames
    silence_count = 0
    for i in range(n_frames - 1, -1, -1):
        if rms_list[i] < threshold:
            silence_count += 1
            if silence_count >= min_silence_frames:
                end_frame = i
        else:
            break

    if start_frame >= end_frame:
        return waveform  # 全是静音，不trim

    start_sample = start_frame * frame_size
    end_sample = end_frame * frame_size

    trimmed = waveform[..., start_sample:end_sample]
    if trimmed.shape[-1] > 0:
        return trimmed
    return waveform


def concat_audio(audio_list, crossfade_ms=100, target_lengths=None,
                 normalize_loudness=True, max_gain_db=6.0, min_gain_db=-3.0):
    """拼接多个音频字典，使用100ms等功率交叉淡入淡出（equal-power crossfade）

    社区成熟方案（参考H3 Motion Context v0.2.0和ComfyUI-H3-Multishot）：
    1. trim掉每段音频首尾的静音（MiniMax-H3生成的音频自带淡入淡出静音）
    2. 以各段RMS中位数为目标做逐段响度归一化（增益钳制在 min_gain_db ~ max_gain_db）
    3. 100ms等功率交叉淡入淡出拼接（不使用末尾循环延伸，避免可感知的重复）

    Args:
        audio_list: [{"waveform": [B,C,L], "sample_rate": int}, ...]
        crossfade_ms: 交叉淡入淡出时长（毫秒），默认100ms
        target_lengths: 每段音频对应的目标长度（samples），用于pad对齐。
                        如果为None，不做对齐。
        normalize_loudness: 是否按各段RMS中位数做响度归一化
        max_gain_db: 单段最大提升增益
        min_gain_db: 单段最大衰减增益

    Returns:
        {"waveform": [B,C,L], "sample_rate": int} 或 None
    """
    if not audio_list:
        return None
    if len(audio_list) == 1:
        result = audio_list[0]
        if result is not None:
            # trim首尾静音
            wf = _trim_silence(result["waveform"], result["sample_rate"])
            # 仅截断过长的，不做循环延伸
            if target_lengths and len(target_lengths) > 0:
                target = target_lengths[0]
                if wf.shape[-1] > target:
                    wf = wf[..., :target]
            result = {"waveform": wf, "sample_rate": result["sample_rate"]}
        return result

    waveforms = []
    for i, a in enumerate(audio_list):
        if a is None:
            continue
        wf = a["waveform"]
        sr = a["sample_rate"]

        # Step 1: trim首尾静音（关键！解决MiniMax-H3音频开头静音导致的拼接间隙）
        original_len = wf.shape[-1]
        wf = _trim_silence(wf, sr)
        trimmed_len = wf.shape[-1]
        if trimmed_len < original_len:
            _LOG.info(f"[concat_audio] 第{i+1}段音频trim静音: {original_len} -> {trimmed_len} samples (去掉{original_len-trimmed_len}={ (original_len-trimmed_len)/sr*1000:.0f}ms)")

        # Step 2: 长度对齐（仅截断过长的，不做循环延伸避免重复）
        if target_lengths and i < len(target_lengths):
            target = target_lengths[i]
            if wf.shape[-1] > target:
                wf = wf[..., :target]
        waveforms.append(wf)

    if not waveforms:
        return None

    # Step 1.5: 逐段响度归一化（以各段RMS中位数为目标，避免后段衰减/前段过响）
    # 同时做峰值保护：单段增益不能把峰值推过峰值上限，避免削波失真
    peak_ceiling_db = -1.0
    peak_ceiling = 10.0 ** (peak_ceiling_db / 20.0)
    if normalize_loudness and len(waveforms) > 1:
        rms_dbs = []
        peaks_db = []
        for wf in waveforms:
            rms = torch.sqrt(torch.mean(wf.float() ** 2) + 1e-12)
            rms_dbs.append((20.0 * torch.log10(rms + 1e-10)).item())
            peaks_db.append((20.0 * torch.log10(torch.max(torch.abs(wf.float())) + 1e-10)).item())
        target_db = sorted(rms_dbs)[len(rms_dbs) // 2]
        for i, wf in enumerate(waveforms):
            desired_gain = max(min_gain_db, min(max_gain_db, target_db - rms_dbs[i]))
            peak_headroom = peak_ceiling_db - peaks_db[i]
            gain_db = min(desired_gain, peak_headroom)
            if abs(gain_db) > 0.01:
                gain = 10.0 ** (gain_db / 20.0)
                waveforms[i] = wf * gain
                if gain_db < desired_gain - 0.01:
                    _LOG.info(f"[concat_audio] 第{i+1}段响度归一化: {rms_dbs[i]:.2f}dB -> {rms_dbs[i]+gain_db:.2f}dB (gain {gain_db:+.2f}dB，峰值保护限制，原目标 {target_db:.2f}dB)")
                else:
                    _LOG.info(f"[concat_audio] 第{i+1}段响度归一化: {rms_dbs[i]:.2f}dB -> {target_db:.2f}dB (gain {gain_db:+.2f}dB)")
            else:
                _LOG.info(f"[concat_audio] 第{i+1}段响度已对齐: {rms_dbs[i]:.2f}dB (目标 {target_db:.2f}dB)")

    sr = audio_list[0]["sample_rate"]
    crossfade_samples = int(sr * crossfade_ms / 1000)  # 40ms = 1280 samples @ 32kHz

    # 等功率交叉淡入淡出曲线（sqrt保证功率恒定）
    fade_out = torch.sqrt(torch.linspace(1.0, 0.0, crossfade_samples, device=waveforms[0].device))
    fade_in = torch.sqrt(torch.linspace(0.0, 1.0, crossfade_samples, device=waveforms[0].device))

    result = waveforms[0].clone()

    for i in range(1, len(waveforms)):
        next_wave = waveforms[i]
        # 确保交叉区域不超过较短音频的长度
        cf = min(crossfade_samples, result.shape[-1], next_wave.shape[-1])
        if cf < 2:
            # 音频太短，直接拼接
            result = torch.cat([result, next_wave], dim=-1)
            continue

        # 取当前结果的最后cf帧做淡出
        tail = result[..., -cf:].clone()
        # 取下一段的前cf帧做淡入
        head = next_wave[..., :cf].clone()

        # 等功率交叉淡入淡出
        crossfaded = tail * fade_out[-cf:] + head * fade_in[:cf]

        # 拼接：去掉当前结果的最后cf帧，加上交叉区域，加上下一段剩余部分
        result = torch.cat([result[..., :-cf], crossfaded, next_wave[..., cf:]], dim=-1)

    # 交叉淡化叠加后可能出现瞬时过峰：整体等比下调到峰值上限，保持波形不失真
    peak = float(torch.max(torch.abs(result.float())).item())
    if peak > peak_ceiling:
        scale = peak_ceiling / peak
        result = result * scale
        _LOG.info(f"[concat_audio] 拼接后峰值 {20*math.log10(peak):.2f}dBFS 超过上限 {peak_ceiling_db:.1f}dBFS，整体等比下调 {20*math.log10(scale):.2f}dB（无削波）")

    return {"waveform": result, "sample_rate": sr}


def _as_bcf_tensor(audio):
    """把 ComfyUI AUDIO 字典的 waveform 规范为 [1, C, L] float32 CPU 张量。"""
    if not isinstance(audio, dict) or audio.get("waveform") is None:
        return None
    wf = audio["waveform"]
    if not torch.is_tensor(wf):
        return None
    wf = wf.detach().float().cpu()
    if wf.ndim == 1:
        wf = wf.unsqueeze(0).unsqueeze(0)
    elif wf.ndim == 2:
        wf = wf.unsqueeze(0)
    elif wf.ndim > 3:
        wf = wf.reshape(-1, wf.shape[-2], wf.shape[-1])
    if wf.shape[0] != 1:
        wf = wf[:1]
    return wf


def _resample_waveform(wf, src_sr, dst_sr):
    """线性重采样 [1,C,L]；长度按目标采样率四舍五入。"""
    if wf is None or int(src_sr) == int(dst_sr):
        return wf
    src_sr, dst_sr = int(src_sr), int(dst_sr)
    if src_sr <= 0 or dst_sr <= 0:
        return wf
    new_len = max(1, int(round(wf.shape[-1] * dst_sr / src_sr)))
    return torch.nn.functional.interpolate(
        wf, size=new_len, mode="linear", align_corners=False
    )


def _fit_length(wf, target_len, loop_if_short=False, crossfade_ms=500):
    """把 [1,C,L] 对齐到目标长度；可选带交叉淡化循环。"""
    if wf.shape[-1] >= target_len:
        return wf[..., :target_len]
    if not loop_if_short or wf.shape[-1] <= 0:
        pad = torch.zeros((wf.shape[0], wf.shape[1], target_len - wf.shape[-1]),
                          dtype=wf.dtype, device=wf.device)
        return torch.cat([wf, pad], dim=-1)
    sr = AUDIO_SAMPLE_RATE
    cf = max(2, min(int(sr * crossfade_ms / 1000), wf.shape[-1] // 4))
    fade_out = torch.sqrt(torch.linspace(1.0, 0.0, cf, dtype=wf.dtype, device=wf.device))
    fade_in = torch.sqrt(torch.linspace(0.0, 1.0, cf, dtype=wf.dtype, device=wf.device))
    result = wf.clone()
    while result.shape[-1] < target_len:
        tail = result[..., -cf:] * fade_out
        head = wf[..., :cf] * fade_in
        result = torch.cat([result[..., :-cf], tail + head, wf[..., cf:]], dim=-1)
    return result[..., :target_len]


def _rms_db(wf):
    rms = torch.sqrt(torch.mean(wf.float() ** 2) + 1e-12)
    return float((20.0 * torch.log10(rms + 1e-10)).item())


def _apply_fade(wf, sr, fade_in_ms=300, fade_out_ms=600):
    """首尾淡入淡出，避免切镜/起止处爆音。"""
    if wf is None or wf.shape[-1] < 4:
        return wf
    n = wf.shape[-1]
    fi = max(0, min(int(sr * fade_in_ms / 1000), n // 4))
    fo = max(0, min(int(sr * fade_out_ms / 1000), n // 3))
    out = wf.clone()
    if fi > 1:
        ramp = torch.linspace(0.0, 1.0, fi, dtype=out.dtype, device=out.device)
        out[..., :fi] *= ramp
    if fo > 1:
        ramp = torch.linspace(1.0, 0.0, fo, dtype=out.dtype, device=out.device)
        out[..., -fo:] *= ramp
    return out


def _scene_activity_envelope(scene_wf, sr, frame_ms=20, hop_ms=10):
    """按场景音 RMS 生成 0~1 活动度包络，用于音乐侧链压低。"""
    if scene_wf is None or scene_wf.shape[-1] < 4:
        return None
    mono = scene_wf.mean(dim=1, keepdim=False)  # [1, L]
    frame = max(1, int(sr * frame_ms / 1000))
    hop = max(1, int(sr * hop_ms / 1000))
    n = mono.shape[-1]
    if n <= frame:
        return torch.zeros(1, dtype=torch.float32)
    starts = list(range(0, max(1, n - frame + 1), hop))
    vals = []
    for s in starts:
        seg = mono[..., s:s + frame]
        vals.append(float(torch.sqrt(torch.mean(seg ** 2) + 1e-12).item()))
    import math as _math
    db = [20.0 * _math.log10(max(v, 1e-10)) for v in vals]
    med = sorted(db)[len(db) // 2]
    # 低于典型场景响度 -6dB 视为安静，高于典型响度视为有动作/人声
    act = [max(0.0, min(1.0, (d - (med - 6.0)) / 6.0)) for d in db]
    # 5 点滑动平均，避免增益抖动
    smooth = []
    for i in range(len(act)):
        lo, hi = max(0, i - 2), min(len(act), i + 3)
        smooth.append(sum(act[lo:hi]) / (hi - lo))
    env = torch.tensor(smooth, dtype=torch.float32).view(1, 1, -1)
    if env.shape[-1] > 1:
        env = torch.nn.functional.interpolate(env, size=n, mode="linear", align_corners=False)
    else:
        env = env.view(-1).repeat(n)
    return env.view(-1)


def mix_music_track(scene_audio, music_audio, target_duration_s=None,
                    music_mix_db=-12.0, duck_db=-4.0,
                    fade_in_ms=300, fade_out_ms=600,
                    loop_music_if_short=True, peak_ceiling_db=-1.0):
    """将全片统一连续配乐混入逐镜场景音（背景音乐轨与画面音轨解耦）。

    - 场景音：保留每镜独立生成的环境音/动作音/呼吸声，按镜头硬切拼接；
    - 配乐：同一条连续器乐曲覆盖全片，不做逐镜重置，从根本上消除跨镜配乐跳变；
    - 响度：以场景音整体 RMS 为基准，music_mix_db 为负值（默认 -12dB）；
    - 侧链：场景音活动度高时把配乐再压低 duck_db（默认 -4dB），保证环境音清晰；
    - 峰值：混合后若超过 -1dBFS 则整体等比下调，避免削波。

    Args:
        scene_audio: 场景音 AUDIO 字典（可为 None）
        music_audio: 统一配乐 AUDIO 字典
        target_duration_s: 成片时长（秒）；None 则以场景音长度为准
        music_mix_db: 配乐相对场景音 RMS 的电平（dB，建议 -14 ~ -8）
        duck_db: 场景活动时的侧链压低量（dB，负值）
    Returns:
        混合后的 AUDIO 字典 {"waveform": [1,C,L], "sample_rate": int}
    """
    scene = _as_bcf_tensor(scene_audio)
    music = _as_bcf_tensor(music_audio)
    if music is None:
        return scene_audio
    sr = int((scene_audio or {}).get("sample_rate") or (music_audio or {}).get("sample_rate") or AUDIO_SAMPLE_RATE)
    if scene is not None:
        scene = _resample_waveform(scene, (scene_audio or {}).get("sample_rate", sr), sr)
    music = _resample_waveform(music, music_audio.get("sample_rate", sr), sr)

    if target_duration_s and target_duration_s > 0:
        target_len = int(round(float(target_duration_s) * sr))
    elif scene is not None:
        target_len = int(scene.shape[-1])
    else:
        target_len = int(music.shape[-1])

    if scene is not None:
        scene = _fit_length(scene, target_len, loop_if_short=False)
    music = _fit_length(music, target_len, loop_if_short=loop_music_if_short)

    # 声道数对齐：任一为立体声则输出立体声
    channels = max(scene.shape[1] if scene is not None else 1, music.shape[1])
    if scene is not None and scene.shape[1] < channels:
        scene = scene.repeat(1, channels, 1)
    if music.shape[1] < channels:
        music = music.repeat(1, channels, 1)

    scene_db = _rms_db(scene) if scene is not None else -24.0
    # 场景音整体归一化基准（保留原有动态），配乐按相对电平对齐
    music_target_db = scene_db + float(music_mix_db)
    music_db = _rms_db(music)
    gain_db = music_target_db - music_db
    music = music * (10.0 ** (gain_db / 20.0))
    music = _apply_fade(music, sr, fade_in_ms=fade_in_ms, fade_out_ms=fade_out_ms)

    # 侧链压低：按场景活动度包络逐段压低配乐
    duck_range = (0.0, 0.0)
    if scene is not None and float(duck_db) < 0.0:
        env = _scene_activity_envelope(scene, sr)
        if env is not None and env.numel() > 0:
            n = music.shape[-1]
            env = env[:n]
            if env.numel() < n:
                env = torch.cat([env, env[-1:].repeat(n - env.numel())])
            act = env.to(music.dtype)
            duck_gain_db = float(duck_db) * act
            music = music * torch.pow(10.0, duck_gain_db / 20.0).view(1, 1, -1)
            duck_range = (float(duck_gain_db.min().item()), float(duck_gain_db.max().item()))

    mixed = music if scene is None else scene + music
    peak = float(torch.max(torch.abs(mixed)).item()) if mixed.numel() else 0.0
    ceil = 10.0 ** (peak_ceiling_db / 20.0)
    scaled = False
    if peak > ceil:
        mixed = mixed * (ceil / peak)
        scaled = True
    _LOG.info(
        "[mix_music] 统一配乐混音完成: 时长=%.2fs sr=%d sceneRMS=%.2fdB musicTarget=%.2fdB "
        "gain=%+.2fdB duck=[%.2f,%.2f]dB peak=%.2fdB%s",
        target_len / sr, sr, scene_db, music_target_db, gain_db,
        duck_range[0], duck_range[1],
        20.0 * math.log10(max(peak, 1e-10)),
        "（峰值保护已整体下调）" if scaled else "",
    )
    return {"waveform": mixed, "sample_rate": sr}


def _find_ffmpeg():
    """定位可用的 ffmpeg：优先 imageio_ffmpeg 自带二进制（已支持 vidstab），再退回 PATH。"""
    import shutil
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe:
            return exe
    except Exception:
        pass
    return shutil.which("ffmpeg")


def stabilize_video_frames(images_u8, fps=FPS, smoothing=20, zoom=3.0,
                           maxshift=30, maxangle=0.04, shakiness=5):
    """对单个镜头的 uint8 帧序列做轻量 vidstab 双遍防抖。

    输入/输出: CPU uint8 张量 [T,H,W,3]（RGB）。仅做全局平移/轻微旋转平滑，
    不修改表情与构图内容。任何异常或帧数不一致时安全返回原帧。

    为什么放在单镜头内：分镜头之间是硬切，整片全局防抖会把切点误当运动；
    逐镜检测/变换后再硬切拼接，既稳又不产生切点残影。
    """
    try:
        import os
        import shutil
        import subprocess
        import tempfile
        import numpy as np

        if images_u8 is None or images_u8.ndim != 4 or images_u8.shape[0] < 8:
            return images_u8
        ffmpeg = _find_ffmpeg()
        if not ffmpeg:
            _LOG.warning("[stabilize] 未找到 ffmpeg，跳过防抖")
            return images_u8

        arr = images_u8.detach().cpu().numpy().astype(np.uint8, copy=False)
        t, h, w = int(arr.shape[0]), int(arr.shape[1]), int(arr.shape[2])
        tmp = tempfile.mkdtemp(prefix="h3_longvideo_stab_")
        try:
            in_mp4 = os.path.join(tmp, "in.mp4")
            out_mp4 = os.path.join(tmp, "out.mp4")
            trf = "transforms.trf"
            cmd_in = [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{w}x{h}", "-r", str(int(fps)), "-i", "-",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12",
                "-pix_fmt", "yuv420p", in_mp4,
            ]
            subprocess.run(cmd_in, input=arr.tobytes(), check=True, cwd=tmp, timeout=120)
            detect = (f"vidstabdetect=shakiness={float(shakiness):.1f}:accuracy=15:"
                      f"stepsize=6:mincontrast=0.2:show=0:result={trf}")
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", in_mp4,
                 "-vf", detect, "-an", "-f", "null", "-"],
                check=True, cwd=tmp, timeout=120,
            )
            transform = (f"vidstabtransform=input={trf}:smoothing={int(smoothing)}:"
                         f"optzoom=0:zoom={float(zoom):.1f}:maxshift={int(maxshift)}:"
                         f"maxangle={float(maxangle):.3f}:interpol=bicubic:crop=black")
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", in_mp4,
                 "-vf", transform, "-an", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "12", "-pix_fmt", "yuv420p", out_mp4],
                check=True, cwd=tmp, timeout=180,
            )
            import cv2
            cap = cv2.VideoCapture(out_mp4)
            frames = []
            while True:
                ok, bgr = cap.read()
                if not ok:
                    break
                frames.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            cap.release()
            if len(frames) != t:
                _LOG.warning(f"[stabilize] 防抖输出帧数不一致({len(frames)}!={t})，安全回退原帧")
                return images_u8
            out = torch.from_numpy(np.stack(frames, axis=0).astype(np.uint8))
            _LOG.info(f"[stabilize] 镜头防抖完成: {t}帧 {w}x{h} (smoothing={smoothing}, zoom={zoom})")
            return out
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    except Exception as e:
        _LOG.warning(f"[stabilize] 防抖失败，安全回退原帧: {e}")
        return images_u8


def deflicker_video_frames(images_u8, strength=1.0, temporal_sigma=2.0,
                           max_gain=0.06):
    """逐镜低频亮度稳定：抑制 H3 背景间歇性亮度闪烁，不重绘、不磨皮。

    原理（社区常用时域亮度 Deflicker 思路）：
    1) 对每帧提取低分辨率低频亮度场（只保留背景/环境照明，不碰五官与纹理高频）；
    2) 沿时间做对称高斯平滑，仅保留缓慢的光线变化；
    3) 用「平滑场 / 当前场」得到逐像素低频增益，限制在 ±max_gain 内并空间平滑后
       乘回 RGB。脸部、衣物等原本稳定的区域比值≈1，不会被改亮/改暗；
    4) 若整镜低频亮度时域残差很小（正常稳定镜头），自动跳过，避免无谓处理。

    输入/输出: CPU uint8 张量 [T,H,W,3]（RGB）。任何异常安全回退原帧。
    """
    try:
        import numpy as np
        import cv2

        if images_u8 is None or images_u8.ndim != 4 or images_u8.shape[0] < 4:
            return images_u8

        arr = images_u8.detach().cpu().numpy().astype(np.float32, copy=False)
        t, h, w = int(arr.shape[0]), int(arr.shape[1]), int(arr.shape[2])
        if h < 32 or w < 32:
            return images_u8

        # 1) 低频亮度场：8× 降采样 + 高斯模糊，只保留环境照明明暗
        ds = max(1, min(8, w // 40, h // 40))
        sw, sh = max(2, w // ds), max(2, h // ds)
        lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
        low = []
        for i in range(t):
            small = cv2.resize(lum[i], (sw, sh), interpolation=cv2.INTER_AREA)
            small = cv2.GaussianBlur(small, (0, 0), 2.5)
            low.append(cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR))
        low = np.stack(low, axis=0)  # [T,H,W]

        # 2) 对称高斯时间平滑（边界重复，避免首尾变暗/变亮）
        sig = max(0.5, float(temporal_sigma))
        radius = max(1, int(round(3.0 * sig)))
        offsets = np.arange(-radius, radius + 1)
        kernel = np.exp(-0.5 * (offsets / sig) ** 2)
        kernel = kernel / kernel.sum()
        smooth = np.zeros_like(low)
        for off, weight in zip(offsets, kernel):
            idx = np.clip(np.arange(t) + int(off), 0, t - 1)
            smooth += float(weight) * low[idx]

        # 3) 低频时域残差：稳定镜头残差很小，直接跳过
        flicker_in = float(np.mean(np.abs(smooth - low)))
        if flicker_in < 0.35:
            _LOG.info(f"[deflicker] 镜头亮度稳定（残差={flicker_in:.2f}），跳过")
            return images_u8

        gain = np.clip(smooth / np.maximum(low, 1.0), 1.0 - float(max_gain),
                       1.0 + float(max_gain))
        gain = 1.0 + (gain - 1.0) * float(np.clip(strength, 0.0, 1.0))
        gblur = max(2.5, min(w, h) / 80.0)
        out = np.empty_like(arr)
        for i in range(t):
            g = cv2.GaussianBlur(gain[i], (0, 0), gblur)
            out[i] = np.clip(arr[i] * g[..., None], 0.0, 255.0)
        _LOG.info(f"[deflicker] 镜头低频亮度稳定完成: {t}帧 {w}x{h} "
                  f"(残差={flicker_in:.2f}, strength={float(strength):.2f}, "
                  f"max_gain={float(max_gain):.2f})")
        return torch.from_numpy(np.rint(out).astype(np.uint8))
    except Exception as e:
        _LOG.warning(f"[deflicker] 低频亮度稳定失败，安全回退原帧: {e}")
        return images_u8


def ceramic_grade_video_frames(images_u8, wb_r=0.97, wb_g=1.00, wb_b=1.06,
                               exposure_ev=0.0, mid_gamma=1.0, glow_strength=0.0,
                               skin_brighten=3.0, reduce_yellow=3.0, rosy=1.0,
                               texture_restore=1.0, auto_exposure=True):
    """非生成式视频瓷感调色（逐帧 LAB 皮肤蒙版 + 全镜头统一影调）。

    针对 H3 生成的暖黄/油光成片：
    1) 中性偏冷白平衡（R 略降、B 略升）去掉橙黄环境染色；
    2) 线性曝光 + 柔肩高光 + 奶油柔光，提亮但不把白上衣/窗光推爆；
    3) 纯色彩 YCrCb/HSV 皮肤蒙版（不依赖 MediaPipe，不抖动），在 LAB 低频层
       提亮、去黄(b↓)、轻增粉(a↑)，高频纹理按比例回叠，保留毛孔细纹不磨皮。
    曝光/提亮参数按整个镜头抽样计算一次，保证镜头内不闪烁。
    输入/输出: CPU uint8 张量 [T,H,W,3]（RGB）。任何异常时安全返回原帧。
    """
    try:
        import numpy as np
        import cv2

        if images_u8 is None or images_u8.ndim != 4 or images_u8.shape[0] == 0:
            return images_u8
        arr_all = images_u8.detach().cpu().numpy()
        t = int(arr_all.shape[0])
        h, w = int(arr_all.shape[1]), int(arr_all.shape[2])

        ev, gm, gs, br, dy, ro = (float(exposure_ev), float(mid_gamma),
                                  float(glow_strength), float(skin_brighten),
                                  float(reduce_yellow), float(rosy))
        tr = float(texture_restore)
        if auto_exposure:
            # 抽样整镜最多 5 帧，一次性求镜头级参数（避免逐帧自动曝光闪烁）
            sample_idx = sorted(set(int(round(i * (t - 1) / max(1, min(5, t) - 1)))
                                    for i in range(min(5, t))))
            exp_vals = []
            for si in sample_idx:
                x0 = arr_all[si].astype(np.float32) / 255.0
                lum0 = 0.299 * x0[..., 0] + 0.587 * x0[..., 1] + 0.114 * x0[..., 2]
                p50, p90, p95 = [float(v) for v in np.percentile(lum0, [50, 90, 95])]
                exp_vals.append(0.55 * p50 + 0.25 * p90 + 0.20 * p95)
            exp_idx = float(np.median(exp_vals))
            lift = float(np.clip((0.70 - exp_idx) / (0.70 - 0.44), 0.0, 1.0))
            # 只对偏暗镜头补光；已经明亮的镜头不额外抬曝光/提亮肤色，避免高光发白
            ev = 0.12 * lift
            gm = 1.0 + 0.03 * lift
            gs = 0.02 * lift
            br = 3.0 * lift
        wb = np.array([float(wb_r), float(wb_g), float(wb_b)], dtype=np.float32)[None, None, :]
        knee, ceil = 0.94, 0.985
        prev_mask = None
        outs = []
        for i in range(t):
            x = arr_all[i].astype(np.float32) / 255.0
            x = x * wb
            if ev > 1e-4:
                x = x * (2.0 ** ev)
            shoulder = 0.86
            over = np.maximum(x - shoulder, 0.0)
            x = np.minimum(x, shoulder) + (1.0 - shoulder) * (
                1.0 - np.exp(-over / (1.0 - shoulder)))
            if abs(gm - 1.0) > 1e-4:
                x = 1.0 - np.power(np.clip(1.0 - x, 0.0, 1.0), gm)
            if gs > 1e-4:
                lum = 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
                hl = np.clip((lum - 0.58) / 0.42, 0.0, 1.0)
                sig = max(3.0, min(h, w) * 0.012)
                halo = cv2.GaussianBlur((hl * lum).astype(np.float32), (0, 0), sig)
                halo = halo / max(float(halo.max()), 1e-5)
                x = 1.0 - (1.0 - x) * (1.0 - gs * halo[..., None])
            x = np.clip(x, 0.0, 1.0)
            mid8 = (x * 255.0 + 0.5).astype(np.uint8)

            ycrcb = cv2.cvtColor(mid8, cv2.COLOR_RGB2YCrCb)
            hsv = cv2.cvtColor(mid8, cv2.COLOR_RGB2HSV)
            Y = ycrcb[..., 0].astype(np.int16)
            Cr = ycrcb[..., 1].astype(np.int16)
            Cb = ycrcb[..., 2].astype(np.int16)
            S = hsv[..., 1].astype(np.int16)
            skin = ((Cr >= 133) & (Cr <= 178) & (Cb >= 75) & (Cb <= 132) &
                    (Y >= 45) & (Y <= 245) & (S >= 25) & (S <= 175)).astype(np.uint8)
            skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
            skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            sm = cv2.GaussianBlur(skin.astype(np.float32), (0, 0), 7.0) * skin
            if prev_mask is not None:
                sm = 0.65 * sm + 0.35 * prev_mask
            prev_mask = sm
            if float(sm.mean()) >= 1e-4:
                lab = cv2.cvtColor(mid8, cv2.COLOR_RGB2LAB).astype(np.float32)
                L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
                sig_l = max(1.2, min(h, w) * 0.0022)
                L_low = cv2.GaussianBlur(L, (0, 0), sig_l)
                H = L - L_low
                skin_g = 1.0 + max(br, 0.0) * 0.025
                L_low2 = 255.0 * np.power(np.clip(L_low / 255.0, 0.0, 1.0), 1.0 / skin_g)
                L2 = np.clip(L_low2 + H * tr, 0, 255)
                a2 = np.clip(a + ro, 0, 255)
                b2 = np.clip(b - dy, 0, 255)
                L_out = L * (1.0 - sm) + L2 * sm
                a_out = a * (1.0 - sm) + a2 * sm
                b_out = b * (1.0 - sm) + b2 * sm
                lab2 = np.stack([L_out, a_out, b_out], axis=-1)
                mid8 = cv2.cvtColor(np.clip(lab2, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
                x = mid8.astype(np.float32) / 255.0
            over_hl = np.maximum(x - knee, 0.0)
            x = np.where(x > knee, knee + (ceil - knee) * (1.0 - np.exp(-over_hl / (ceil - knee))), x)
            outs.append((np.clip(x, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8))
        out_t = torch.from_numpy(np.stack(outs, axis=0))
        _LOG.info(f"[ceramic_grade] 视频瓷感调色完成: {t}帧 {w}x{h} "
                  f"(EV+{ev:.2f}, gamma={gm:.2f}, 去黄b-{dy:.1f}, 提亮L+{br:.1f}, 增粉a+{ro:.1f})")
        return out_t
    except Exception as e:
        _LOG.warning(f"[ceramic_grade] 调色失败，安全回退原帧: {e}")
        return images_u8
