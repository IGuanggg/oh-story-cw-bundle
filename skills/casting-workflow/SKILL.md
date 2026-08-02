---
name: casting-workflow
description: Operate the local Casting-Workflow short-fiction project. Use for corpus distillation, 熔铸/仿写/创作/重写, staged prompts, native CW ranking scans, importing external Fanqie or Zhihu Salt market reports, platform-ready output, benchmark deconstruction, covers, style/RAG constraints, anti-pattern recipes, originality audits, and local humanity/朱雀代理 checks.
---

# Casting Workflow

Use the local project at `D:\AI小说\Casting-Workflow` through `scripts/casting.py`. Let the wrapper resolve aliases such as `家庭伦理` to `06_家庭伦理`, select the project virtual environment, and expand source files for audits.

The packaged skill does not bundle the large CW repository or corpus. On another installation, keep that project available and set `CASTING_WORKFLOW_HOME` to its root; otherwise the wrapper uses the local default above.

CW is the sole short-fiction writing engine. Its corpus distillation, fusion context, RAG constraints, anti-pattern rules, and checks own every prose decision. Never send CW prose through `story-short-write`, `story-deslop`, or a prose-rewriting review flow.

**Fusion with story toolbox (long-form / mixed projects):**  
`story-deslop` may **borrow** CW checkers only (`tools/deslop_reporter.py`, `anti_ai_reporter.py`, `humanity_scorer.py`, optional `check_story.py`) via `story-deslop/scripts/cw-fusion-check.py` for objective pre/post gates. That path does **not** transfer prose ownership to story-deslop when the user is on a pure CW short-fiction job. Conversely, when the user is on `/story-deslop` for existing story-toolbox chapters, CW checks are advisors mapped into deslop Gates A–G—see `story-deslop/references/casting-workflow-fusion.md`.

## Route the request

- Prepare a category for writing: run `prepare`.
- Generate one pipeline stage: run `stage`.
- Write or rewrite a complete short story: prepare context, read the generated prompt/context, write `output/story.txt`, then run `check`.
- Run CW's native ranking collectors when requested: run `scan`.
- Import a Fanqie or Zhihu Salt ranking report produced by another application: run `market`.
- Deconstruct a benchmark short story: run `analyze`; Codex then fills the short-fiction Stage 2-6 analysis without generating prose.
- Generate a cover after locking the prose: run `cover`.
- Check an existing story: run `check` directly.
- Diagnose setup: run `doctor` or `categories`.

Run the wrapper with the Python available in the current environment:

```powershell
python scripts/casting.py doctor
```

If `python` is unavailable, use `D:\AI小说\Casting-Workflow\.venv\Scripts\python.exe` to launch the wrapper.

## Prepare a story

Default to both human style alignment and RAG constraints:

```powershell
python scripts/casting.py prepare --category 家庭伦理
```

Add `--platform fanqie` or `--platform zhihu`. Read `output/fusion_context.txt`, `output/rag.json`, and `output/platform_context.md` after the command. Treat them as constraints and statistical guidance, not source text to copy. Current scan evidence overrides stable platform heuristics.

When the user asks for a complete story, write the final body directly to `output/story.txt`. Do not stop after generating a prompt unless the user asks only for a prompt.

## Use staged creation

Generate one stage:

```powershell
python scripts/casting.py stage --stage 脑洞 --category 家庭伦理
```

For a chained stage, generate the prior stage output yourself, save it as `output/{阶段}_output.txt`, then pass it to the next stage:

```powershell
python scripts/casting.py stage --stage 人设 --category 家庭伦理 --previous output/脑洞_output.txt
```

For short fiction with a strong anti-pattern recipe:

```powershell
python scripts/casting.py stage --stage 正文 --category 家庭伦理 --previous output/大纲_output.txt --anti --recipe 重度反模式 --short-mode --rag
```

Add `--platform fanqie` or `--platform zhihu`, and read the emitted platform context with the stage prompt.

Do not imply that the pipeline itself calls an LLM. It generates an LLM prompt; Codex must read that prompt and create the requested stage output.

The upstream README advertises `run_pipeline.py --auto`. Local source inspection shows that `--auto` generates 12 prompt files plus placeholder `*_output.txt` files; it does not call an LLM and can overwrite completed stage outputs. Do not run it over existing work unless the user explicitly requests prompt scaffolding. For a real one-command user experience, orchestrate each requested stage, fill its output, and continue to the next stage yourself.

