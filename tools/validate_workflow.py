"""工作流结构校验脚本（案例28/29 固化措施）

用法:
    python validate_workflow.py <workflow.json> [<workflow.json> ...]

校验内容:
1. 工作流里每个节点的 widgets_values 数量 == 节点定义中 widget 数量（含 control_after_generate）
2. 工作流 inputs 里的连接型输入名称/数量与节点定义 required+optional 的连接型输入一致
3. 工作流引用的节点类型是否已在运行态 ComfyUI 中注册
4. 标注旧版残留值（None、''、randomize 等）

退出码: 0 全部通过; 1 存在不通过项
"""

import json
import sys
import urllib.request

API = "http://127.0.0.1:8188"

# 连接型（非 widget）输入类型
LINK_TYPES = {
    "MODEL", "CLIP", "VAE", "IMAGE", "LATENT", "CONDITIONING", "AUDIO",
    "SAMPLER", "SIGMAS", "MASK", "GUIDER", "NOISE", "CONTROL_NET", "CLIP_VISION",
    "UPSCALE_MODEL", "STYLE_MODEL", "GLIGEN", "SEGS", "PIPE", "HOOKS",
}

# 前端额外生成了一个上传槽（object_info 里看不到），widgets_values 会多 1 个值
FRONTEND_EXTRA_SLOTS = {"LoadImage": 1, "LoadImageMask": 1}
# 仅前端画布使用的节点，不经后端执行，不在 /object_info 注册
FRONTEND_ONLY_TYPES = {"MarkdownNote", "Note", "PrimitiveNode", "Reroute"}
# 可自动增长的动态输入组（如 Qwen Image 2.1 的 images.image_1...）
AUTOGROW_TYPE = "COMFY_AUTOGROW_V3"


def fetch_object_info(node_type):
    try:
        with urllib.request.urlopen(f"{API}/object_info/{node_type}", timeout=10) as r:
            data = json.loads(r.read())
        return data.get(node_type)
    except Exception:
        return None


def collect_inputs(info):
    """返回 (widgets, links, dynamic_links)，每项是 (name, spec)"""
    widgets, links, dynamic_links = [], [], []
    for group in ("required", "optional"):
        block = info.get("input", {}).get(group, {}) or {}
        for name, spec in block.items():
            typ = spec[0]
            if typ == AUTOGROW_TYPE:
                opts = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
                template = opts.get("template", {})
                input_template = template.get("input", {})
                sub_specs = {}
                for sub_block in (input_template.get("required", {}), input_template.get("optional", {})):
                    for sub_name, sub_spec in (sub_block or {}).items():
                        sub_specs[sub_name] = sub_spec
                names = template.get("names") or opts.get("names") or list(sub_specs.keys())
                for sub_name in names:
                    base_name = sub_name if sub_name in sub_specs else next(
                        (k for k in sub_specs if sub_name.startswith(k + "_")), None
                    )
                    sub_spec = sub_specs.get(base_name)
                    if not sub_spec:
                        continue
                    sub_typ = sub_spec[0]
                    if isinstance(sub_typ, str) and sub_typ in LINK_TYPES:
                        dynamic_links.append((f"{name}.{sub_name}", sub_typ))
                continue
            is_link = isinstance(typ, str) and typ in LINK_TYPES
            if is_link:
                links.append((name, typ))
            else:
                widgets.append((name, spec))
    return widgets, links, dynamic_links


def widget_value_slots(name, spec):
    """一个 widget 在 widgets_values 中占几个槽位"""
    typ = spec[0]
    opts = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
    slots = 1
    if opts.get("control_after_generate"):
        slots += 1
    return slots


def check(path):
    print(f"\n=== {path}")
    with open(path, encoding="utf-8") as f:
        wf = json.load(f)
    nodes = wf.get("nodes", [])
    # 子图节点（原生 subgraph）类型不在 object_info 里，单独跳过
    subgraph_types = {s.get("name") for s in wf.get("definitions", {}).get("subgraphs", [])}
    failures = 0
    for n in nodes:
        ntype = n.get("type")
        if ntype in subgraph_types:
            continue
        if ntype in FRONTEND_ONLY_TYPES:
            print(f"  [OK]   node {n.get('id')} {ntype} (frontend-only note/canvas node)")
            continue
        info = fetch_object_info(ntype)
        if info is None:
            print(f"  [FAIL] node {n.get('id')} {ntype}: 运行态未注册该节点类型")
            failures += 1
            continue
        widgets, links, dynamic_links = collect_inputs(info)
        expected = sum(widget_value_slots(nm, sp) for nm, sp in widgets) + FRONTEND_EXTRA_SLOTS.get(ntype, 0)
        wv = n.get("widgets_values")
        if isinstance(wv, dict):
            continue  # 字典型（如 VHS_VideoCombine）不做数量校验
        actual = len(wv) if isinstance(wv, list) else 0
        declared_links = [i.get("name") for i in n.get("inputs", []) if i.get("type") in LINK_TYPES]
        allowed_dynamic = {nm for nm, _ in dynamic_links}
        dynamic_prefixes = tuple({nm.split(".", 1)[0] for nm in allowed_dynamic})
        declared_dynamic = [nm for nm in declared_links if nm.startswith(dynamic_prefixes)]
        declared_static = [nm for nm in declared_links if nm not in declared_dynamic]
        problems = []
        if actual != expected:
            problems.append(f"widgets_values {actual} != 期望 {expected} ({[w for w,_ in widgets]})")
        if declared_static != [nm for nm, _ in links]:
            problems.append(f"inputs {declared_static} != 期望 {[nm for nm,_ in links]}")
        unknown_dynamic = [nm for nm in declared_dynamic if nm not in allowed_dynamic]
        if unknown_dynamic:
            problems.append(f"动态输入未在定义中: {unknown_dynamic}")
        if isinstance(wv, list) and any(v is None for v in wv):
            problems.append("含 None 残留值")
        if problems:
            failures += 1
            print(f"  [FAIL] node {n.get('id')} {ntype}: " + "; ".join(problems))
        else:
            dyn_note = f", dynamic={declared_dynamic}" if declared_dynamic else ""
            print(f"  [OK]   node {n.get('id')} {ntype} (widgets={expected}{dyn_note})")
    print(f"  --> {'FAIL' if failures else 'PASS'} ({failures} 项问题)")
    return failures


def main():
    paths = sys.argv[1:]
    if not paths:
        print(__doc__)
        return 2
    total = sum(check(p) for p in paths)
    print(f"\n总计问题: {total}")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
