# oh-story-cw-bundle

完整网文 skill 包：**oh-story-claudecode v0.7.2** + 本地 **Casting-Workflow（CW）融合** + 轻量 `casting-workflow` skill。

适合分发给其他 Agent / 其他机器安装，也可直接作为 GitHub 仓库使用。

## 包含内容

| Skill | 说明 |
|-------|------|
| `browser-cdp` | CDP 浏览器工具 |
| `story` | 主入口 / Dashboard |
| `story-cover` | 封面 |
| `story-deslop` | 去 AI 味（**含 CW 融合** `1.1.0-cw-fusion`） |
| `story-import` | 逆向导入 |
| `story-long-*` | 长篇扫榜 / 拆文 / 写作 |
| `story-short-*` | 短篇扫榜 / 拆文 / 写作 |
| `story-review` | 多视角审查 |
| `story-setup` | 环境部署（agents v21） |
| `casting-workflow` | 本地 CW 项目轻量 wrapper（**不含** CW 大仓库） |

上游：[`worldwonderer/oh-story-claudecode`](https://github.com/worldwonderer/oh-story-claudecode) @ `06ee854`

本包在 `story-deslop` 上保留了 CW 融合层，**不是**纯上游快照。

## 不包含（有意排除）

- Casting-Workflow 本体（语料、venv、runs、output）
- 私人小说正文 / 书目
- 各项目里已部署的 hooks 实例

CW 复检需要目标机器自备 Casting-Workflow 项目，并设置：

```bash
export CASTING_WORKFLOW_HOME=/path/to/Casting-Workflow
```

Windows PowerShell:

```powershell
$env:CASTING_WORKFLOW_HOME = "D:\AI小说\Casting-Workflow"
```

无 CW 时：`story-deslop` 仍可纯用，报告写 `CW: unavailable`。

## 安装（Claude Code / Agent Skills）

### 方式 A：一键脚本（Windows）

```powershell
./install/install-to-claude.ps1
```

会复制到 `%USERPROFILE%\.agents\skills`，并在 `%USERPROFILE%\.claude\skills` 建立 junction。

### 方式 B：手动复制

```powershell
$src = "$PWD\skills"
$dst = "$HOME\.agents\skills"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Get-ChildItem $src -Directory | ForEach-Object {
  $target = Join-Path $dst $_.Name
  if (Test-Path $target) { Remove-Item $target -Recurse -Force }
  Copy-Item $_.FullName $target -Recurse -Force
}
```

### 方式 C：项目级 skills

把 `skills/*` 拷到项目的 `.agents/skills/` 或平台要求的 skills 目录。

### 项目 hooks / agents 部署

全局 skill 装好后，在写作项目根目录运行 `/story-setup`（或 `$story-setup`），把 agents v21 与 hooks 落到该项目。

## CW 融合说明

- **story-deslop 改写**，**CW 复检**（`deslop_reporter` / `anti_ai_reporter` / `humanity_scorer`）
- 融合规范：`skills/story-deslop/references/casting-workflow-fusion.md`
- 检查脚本：`skills/story-deslop/scripts/cw-fusion-check.py`
- 版本戳：`skills/story-deslop/VERSION` → `1.1.0-cw-fusion`
- 纯 CW 短篇路径请用 `/casting-workflow`；不要默认把 CW 成品再丢进 deslop 重写

## 校验

```bash
python - <<'PY'
import json, hashlib
from pathlib import Path
m=json.loads(Path('MANIFEST.json').read_text(encoding='utf-8'))
bad=[]
for rel, expect in m['sha256'].items():
    p=Path(rel)
    if not p.is_file():
        bad.append(('missing', rel)); continue
    got=hashlib.sha256(p.read_bytes()).hexdigest()
    if got!=expect: bad.append(('hash', rel))
print('files', len(m['sha256']), 'bad', len(bad))
if bad: raise SystemExit(bad[:20])
print('OK', m['story_deslop'])
PY
```

## 触发示例

- `/story` `/story-setup` `/story-deslop` `/去AI味` `/用CW标准去AI味`
- `/casting-workflow`（需本地 CW 项目）
- `/story-review` `/story-long-write` `/story-short-write`

## 许可与来源

- oh-story 上游见 worldwonderer/oh-story-claudecode 原仓库许可
- 本包额外包含本地 CW 融合补丁与 `casting-workflow` wrapper
- 上传/分发前请自行确认你对 CW 与语料的授权范围；本包**未**附带语料库

## Manifest

见 `MANIFEST.json`（含每文件 sha256）。
