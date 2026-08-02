#!/usr/bin/env python3
"""Small, reliable CLI wrapper for the local Casting-Workflow project."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path


DEFAULT_PROJECT = Path(r"D:\AI小说\Casting-Workflow")

PLATFORM_PROFILES = {
    "fanqie": """# 目标平台：番茄短篇

- 最新真实扫榜结果优先于这些稳定原则。
- 冲突前置、目标清楚、信息释放快，段落适合移动端阅读。
- 情绪回报必须落到具体事件和人物选择，不能靠总结句或模板化金句代替。
- 标题、导语、开篇和正文围绕同一个核心冲突。
- 正文只服从 CW 的语料蒸馏、RAG、反模式和独创审计。
""",
    "zhihu": """# 目标平台：知乎盐选

- 最新真实扫榜结果优先于这些历史稳定原则。
- 重视可信的职业/社会细节、人物判断和信息差，情绪克制但要有后劲。
- 开头尽快建立异常关系、两难处境或认知缺口；反转必须由前文事实支撑。
- 导语单独交付，可独立成微型故事，但不能解释完核心悬念或硬造金句。
- 正文格式：纯数字小节 `1.` / `2.`，对话使用 `「」`，无空行、无缩进。
- 正文只服从 CW 的语料蒸馏、RAG、反模式和独创审计。
""",
}

PLATFORM_LABELS = {"fanqie": "番茄短篇", "zhihu": "知乎盐选"}

NATIVE_SCAN_PLATFORMS = (
    "ciweimao", "dz", "fanqie", "heiyan", "jjwxc", "qidian", "qimao",
)


def force_utf8_console() -> None:
    """Keep Chinese output readable when Codex launches Windows Python."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")


def project_root(value: str | None) -> Path:
    root = Path(value or os.environ.get("CASTING_WORKFLOW_HOME", DEFAULT_PROJECT))
    root = root.expanduser().resolve()
    required = (root / "run_pipeline.py", root / "tools", root / "corpus")
    if not all(p.exists() for p in required):
        raise SystemExit(f"Casting-Workflow 项目无效: {root}")
    return root


def python_bin(root: Path) -> str:
    candidates = (
        root / ".venv" / "Scripts" / "python.exe",
        root / ".venv" / "bin" / "python",
    )
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return sys.executable


def category_dirs(root: Path) -> list[Path]:
    return sorted(p for p in (root / "corpus").iterdir() if p.is_dir())


def category_label(name: str) -> str:
    return re.sub(r"^\d+[_-]", "", name).strip().casefold()


def resolve_category(root: Path, requested: str) -> str:
    requested = requested.strip()
    dirs = category_dirs(root)
    exact = [p for p in dirs if p.name.casefold() == requested.casefold()]
    if len(exact) == 1:
        return exact[0].name

    key = category_label(requested)
    suffix = [p for p in dirs if category_label(p.name) == key]
    if len(suffix) == 1:
        return suffix[0].name

    fuzzy = [p for p in dirs if key in category_label(p.name)]
    if len(fuzzy) == 1:
        return fuzzy[0].name

    choices = "、".join(p.name for p in dirs)
    if not fuzzy:
        raise SystemExit(f"找不到分类“{requested}”。可用分类: {choices}")
    raise SystemExit(f"分类“{requested}”匹配多个目录: {'、'.join(p.name for p in fuzzy)}")


