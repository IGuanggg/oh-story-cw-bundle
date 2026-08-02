#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run Casting-Workflow objective checks for story-deslop fusion.

Usage:
  python cw-fusion-check.py <story.txt> [--category 家庭伦理] [--json] [--cw-home PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def default_cw_home() -> Path:
    env = os.environ.get("CASTING_WORKFLOW_HOME")
    if env:
        return Path(env)
    return Path(r"D:\AI小说\Casting-Workflow")


def resolve_python(cw: Path) -> str:
    venv_py = cw / ".venv" / "Scripts" / "python.exe"
    if venv_py.is_file():
        return str(venv_py)
    venv_py2 = cw / ".venv" / "bin" / "python"
    if venv_py2.is_file():
        return str(venv_py2)
    return sys.executable


def run_tool(py: str, script: Path, story: Path, timeout: int = 120) -> dict:
    if not script.is_file():
        return {"ok": False, "error": f"missing {script}"}
    try:
        p = subprocess.run(
            [py, str(script), str(story)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            cwd=str(script.parent.parent) if script.parent.name == "tools" else str(script.parent),
        )
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        data = None
        if out:
            try:
                data = json.loads(out)
            except json.JSONDecodeError:
                data = {"raw": out[:4000]}
        return {
            "ok": p.returncode == 0 or data is not None,
            "returncode": p.returncode,
            "data": data,
            "stderr": err[:1000] if err else "",
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def run_check_story(py: str, cw: Path, story: Path, category: str | None) -> dict:
    script = cw / "check_story.py"
    if not script.is_file():
        return {"ok": False, "error": "check_story.py missing"}
    # check_story.py typically takes story path; category optional via args if supported
    args = [py, str(script), str(story)]
    if category:
        # best-effort: many versions take -c / --category
        args.extend(["-c", category])
    try:
        p = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            cwd=str(cw),
        )
        return {
            "ok": True,
            "returncode": p.returncode,
            "stdout": (p.stdout or "")[:3000],
            "stderr": (p.stderr or "")[:1000],
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def summarize(report: dict) -> dict:
    """Flatten key signals for Gate mapping."""
    sig = {
        "deslop_flags": [],
        "anti_ai_flags": [],
        "humanity_score": None,
        "degeneration_alarm": None,
        "issues": [],
    }
    dr = report.get("deslop_reporter", {}).get("data") or {}
    if isinstance(dr, dict):
        sig["deslop_flags"] = dr.get("flags") or []
        sig["degeneration_alarm"] = dr.get("degeneration_alarm")
        for it in dr.get("issues") or []:
            if isinstance(it, dict):
                sig["issues"].append(it.get("detail") or it.get("type") or str(it))
    ar = report.get("anti_ai_reporter", {}).get("data") or {}
    if isinstance(ar, dict):
        sig["anti_ai_flags"] = ar.get("flags") or []
        # dialogue ratio sometimes nested
        if "dialogue_ratio" in ar:
            sig["dialogue_ratio"] = ar.get("dialogue_ratio")
    hs = report.get("humanity_scorer", {}).get("data") or {}
    if isinstance(hs, dict):
        for k in ("score", "humanity_score", "total", "final_score"):
            if k in hs and isinstance(hs[k], (int, float)):
                sig["humanity_score"] = hs[k]
                break
        if sig["humanity_score"] is None and "overall" in hs:
            sig["humanity_score"] = hs["overall"]
    return sig


def map_to_gates(sig: dict) -> list[str]:
    hints = []
    flags = set(sig.get("deslop_flags") or []) | set(sig.get("anti_ai_flags") or [])
    mapping = {
        "not_x_but_y": "Gate B: 否定铺垫/翻转句式",
        "aiish_present": "Gate B: AIISH 句式软信号",
        "abstract_dense": "Gate C: 抽象情绪过密",
        "dialogue_sparse": "Gate E: 对话偏少",
        "dialogue_ratio_low": "Gate E: 对话占比偏低",
        "scene_sparse": "Gate D: 场景锚点偏少（补具体场内，不补解释）",
        "no_hook": "Gate F: 收束空/缺钩子（动作收，不升华）",
        "tier1_leak": "Gate A: 工程词泄漏（直接删）",
        "repeat_long": "Gate C/D: 长句复读",
        "repeat_adjacent": "Gate C/D: 邻行复读",
        "placeholder": "删除占位/拒绝语",
        "truncate": "[需复核] 文本截断风险",
    }
    for f in flags:
        if f in mapping:
            hints.append(mapping[f])
        else:
            hints.append(f"CW flag: {f}")
    return hints


def main() -> int:
    ap = argparse.ArgumentParser(description="CW fusion checks for story-deslop")
    ap.add_argument("story", type=Path)
    ap.add_argument("--category", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--cw-home", type=Path, default=None)
    ap.add_argument("--with-check-story", action="store_true")
    args = ap.parse_args()

    story = args.story.resolve()
    if not story.is_file():
        print(f"[CW-FUSION] story not found: {story}", file=sys.stderr)
        return 2

    cw = (args.cw_home or default_cw_home()).resolve()
    report = {
        "story": str(story),
        "cw_home": str(cw),
        "cw_available": cw.is_dir(),
    }
    if not cw.is_dir():
        report["status"] = "unavailable"
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("CW: unavailable")
            print(f"CASTING_WORKFLOW_HOME expected at: {cw}")
        return 0

    py = resolve_python(cw)
    tools = cw / "tools"
    report["python"] = py
    report["deslop_reporter"] = run_tool(py, tools / "deslop_reporter.py", story)
    report["anti_ai_reporter"] = run_tool(py, tools / "anti_ai_reporter.py", story)
    report["humanity_scorer"] = run_tool(py, tools / "humanity_scorer.py", story)
    if args.with_check_story or args.category:
        report["check_story"] = run_check_story(py, cw, story, args.category)

    sig = summarize(report)
    report["summary"] = sig
    report["gate_hints"] = map_to_gates(sig)
    report["status"] = "ok"

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print("### Casting-Workflow 融合复检")
    print(f"- CW_HOME: {cw}")
    print(f"- python: {py}")
    for name in ("deslop_reporter", "anti_ai_reporter", "humanity_scorer"):
        block = report.get(name) or {}
        ok = block.get("ok")
        print(f"- {name}: ok={ok}")
        if block.get("error"):
            print(f"  error: {block['error']}")
        if block.get("stderr"):
            print(f"  stderr: {block['stderr'][:200]}")
    print(f"- deslop flags: {sig.get('deslop_flags')}")
    print(f"- anti_ai flags: {sig.get('anti_ai_flags')}")
    print(f"- degeneration_alarm: {sig.get('degeneration_alarm')}")
    print(f"- humanity_score: {sig.get('humanity_score')} (local proxy)")
    if sig.get("issues"):
        print("- issues:")
        for it in sig["issues"][:12]:
            print(f"  - {it}")
    if report.get("gate_hints"):
        print("- 建议并入 Gate:")
        for h in report["gate_hints"]:
            print(f"  - {h}")
    if "check_story" in report:
        cs = report["check_story"]
        print(f"- check_story returncode={cs.get('returncode')} ok={cs.get('ok')}")
        if cs.get("stdout"):
            print(cs["stdout"][:1500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
