# Command reference

## Paths

- Project: `D:\AI小说\Casting-Workflow`
- Final story: `output/story.txt`
- Fusion context: `output/fusion_context.txt`
- RAG constraints: `output/rag.json`
- Stage prompt: `output/{阶段}_llm_prompt.txt`
- Stage result: `output/{阶段}_output.txt`
- Rule report: `output/story_check_report.txt`
- Audit report: `output/story_audit.txt`
- Platform context: `output/platform_context.md`
- Imported external market report: `output/market_context.md`
- Native CW ranking snapshots: `scan_output/`
- Benchmark deconstruction: `analysis/{书名}/`

Set `CASTING_WORKFLOW_HOME` when the project moves.

## Wrapper commands

```powershell
# Health and categories
python scripts/casting.py doctor
python scripts/casting.py categories

# Style-aligned, RAG-constrained preparation
python scripts/casting.py prepare --category 家庭伦理 --sample 5 --top-k 5
python scripts/casting.py prepare --category 家庭伦理 --platform fanqie
python scripts/casting.py prepare --category 现代言情 --platform zhihu

# Prompt generation
python scripts/casting.py stage --stage 脑洞 --category 家庭伦理
python scripts/casting.py stage --stage 人设 --category 家庭伦理 --previous output/脑洞_output.txt
python scripts/casting.py stage --stage 正文 --category 家庭伦理 --anti --recipe 重度反模式 --short-mode --rag

# Native CW ranking collectors remain available
python scripts/casting.py scan --platform fanqie
python scripts/casting.py scan --platform qidian --type hotsales

# Or import market evidence produced by another application
python scripts/casting.py market --platform fanqie --input 番茄榜单.md
python scripts/casting.py market --platform zhihu --input 知乎盐选榜单.md

# Deterministic short-fiction analysis skeleton (Codex fills Stage 2-6)
python scripts/casting.py analyze --input 对标短篇.txt --book 对标作品

# Cover (prefer GPT_IMAGE_API_KEY instead of a command-line key)
python scripts/casting.py cover --book-dir covers/书名 --prompt "vertical Chinese web-fiction cover"

# Final platform format checks
python scripts/casting.py format-check --platform zhihu --story output/story.txt
python scripts/casting.py format-check --platform fanqie --story output/story.txt

# Full local validation
python scripts/casting.py check --category 家庭伦理 --story output/story.txt
```

The wrapper accepts either a complete corpus directory name or a unique suffix. For example, `家庭伦理` resolves to `06_家庭伦理`.

## Upstream `--auto`

The repository README presents `python run_pipeline.py --auto -c 分类` as the quick start. In v6.3 this creates all 12 prompt files and placeholder stage outputs. It does not invoke an LLM. Existing `output/{阶段}_output.txt` files may be overwritten with placeholders, so prefer the wrapper's `stage` command and let Codex fill each stage.

When corpus content is replaced, the upstream manual requires rebuilding all five caches with `run_pipeline.py --rebuild-all-caches`. Never rebuild merely because a category was selected.

## Natural-language examples

- “用 Casting Workflow 写一篇一万字家庭伦理短篇，写完检查。”
- “用 CW 原生扫榜看番茄短篇，再蒸馏写一篇家庭伦理故事。”
- “读取外部软件导出的番茄榜单，用 CW 蒸馏写一篇家庭伦理故事。”
- “按知乎盐选格式交付，正文只走 CW，投稿声明选无声明。”
- “把现有 story.txt 用重度反模式重写。”
- “只生成家庭伦理的脑洞提示词。”
- “检查这篇正文有没有复制家庭伦理语料。”
- “列出项目里有哪些小说分类。”
