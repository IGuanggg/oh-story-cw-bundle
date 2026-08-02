# Casting-Workflow × story-deslop 融合规范

本文件定义：**story-deslop 负责改写**，**Casting-Workflow（CW）负责客观门禁与语料约束**。  
默认项目路径：`D:\AI小说\Casting-Workflow`（可用环境变量 `CASTING_WORKFLOW_HOME` 覆盖）。

## 职责边界

| 组件 | 负责 | 不负责 |
|---|---|---|
| story-deslop Gates A–G | 改「怎么说」：禁用词、句式、心理外化、节奏、对话、去升华、去解释腔 | 不新增情节；不承诺任何 AI 检测分数 |
| CW `deslop_reporter` | 退化/工程词泄漏/复读/截断/占位符 | 不直接改文 |
| CW `anti_ai_reporter` | AIISH 软信号、对话占比、场景/钩子密度、not_x_but_y | 不直接改文 |
| CW `humanity_scorer` | 本地人性统计分（代理，非朱雀） | 不是外网鉴伪服务 |
| CW `check_story` / `audit` | 规则 + 源语料相似度（短篇分类语料时） | 长篇无对应语料时跳过 audit 源比对 |
| CW fusion/RAG/anti-pattern | **写作前**约束与重度反模式配方 | 不得把语料句拷进正文 |

## 何时调用 CW

1. **文件模式**去 AI 味：扫描前 + 落盘后各跑一轮 `scripts/cw-fusion-check.py`。  
2. 用户明确说「用 CW 标准 / 熔铸标准 / 人性分 / 反模式查一下」。  
3. 短篇且能解析题材分类（家庭伦理、追妻等）时，额外可 `check --category`。  
4. CW 目录不存在或 Python 失败：**静默降级**，仅用 story-deslop 原流程，报告写 `CW: unavailable`。

## 融合流水线（强制顺序）

```
[0] 路径解析：正文文件 / 临时落盘
[1] CW 预检（可选但默认开启文件模式）
    - deslop_reporter.py
    - anti_ai_reporter.py
    - humanity_scorer.py
[2] story-deslop 原 Phase1：check-ai-patterns.js + 7 Gate 扫描
[3] 合并告警：CW flags 映射到 Gate（见下表），再诊断轻度/中度/重度
[4] 逐项清除（删除优先 → Gate A-G），遵守原字数/比例上限
[5] 确定性收尾：check-ai-patterns + normalize-punctuation + check-degeneration
[6] CW 复检：同 [1]；humanity 分与 flags 对比前后
[7] 报告输出：双轨结果并列，不互相覆盖
```

## CW flag → Gate 映射

| CW / 工具信号 | 并入 |
|---|---|
| not_x_but_y / aiish_present | Gate B |
| abstract_dense | Gate C |
| dialogue_sparse / dialogue_ratio_low | Gate E |
| scene_sparse | Gate D（补场内具体，不补解释） |
| no_hook | Gate F 周边：收束别空，用动作/未决事件，不升华 |
| dash_hits 过高 | Gate D + 标点收尾 |
| engineering_leak tier1 | 直接删工程词（Gate A 优先） |
| repeat_long / repeat_adjacent | Gate C/D 合并去重 |
| placeholder / truncate | 删占位；截断标 `[需复核]` |
| audit 源语料命中 | **禁止**为去 AI 而「更像语料」；应改写拉开，报告标风险 |
| humanity 分 | 仅对比前后趋势，不设硬通过分，不写「0% AI」 |

## 与 casting-workflow skill 的关系

- **纯 CW 短篇创作路径**（`/casting-workflow`）：正文所有权在 CW；写完用 `casting.py check`。  
- **story 工具箱路径**（`/story-deslop`）：正文所有权在 story 项目；**借用** CW 检查器做客观复检。  
- 二者可并用：story 写长篇/短篇 → deslop 融合 CW 复检；短篇若用户切换到 CW 引擎，则不再用 deslop 改写正文。

## 命令（由脚本封装）

```bash
# 推荐：skill 内封装
python scripts/cw-fusion-check.py <正文.txt> [--category 家庭伦理] [--json]

# 等价手动
set CASTING_WORKFLOW_HOME=D:\AI小说\Casting-Workflow
%CASTING_WORKFLOW_HOME%\.venv\Scripts\python.exe tools/deslop_reporter.py 正文.txt
%CASTING_WORKFLOW_HOME%\.venv\Scripts\python.exe tools/anti_ai_reporter.py 正文.txt
%CASTING_WORKFLOW_HOME%\.venv\Scripts\python.exe tools/humanity_scorer.py 正文.txt
```

## 报告模板（追加到 deslop 报告）

```markdown
### Casting-Workflow 融合复检
- CW_HOME: {path|unavailable}
- deslop_reporter: flags={...} degeneration_alarm={bool}
- anti_ai_reporter: flags={...} dialogue_ratio={..}
- humanity_scorer: score={..} (local proxy)
- 与改写前对比: humanity {before} → {after}；blocking flags {n0} → {n1}
- 处置: {已吸收进 Gate / 仅提示 / 需复核}
```