## Use native or external market evidence

Keep CW's native collectors available as an optional fallback:

```powershell
python scripts/casting.py scan --platform fanqie
python scripts/casting.py scan --platform qidian --type hotsales
```

Native platforms: `ciweimao`, `dz`, `fanqie`, `heiyan`, `jjwxc`, `qidian`, and `qimao`. These commands call CW's existing `tools/story_capture.py` and `tools/scan_scripts/`; the skill does not replace or reimplement them. Zhihu Salt has no native CW collector.

When another application performs the scan, export a UTF-8 TXT/Markdown report and import it with:

```powershell
python scripts/casting.py market --platform fanqie --input <榜单报告.md>
python scripts/casting.py market --platform zhihu --input <榜单报告.md>
```

Read native snapshots from `scan_output/` or the imported `output/market_context.md` with the fusion, RAG, and platform contexts. Treat market data as time-sensitive evidence for topic, title, opening, structure, and packaging. Never use it as a prose imitation source.

For a benchmark story, run `casting.py analyze --input <file> --book <name>`. This creates a deterministic short-fiction skeleton. Codex fills its analysis stages and feeds CW only abstractions such as functional beats, emotional curve, reversal mechanism, pacing, dialogue ratio, and title/opening patterns. Never copy sample sentences into generated prose.

External market reports and benchmark analyses remain evidence layers; neither owns prose.

## Deliver platform-ready output

Always keep the title, introduction/blurb, story body, and submission metadata separate. The final body remains a CW artifact. If platform adaptation changes prose, revise through CW and rerun `check`.

For **Zhihu Salt**, deliver:

- `正文.md`: pure numeric section markers (`1.`, `2.`), dialogue in `「」`, no Markdown headings, no blank lines between adjacent body paragraphs, and no indentation.
- `投稿信息.md`: work title, unique primary question, question-specific introduction, 200-500 character synopsis, one quotable line, protagonist profile, seven tags, and the submission declaration fixed to `无声明`.
- Keep the question-specific introduction outside `正文.md`; do not repeat it as the first body paragraph unless the story itself requires that text.
- Run `casting.py format-check --platform zhihu --story <正文.md>` and then the normal CW `check` before handoff.

For **Fanqie**, use `###第N章`, half-width dialogue quotes, mobile-friendly short paragraphs, then run `format-check --platform fanqie` and the normal CW `check`.

Read [references/platform-output.md](references/platform-output.md) whenever packaging a final Fanqie or Zhihu Salt deliverable.

## Validate a story

Run all three local checks in one command:

```powershell
python scripts/casting.py check --category 家庭伦理 --story output/story.txt
```

Report separately:

- `check_story.py` rule verdict and EI.
- `audit.py` confirmed source matches versus Bloom warnings.
- `humanity_scorer.py` local statistical score.

Call the last item a local proxy, not the external Zhuque service. A nonzero audit exit can come from banned style items even when all source comparisons are `OK`; read `output/story_audit.txt` before claiming plagiarism.

## Guardrails

- Preserve `corpus`, `prompt`, `config`, and `data`; do not delete or rebuild caches unless explicitly requested.
- After the user replaces corpus files, explain that the upstream manual requires `run_pipeline.py --rebuild-all-caches`. Run it only with explicit permission because rebuilding can take minutes and rewrites expensive caches.
- Do not run `inject_punctuation.py` automatically. It has previously inserted commas inside valid words. Run it only when explicitly requested, then inspect word boundaries and retain a reversible copy.
- Follow the selected platform contract: Fanqie uses `###第N章` + half-width quotes; Zhihu Salt uses pure numeric sections + `「」`. If `check_story.py` expects another marker, distinguish parser warnings from actual missing sections instead of changing valid platform formatting.
- Never claim EI targets were achieved unless `tools/anti_pattern.py --ei` reports them. Do not stuff words such as “原来/真相/没想到” merely to game the lexical EI scorer.
- Use explicit source paths for audits on Windows; do not pass a quoted `*.txt` glob to Python.
- Never pass an API key in user-visible logs. Prefer `GPT_IMAGE_API_KEY`; the wrapper redacts an explicitly supplied cover key.

Read [references/usage.md](references/usage.md) only when command details or output locations are needed.
