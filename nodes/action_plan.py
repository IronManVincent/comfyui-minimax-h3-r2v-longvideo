"""动作迁移动态时长 / 分段 / 音频检测节点。

根据当前生效的参考视频（原始视频或外部白模视频）自动推导：
- H3 合法的 17n+5 帧数（24fps）
- SeedVR2 每段 81 帧的循环次数
- RIFE 每段 27 帧的循环次数与最终应保留帧数
- 参考视频是否带可用音轨
- 参考视频横竖屏方向

无参考视频（仅参考图 + 提示词）时回退到手动秒数。
"""

import math

import torch


def _detect_audio(audio):
    """安全检测 AUDIO 是否有可用波形；VHS 无音轨时访问会抛异常。"""
    if audio is None:
        return False
    try:
        if isinstance(audio, dict):
            waveform = audio.get("waveform")
        elif hasattr(audio, "__getitem__"):
            waveform = audio["waveform"]
        else:
            return False
        if waveform is None:
            return False
        if isinstance(waveform, torch.Tensor):
            if waveform.numel() == 0:
                return False
            peak = float(waveform.detach().abs().max().item())
            return peak > 1e-4
        # 兼容 numpy 数组 / list
        arr = torch.as_tensor(waveform)
        if arr.numel() == 0:
            return False
        return float(arr.detach().abs().max().item()) > 1e-4
    except Exception:
        return False


def _legal_h3_length(raw_frames):
    """把任意帧数向上对齐到 MiniMax H3 的 17n+5 合法长度。"""
    base = max(5, int(round(raw_frames)))
    length = base + ((5 - base % 17) % 17)
    # H3 节点上限 3600；17*211+5 = 3592 是最大合法值
    if length > 3600:
        length = 3592
    return length


class MiniMaxH3ActionPlan:
    """计算动作迁移 H3 / SeedVR2 / RIFE 的动态计划。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "fallback_seconds": (
                    "FLOAT",
                    {
                        "default": 10.0,
                        "min": 1.0,
                        "max": 120.0,
                        "step": 0.1,
                        "tooltip": "无参考视频（仅参考图+提示词）时使用的时长；有参考视频时忽略。",
                    },
                ),
            },
            "optional": {
                "frames": ("IMAGE", {"tooltip": "当前生效的参考视频/白模帧；空接时为 None。"}),
                "audio": ("AUDIO", {"tooltip": "当前生效的参考音轨；用于自动检测是否有可用音频。"}),
            },
        }

    RETURN_TYPES = ("INT", "FLOAT", "INT", "INT", "INT", "BOOLEAN", "BOOLEAN")
    RETURN_NAMES = (
        "h3_length",
        "duration",
        "seedvr_chunks",
        "rife_chunks",
        "rife_total_frames",
        "has_audio",
        "is_landscape",
    )
    FUNCTION = "plan"
    CATEGORY = "MiniMaxH3/ActionTransfer"

    def plan(self, fallback_seconds=10.0, frames=None, audio=None):
        frame_count = 0
        is_landscape = False
        if frames is not None:
            try:
                frame_count = int(frames.shape[0])
                # ComfyUI IMAGE: [B, H, W, C]
                is_landscape = bool(int(frames.shape[2]) > int(frames.shape[1]))
            except Exception:
                frame_count = 0

        if frame_count > 0:
            length = _legal_h3_length(frame_count)
        else:
            length = _legal_h3_length(fallback_seconds * 24.0)

        seedvr_chunks = max(1, int(math.ceil(length / 81.0)))
        # RIFE 每段固定取 66 个输出帧（60fps 下 1.1s）；分段起点按 1.1s 步进并重叠 1 源帧，
        # 拼接后裁到 round(length*2.5) 帧，保证任意时长都能精确覆盖。
        rife_total_frames = max(1, int(round(length * 2.5)))
        rife_chunks = max(1, int(math.ceil(rife_total_frames / 66.0)))
        has_audio = _detect_audio(audio)
        duration = length / 24.0
        return (
            int(length),
            float(duration),
            int(seedvr_chunks),
            int(rife_chunks),
            int(rife_total_frames),
            bool(has_audio),
            bool(is_landscape),
        )


NODE_CLASS_MAPPINGS = {
    "MiniMaxH3ActionPlan": MiniMaxH3ActionPlan,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "MiniMaxH3ActionPlan": "MiniMax-H3 动作迁移计划（时长/分段/音频/横竖屏）",
}