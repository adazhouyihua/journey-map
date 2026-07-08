#!/usr/bin/env python3
"""
journey.py — 从 YAML 数据生成"现状旅程" HTML 文件。

设计目标：将多 JOB 的用户旅程数据渲染为可视化 HTML，包含阶段时间轴、行为、
想法气泡 + 情绪曲线叠加、需求行。全页压缩到一屏内可见。

用法：
    python scripts/journey.py <input.yaml> [-o <output.html>]

如果不指定 -o，输出文件名 = 输入文件名同目录下的 现状旅程.html。

依赖：Python 3.8+，PyYAML。

输入 YAML 结构示例见 templates/现状旅程.yaml。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any


def load_yaml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    import yaml
    return yaml.safe_load(text)


# ---------------------------------------------------------------------------
# 数据转换：YAML → JS 可用的 JSON 结构
# ---------------------------------------------------------------------------

def _to_json(obj, default=str):
    """自定义 JSON 序列化，确保中文不被转义"""
    import json as _json
    return _json.dumps(obj, ensure_ascii=False, default=default)


def convert_to_js_data(data: dict) -> dict:
    """将层级 YAML 结构转为 JS 渲染所需的扁平结构"""
    phases_raw = data.get("phases", [])
    bg_options = ["bg-slate-700", "bg-slate-600"]

    phases = []
    stages = []
    doings = []
    think_feels = []
    emotions = []
    needs = []

    for pi, phase in enumerate(phases_raw):
        phase_stages = phase.get("stages", [])
        phases.append({
            "name": phase.get("name", ""),
            "bg": bg_options[pi % 2],
            "stageCount": len(phase_stages),
            "important": False
        })
        for stage in phase_stages:
            stages.append({"text": stage.get("name", ""), "important": False})

            # behaviors → doings
            bs = stage.get("behaviors", [])
            doings.append([{"text": str(b), "important": False} for b in bs])

            # thoughts → thinkFeels
            ts = stage.get("thoughts", [])
            tf_list = []
            for t in ts:
                if isinstance(t, dict):
                    tf_list.append({
                        "title": t.get("summary", ""),
                        "desc": t.get("detail", "") or t.get("summary", ""),
                        "important": bool(t.get("is_important", False) or t.get("important", False))
                    })
                else:
                    tf_list.append({"title": str(t), "desc": str(t), "important": False})
            think_feels.append(tf_list)

            # feeling → emotions
            try:
                val = float(stage.get("feeling_value", 3))
            except (TypeError, ValueError):
                val = 3.0
            emotions.append({
                "score": str(val),
                "label": stage.get("feeling_label", ""),
                "important": False
            })

            # needs
            ns = stage.get("needs", [])
            nd_list = []
            for n in ns:
                if isinstance(n, dict):
                    is_imp = n.get("is_important", False) or n.get("important", False)
                    nd_list.append({
                        "title": n.get("summary", ""),
                        "desc": n.get("detail", "") or "",
                        "type": "amber" if is_imp else "blue",
                        "important": False
                    })
                else:
                    nd_list.append({"title": str(n), "desc": "", "type": "blue", "important": False})
            needs.append(nd_list)

    return {
        "phases": phases,
        "stages": stages,
        "doings": doings,
        "thinkFeels": think_feels,
        "emotions": emotions,
        "needs": needs
    }


# ---------------------------------------------------------------------------
# HTML 生成（可编辑版本）
# ---------------------------------------------------------------------------

def _esc(s: str) -> str:
    import html
    if s is None:
        return ""
    return html.escape(str(s), quote=True)


def render_html(data: dict) -> str:
    title = data.get("title", "CUSTOMER JOURNEY MAP")
    js_data = convert_to_js_data(data)
    js_data_json = _to_json(js_data)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{_esc(title)}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body {{ background-color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; padding-top: 50px !important; }}
        /* ── Toolbar ── */
        #journey-toolbar {{
            position: fixed; top: 0; left: 0; right: 0; z-index: 9999;
            background: #fff; color: #334155; display: flex; align-items: center;
            justify-content: space-between; padding: 6px 16px; gap: 10px;
            font-size: 13px; border-bottom: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,.06);
        }}
        #journey-toolbar .tb-left {{ display: flex; align-items: center; gap: 8px; font-size: 12px; }}
        #journey-toolbar .tb-right {{ display: flex; align-items: center; gap: 8px; }}
        #journey-toolbar button {{
            border: 1.5px solid #cbd5e1; border-radius: 5px; padding: 4px 12px; cursor: pointer;
            font-size: 12px; font-weight: 600; transition: all .15s;
            display: inline-flex; align-items: center; gap: 4px;
            background: #fff; color: #475569;
        }}
        #journey-toolbar button:hover {{ background: #f1f5f9; border-color: #94a3b8; }}
        #journey-toolbar .btn-edit {{ border-color: #3b82f6; color: #3b82f6; }}
        #journey-toolbar .btn-edit:hover {{ background: #eff6ff; }}
        #journey-toolbar .btn-edit.active {{ background: #3b82f6; color: #fff; border-color: #3b82f6; }}
        #journey-toolbar .btn-save, #journey-toolbar .btn-sync {{ border-color: #3b82f6; color: #3b82f6; }}
        #journey-toolbar .btn-save:hover, #journey-toolbar .btn-sync:hover {{ background: #eff6ff; }}
        #journey-toolbar .tb-status {{ font-size: 11px; color: #94a3b8; }}
        /* ── Edit-mode hints ── */
        body.editing .editable-text {{ outline: 1.5px dashed #3b82f6; outline-offset: 2px; border-radius: 3px; padding: 1px 3px; cursor: text; background: rgba(59,130,246,0.04); }}
        body.editing .editable-card {{ outline: 1.5px dashed #94a3b8; outline-offset: 1px; }}
        body.editing .editable-cell {{ outline: 1.5px dashed #cbd5e1; outline-offset: 1px; }}
        /* ── Inline controls ── */
        .item-ctrl {{ display: none; position: absolute; top: -8px; right: -4px; z-index: 100; gap: 2px; }}
        body.editing .item-ctrl {{ display: flex; }}
        .item-ctrl button {{
            width: 18px; height: 18px; border-radius: 50%; border: none;
            font-size: 10px; line-height: 1; cursor: pointer; display: flex;
            align-items: center; justify-content: center; font-weight: bold;
            box-shadow: 0 1px 3px rgba(0,0,0,.15); transition: all .12s;
        }}
        .item-ctrl .btn-star {{ background: #f1f5f9; color: #94a3b8; }}
        .item-ctrl .btn-star.on {{ background: #fef3c7; color: #f59e0b; }}
        .item-ctrl .btn-del {{ background: #fee2e2; color: #ef4444; }}
        .item-ctrl .btn-del:hover {{ background: #ef4444; color: #fff; }}
        .item-ctrl .btn-star:hover {{ background: #f59e0b; color: #fff; }}
        /* ── Add buttons ── */
        .add-item-btn {{ display: none; }}
        body.editing .add-item-btn {{ display: flex; align-items: center; justify-content: center; padding: 3px 0; margin-top: 4px; border: 1.5px dashed #cbd5e1; border-radius: 4px; color: #94a3b8; font-size: 11px; cursor: pointer; transition: all .12s; background: transparent; }}
        body.editing .add-item-btn:hover {{ border-color: #3b82f6; color: #3b82f6; background: rgba(59,130,246,0.05); }}
        /* ── Stage add buttons: subtle + buttons inside each stage cell ── */
        .stage-add-btn {{ display: none; }}
        body.editing .stage-add-btn {{
            display: flex; align-items: center; justify-content: center;
            width: 16px; height: 16px; border-radius: 50%;
            border: 1.5px solid #93c5fd; background: rgba(239,246,255,0.85); color: #60a5fa;
            font-size: 13px; font-weight: bold; line-height: 1;
            cursor: pointer; transition: all .15s;
            position: absolute; bottom: 4px; z-index: 200;
            margin: 0; padding: 0;
        }}
        body.editing .stage-add-btn:hover {{ border-color: #3b82f6; background: #eff6ff; color: #3b82f6; }}
        .stage-add-left {{ left: 4px; }}
        .stage-add-right {{ right: 4px; }}
        /* ── Toast ── */
        #journey-toast {{
            position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%);
            background: #1e293b; color: #fff; padding: 8px 20px; border-radius: 6px;
            font-size: 13px; z-index: 99999; opacity: 0; pointer-events: none; transition: opacity .25s;
        }}
        #journey-toast.show {{ opacity: 1; }}
    </style>
</head>
<body class="p-4">

<div id="journey-toolbar">
    <div class="tb-left" style="font-size:11px;color:#94a3b8;font-weight:600;">用户旅程编辑器</div>
    <div class="tb-right">
        <span class="tb-status" id="tb-status"></span>
        <button class="btn-edit" id="btn-edit" onclick="toggleEditMode()">编辑模式</button>
        <button class="btn-sync" onclick="syncYaml()" id="btn-sync-yaml" title="直接覆盖同目录下的 YAML 源文件">同步 YAML</button>
    </div>
</div>
<div id="journey-toast"></div>

<div class="min-w-[1400px] w-full max-w-full overflow-x-auto bg-white border border-gray-200 rounded shadow-sm relative pt-4 font-sans text-slate-800 pb-8" id="journey-main">
    <div class="mb-3 border-l-[5px] border-blue-600 pl-3 ml-4">
        <h2 class="text-lg font-black text-slate-800 tracking-wide"><span class="text-slate-500 font-bold mr-2">JOB：</span><span class="editable-text" contenteditable="false" data-section="title" data-field="title" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">{_esc(title)}</span></h2>
    </div>
    <div class="flex flex-col border border-slate-200 bg-white rounded shadow-sm" id="journey-table"></div>
</div>

<script>
// ═══════════════ DATA ═══════════════
const DEFAULT_DATA = {js_data_json};

function deepClone(obj) {{ return JSON.parse(JSON.stringify(obj)); }}

let appData = deepClone(DEFAULT_DATA);

function ensureStructure() {{
    if (!appData.phases || appData.phases.length === 0) appData.phases = deepClone(DEFAULT_DATA.phases);
    if (!appData.stages) appData.stages = deepClone(DEFAULT_DATA.stages);
    if (!appData.doings) appData.doings = deepClone(DEFAULT_DATA.doings);
    if (!appData.thinkFeels) appData.thinkFeels = deepClone(DEFAULT_DATA.thinkFeels);
    if (!appData.emotions) appData.emotions = deepClone(DEFAULT_DATA.emotions);
    if (!appData.needs) appData.needs = deepClone(DEFAULT_DATA.needs);
    const n = appData.stages.length;
    ['doings','thinkFeels','needs','emotions'].forEach(k => {{
        while (appData[k].length < n) {{
            if (k === 'emotions') appData[k].push({{ score: "3", label: "一般" }});
            else appData[k].push([]);
        }}
        if (appData[k].length > n) appData[k] = appData[k].slice(0, n);
    }});
    appData.phases.forEach(p => {{
        if (p.important === undefined) p.important = false;
        if (p.stageCount === undefined) p.stageCount = 1;
    }});
    const totalSC = appData.phases.reduce((s, p) => s + (p.stageCount || 0), 0);
    if (totalSC !== appData.stages.length && appData.phases.length > 0) {{
        const base = Math.floor(appData.stages.length / appData.phases.length);
        const rem = appData.stages.length % appData.phases.length;
        appData.phases.forEach((p, i) => {{ p.stageCount = base + (i < rem ? 1 : 0); }});
    }}
    appData.stages.forEach(s => {{ if (s.important === undefined) s.important = false; }});
    ['doings','thinkFeels','needs'].forEach(k => {{
        appData[k].forEach(col => col.forEach(item => {{ if (item.important === undefined) item.important = false; }}));
    }});
    appData.emotions.forEach(e => {{ if (e.important === undefined) e.important = false; }});
}}
ensureStructure();

let editMode = false;
let hasUnsavedChanges = false;

function escHtml(s) {{ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }}

// ═══════════════ RENDER ═══════════════
function renderAll() {{
    const container = document.getElementById('journey-table');
    const n = appData.stages.length;
    const colPct = (100 / n).toFixed(10);
    const phaseCols = appData.phases.map(p => p.stageCount || 0);

    // Dynamically expand wrapper so cells never squeeze below 150px
    const MIN_CELL = 150;
    const contentMinW = n * MIN_CELL;
    const wrapperMinW = Math.max(1400, contentMinW + 100);
    const mainEl = document.getElementById('journey-main');
    mainEl.style.minWidth = wrapperMinW + 'px';
    mainEl.style.maxWidth = 'none';

    // Phase row
    let phaseHTML = '';
    const phaseNames = appData.phases.map(p => p.name);
    const phaseBgs = appData.phases.map(p => p.bg);
    phaseCols.forEach((cnt, pi) => {{
        const w = parseFloat(colPct) * cnt;
        const isFirst = pi === 0;
        const isLast = pi === phaseCols.length - 1;
        const phasesLen = phaseCols.length;
        let clip;
        if (phasesLen === 1) clip = 'none';
        else if (isFirst) clip = 'polygon(0% 0%, calc(100% - 10px) 0%, 100% 50%, calc(100% - 10px) 100%, 0% 100%)';
        else if (isLast) clip = 'polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%, 10px 50%)';
        else clip = 'polygon(0% 0%, calc(100% - 10px) 0%, 100% 50%, calc(100% - 10px) 100%, 0% 100%, 10px 50%)';
        const ml = isFirst ? '' : 'ml-2';
        const insertBeforeBtn = '<button class="add-item-btn" style="position:absolute;left:3px;bottom:2px;width:16px;height:16px;border-radius:50%;margin:0;padding:0;font-size:12px;line-height:1;z-index:200;" onclick="event.stopPropagation();addPhaseAt(' + pi + ')" title="在此前插入阶段">+</button>';
        const insertAfterBtn = isLast ? '<button class="add-item-btn" style="position:absolute;right:14px;bottom:2px;width:16px;height:16px;border-radius:50%;margin:0;padding:0;font-size:12px;line-height:1;z-index:200;" onclick="event.stopPropagation();addPhaseAt(' + (pi+1) + ')" title="在末尾追加阶段">+</button>' : '';
        phaseHTML += '<div style="width: ' + w + '%; clip-path: ' + clip + '" class="h-full relative text-white flex items-center justify-center shadow-sm ' + phaseBgs[pi] + '" data-section="phases" data-idx="' + pi + '">' + insertBeforeBtn + insertAfterBtn + '<div class="text-[11px] font-bold whitespace-nowrap ' + ml + ' mr-2 editable-text" contenteditable="false" data-section="phases" data-idx="' + pi + '" data-field="name" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">' + escHtml(phaseNames[pi]) + '</div><div class="item-ctrl" style="top:1px;right:4px;z-index:200;"><button class="btn-del" title="删除阶段" onclick="event.stopPropagation();deletePhase(' + pi + ')">×</button></div></div>';
    }});

    // Stage row — each cell has left/right + buttons bound to its phase
    let stageHTML = '';
    appData.stages.forEach((s, i) => {{
        const pi = findPhaseForStage(i);
        let rel = i;
        for (let p = 0; p < pi; p++) rel -= (appData.phases[p].stageCount || 0);
        const leftBtn = '<button class="stage-add-btn stage-add-left" onclick="event.stopPropagation();addStageInPhase(' + pi + ',' + rel + ')" title="在此环节前插入">+</button>';
        const rightBtn = '<button class="stage-add-btn stage-add-right" onclick="event.stopPropagation();addStageInPhase(' + pi + ',' + (rel+1) + ')" title="在此环节后插入">+</button>';
        stageHTML += '<div style="width: ' + colPct + '%; min-width: 150px;" class="border-r border-slate-200 last:border-r-0 flex items-center justify-center h-full relative px-2 editable-cell flex-shrink-0" data-section="stages" data-idx="' + i + '">' + leftBtn + rightBtn + '<div class="w-full truncate text-center bg-white border border-slate-200 shadow-sm rounded py-1 px-1.5 text-[11px] font-bold text-slate-700 editable-text" contenteditable="false" data-section="stages" data-idx="' + i + '" data-field="text" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">' + escHtml(s.text) + '</div><div class="item-ctrl"><button class="btn-del" title="删除环节" onclick="event.stopPropagation();deleteColumn(' + i + ')">×</button></div></div>';
    }});

    // Doing row
    let doingHTML = '';
    appData.doings.forEach((col, ci) => {{
        let itemsHTML = col.map((item, ii) =>
            '<div class="text-left py-0.5 text-[11px] text-slate-700 font-medium flex items-start gap-1 leading-snug relative editable-card" data-section="doings" data-col="' + ci + '" data-idx="' + ii + '"><span class="text-[#3b82f6] mt-[1px] leading-none shrink-0 font-bold">▪</span><span class="editable-text" contenteditable="false" data-section="doings" data-col="' + ci + '" data-idx="' + ii + '" data-field="text" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">' + escHtml(item.text) + '</span><div class="item-ctrl"><button class="btn-del" title="删除" onclick="event.stopPropagation();deleteItem(\\'doings\\',' + ci + ',' + ii + ')">×</button></div></div>'
        ).join('');
        doingHTML += '<div style="width: ' + colPct + '%; min-width: 150px;" class="p-1.5 border-r border-slate-200 border-dashed last:border-r-0 flex flex-col gap-0.5 flex-shrink-0" data-section="doings-col" data-col="' + ci + '">' + itemsHTML + '<button class="add-item-btn" onclick="addItem(\\'doings\\',' + ci + ')">+ 添加行为</button></div>';
    }});

    // Think & Feel row
    let tfHTML = '';
    appData.thinkFeels.forEach((col, ci) => {{
        let cardsHTML = col.map((item, ii) => {{
            const imp = item.important;
            const cardBg = imp ? 'bg-red-50/90 border-red-200' : 'bg-white/90 border-slate-200 hover:border-blue-300';
            const arrowBg = imp ? 'border-red-200 bg-red-50' : 'border-slate-200 bg-white group-hover:border-blue-300';
            const titleColor = imp ? 'text-red-700' : 'text-slate-700';
            const descColor = imp ? 'text-red-600' : 'text-slate-600';
            return '<div class="backdrop-blur-sm border shadow-sm rounded p-2 mb-1.5 w-[98%] max-w-[200px] relative group transition-colors hover:z-50 ' + cardBg + ' editable-card" data-section="thinkFeels" data-col="' + ci + '" data-idx="' + ii + '"><div class="absolute -bottom-[4px] left-1/2 -translate-x-1/2 w-1.5 h-1.5 border-b border-r rotate-45 transition-colors ' + arrowBg + '"></div><div class="text-[10px] leading-snug break-words relative z-10 flex flex-col gap-0.5 text-left"><div class="flex items-start gap-1 font-bold ' + titleColor + '"><span class="editable-text" contenteditable="false" data-section="thinkFeels" data-col="' + ci + '" data-idx="' + ii + '" data-field="title" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">' + escHtml(item.title) + '</span></div><div class="leading-relaxed mt-0.5 ' + descColor + ' editable-text" contenteditable="false" data-section="thinkFeels" data-col="' + ci + '" data-idx="' + ii + '" data-field="desc" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'&&!event.shiftKey){{event.preventDefault();this.blur();}}">' + escHtml(item.desc) + '</div></div><div class="item-ctrl"><button class="btn-star' + (imp ? ' on' : '') + '" title="' + (imp ? '取消重点' : '标记重点') + '" onclick="event.stopPropagation();toggleImportant(\\'thinkFeels\\',' + ci + ',' + ii + ')">⭐</button><button class="btn-del" title="删除" onclick="event.stopPropagation();deleteItem(\\'thinkFeels\\',' + ci + ',' + ii + ')">×</button></div></div>';
        }}).join('');
        tfHTML += '<div style="width: ' + colPct + '%; min-width: 150px;" class="px-1.5 flex flex-col items-center relative z-10 hover:z-50 flex-shrink-0">' + cardsHTML + '<button class="add-item-btn" onclick="addItem(\\'thinkFeels\\',' + ci + ')" style="max-width:200px">+ 添加想法</button></div>';
    }});

    // Emotion chart
    const emotionPathPoints = appData.emotions.map((e, i) => {{
        const x = (parseFloat(colPct) * i + parseFloat(colPct) / 2);
        const score = parseFloat(e.score) || 3;
        const y = Math.max(5, Math.min(95, 100 - score * 15));
        return {{ x, y }};
    }});
    let pathD = '';
    emotionPathPoints.forEach((p, i) => {{
        if (i === 0) pathD += 'M ' + p.x.toFixed(2) + ' ' + p.y.toFixed(2);
        else {{
            const prev = emotionPathPoints[i-1];
            const cp = prev.x + (p.x - prev.x) / 2;
            pathD += ' C ' + cp.toFixed(2) + ' ' + prev.y.toFixed(2) + ', ' + cp.toFixed(2) + ' ' + p.y.toFixed(2) + ', ' + p.x.toFixed(2) + ' ' + p.y.toFixed(2);
        }}
    }});
    const lp = emotionPathPoints[emotionPathPoints.length-1];
    const fp = emotionPathPoints[0];
    const areaD = pathD + ' L ' + lp.x.toFixed(2) + ' 100 L ' + fp.x.toFixed(2) + ' 100 Z';

    let emotionLabelsHTML = '';
    appData.emotions.forEach((e, i) => {{
        const x = (parseFloat(colPct) * i + parseFloat(colPct) / 2).toFixed(2);
        const score = parseFloat(e.score) || 3;
        const y = Math.max(5, Math.min(95, 100 - score * 15));
        emotionLabelsHTML += '<div class="absolute flex flex-col items-center justify-center -translate-x-1/2 -translate-y-1/2 editable-cell pointer-events-auto" style="left: ' + x + '%; top: ' + y + '%;" data-section="emotions" data-idx="' + i + '"><div class="text-[9px] font-bold text-slate-600 leading-none editable-text pointer-events-auto" contenteditable="false" data-section="emotions" data-idx="' + i + '" data-field="score" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">' + escHtml(e.score) + '</div><div class="text-[11px] whitespace-nowrap text-slate-800 mt-0.5 editable-text pointer-events-auto" contenteditable="false" data-section="emotions" data-idx="' + i + '" data-field="label" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">' + escHtml(e.label) + '</div></div>';
    }});

    const gridLinesHTML = Array.from({{length: n}}, (_, i) =>
        '<div style="width: ' + colPct + '%; min-width: 150px;" class="h-full border-r border-dashed border-slate-200 last:border-r-0 relative flex-shrink-0"></div>'
    ).join('');

    // Needs row
    let needsHTML = '';
    appData.needs.forEach((col, ci) => {{
        let cardsHTML = col.map((item, ii) => {{
            const isAmber = item.type === 'amber';
            const bgClass = isAmber ? 'bg-amber-50/80 border-amber-300 hover:border-amber-400' : 'bg-blue-50/50 border-blue-100 hover:border-blue-300';
            const textClass = isAmber ? 'text-amber-700 font-bold' : 'text-slate-800 font-medium';
            const iconHTML = isAmber ? '<span class="text-amber-500 mr-1 text-[10px] mt-[1px]">💡</span>' : '<span class="text-blue-500 font-bold mr-1 mt-[1px]">•</span>';
            const descHTML = item.desc ? '<div class="mt-0.5 pl-3 ' + (isAmber?'text-amber-700/80':'text-slate-600') + ' editable-text" contenteditable="false" data-section="needs" data-col="' + ci + '" data-idx="' + ii + '" data-field="desc" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'&&!event.shiftKey){{event.preventDefault();this.blur();}}">' + escHtml(item.desc) + '</div>' : '';
            return '<div class="group relative border rounded p-1.5 text-left text-[10px] leading-relaxed transition-colors hover:z-50 ' + bgClass + ' editable-card" data-section="needs" data-col="' + ci + '" data-idx="' + ii + '"><div class="flex items-start ' + textClass + '">' + iconHTML + '<span class="editable-text" contenteditable="false" data-section="needs" data-col="' + ci + '" data-idx="' + ii + '" data-field="title" onblur="onTextBlur(this)" onkeydown="if(event.key===\\'Enter\\'){{event.preventDefault();this.blur();}}">' + escHtml(item.title) + '</span></div>' + descHTML + '<div class="item-ctrl"><button class="btn-star' + (item.type==='amber'?' on':'') + '" title="' + (item.type==='amber'?'取消重点':'标记重点') + '" onclick="event.stopPropagation();toggleImportant(\\'needs\\',' + ci + ',' + ii + ')">⭐</button><button class="btn-del" title="删除" onclick="event.stopPropagation();deleteItem(\\'needs\\',' + ci + ',' + ii + ')">×</button></div></div>';
        }}).join('');
        needsHTML += '<div style="width: ' + colPct + '%; min-width: 150px;" class="p-1.5 border-r border-[#cbd5e1] border-dashed last:border-r-0 flex flex-col gap-1 flex-shrink-0" data-section="needs-col" data-col="' + ci + '">' + cardsHTML + '<button class="add-item-btn" onclick="addItem(\\'needs\\',' + ci + ')">+ 添加需求</button></div>';
    }});

    function rowLabel(cn, en) {{
        return '<div class="w-20 flex-shrink-0 flex flex-col justify-center items-center text-center border-r border-[#e2e8f0] bg-[#f8fafc] z-10 relative"><span class="text-[11px] font-bold text-slate-800 tracking-wide">' + cn + '</span><span class="text-[9px] text-slate-400 font-bold uppercase mt-0.5 tracking-wider">' + en + '</span></div>';
    }}

    container.innerHTML =
        '<div class="flex relative border-b border-slate-200 bg-white h-9">' + rowLabel('阶段', 'Phase') + '<div class="flex-1 flex" style="position:relative;min-width:' + contentMinW + 'px" id="phase-container">' + phaseHTML + '</div></div>' +
        '<div class="flex border-b border-slate-200 bg-slate-50 h-10">' + rowLabel('环节', 'Stage') + '<div class="flex-1 flex" style="min-width:' + contentMinW + 'px">' + stageHTML + '</div></div>' +
        '<div class="flex border-b border-slate-200 min-h-[64px] bg-white">' + rowLabel('行为', 'Doing') + '<div class="flex-1 flex" style="min-width:' + contentMinW + 'px">' + doingHTML + '</div></div>' +
        '<div class="flex bg-[#f8fafc] border-b border-slate-200">' + rowLabel('想法与情绪', 'Think & Feel') + '<div class="flex-1 relative flex flex-col" style="min-width:' + contentMinW + 'px"><div class="absolute inset-0 flex pointer-events-none z-0">' + gridLinesHTML + '</div><div class="flex w-full relative pt-1.5 z-10" style="padding-bottom: 108px">' + tfHTML + '</div><div class="absolute left-0 right-0 bottom-1.5 h-[100px] pointer-events-none z-0"><svg class="w-full h-full overflow-visible" preserveAspectRatio="none" viewBox="0 0 100 100"><defs><linearGradient id="areaG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#22c55e" stop-opacity="0.4"/><stop offset="50%" stop-color="#fbbf24" stop-opacity="0.2"/><stop offset="100%" stop-color="#ef4444" stop-opacity="0.1"/></linearGradient></defs><path d="' + areaD + '" fill="url(#areaG)" stroke="none"/><path d="' + pathD + '" fill="none" stroke="#6a1b9a" stroke-width="0.4" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round"/></svg></div><div class="absolute left-0 right-0 bottom-1.5 h-[100px] pointer-events-none z-20">' + emotionLabelsHTML + '</div></div></div>' +
        '<div class="flex border-b border-slate-200 min-h-[80px] bg-white rounded-b-sm">' + rowLabel('需求', 'Needs') + '<div class="flex-1 flex" style="min-width:' + contentMinW + 'px">' + needsHTML + '</div></div>';

    applyEditMode();
    // Sync phase pixel widths to stage positions after layout settles
    requestAnimationFrame(() => syncPhaseWidths());
    setTimeout(() => syncPhaseWidths(), 80);
}}

// ═══════════════ EDIT MODE ═══════════════
async function toggleEditMode() {{
    if (editMode) {{
        // Exit edit mode first, then save — so saved HTML has clean non-editing state
        editMode = false;
        applyEditMode();
        const btn = document.getElementById('btn-edit');
        btn.textContent = '编辑模式';
        btn.classList.remove('active');
        if (hasUnsavedChanges) {{
            hasUnsavedChanges = false;
            await saveData();
        }}
        setStatus('就绪');
    }} else {{
        // Enter edit mode
        editMode = true;
        hasUnsavedChanges = false;
        applyEditMode();
        const btn = document.getElementById('btn-edit');
        btn.textContent = '保存';
        btn.classList.add('active');
    }}
}}

function applyEditMode() {{
    if (editMode) document.body.classList.add('editing');
    else document.body.classList.remove('editing');
    document.querySelectorAll('.editable-text').forEach(el => el.contentEditable = editMode ? 'true' : 'false');
}}

// ═══════════════ TEXT CHANGE ═══════════════
function onTextBlur(el) {{
    if (!editMode) return;
    const section = el.dataset.section;
    const field = el.dataset.field || 'text';
    const newVal = el.textContent.trim();
    if (section === 'stages') {{ const idx = parseInt(el.dataset.idx); appData.stages[idx][field] = newVal; }}
    else if (section === 'phases') {{ const idx = parseInt(el.dataset.idx); appData.phases[idx][field] = newVal; }}
    else if (section === 'doings' || section === 'thinkFeels' || section === 'needs') {{
        const col = parseInt(el.dataset.col); const idx = parseInt(el.dataset.idx);
        if (appData[section] && appData[section][col] && appData[section][col][idx]) appData[section][col][idx][field] = newVal;
    }}
    else if (section === 'emotions') {{
        const idx = parseInt(el.dataset.idx); appData.emotions[idx][field] = newVal;
        clearTimeout(window._emRedraw); window._emRedraw = setTimeout(() => renderAll(), 250);
    }}
    hasUnsavedChanges = true;
    setStatus('已修改 (未保存)');
}}

// ═══════════════ PHASE-STAGE HELPERS ═══════════════
function findPhaseForStage(stageIdx) {{
    let cum = 0;
    for (let i = 0; i < appData.phases.length; i++) {{ cum += (appData.phases[i].stageCount || 0); if (stageIdx < cum) return i; }}
    return appData.phases.length - 1;
}}

// Sync phase widths to actual stage pixel positions using absolute positioning.
function syncPhaseWidths() {{
    const stageCells = document.querySelectorAll('.editable-cell[data-section="stages"]');
    const phaseCells = document.querySelectorAll('[data-section="phases"]:not(.editable-text)');
    const container = document.getElementById('phase-container');
    if (!stageCells.length || !phaseCells.length || !container) return;
    const containerRect = container.getBoundingClientRect();
    const stageRects = [];
    for (let i = 0; i < stageCells.length; i++) {{ stageRects.push(stageCells[i].getBoundingClientRect()); }}
    let cum = 0;
    for (let p = 0; p < phaseCells.length && p < appData.phases.length; p++) {{
        const sc = appData.phases[p].stageCount || 0;
        if (sc <= 0 || cum >= stageRects.length) {{ cum += sc; continue; }}
        const lastIdx = Math.min(cum + sc - 1, stageRects.length - 1);
        const left = stageRects[cum].left - containerRect.left;
        const right = stageRects[lastIdx].right - containerRect.left;
        const phase = phaseCells[p];
        phase.style.position = 'absolute';
        phase.style.left = left + 'px';
        phase.style.width = (right - left) + 'px';
        phase.style.top = '0';
        phase.style.height = '100%';
        phase.style.flex = '';
        cum += sc;
    }}
}}

// ═══════════════ ADD / DELETE ═══════════════
// Add a stage to a specific phase at a relative position within that phase.
function addStageInPhase(phaseIdx, relPos) {{
    if (!editMode) return;
    let absIdx = 0;
    for (let p = 0; p < phaseIdx; p++) absIdx += (appData.phases[p].stageCount || 0);
    absIdx += relPos;
    appData.phases[phaseIdx].stageCount = (appData.phases[phaseIdx].stageCount || 1) + 1;
    appData.stages.splice(absIdx, 0, {{ text: '新环节', important: false }});
    appData.doings.splice(absIdx, 0, []);
    appData.thinkFeels.splice(absIdx, 0, []);
    appData.emotions.splice(absIdx, 0, {{ score: '3', label: '一般' }});
    appData.needs.splice(absIdx, 0, []);
    hasUnsavedChanges = true;
    renderAll();
    setStatus('已添加环节 (未保存)');
}}

function deleteColumn(idx) {{
    if (!editMode) return;
    if (appData.stages.length <= 1) {{ toast('至少保留一个环节'); return; }}
    if (!confirm('确定要删除环节"' + appData.stages[idx].text + '"及其所有数据吗？')) return;
    const pi = findPhaseForStage(idx);
    if (pi >= 0 && appData.phases[pi].stageCount > 1) appData.phases[pi].stageCount--;
    else if (pi >= 0 && appData.phases.length > 1) appData.phases.splice(pi, 1);
    appData.stages.splice(idx, 1); appData.doings.splice(idx, 1); appData.thinkFeels.splice(idx, 1);
    appData.emotions.splice(idx, 1); appData.needs.splice(idx, 1);
    hasUnsavedChanges = true;
    renderAll();
    setStatus('已删除环节 (未保存)');
}}

function addPhaseAt(atIndex) {{
    if (!editMode) return;
    let stagePos = 0;
    for (let p = 0; p < atIndex && p < appData.phases.length; p++) stagePos += (appData.phases[p].stageCount || 0);
    const bgOptions = ['bg-slate-700', 'bg-slate-600'];
    appData.phases.splice(atIndex, 0, {{ name: '新场景', bg: bgOptions[atIndex % 2], stageCount: 1, important: false }});
    appData.stages.splice(stagePos, 0, {{ text: '新环节', important: false }});
    appData.doings.splice(stagePos, 0, []); appData.thinkFeels.splice(stagePos, 0, []);
    appData.emotions.splice(stagePos, 0, {{ score: '3', label: '一般' }}); appData.needs.splice(stagePos, 0, []);
    hasUnsavedChanges = true;
    renderAll();
    setStatus('已添加阶段+环节 (未保存)');
}}

function deletePhase(idx) {{
    if (!editMode) return;
    if (appData.phases.length <= 1) {{ toast('至少保留一个阶段'); return; }}
    const count = appData.phases[idx].stageCount || 0;
    let stageStart = 0;
    for (let p = 0; p < idx; p++) stageStart += (appData.phases[p].stageCount || 0);
    if (!confirm('确定要删除阶段"' + appData.phases[idx].name + '"及其 ' + count + ' 个环节吗？')) return;
    appData.stages.splice(stageStart, count); appData.doings.splice(stageStart, count);
    appData.thinkFeels.splice(stageStart, count); appData.emotions.splice(stageStart, count);
    appData.needs.splice(stageStart, count);
    appData.phases.splice(idx, 1);
    hasUnsavedChanges = true;
    renderAll();
    setStatus('已删除阶段及环节 (未保存)');
}}

function addItem(section, colIndex) {{
    if (!editMode) return;
    let newItem;
    if (section === 'doings') newItem = {{ text: '新行为', important: false }};
    else if (section === 'thinkFeels') newItem = {{ title: '新想法', desc: '描述内容', important: false }};
    else if (section === 'needs') newItem = {{ title: '新需求', desc: '', type: 'blue', important: false }};
    appData[section][colIndex].push(newItem);
    hasUnsavedChanges = true;
    renderAll();
    setStatus('已添加 (未保存)');
}}

function deleteItem(section, colIndex, itemIndex) {{
    if (!editMode) return;
    if (!confirm('确定要删除此项吗？')) return;
    appData[section][colIndex].splice(itemIndex, 1);
    hasUnsavedChanges = true;
    renderAll();
    setStatus('已删除 (未保存)');
}}

function toggleImportant(section, colIndex, itemIndex) {{
    if (!editMode) return;
    if (section === 'needs') {{
        const item = appData.needs[colIndex][itemIndex];
        item.type = item.type === 'amber' ? 'blue' : 'amber';
    }} else if (section === 'thinkFeels') {{
        const item = appData.thinkFeels[colIndex][itemIndex];
        item.important = !item.important;
    }}
    hasUnsavedChanges = true;
    renderAll();
    setStatus('已修改 (未保存)');
}}

// ═══════════════ SAVE ═══════════════
let _dirHandle = null;     // FileSystemDirectoryHandle — persisted across sessions
let _origFileName = null;  // original filename for this session

// IndexedDB helpers — persist directory handle so saves go back to the same folder after refresh
function getHandleStore() {{
    return new Promise((resolve, reject) => {{
        const req = indexedDB.open('journey-editor', 1);
        req.onupgradeneeded = () => {{ req.result.createObjectStore('handles'); }};
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
    }});
}}

async function loadSavedHandle() {{
    try {{
        const db = await getHandleStore();
        const tx = db.transaction('handles', 'readonly');
        // Try to load directory handle first, then file handle (backward compat)
        const dirHandle = await new Promise(r => {{
            const req = tx.objectStore('handles').get('htmlDir');
            req.onsuccess = () => r(req.result);
            req.onerror = () => r(null);
        }});
        if (dirHandle) {{
            try {{
                let perm = await dirHandle.queryPermission({{mode:'readwrite'}});
                if (perm !== 'granted') {{
                    perm = await dirHandle.requestPermission({{mode:'readwrite'}});
                }}
                if (perm === 'granted') _dirHandle = dirHandle;
            }} catch(e) {{}}
        }}
        // NO longer load filename from localStorage here —
        // detectOrigFilename() always prefers the real URL filename
    }} catch(e) {{}}
}}

async function persistDirHandle(handle) {{
    try {{
        const db = await getHandleStore();
        const tx = db.transaction('handles', 'readwrite');
        tx.objectStore('handles').put(handle, 'htmlDir');
        await new Promise(r => {{ tx.oncomplete = () => r(); }});
    }} catch(e) {{}}
}}

async function saveData() {{
    if (document.activeElement && document.activeElement.contentEditable === 'true') document.activeElement.blur();
    await new Promise(r => setTimeout(r, 100));

    const newDataJson = JSON.stringify(appData);
    const currentHtml = document.documentElement.outerHTML;
    const newHtml = '<!DOCTYPE html>\\n' + currentHtml.replace(
        /const DEFAULT_DATA = \\{{[\\s\\S]*?\\}};/,
        'const DEFAULT_DATA = ' + newDataJson + ';'
    );
    hasUnsavedChanges = false;

    // Determine target filename — ALWAYS prefer the actual URL filename
    function detectOrigFilename() {{
        // Always extract from URL first — never trust stale localStorage
        const path = window.location.pathname;
        const name = path.substring(path.lastIndexOf('/') + 1);
        if (name && name.endsWith('.html')) {{
            const detected = decodeURIComponent(name);
            _origFileName = detected;
            localStorage.setItem('journey-orig-filename', detected);
            return detected;
        }}
        // Fallback: use stored name if URL doesn't give us one
        if (_origFileName) return _origFileName;
        const saved = localStorage.getItem('journey-orig-filename');
        if (saved) {{ _origFileName = saved; return saved; }}
        return null;
    }}
    const targetName = detectOrigFilename() || (title + '.html');

    if (window.showDirectoryPicker) {{
        try {{
            // Obtain directory handle: stored first, then picker
            if (_dirHandle) {{
                try {{
                    let perm = await _dirHandle.queryPermission({{mode:'readwrite'}});
                    if (perm !== 'granted') {{
                        perm = await _dirHandle.requestPermission({{mode:'readwrite'}});
                    }}
                    if (perm !== 'granted') _dirHandle = null;
                }} catch(e) {{ _dirHandle = null; }}
            }}
            if (!_dirHandle) {{
                setStatus('请选择 HTML 文件所在的文件夹...');
                _dirHandle = await window.showDirectoryPicker();
                await persistDirHandle(_dirHandle);
            }}

            // ── Atomic save: write to temp file → remove original → rename temp ──
            const tempName = '.journey_tmp_' + Date.now() + '.html';
            let tempHandle;
            try {{
                // 1. Create and write temp file
                tempHandle = await _dirHandle.getFileHandle(tempName, {{ create: true }});
                const w = await tempHandle.createWritable();
                await w.write(newHtml);
                await w.close();

                // 2. Verify temp file was written correctly
                const verifyFile = await tempHandle.getFile();
                if (verifyFile.size === 0) throw new Error('写入验证失败：临时文件为空');

                // 3. Remove original file (if it exists)
                try {{ await _dirHandle.removeEntry(targetName); }} catch(e) {{
                    // File might not exist yet — that's OK for new files
                }}

                // 4. Rename temp → target
                await tempHandle.move(targetName);
                tempHandle = null; // moved, no longer need to clean up

                // 5. Remember the filename for next time
                _origFileName = targetName;
                localStorage.setItem('journey-orig-filename', targetName);

                setStatus('已保存 ' + new Date().toLocaleTimeString());
                toast('HTML 文件已更新');
                return;
            }} finally {{
                // Clean up temp file if something went wrong before rename
                if (tempHandle) {{
                    try {{ await _dirHandle.removeEntry(tempName); }} catch(e) {{}}
                }}
            }}
        }} catch(e) {{
            if (e.name === 'AbortError') {{
                hasUnsavedChanges = true;
                setStatus('已取消保存');
                toast('已取消保存');
            }} else {{
                console.error('保存失败:', e);
                hasUnsavedChanges = true;
                setStatus('保存失败: ' + (e.message || e.name) + ' — 请重试');
                toast('保存失败: ' + (e.message || e.name));
            }}
            return;
        }}
    }}
    // Fallback: download — only when showDirectoryPicker is NOT available at all
    const blob = new Blob([newHtml], {{ type: 'text/html;charset=utf-8' }});
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = targetName; a.click(); URL.revokeObjectURL(a.href);
    setStatus('已下载（浏览器不支持直接写入文件）');
    toast('已下载，请手动替换原文件');
}}

function buildYamlContent() {{
    const n = appData.stages.length;
    const phaseCols = appData.phases.map(p => p.stageCount || 0);
    const lines = [];
    lines.push('# ============================================================');
    lines.push('# 未来旅程数据文件（YAML）');
    lines.push('# 用法：');
    lines.push('#   python D:\\\\设计思维\\\\design-thinking-validation\\\\scripts\\\\journey.py 这个文件.yaml');
    lines.push('# ============================================================');
    lines.push('');
    lines.push('title: ' + yamlStr(document.querySelector('h2')?.textContent?.replace(/^JOB[：:]\\s*/, '').trim() || ''));
    lines.push('');
    lines.push('phases:');
    let si = 0;
    phaseCols.forEach((cnt, pi) => {{
        const phase = appData.phases[pi] || {{ name: '场景' }};
        lines.push('  - name: ' + yamlStr(phase.name));
        lines.push('    stages:');
        for (let j = 0; j < cnt && si < n; j++, si++) {{
            const s = appData.stages[si]; const d = appData.doings[si] || [];
            const t = appData.thinkFeels[si] || []; const e = appData.emotions[si] || {{}};
            const nd = appData.needs[si] || [];
            lines.push('      - name: ' + yamlStr(s.text));
            if (d.length > 0) {{ lines.push('        behaviors:'); d.forEach(x => lines.push('          - ' + yamlStr(x.text))); }}
            else lines.push('        behaviors: []');
            if (t.length > 0) {{ lines.push('        thoughts:'); t.forEach(x => {{ lines.push('          - summary: ' + yamlStr(x.title)); if (x.important) lines.push('            is_important: true'); if (x.desc && x.desc !== x.title) lines.push('            detail: ' + yamlStr(x.desc)); }}); }}
            else lines.push('        thoughts: []');
            lines.push('        feeling_value: ' + (parseFloat(e.score) || 3));
            lines.push('        feeling_label: ' + yamlStr(e.label || ''));
            if (nd.length > 0) {{ lines.push('        needs:'); nd.forEach(x => {{ lines.push('          - summary: ' + yamlStr(x.title)); if (x.type === 'amber') lines.push('            is_important: true'); if (x.desc && x.desc !== x.title) lines.push('            detail: ' + yamlStr(x.desc)); }}); }}
            else lines.push('        needs: []');
        }}
    }});
    return lines.join('\\n');
}}

function yamlStr(s) {{
    s = String(s);
    if (/[:\\{{\\}}\\[\\],&\\*\\?#\\|<>=!%@`'"]/.test(s) || s.includes('#') || s.includes('"') || s.trim() !== s)
        return '"' + s.replace(/\\\\/g, '\\\\\\\\').replace(/"/g, '\\\\"') + '"';
    return s;
}}

let yamlFileHandle = null;
async function syncYaml() {{
    if (document.activeElement && document.activeElement.contentEditable === 'true') document.activeElement.blur();
    await new Promise(r => setTimeout(r, 150));
    const yamlText = buildYamlContent();
    if (!window.showSaveFilePicker) {{ downloadYaml(yamlText); toast('浏览器不支持直接写入，已下载文件'); return; }}
    if (yamlFileHandle) {{
        try {{ const perm = await yamlFileHandle.queryPermission({{ mode: 'readwrite' }}); if (perm !== 'granted') {{ const req = await yamlFileHandle.requestPermission({{ mode: 'readwrite' }}); if (req !== 'granted') yamlFileHandle = null; }} }} catch(e) {{ yamlFileHandle = null; }}
    }}
    if (!yamlFileHandle) {{
        try {{ [yamlFileHandle] = await window.showSaveFilePicker({{ suggestedName: 'journey_export.yaml', types: [{{ description: 'YAML', accept: {{ 'text/yaml': ['.yaml', '.yml'] }} }}] }}); }} catch(e) {{ if (e.name !== 'AbortError') console.error(e); return; }}
    }}
    try {{ const w = await yamlFileHandle.createWritable(); await w.write(yamlText); await w.close(); setStatus('YAML 已同步 ' + new Date().toLocaleTimeString()); toast('YAML 源文件已更新'); }} catch(e) {{ downloadYaml(yamlText); toast('写入失败，已下载文件'); }}
}}

function downloadYaml(text) {{
    const blob = new Blob([text], {{ type: 'text/yaml;charset=utf-8' }});
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = 'journey_export.yaml'; a.click(); URL.revokeObjectURL(a.href);
}}

// ═══════════════ UTILS ═══════════════
function setStatus(msg) {{ document.getElementById('tb-status').textContent = msg; }}
function toast(msg) {{ const el = document.getElementById('journey-toast'); el.textContent = msg; el.classList.add('show'); clearTimeout(el._to); el._to = setTimeout(() => el.classList.remove('show'), 2000); }}
document.addEventListener('keydown', function(e) {{ if ((e.ctrlKey || e.metaKey) && e.key === 's') {{ e.preventDefault(); saveData(); }} }});

// ═══════════════ INIT ═══════════════
loadSavedHandle();
renderAll();
setStatus('就绪 — 点击「编辑模式」开始编辑');
window.addEventListener('resize', () => {{ syncPhaseWidths(); }});
</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description="把 journey YAML 数据渲染为 HTML 现状旅程图。")
    p.add_argument("input", type=Path, help="输入 YAML 路径")
    p.add_argument("-o", "--output", type=Path, default=None, help="输出 HTML 路径（默认同目录下的 现状旅程.html）")
    args = p.parse_args()

    if not args.input.exists():
        print(f"错误：找不到输入文件 {args.input}", file=sys.stderr)
        sys.exit(1)

    try:
        import yaml  # noqa: F401
    except ImportError:
        print("错误：需要安装 PyYAML。请运行：pip install pyyaml", file=sys.stderr)
        sys.exit(1)

    data = load_yaml(args.input)
    if not isinstance(data, dict):
        print("错误：YAML 根必须是 dict（含 title/phases 等字段）", file=sys.stderr)
        sys.exit(1)

    html_out = render_html(data)

    out = args.output or args.input.parent / "现状旅程.html"
    out.write_text(html_out, encoding="utf-8")
    print(f"已生成：{out}")


if __name__ == "__main__":
    main()