def run(
    root: Path,
    args: list[str],
    *,
    allow_failure: bool = False,
    display: str | None = None,
) -> int:
    cmd = [python_bin(root), *args]
    print("+", display or " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=root)
    if result.returncode and not allow_failure:
        raise SystemExit(result.returncode)
    return result.returncode


def list_categories(root: Path) -> int:
    for folder in category_dirs(root):
        count = sum(1 for p in folder.glob("*.txt") if p.is_file())
        print(f"{folder.name}\t{count}篇")
    return 0


def write_platform_context(root: Path, platform: str | None) -> Path | None:
    if not platform:
        return None
    output = root / "output"
    output.mkdir(exist_ok=True)
    path = output / "platform_context.md"
    text = PLATFORM_PROFILES[platform].rstrip()
    text += f"\n\n生成日期：{dt.date.today().isoformat()}\n"
    path.write_text(text, encoding="utf-8")
    return path


def prepare(root: Path, ns: argparse.Namespace) -> int:
    category = resolve_category(root, ns.category)
    output = root / "output"
    output.mkdir(exist_ok=True)
    rag_path = output / "rag.json"

    if not ns.no_rag:
        run(root, [
            "tools/rag_retriever.py", "--category", category,
            "--top-k", str(ns.top_k), "--out", str(rag_path),
        ])

    args = [
        "tools/fusion.py", "--category", category,
        "--sample", str(ns.sample),
    ]
    if not ns.no_style:
        args.append("--style-align")
    if not ns.no_rag:
        args.extend(["--rag", str(rag_path)])
    run(root, args)
    platform_context = write_platform_context(root, ns.platform)

    print(f"CATEGORY={category}")
    print(f"FUSION={output / 'fusion_context.txt'}")
    if not ns.no_rag:
        print(f"RAG={rag_path}")
    if platform_context:
        print(f"PLATFORM={PLATFORM_LABELS[ns.platform]}")
        print(f"PLATFORM_CONTEXT={platform_context}")
    return 0


def stage(root: Path, ns: argparse.Namespace) -> int:
    category = resolve_category(root, ns.category)
    args = ["run_pipeline.py", "-s", ns.stage, "-c", category]
    if ns.previous:
        previous = Path(ns.previous)
        if not previous.is_absolute():
            previous = root / previous
        if not previous.exists():
            raise SystemExit(f"前序文件不存在: {previous}")
        args.extend(["-P", str(previous)])
    if ns.anti:
        args.append("--anti")
    if ns.recipe:
        args.extend(["--recipe", ns.recipe])
    if ns.short_mode:
        args.append("--short-mode")
    if ns.rag:
        args.append("--rag")
    run(root, args)
    platform_context = write_platform_context(root, ns.platform)
    prompt = root / "output" / f"{ns.stage}_llm_prompt.txt"
    print(f"CATEGORY={category}")
    print(f"PROMPT={prompt}")
    if platform_context:
        print(f"PLATFORM={PLATFORM_LABELS[ns.platform]}")
        print(f"PLATFORM_CONTEXT={platform_context}")
    return 0


def market_context(root: Path, ns: argparse.Namespace) -> int:
    """Import a ranking/market report produced by an external application."""
    source = Path(ns.input)
    if not source.is_absolute():
        source = source.resolve()
    if not source.exists() or not source.is_file():
        raise SystemExit(f"外部榜单报告不存在: {source}")
    content = source.read_text(encoding="utf-8-sig").strip()
    if not content:
        raise SystemExit(f"外部榜单报告为空: {source}")
    output = root / "output"
    output.mkdir(exist_ok=True)
    target = output / "market_context.md"
    header = (
        f"# 外部市场报告：{PLATFORM_LABELS[ns.platform]}\n\n"
        f"- 导入日期：{dt.date.today().isoformat()}\n"
        f"- 来源文件：{source}\n"
        "- 用途：只作为选题、标题、结构和平台趋势参考；不得作为正文仿写源。\n\n"
    )
    target.write_text(header + content + "\n", encoding="utf-8")
    print(f"PLATFORM={PLATFORM_LABELS[ns.platform]}")
    print(f"MARKET_CONTEXT={target}")
    return 0


def scan(root: Path, ns: argparse.Namespace) -> int:
    """Expose the native CW ranking collectors without replacing external reports."""
    outdir = Path(ns.outdir)
    if not outdir.is_absolute():
        outdir = root / outdir
    outdir = outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    args = [
        "tools/story_capture.py", "--platform", ns.platform,
        "--chrome-port", str(ns.port), "--outdir", str(outdir),
    ]
    if ns.node:
        args.extend(["--node", ns.node])
    for flag, value in (
        ("--type", ns.type), ("--channel", ns.channel),
        ("--top", ns.top), ("--pages", ns.pages),
    ):
        if value is not None:
            args.extend([flag, str(value)])
    if ns.booklist:
        args.append("--booklist")
    if ns.detail:
        args.append("--detail")
    if ns.print_cmd:
        args.append("--print-cmd")
    run(root, args)
    print(f"PLATFORM={ns.platform}")
    print(f"SCAN_OUTPUT={outdir}")
    return 0


def analyze_short(root: Path, ns: argparse.Namespace) -> int:
    source = Path(ns.input)
    if not source.is_absolute():
        source = (root / source).resolve()
    if not source.exists():
        raise SystemExit(f"拆解输入不存在: {source}")
    outdir = Path(ns.out)
    if not outdir.is_absolute():
        outdir = (root / outdir).resolve()
    args = [
        "tools/story_analyze.py", "--input", str(source),
        "--out", str(outdir), "--length", "short",
    ]
    if ns.book:
        args.extend(["--book", ns.book])
    if ns.force:
        args.append("--force")
    run(root, args)
    print("ANALYZE_MODE=short")
    print(f"ANALYSIS_ROOT={outdir}")
    print("NEXT=由 Codex 填充短篇 Stage 2-6；只提取结构与统计，不生成或改写正文")
    return 0


def cover(root: Path, ns: argparse.Namespace) -> int:
    book_dir = Path(ns.book_dir)
    if not book_dir.is_absolute():
        book_dir = (root / book_dir).resolve()
    args = ["tools/cover_gen.py", "--book-dir", str(book_dir), "--prompt", ns.prompt]
    display_args = list(args)
    if ns.api_key:
        args.extend(["--api-key", ns.api_key])
        display_args.extend(["--api-key", "<redacted>"])
    for flag, value in (
        ("--api-base-url", ns.api_base_url), ("--model", ns.model),
        ("--size", ns.size), ("--ref-image", ns.ref_image),
        ("--upload-size", ns.upload_size),
    ):
        if value:
            args.extend([flag, value])
            display_args.extend([flag, value])
    if ns.print_env:
        args.append("--print-env")
        display_args.append("--print-env")
    run(root, args, display=" ".join(display_args))
    print(f"COVER_DIR={book_dir}")
    return 0


def format_check(root: Path, ns: argparse.Namespace) -> int:
    story = Path(ns.story)
    if not story.is_absolute():
        story = (root / story).resolve()
    if not story.exists():
        raise SystemExit(f"正文不存在: {story}")
    text = story.read_text(encoding="utf-8-sig")
    issues: list[str] = []
    if "\n\n" in text.replace("\r\n", "\n"):
        issues.append("正文存在空行；平台正文相邻段落只允许一个换行")
    if re.search(r"(?m)^[ \u3000]+\S", text):
        issues.append("正文存在段首缩进")
    if re.search(r"……|——|—|--", text):
        issues.append("正文含禁用停顿符号（……/——/—/--）")
    if ns.platform == "zhihu":
        if re.search(r"(?m)^#{1,6}", text):
            issues.append("知乎盐选正文不得使用 Markdown 章节标题")
        if not re.search(r"(?m)^1\.\s*$", text):
            issues.append("知乎盐选正文缺少纯数字首节标记 `1.`")
        if re.search(r'(?m)^.*[\"“”].*$', text):
            issues.append("知乎盐选对话应统一使用中文直角引号「」")
    else:
        if not re.search(r"(?m)^###第[一二三四五六七八九十百0-9]+章\s*$", text):
            issues.append("番茄正文缺少 `###第N章` 章节标记")
    if issues:
        print(f"FORMAT=FAIL ({PLATFORM_LABELS[ns.platform]})")
        for item in issues:
            print(f"- {item}")
        return 1
    print(f"FORMAT=PASS ({PLATFORM_LABELS[ns.platform]})")
    print(f"STORY={story}")
    return 0


def check(root: Path, ns: argparse.Namespace) -> int:
    category = resolve_category(root, ns.category)
    story = Path(ns.story)
    if not story.is_absolute():
        story = root / story
    story = story.resolve()
    if not story.exists():
        raise SystemExit(f"正文不存在: {story}")

    genre = category_label(category)
    codes = []
    codes.append(run(root, ["check_story.py", str(story), "--genre", genre], allow_failure=True))

    sources = [str(p.resolve()) for p in (root / "corpus" / category).glob("*.txt") if p.is_file()]
    if not sources:
        raise SystemExit(f"分类目录没有 txt 源文: {root / 'corpus' / category}")
    codes.append(run(
        root,
        ["tools/audit.py", str(story), *sources],
        allow_failure=True,
        display=f"tools/audit.py {story} <{len(sources)} source files>",
    ))
    codes.append(run(root, ["tools/humanity_scorer.py", str(story)], allow_failure=True))

    print(f"CATEGORY={category}")
    print(f"STORY={story}")
    print(f"AUDIT_SOURCES={len(sources)}")
    print(f"CHECK_REPORT={root / 'output' / 'story_check_report.txt'}")
    print(f"AUDIT_REPORT={root / 'output' / 'story_audit.txt'}")
    return 1 if any(codes) else 0


def doctor(root: Path) -> int:
    py = python_bin(root)
    checks = {
        "project": root.exists(),
        "python": Path(py).exists(),
        "pipeline": (root / "run_pipeline.py").exists(),
        "checker": (root / "check_story.py").exists(),
        "corpus": (root / "corpus").exists(),
    }
    for key, ok in checks.items():
        print(f"{key}: {'OK' if ok else 'FAIL'}")
    print(f"PROJECT={root}")
    print(f"PYTHON={py}")
    return 0 if all(checks.values()) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Casting-Workflow 简化入口")
    parser.add_argument("--project", help="项目目录；默认使用 CASTING_WORKFLOW_HOME 或本机固定路径")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("categories", help="列出可用语料分类")
    sub.add_parser("doctor", help="检查项目与虚拟环境")

    p = sub.add_parser("prepare", help="生成风格对齐 + RAG 的融合上下文")
    p.add_argument("--category", required=True)
    p.add_argument("--sample", type=int, default=5)
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--platform", choices=tuple(PLATFORM_PROFILES), help="目标发布平台：fanqie 或 zhihu")
    p.add_argument("--no-style", action="store_true")
    p.add_argument("--no-rag", action="store_true")

    p = sub.add_parser("stage", help="生成指定阶段的 LLM 提示词")
    p.add_argument("--stage", required=True, choices=("脑洞", "人设", "大纲", "开篇", "正文", "优化", "润色", "续写", "扩写"))
    p.add_argument("--category", required=True)
    p.add_argument("--previous")
    p.add_argument("--anti", action="store_true")
    p.add_argument("--recipe")
    p.add_argument("--short-mode", action="store_true")
    p.add_argument("--rag", action="store_true")
    p.add_argument("--platform", choices=tuple(PLATFORM_PROFILES), help="生成平台约束文件，需与提示词一并读取")

    p = sub.add_parser("market", help="导入其他软件生成的番茄/知乎榜单报告")
    p.add_argument("--platform", choices=tuple(PLATFORM_PROFILES), required=True)
    p.add_argument("--input", required=True)

    p = sub.add_parser("scan", help="运行 CW 原生扫榜采集器")
    p.add_argument("--platform", choices=NATIVE_SCAN_PLATFORMS, required=True)
    p.add_argument("--port", type=int, default=9222)
    p.add_argument("--outdir", default="scan_output")
    p.add_argument("--node")
    p.add_argument("--type")
    p.add_argument("--channel")
    p.add_argument("--top", type=int)
    p.add_argument("--pages", type=int)
    p.add_argument("--booklist", action="store_true")
    p.add_argument("--detail", action="store_true")
    p.add_argument("--print-cmd", action="store_true")

    p = sub.add_parser("analyze", help="为对标短篇生成确定性拆解骨架")
    p.add_argument("--input", required=True)
    p.add_argument("--out", default="analysis")
    p.add_argument("--book")
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("cover", help="生成短篇封面（需要图像 API）")
    p.add_argument("--book-dir", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--api-key")
    p.add_argument("--api-base-url")
    p.add_argument("--model")
    p.add_argument("--size")
    p.add_argument("--ref-image")
    p.add_argument("--upload-size")
    p.add_argument("--print-env", action="store_true")

    p = sub.add_parser("format-check", help="验证番茄或知乎盐选最终正文格式")
    p.add_argument("--platform", choices=tuple(PLATFORM_PROFILES), required=True)
    p.add_argument("--story", default="output/story.txt")

    p = sub.add_parser("check", help="一次运行规则、独创度和人类度检查")
    p.add_argument("--story", default="output/story.txt")
    p.add_argument("--category", required=True)
    return parser


def main() -> int:
    force_utf8_console()
    parser = build_parser()
    ns = parser.parse_args()
    root = project_root(ns.project)
    if ns.command == "categories":
        return list_categories(root)
    if ns.command == "doctor":
        return doctor(root)
    if ns.command == "prepare":
        return prepare(root, ns)
    if ns.command == "stage":
        return stage(root, ns)
    if ns.command == "market":
        return market_context(root, ns)
    if ns.command == "scan":
        return scan(root, ns)
    if ns.command == "analyze":
        return analyze_short(root, ns)
    if ns.command == "cover":
        return cover(root, ns)
    if ns.command == "format-check":
        return format_check(root, ns)
    if ns.command == "check":
        return check(root, ns)
    parser.error("未知命令")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
