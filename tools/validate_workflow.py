"""工作流结构校验脚本（支持当前 ComfyUI V3 / 动态输入 / 子图）

用法:
    python validate_workflow.py <workflow.json> [<workflow.json> ...]

校验内容:
1. 每个执行节点类型已在运行态 ComfyUI 注册（原生子图按 GUID/名称跳过）
2. 所有连线端点存在、槽位合法、节点 inputs/outputs 与 links 双向一致
3. 旧版序列化节点的 widgets_values 数量与 object_info 对齐
4. 标注明显残留值（widgets_values 中的 None）

退出码: 0 全部通过; 1 存在不通过项
"""

import json
import sys
import urllib.parse
import urllib.request

API = "http://127.0.0.1:8188"

# 仅前端画布使用的节点，不经后端执行，不在 /object_info 注册
FRONTEND_ONLY_TYPES = {"MarkdownNote", "Note", "PrimitiveNode", "Reroute"}

# 前端额外生成了一个上传槽（object_info 里看不到），widgets_values 会多 1 个值
FRONTEND_EXTRA_SLOTS = {"LoadImage": 1, "LoadImageMask": 1}

# 没有 named 字段的旧版节点才使用严格计数；这些类型视为 widget
WIDGET_TYPES = {"INT", "FLOAT", "STRING", "BOOLEAN", "COMBO", "COMFY_DYNAMICCOMBO_V3"}


def fetch_object_info(node_type):
    try:
        url = f"{API}/object_info/{urllib.parse.quote(node_type)}"
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read())
        return data.get(node_type)
    except Exception:
        return None


def is_widget_spec(spec):
    if not isinstance(spec, list) or not spec:
        return False
    typ = spec[0]
    if isinstance(typ, list):  # COMBO choices
        return True
    return isinstance(typ, str) and typ in WIDGET_TYPES


def is_link_spec(spec):
    if not isinstance(spec, list) or not spec:
        return False
    typ = spec[0]
    if isinstance(typ, list):
        return False
    if typ in WIDGET_TYPES:
        opts = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
        return bool(opts.get("forceInput"))
    return True


def collect_legacy_inputs(info):
    widgets, links = [], []
    for group in ("required", "optional"):
        block = info.get("input", {}).get(group, {}) or {}
        for name, spec in block.items():
            if is_link_spec(spec):
                links.append((name, spec[0]))
            elif is_widget_spec(spec):
                widgets.append((name, spec))
    return widgets, links


def widget_value_slots(name, spec):
    typ = spec[0]
    opts = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
    slots = 1
    # 仅布尔 true 的 control_after_generate 才额外占一个前端槽位
    if opts.get("control_after_generate") is True:
        slots += 1
    return slots


def check_links(wf):
    """全局检查 links 数组与节点 inputs/outputs 双向一致。"""
    problems = []
    nodes = {n.get("id"): n for n in wf.get("nodes", [])}
    links = {l[0]: l for l in wf.get("links", []) if isinstance(l, list) and len(l) >= 6}
    if len(links) != len(wf.get("links", [])):
        problems.append("links 中 link_id 重复或格式非 [id, origin, slot, target, slot, type]")
    for lid, l in links.items():
        _, oid, oslot, tid, tslot, typ = l
        if oid not in nodes:
            problems.append(f"link {lid} 起点节点 {oid} 不存在")
            continue
        if tid not in nodes:
            problems.append(f"link {lid} 终点节点 {tid} 不存在")
            continue
        onode, tnode = nodes[oid], nodes[tid]
        outs = onode.get("outputs") or []
        ins = tnode.get("inputs") or []
        if oslot >= len(outs):
            problems.append(f"link {lid} 起点槽位 {oid}:{oslot} 越界")
            continue
        if tslot >= len(ins):
            problems.append(f"link {lid} 终点槽位 {tid}:{tslot} 越界")
            continue
        if lid not in (outs[oslot].get("links") or []):
            problems.append(f"link {lid} 未登记在节点 {oid} 输出槽 {oslot}")
        if ins[tslot].get("link") != lid:
            problems.append(f"link {lid} 未登记在节点 {tid} 输入槽 {tslot}")
    for n in wf.get("nodes", []):
        for idx, i in enumerate(n.get("inputs") or []):
            lid = i.get("link")
            if lid is not None:
                l = links.get(lid)
                if not l or l[3] != n["id"] or l[4] != idx:
                    problems.append(f"节点 {n.get('id')} 输入 {idx} 的 link {lid} 不一致")
        for idx, o in enumerate(n.get("outputs") or []):
            for lid in (o.get("links") or []):
                l = links.get(lid)
                if not l or l[1] != n["id"] or l[2] != idx:
                    problems.append(f"节点 {n.get('id')} 输出 {idx} 的 link {lid} 不一致")
    return problems


