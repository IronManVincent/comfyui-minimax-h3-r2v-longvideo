/**
 * MiniMax-H3 分镜头列表节点 - 前端 UI（v2.16.0）
 *
 * 目标：
 * 1. 兼容 ComfyUI Nodes 2.0（Vue 节点）与旧版 LiteGraph 节点。
 * 2. 仅保留「添加分镜头」「删除最后一段」两个操作按钮。
 * 3. 不修改后端 widget 名称，不直接改写 node.widgets 数组，避免破坏新版 widget store。
 * 4. 分镜头卡片直接编辑 shots_data，并保持已有字段（如 summary / retention_analysis）原样透传。
 */
import { app } from "../../../scripts/app.js";

const NODE_CLASS = "MiniMaxH3ShotList";
const GLOBAL_REGISTER_FLAG = "__MiniMaxH3ShotListUI_v216__";
const STYLE_ID = "minimax-h3-longvideo-style-v216";
const EDITOR_CLASS = "minimax-shot-editor";
const BTN_ADD = "➕ 添加分镜头";
const BTN_DELETE = "➖ 删除最后一段";

function isShotListNode(node) {
    return !!node && (node.comfyClass === NODE_CLASS || node.type === NODE_CLASS);
}

function injectStyle() {
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
        /* 隐藏 shots_data JSON 原始控件（Vue 节点与旧版 DOM 节点均适用） */
        [data-widget-name="shots_data"] {
            display: none !important;
        }

        .${EDITOR_CLASS} {
            width: 100%;
            box-sizing: border-box;
            padding: 8px;
            background: #141418;
            border: 1px solid #34343a;
            border-radius: 8px;
            display: flex;
            flex-direction: column;
            gap: 10px;
            overflow-y: auto;
            color: #e4e4e7;
            font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
        }
        .${EDITOR_CLASS} * {
            box-sizing: border-box;
        }
        .minimax-shot-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 2px 2px;
            flex: 0 0 auto;
        }
        .minimax-shot-header-title {
            color: #d4d4d8;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: .3px;
        }
        .minimax-shot-count {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 22px;
            height: 18px;
            padding: 0 6px;
            margin-left: 6px;
            border-radius: 999px;
            background: rgba(96, 165, 250, .16);
            color: #93c5fd;
            font-size: 11px;
            font-weight: 700;
        }
        .minimax-shot-hint {
            color: #71717a;
            font-size: 10px;
        }
        .minimax-shot-empty {
            color: #8b8b95;
            text-align: center;
            padding: 24px 12px;
            font-size: 12px;
            line-height: 1.6;
        }
        .minimax-shot-card {
            background: linear-gradient(180deg, #1d1d23 0%, #18181d 100%);
            border: 1px solid #3a3a44;
            border-radius: 8px;
            padding: 10px;
            display: flex;
            flex-direction: column;
            gap: 6px;
            flex: 0 0 auto;
            box-shadow: 0 1px 0 rgba(255, 255, 255, .03) inset;
        }
        .minimax-shot-card-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }
        .minimax-shot-card-title {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            color: #e4e4e7;
            font-size: 12px;
            font-weight: 700;
        }
        .minimax-shot-index {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 18px;
            height: 18px;
            border-radius: 5px;
            background: rgba(96, 165, 250, .18);
            color: #93c5fd;
            font-size: 10px;
            font-weight: 700;
        }
        .minimax-shot-duration-badge {
            color: #a1a1aa;
            font-size: 10px;
            background: rgba(255, 255, 255, .04);
            border: 1px solid #3a3a44;
            border-radius: 999px;
            padding: 1px 7px;
            white-space: nowrap;
        }
        .minimax-shot-label {
            color: #9ca3af;
            font-size: 10px;
            line-height: 1.2;
        }
        .minimax-shot-editor textarea,
        .${EDITOR_CLASS} textarea {
            width: 100%;
            min-height: 88px;
            height: 96px;
            resize: vertical;
            padding: 7px 8px;
            background: #111114;
            color: #e4e4e7;
            border: 1px solid #3f3f46;
            border-radius: 6px;
            font-size: 11px;
            line-height: 1.5;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            outline: none;
        }
        .${EDITOR_CLASS} textarea::placeholder,
        .${EDITOR_CLASS} input::placeholder {
            color: #52525b;
        }
        .minimax-shot-grid {
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            gap: 8px;
        }
        .minimax-shot-field {
            display: flex;
            flex-direction: column;
            gap: 3px;
            min-width: 0;
        }
        .${EDITOR_CLASS} input[type="number"] {
            width: 100%;
            padding: 5px 7px;
            background: #111114;
            color: #e4e4e7;
            border: 1px solid #3f3f46;
            border-radius: 6px;
            font-size: 11px;
            outline: none;
        }
        .${EDITOR_CLASS} textarea:focus,
        .${EDITOR_CLASS} input[type="number"]:focus {
            border-color: #60a5fa;
            box-shadow: 0 0 0 2px rgba(96, 165, 250, .16);
        }
    `;
    document.head.appendChild(style);
}

function genId() {
    return "shot_" + Date.now() + "_" + Math.random().toString(36).slice(2, 7);
}

function randomSeed() {
    return Math.floor(Math.random() * 1000000000);
}

function normalizeShot(raw) {
    const shot = raw && typeof raw === "object" ? { ...raw } : {};
    if (typeof shot.id !== "string" || !shot.id) shot.id = genId();
    if (typeof shot.prompt !== "string") shot.prompt = "";
    const duration = Number(shot.duration);
    shot.duration = Number.isFinite(duration) ? Math.max(0.5, Math.min(30, duration)) : 3;
    const seed = Number(shot.seed);
    shot.seed = Number.isFinite(seed) && seed >= 0 ? Math.floor(seed) : randomSeed();
    if (typeof shot.enabled !== "boolean") shot.enabled = true;
    return shot;
}

function createBlankShot() {
    return {
        id: genId(),
        prompt: "",
        duration: 3,
        seed: randomSeed(),
        enabled: true,
    };
}

function parseShots(text, { fallback = true } = {}) {
    if (!text || !String(text).trim()) {
        return fallback ? [createBlankShot()] : [];
    }
    try {
        const data = JSON.parse(text);
        const shots = Array.isArray(data?.shots) ? data.shots : [];
        if (shots.length === 0) return fallback ? [createBlankShot()] : [];
        return shots.map(normalizeShot);
    } catch (e) {
        console.warn("[MiniMaxH3-LongVideo] shots_data JSON 解析失败，已使用空白分镜兜底", e);
        return fallback ? [createBlankShot()] : [];
    }
}

function serializeShots(shots) {
    return JSON.stringify({ shots: shots }, null, 2);
}

function commitShots(node, shots, rerender = true) {
    if (!node.shotsWidget) return;
    node.shotsWidget.value = serializeShots(shots);
    if (rerender) node.renderShotEditor();
    node.setDirtyCanvas?.(true, true);
}

function addShot(node) {
    const shots = parseShots(node.shotsWidget?.value);
    shots.push(createBlankShot());
    commitShots(node, shots, true);
}

function removeLastShot(node) {
    const shots = parseShots(node.shotsWidget?.value);
    if (shots.length <= 1) {
        alert("至少保留一个分镜头");
        return;
    }
    shots.pop();
    commitShots(node, shots, true);
}

function hideRawShotsWidget(node) {
    const widget = node.shotsWidget;
    if (!widget) return;
    // 新版前端：type=hidden 不再渲染该行
    widget.type = "hidden";
    widget.hidden = true;
    // 旧版前端：同时隐藏 DOM 行
    if (widget.element) {
        widget.element.style.display = "none";
        const row = widget.element.closest(".comfy-widget, .widget, [data-widget-name=" + JSON.stringify(widget.name) + "]");
        if (row) row.style.display = "none";
    }
}

function findShotEditorContainer(node) {
    const own = node.editorContainer;
    if (own && own.isConnected && own.classList?.contains(EDITOR_CLASS)) {
        return own;
    }

    const scoped = document.querySelector(
        `[data-node-id="${node.id}"] .${EDITOR_CLASS}`
    );
    if (scoped) return scoped;

    const legacyScoped = document.querySelector(
        `.litegraph-node[data-node-id="${node.id}"] .${EDITOR_CLASS}`
    );
    if (legacyScoped) return legacyScoped;

    return document.querySelector(`.${EDITOR_CLASS}`);
}

function applyEditorHeight(node, container, shotCount) {
    // 节点随分镜数量动态长高/变矮；超过约 3 个分镜时编辑区内部滚动，避免画布无限膨胀
    const editorHeight = Math.min(Math.max(shotCount * 278 + 42, 140), 860);
    container.style.height = editorHeight + "px";
    container.style.minHeight = editorHeight + "px";
    container.style.maxHeight = editorHeight + "px";
    container.style.overflowY = "auto";

    const row =
        container.closest('[data-widget-name="shot_editor"]') ||
        container.closest(".dom-widget") ||
        container.parentElement;

    if (row) {
        row.style.height = editorHeight + "px";
        row.style.minHeight = editorHeight + "px";
        row.style.maxHeight = editorHeight + "px";
        row.style.overflow = "visible";
    }

    try {
        // 保留节点原有宽度，只按卡片数量调整高度；5 张及以上在编辑器内部滚动
        const currentWidth = Number(node.size?.[0]) || 620;
        const totalHeight = Math.min(1240, Math.max(360, 250 + editorHeight));
        node.setSize([Math.max(620, currentWidth), totalHeight]);
        node.setDirtyCanvas?.(true, true);
    } catch (e) {
        // 新版前端节点尺寸由响应式 store 管理，失败不影响编辑功能
    }
}

function renderShotEditor(node) {
    if (!node || !node._editorInitialized) return;

    const shotsWidget = node.shotsWidget || node.widgets?.find((w) => w.name === "shots_data");
    if (!shotsWidget) return;
    node.shotsWidget = shotsWidget;

    const shots = parseShots(shotsWidget.value);
    const container = findShotEditorContainer(node);
    if (!container) {
        node._editorRetry = (node._editorRetry || 0) + 1;
        if (node._editorRetry <= 40) {
            setTimeout(() => {
                if (node._editorInitialized) renderShotEditor(node);
            }, 120);
        }
        return;
    }
    node._editorRetry = 0;
    node.editorContainer = container;
    container.replaceChildren();

    const header = document.createElement("div");
    header.className = "minimax-shot-header";
    const titleWrap = document.createElement("div");
    titleWrap.className = "minimax-shot-header-title";
    titleWrap.textContent = "分镜头列表";
    const count = document.createElement("span");
    count.className = "minimax-shot-count";
    count.textContent = String(shots.length);
    titleWrap.appendChild(count);
    header.appendChild(titleWrap);
    const hint = document.createElement("span");
    hint.className = "minimax-shot-hint";
    hint.textContent = "添加后直接编辑卡片";
    header.appendChild(hint);
    container.appendChild(header);

    if (shots.length === 0) {
        const empty = document.createElement("div");
        empty.className = "minimax-shot-empty";
        empty.textContent = "暂无分镜头，点击上方「添加分镜头」开始编辑";
        container.appendChild(empty);
        applyEditorHeight(node, container, 0);
        return;
    }

    shots.forEach((shot, index) => {
        const card = document.createElement("div");
        card.className = "minimax-shot-card";

        const head = document.createElement("div");
        head.className = "minimax-shot-card-head";

        const title = document.createElement("div");
        title.className = "minimax-shot-card-title";
        const indexBadge = document.createElement("span");
        indexBadge.className = "minimax-shot-index";
        indexBadge.textContent = String(index + 1).padStart(2, "0");
        title.appendChild(indexBadge);
        const titleText = document.createElement("span");
        titleText.textContent = `分镜头 ${index + 1}`;
        title.appendChild(titleText);
        head.appendChild(title);

        const durationBadge = document.createElement("span");
        durationBadge.className = "minimax-shot-duration-badge";
        durationBadge.textContent = `时长 ${shot.duration}s`;
        head.appendChild(durationBadge);
        card.appendChild(head);

        const promptLabel = document.createElement("div");
        promptLabel.className = "minimax-shot-label";
        promptLabel.textContent = "提示词";
        card.appendChild(promptLabel);

        const promptInput = document.createElement("textarea");
        promptInput.className = "minimax-shot-prompt";
        promptInput.value = shot.prompt || "";
        promptInput.placeholder = "输入该分镜头的提示词…";
        promptInput.spellcheck = false;
        promptInput.addEventListener("input", () => {
            const current = parseShots(node.shotsWidget.value);
            if (current[index]) {
                current[index].prompt = promptInput.value;
                node.shotsWidget.value = serializeShots(current);
                node.setDirtyCanvas?.(true, true);
            }
        });
        card.appendChild(promptInput);

        const grid = document.createElement("div");
        grid.className = "minimax-shot-grid";

        const durationField = document.createElement("div");
        durationField.className = "minimax-shot-field";
        const durLabel = document.createElement("div");
        durLabel.className = "minimax-shot-label";
        durLabel.textContent = "时长（秒）";
        durationField.appendChild(durLabel);
        const durationInput = document.createElement("input");
        durationInput.type = "number";
        durationInput.min = "0.5";
        durationInput.max = "30";
        durationInput.step = "0.1";
        durationInput.value = String(shot.duration);
        durationInput.addEventListener("input", () => {
            const val = parseFloat(durationInput.value);
            if (!Number.isFinite(val)) return;
            const clamped = Math.max(0.5, Math.min(30, val));
            const current = parseShots(node.shotsWidget.value);
            if (current[index]) {
                current[index].duration = clamped;
                node.shotsWidget.value = serializeShots(current);
                durationBadge.textContent = `时长 ${clamped}s`;
                node.setDirtyCanvas?.(true, true);
            }
        });
        durationInput.addEventListener("blur", () => {
            const val = parseFloat(durationInput.value);
            const clamped = Number.isFinite(val) ? Math.max(0.5, Math.min(30, val)) : 3;
            durationInput.value = String(clamped);
        });
        durationField.appendChild(durationInput);
        grid.appendChild(durationField);

        const seedField = document.createElement("div");
        seedField.className = "minimax-shot-field";
        const seedLabel = document.createElement("div");
        seedLabel.className = "minimax-shot-label";
        seedLabel.textContent = "种子";
        seedField.appendChild(seedLabel);
        const seedInput = document.createElement("input");
        seedInput.type = "number";
        seedInput.min = "0";
        seedInput.max = "999999999";
        seedInput.step = "1";
        seedInput.value = String(shot.seed);
        seedInput.addEventListener("input", () => {
            const val = Number(seedInput.value);
            if (!Number.isFinite(val) || val < 0) return;
            const current = parseShots(node.shotsWidget.value);
            if (current[index]) {
                current[index].seed = Math.floor(val);
                node.shotsWidget.value = serializeShots(current);
                node.setDirtyCanvas?.(true, true);
            }
        });
        seedField.appendChild(seedInput);
        grid.appendChild(seedField);

        card.appendChild(grid);
        container.appendChild(card);
    });

    applyEditorHeight(node, container, shots.length);

    // 旧版前端再次确保 shots_data 原始行隐藏
    hideRawShotsWidget(node);
}

function initShotEditor(node) {
    if (!node || node._editorInitialized) return true;
    if (!Array.isArray(node.widgets) || node.widgets.length === 0) return false;

    const shotsWidget = node.widgets.find((w) => w.name === "shots_data");
    if (!shotsWidget) return false;

    node.shotsWidget = shotsWidget;
    if (!shotsWidget.value || !String(shotsWidget.value).trim()) {
        shotsWidget.value = serializeShots([createBlankShot()]);
    }
    hideRawShotsWidget(node);

    // 只添加两个按钮；不改 widget.name，不重排 node.widgets
    try {
        node.addWidget("button", BTN_ADD, null, () => addShot(node));
        node.addWidget("button", BTN_DELETE, null, () => removeLastShot(node));
    } catch (e) {
        console.error("[MiniMaxH3-LongVideo] 添加分镜按钮失败:", e);
        return false;
    }

    // 移除可能残留的旧编辑器容器/控件
    if (node.editorContainer?.parentNode) {
        node.editorContainer.parentNode.removeChild(node.editorContainer);
    }
    const oldEditorWidget = node.widgets?.find((w) => w.name === "shot_editor");
    if (oldEditorWidget && typeof node.removeWidget === "function") {
        try { node.removeWidget(oldEditorWidget); } catch (e) { /* ignore */ }
    }

    const editorContainer = document.createElement("div");
    editorContainer.className = EDITOR_CLASS;
    editorContainer.setAttribute("data-minimax-shot-editor", "1");
    node.editorContainer = editorContainer;

    try {
        const editorWidget = node.addDOMWidget(
            "shot_editor",
            "分镜头编辑器",
            editorContainer,
            () => {}
        );
        node.editorWidget = editorWidget;
    } catch (e) {
        console.error("[MiniMaxH3-LongVideo] addDOMWidget 失败:", e);
        node.editorContainer = null;
        return false;
    }

    node._editorInitialized = true;
    node.renderShotEditor = () => renderShotEditor(node);
    node.renderShotEditor();
    return true;
}

function scheduleInit(node, attempt = 0) {
    if (!isShotListNode(node)) return;
    if (node._editorInitialized) {
        node.renderShotEditor?.();
        return;
    }
    if (initShotEditor(node)) return;
    if (attempt < 40) {
        setTimeout(() => scheduleInit(node, attempt + 1), 150);
    } else {
        console.warn("[MiniMaxH3-LongVideo] 初始化超时：未找到 shots_data widget 或编辑器挂载失败");
    }
}

if (!globalThis[GLOBAL_REGISTER_FLAG]) {
    globalThis[GLOBAL_REGISTER_FLAG] = true;
    injectStyle();

    app.registerExtension({
        name: "MiniMaxH3.ShotList",

        nodeCreated(node) {
            if (isShotListNode(node)) scheduleInit(node, 0);
        },

        loadedGraphNode(node) {
            if (!isShotListNode(node)) return;
            scheduleInit(node, 0);
            // 工作流加载完成后再次渲染，确保读取到已保存的 shots_data
            setTimeout(() => {
                if (node._editorInitialized) node.renderShotEditor?.();
            }, 80);
        },
    });
} else {
    console.warn("[MiniMaxH3-LongVideo] 分镜列表 UI 已注册，跳过重复脚本");
}