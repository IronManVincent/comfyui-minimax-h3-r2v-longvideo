"""MiniMax-H3 长视频导演节点包
动态分镜头管理，循环生成多段视频，自动latent传递和拼接
"""

import os
import sys
import importlib
import importlib.util

WEB_DIRECTORY = "./web"

# 动态导入nodes子模块
_NODE_MODULES = ["director", "utils", "wallpaper_tone", "face_tier_gate", "action_plan"]
for mod_name in _NODE_MODULES:
    try:
        importlib.import_module(f".nodes.{mod_name}", __name__)
    except Exception as e:
        print(f"[MiniMaxH3-LongVideo] 导入 {mod_name} 失败: {e}")

# 收集节点映射
NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

try:
    from .nodes.director import NODE_CLASS_MAPPINGS as _d_mappings
    from .nodes.director import NODE_DISPLAY_NAME_MAPPINGS as _d_display
    NODE_CLASS_MAPPINGS.update(_d_mappings)
    NODE_DISPLAY_NAME_MAPPINGS.update(_d_display)
except Exception as e:
    print(f"[MiniMaxH3-LongVideo] 加载导演节点失败: {e}")

try:
    from .nodes.wallpaper_tone import NODE_CLASS_MAPPINGS as _w_mappings
    from .nodes.wallpaper_tone import NODE_DISPLAY_NAME_MAPPINGS as _w_display
    NODE_CLASS_MAPPINGS.update(_w_mappings)
    NODE_DISPLAY_NAME_MAPPINGS.update(_w_display)
    print(f"[MiniMaxH3-LongVideo] 已加载壁纸通透校正节点: {list(_w_mappings.keys())}")
except Exception as e:
    print(f"[MiniMaxH3-LongVideo] 加载壁纸通透校正节点失败: {e}")

try:
    from .nodes.face_tier_gate import NODE_CLASS_MAPPINGS as _g_mappings
    from .nodes.face_tier_gate import NODE_DISPLAY_NAME_MAPPINGS as _g_display
    NODE_CLASS_MAPPINGS.update(_g_mappings)
    NODE_DISPLAY_NAME_MAPPINGS.update(_g_display)
    print(f"[MiniMaxH3-LongVideo] 已加载人脸质检/自动分档节点: {list(_g_mappings.keys())}")
except Exception as e:
    print(f"[MiniMaxH3-LongVideo] 加载人脸质检/自动分档节点失败: {e}")

try:
    from .nodes.action_plan import NODE_CLASS_MAPPINGS as _a_mappings
    from .nodes.action_plan import NODE_DISPLAY_NAME_MAPPINGS as _a_display
    NODE_CLASS_MAPPINGS.update(_a_mappings)
    NODE_DISPLAY_NAME_MAPPINGS.update(_a_display)
    print(f"[MiniMaxH3-LongVideo] 已加载动作迁移计划节点: {list(_a_mappings.keys())}")
except Exception as e:
    print(f"[MiniMaxH3-LongVideo] 加载动作迁移计划节点失败: {e}")

# 加载内置人像后期节点包（custom_nodes/ComfyUI-PhotoEnhancePost）
_PHOTO_ENHANCE_DIR = os.path.join(os.path.dirname(__file__), "custom_nodes", "ComfyUI-PhotoEnhancePost")
_PHOTO_ENHANCE_INIT = os.path.join(_PHOTO_ENHANCE_DIR, "__init__.py")
if os.path.isfile(_PHOTO_ENHANCE_INIT):
    try:
        _photo_pkg_name = "comfyui_minimax_h3_photo_enhance"
        _photo_spec = importlib.util.spec_from_file_location(
            _photo_pkg_name,
            _PHOTO_ENHANCE_INIT,
            submodule_search_locations=[_PHOTO_ENHANCE_DIR],
        )
        _photo_module = importlib.util.module_from_spec(_photo_spec)
        sys.modules[_photo_pkg_name] = _photo_module
        _photo_spec.loader.exec_module(_photo_module)
        NODE_CLASS_MAPPINGS.update(_photo_module.NODE_CLASS_MAPPINGS)
        NODE_DISPLAY_NAME_MAPPINGS.update(_photo_module.NODE_DISPLAY_NAME_MAPPINGS)
        print(f"[MiniMaxH3-LongVideo] 已加载内置人像后期节点: {len(_photo_module.NODE_CLASS_MAPPINGS)} 个")
    except Exception as e:
        print(f"[MiniMaxH3-LongVideo] 加载内置人像后期节点失败: {e}")

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]

print(f"[MiniMaxH3-LongVideo] 节点包已加载: {list(NODE_CLASS_MAPPINGS.keys())}")