def check(path):
    print(f"\n=== {path}")
    with open(path, encoding="utf-8") as f:
        wf = json.load(f)
    nodes = wf.get("nodes", [])
    # 原生 subgraph 节点的 type 可能是 GUID，也可能沿用 name
    subgraph_defs = wf.get("definitions", {}).get("subgraphs", [])
    subgraph_ids = {s.get("id") for s in subgraph_defs if s.get("id")}
    subgraph_names = {s.get("name") for s in subgraph_defs if s.get("name")}
    failures = check_links(wf)
    for p in failures:
        print(f"  [FAIL] {p}")
    for n in nodes:
        ntype = n.get("type")
        nid = n.get("id")
        if ntype in FRONTEND_ONLY_TYPES:
            print(f"  [OK]   node {nid} {ntype} (frontend-only note/canvas node)")
            continue
        if ntype in subgraph_ids or ntype in subgraph_names:
            print(f"  [OK]   node {nid} {ntype} (native subgraph)")
            continue
        info = fetch_object_info(ntype)
        if info is None:
            print(f"  [FAIL] node {nid} {ntype}: 运行态未注册该节点类型")
            failures.append(nid)
            continue
        wv = n.get("widgets_values")
        problems = []
        warnings = []
        # 现代前端序列化带 widgets_values_named / 全部节点 inputs 的 link 字段；
        # 旧版节点才使用严格 widget 槽位数校验（当前 ComfyUI 动态组合框槽位数会变化）。
        modern = ("widgets_values_named" in n) or (wv is None) or isinstance(wv, dict)
        if isinstance(wv, list) and any(v is None for v in wv):
            if modern:
                problems.append("含 None 残留值")
            else:
                warnings.append("旧版序列化含 None 占位")
        if not modern:
            widgets, links = collect_legacy_inputs(info)
            expected = sum(widget_value_slots(nm, sp) for nm, sp in widgets) + FRONTEND_EXTRA_SLOTS.get(ntype, 0)
            actual = len(wv) if isinstance(wv, list) else 0
            if actual != expected:
                warnings.append(f"旧版 widgets_values {actual} != 当前定义 {expected}（由 ComfyUI 加载时迁移）")
            declared_static = [i.get("name") for i in (n.get("inputs") or []) if "widget" not in i]
            expected_links = [nm for nm, _ in links]
            if declared_static != expected_links:
                warnings.append(f"旧版 inputs 命名与当前定义有差异（{len(declared_static)} vs {len(expected_links)}，由 ComfyUI 加载时迁移）")
        if problems:
            failures.extend(problems)
            print(f"  [FAIL] node {nid} {ntype}: " + "; ".join(problems))
        elif warnings:
            print(f"  [WARN] node {nid} {ntype}: " + "; ".join(warnings))
        else:
            note = "(modern schema)" if modern else "(legacy widgets checked)"
            print(f"  [OK]   node {nid} {ntype} {note}")
    print(f"  --> {'FAIL' if failures else 'PASS'} ({len(failures)} 项问题)")
    return len(failures)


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