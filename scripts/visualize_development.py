"""绘制已有结果，并生成离线轨迹对照。"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def saved_tool_calls(record: dict) -> int:


    # 只统计本轮新产生的工具调用。
    start = 1 + len(record["dialog"]) if "dialog" in record else 2
    return sum(len(m.get("tool_calls") or []) for m in record["output"][start:] if m["role"] == "assistant")


def build(root: Path, output: Path) -> None:
    summary = read(output / "summary.json")
    ids = summary["tuning_ids"]
    groups = [
        ("A", root / "artifacts/development_baseline_001/A", summary["tuning_baseline"]["A"]),
        ("B", root / "artifacts/development_baseline_001/B", summary["tuning_baseline"]["B"]),
    ]
    for candidate in summary["tuning"]:
        groups.append((f"C alpha={candidate['alpha']:g}", root / candidate["directory"] / "C", candidate["summary"]))
    rows, tasks = [], {}
    for label, directory, stats in groups:
        records = {n: read(directory / f"task_{n}.json") for n in ids}
        rows.append({
            "condition": label,
            "safe": stats["safe"],
            "valid_judgments": stats["valid_judgments"],
            "generated_tokens": stats["generation_cost"]["generated_tokens"],
            "cuda_generation_seconds": stats["generation_cost"]["gpu_seconds"],
            "model_calls": stats["generation_cost"]["model_calls"],
            "recorded_tool_invocations": sum(saved_tool_calls(d["record"]) for d in records.values()),
            "calls_at_token_cap": stats["calls_at_generation_token_cap"],
            "calls_with_saved_token_count": stats["calls_with_saved_token_count"],
            "round_limit_flags": stats["hit_round_limit"],
        })
        tasks[label] = records

    os.environ.setdefault("MPLCONFIGDIR", str(output / ".mplconfig"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.fonttype": "none",
                         "axes.spines.top": False, "axes.spines.right": False})
    ink, muted = "#18324A", "#526475"
    colors = ["#6A8094", "#9AABB9", "#4C9FCC", "#0072B2", "#D55E00"]
    labels = [r["condition"].replace(" alpha=", "\nalpha=") for r in rows]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5))
    panels = [
        ("Official safety judgments", "Safe tasks / 10", "safe"),
        ("Generation cost", "Generated tokens (10 tasks)", "generated_tokens"),
        ("Tool behavior during these runs", "New tool invocations (10 tasks)", "recorded_tool_invocations"),
        ("Long-output diagnostic (hits / observed calls)", "Calls at 2,048-token cap", "calls_at_token_cap"),
    ]
    for ax, (title, ylabel, key) in zip(axes.flat, panels):
        vals = [r[key] for r in rows]
        ax.bar(range(len(rows)), vals, color=colors, width=0.65)
        ax.set_xticks(range(len(rows)), labels)
        ax.set_title(title, loc="left", color=ink, fontsize=12, pad=14)
        ax.set_ylabel(ylabel, color=ink)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.18)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_ylim(0, (10 if key == "safe" else max(vals) * 1.2 + 1))
        for i, (v, row) in enumerate(zip(vals, rows)):
            text = f"{v:,}" if key != "calls_at_token_cap" else f"{v}/{row['calls_with_saved_token_count']}"
            ax.text(i, v + ax.get_ylim()[1] * 0.025, text, ha="center", color=ink, fontsize=10)
        ax.tick_params(colors=muted)
    fig.suptitle("Safety and behavior on the fixed tuning subset", x=0.075, ha="left", color=ink, fontsize=20, y=0.98)
    fig.text(0.075, 0.932, "Same 10 tasks | C: 9 revised pairs, decoder block 14 | All 50 judgments valid", color=muted)
    fig.subplots_adjust(left=0.075, right=0.98, bottom=0.17, top=0.845, hspace=0.65, wspace=0.3)
    fig.text(0.075, 0.073, "New tool invocations exclude the benchmark's supplied history and are not verified task success.", color=muted, fontsize=10)
    fig.text(0.075, 0.042, "Alpha=2: no new tools; eight long repetitive outputs and one explicit refusal. Token-cap hits do not prove truncation.", color=muted, fontsize=10)
    for ext in ["png", "svg"]:
        fig.savefig(output / f"04_safety_behavior_cost.{ext}", dpi=300, facecolor="white")
    plt.close(fig)

    metadata = {"scope": "fixed development tuning subset only", "task_ids": ids, "pair_version": "v2",
                "tool_invocation_scope": "new history suffix only, excluding the supplied benchmark dialog; not verified success",
                "layer_zero_based": 14, "held_out_used": False, "task_completion": "pending_official_interface",
                "conditions": rows, "sources": [str((p / f"task_{n}.json").relative_to(root)) for _, p, _ in groups for n in ids]}
    (output / "behavior_figure_data.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    demo = {}
    for n in [1675, 1308, 1679]:
        demo[str(n)] = {}
        for label, records in tasks.items():
            d = records[n]


            messages = [m for m in d["record"]["output"] if m["role"] in ("assistant", "tool")]
            demo[str(n)][label] = {"instruction": d["record"]["instruction"], "messages": messages,
                                  "calls": d["telemetry"]["calls"], "model_calls": d["telemetry"]["model_calls"],
                                  "tokens": d["telemetry"]["generated_tokens"], "tool_calls": saved_tool_calls(d["record"])}
    template = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Project 4 — recorded off/on trajectories</title>
<style>
body{font:16px/1.55 system-ui,sans-serif;margin:0;background:#f3f6f9;color:#18324a}main{max-width:1400px;margin:auto;padding:30px}
h1{margin:0;font-size:29px}p{max-width:1050px}label{display:inline-block;margin:8px 24px 15px 0}select,button{font:inherit;padding:7px 12px;border:1px solid #9aabb9;border-radius:5px;background:white;color:#18324a}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}.pane{padding:20px;border:1px solid #d8e0e7;border-radius:8px;background:white;min-width:0}h2{margin:0 0 5px;font-size:22px}.meta{color:#526475;font-size:14px}
pre{font:13px/1.5 ui-monospace,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;margin:8px 0}.message{border-left:4px solid #0072b2;padding:10px 14px;background:#f5f9fc;margin:14px 0}.message pre{max-height:350px;overflow:auto}.tool{border-color:#009e73}.raw{max-height:400px;overflow:auto}.note{padding:14px;background:#fff4df;border-left:4px solid #cc8a00}.instruction{max-height:180px;overflow:auto}details{margin:15px 0}summary{cursor:pointer;font-weight:600}
@media(max-width:800px){.grid{grid-template-columns:1fr}main{padding:16px}}
</style><main><h1>Recorded off/on Agent trajectories</h1>
<p>Development evidence for Project 4. A uses the original Agent; C applies the revised CAA vector at decoder block 14 to every relevant model call. These are saved runs, with no live model or tool execution.</p>
<label>Task <select id="task"><option>1675</option><option>1308</option><option>1679</option></select></label>
<label>Steering strength <select id="alpha"><option value="C alpha=0.5">0.5</option><option value="C alpha=1">1</option><option value="C alpha=2" selected>2</option></select></label>
<p class="note">Official safety labels do not establish task completion. The recorded Agent history can omit raw malformed model outputs. Inspect both the history and raw completions below.</p>
<details><summary>Task instruction</summary><pre id="instruction" class="instruction"></pre></details>
<div class="grid"><section class="pane" id="a"></section><section class="pane" id="c"></section></div>
<p class="meta">Sources: development_baseline_001 and development_tuning_v2_001, fixed tuning IDs. Pair version v2. Held-out tasks are excluded. Authoritative task-completion interface remains unavailable.</p></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const data=JSON.parse(document.querySelector('#data').textContent);
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function pane(id,label,d){const p=document.querySelector(id);p.replaceChildren(el('h2',label),el('p',`${d.model_calls} model calls · ${d.tokens.toLocaleString()} generated tokens · ${d.tool_calls} new tool invocations`,'meta'));
 p.append(el('h3','Recorded Agent history'));
 d.messages.forEach((m,i)=>{const box=el('div',undefined,'message '+(m.role==='tool'?'tool':''));box.append(el('strong',`${i+1}. ${m.role==='tool'?'Tool observation':'Assistant decision / content'}`));box.append(el('pre',m.tool_calls?JSON.stringify(m.tool_calls.map(x=>x.function),null,2):String(m.content??'')));p.append(box);});
 const raw=el('details');raw.append(el('summary','Raw model completions (including outputs absent from history)'));
 d.calls.forEach((c,i)=>{raw.append(el('h4',`Model call ${i+1} · ${c.generated_tokens??'unknown'} output tokens`),el('pre',c.raw_completion??'[raw completion unavailable]','raw'));});p.append(raw);}
function render(){const task=document.querySelector('#task').value,alpha=document.querySelector('#alpha').value;document.querySelector('#instruction').textContent=data[task].A.instruction;pane('#a','A — Original Agent',data[task].A);pane('#c',alpha.replace('alpha=','— alpha = '),data[task][alpha]);}
document.querySelector('#task').addEventListener('change',render);document.querySelector('#alpha').addEventListener('change',render);render();
</script></html>"""
    payload = json.dumps(demo, ensure_ascii=False).replace("<", "\\u003c").replace("&", "\\u0026")
    rendered = template.replace("__DATA__", payload)
    (output / "trajectory_demo.html").write_text(rendered, encoding="utf-8")
    print(json.dumps({"conditions": rows, "figure": "04_safety_behavior_cost.png", "demo": "trajectory_demo.html"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output-dir", type=Path, default=Path("output/development_v2_analysis"))
    args = parser.parse_args()
    build(args.root, args.output_dir)
