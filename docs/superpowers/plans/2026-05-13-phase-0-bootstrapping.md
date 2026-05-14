# Phase 0 · 基建（Bootstrapping）实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 完成 translation_eval 项目的最初骨架——目录结构、Python 工程、13 个 agent 定义、4+3+2 = 9 个模型适配器、数据加载、自动指标、评测执行器、结果存储；以一份 toy 评测报告（中→英 GPT-4o 在 FLORES 100 条）证明端到端流水线打通。

**Architecture:** Python 单体仓库，模块化为 `models/adapters`（统一适配层）、`eval/runners`（执行）、`eval/metrics`（自动指标）、`eval/data`（数据加载）、`outputs`（结果落盘）。13 个 Claude Code subagent 存放 `.claude/agents/`，由 PI agent 调度。结果用 DuckDB 单文件库存储，便于查询。

**Tech Stack:** Python 3.11+, uv（包管理）, pytest, ruff, anthropic SDK, openai SDK, google-genai, deepl, azure-cognitiveservices-speech, google-cloud-speech, huggingface datasets, sacrebleu, jiwer, duckdb, pydantic, python-dotenv, pyyaml.

**预计耗时**：2 周（按用户"依次做"原则，本 Phase 完成前不进入 Phase 0.5）。

**前置条件**：
- 已读 `docs/superpowers/specs/2026-05-13-translation-eval-research-design.md`
- 拥有以下 API key（写入 `.env`，不提交 git）：`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `DEEPL_API_KEY`, `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`, `GOOGLE_APPLICATION_CREDENTIALS`
- 系统装有 Python 3.11+ 和 uv（`curl -LsSf https://astral.sh/uv/install.sh | sh`）
- 注：单元测试不需要真实 API key —— `tests/adapters/conftest.py` 中的 autouse fixture 会注入 dummy env vars，让 SDK 客户端的 `__init__` 凭证校验通过。真正的 API 调用在 unit test 中被 `@patch` mock；只有在运行 `scripts/run_toy_eval.py`（Task 24）等集成场景时才需要真 key。

---

## Task 1: 仓库初始化与基础文件

**Files:**
- Create: `.gitignore`
- Create: `README.md`
- Create: `LICENSE`
- Create: `.env.example`

- [ ] **Step 1: 初始化 git**

工作目录：`/Users/yiya_workstation/Documents/translation_eval/`

```bash
cd /Users/yiya_workstation/Documents/translation_eval && git init && git branch -M main
```

Expected: `Initialized empty Git repository in ...`

- [ ] **Step 2: 创建 .gitignore**

`.gitignore`：

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
*.egg-info/
.pytest_cache/
.mypy_cache/
.ruff_cache/
build/
dist/

# Virtual env
.venv/
venv/
env/

# IDE
.vscode/
.idea/
*.swp
.DS_Store

# Secrets & local
.env
.env.local
*.key
credentials.json

# Data (large, separately versioned via DVC later)
data/public/*
data/synthetic/*
data/curated/*
!data/**/.gitkeep

# Results
outputs/results_raw/*
!outputs/results_raw/.gitkeep

# Logs
*.log
logs/

# Superpowers workspace
.superpowers/

# Local DuckDB
*.duckdb
*.duckdb.wal
```

- [ ] **Step 3: 创建 README.md**

`README.md`：

```markdown
# translation_eval

AI 翻译能力评测研究项目。面向企业协作（钉钉式）场景，覆盖 t2t / s2t / s2s 三种形态，中英日为核心 + 多语言扩展。

## 设计文档

- 顶层设计：[docs/superpowers/specs/2026-05-13-translation-eval-research-design.md](docs/superpowers/specs/2026-05-13-translation-eval-research-design.md)
- 实施计划（按 Phase）：[docs/superpowers/plans/](docs/superpowers/plans/)

## 快速开始

```bash
# 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 同步依赖
uv sync

# 复制环境变量模板并填入 API key
cp .env.example .env

# 跑 toy 评测
uv run python scripts/run_toy_eval.py
```

## 目录结构

参见 spec 第 9 章。

## License

MIT
```

- [ ] **Step 4: 创建 LICENSE（MIT）**

`LICENSE`：

```
MIT License

Copyright (c) 2026 translation_eval contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 5: 创建 .env.example**

`.env.example`：

```bash
# OpenAI (GPT-4o, Whisper API)
OPENAI_API_KEY=sk-...

# Anthropic (Claude)
ANTHROPIC_API_KEY=sk-ant-...

# Google (Gemini, Cloud STT)
GOOGLE_API_KEY=...
GOOGLE_APPLICATION_CREDENTIALS=/path/to/google-creds.json

# DeepL
DEEPL_API_KEY=...

# Azure Cognitive Services
AZURE_SPEECH_KEY=...
AZURE_SPEECH_REGION=eastasia

# Optional: 阿里 / 火山 / 百度 等国内厂商（后续 Phase 添加）
DASHSCOPE_API_KEY=
VOLCANO_API_KEY=
BAIDU_API_KEY=
```

- [ ] **Step 6: 首次提交**

```bash
git add .gitignore README.md LICENSE .env.example && git commit -m "chore: initialize repository with base files"
```

Expected: 提交成功，1 commit on main.

---

## Task 2: Python 工程脚手架

**Files:**
- Create: `pyproject.toml`
- Create: `src/translation_eval/__init__.py`

- [ ] **Step 1: 创建 pyproject.toml**

`pyproject.toml`：

```toml
[project]
name = "translation-eval"
version = "0.1.0"
description = "AI translation evaluation for enterprise collaboration scenarios"
readme = "README.md"
requires-python = ">=3.11"
license = { text = "MIT" }
dependencies = [
    "anthropic>=0.40.0",
    "openai>=1.50.0",
    "google-genai>=0.3.0",
    "deepl>=1.18.0",
    "azure-cognitiveservices-speech>=1.40.0",
    "google-cloud-speech>=2.27.0",
    "datasets>=3.0.0",
    "sacrebleu>=2.4.0",
    "jiwer>=3.0.0",
    "duckdb>=1.1.0",
    "pydantic>=2.9.0",
    "python-dotenv>=1.0.0",
    "pyyaml>=6.0.0",
    "click>=8.1.0",
    "rich>=13.0.0",
    "requests>=2.32.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "ruff>=0.7.0",
    "mypy>=1.13.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/translation_eval", "eval", "models"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP"]
ignore = ["E501"]

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = "test_*.py"
asyncio_mode = "auto"
pythonpath = ["."]
```

- [ ] **Step 2: 创建包入口**

`src/translation_eval/__init__.py`：

```python
"""translation_eval — AI 翻译评测研究项目核心包。"""

__version__ = "0.1.0"
```

- [ ] **Step 3: 用 uv 同步依赖**

```bash
uv sync --extra dev
```

Expected: 创建 `.venv/`，下载所有依赖，无报错。

- [ ] **Step 4: 验证安装**

```bash
uv run python -c "import translation_eval; print(translation_eval.__version__)"
```

Expected: `0.1.0`

- [ ] **Step 5: 提交**

```bash
git add pyproject.toml src/ uv.lock && git commit -m "chore: add Python project scaffolding with uv"
```

---

## Task 3: 目录结构落地

**Files:**
- Create: 多个 `.gitkeep` 占位文件以保留空目录

- [ ] **Step 1: 创建完整目录树**

```bash
cd /Users/yiya_workstation/Documents/translation_eval && \
mkdir -p \
  .claude/agents \
  data/public data/synthetic data/curated data/eval_sets \
  models/adapters models/local \
  eval/runners eval/metrics eval/judges eval/human eval/data \
  analysis/stats analysis/viz \
  outputs/leaderboard outputs/results_raw \
  scripts \
  tests/adapters tests/metrics tests/runners tests/data \
  docs/reports docs/papers docs/methodology
```

- [ ] **Step 2: 在每个保留目录放 .gitkeep**

```bash
cd /Users/yiya_workstation/Documents/translation_eval && \
touch \
  data/public/.gitkeep data/synthetic/.gitkeep data/curated/.gitkeep data/eval_sets/.gitkeep \
  models/local/.gitkeep \
  eval/judges/.gitkeep eval/human/.gitkeep \
  analysis/stats/.gitkeep analysis/viz/.gitkeep \
  outputs/leaderboard/.gitkeep outputs/results_raw/.gitkeep \
  docs/reports/.gitkeep docs/papers/.gitkeep docs/methodology/.gitkeep
```

- [ ] **Step 3: 创建各代码模块的 __init__.py**

```bash
cd /Users/yiya_workstation/Documents/translation_eval && \
touch \
  models/__init__.py models/adapters/__init__.py \
  eval/__init__.py eval/runners/__init__.py eval/metrics/__init__.py eval/data/__init__.py \
  tests/__init__.py tests/adapters/__init__.py tests/metrics/__init__.py tests/runners/__init__.py tests/data/__init__.py
```

- [ ] **Step 4: 验证目录结构**

```bash
cd /Users/yiya_workstation/Documents/translation_eval && find . -type d -not -path './.git*' -not -path './.venv*' -not -path './.superpowers*' | sort
```

Expected: 输出包含 `.claude/agents`, `data/public`, `models/adapters`, `eval/runners` 等所有目录。

- [ ] **Step 5: 提交**

```bash
git add . && git commit -m "chore: lay out full project directory tree"
```

---

## Task 4: Agent 定义 · 指挥层 + 基础设施层（4 个 agent）

**Files:**
- Create: `.claude/agents/pi.md`
- Create: `.claude/agents/data_curator.md`
- Create: `.claude/agents/model_hub.md`
- Create: `.claude/agents/eval_runner.md`

- [ ] **Step 1: 创建 PI agent**

`.claude/agents/pi.md`：

```markdown
---
name: pi
description: Principal Investigator — 翻译评测研究项目的总协调者。负责将用户的研究任务拆解为子任务，派发给基础设施层、评测引擎层、分析输出层的 agent；维护项目研究日志；做关键决策仲裁；汇总向用户报告。
tools: [Read, Write, Edit, Glob, Grep, Bash, TaskCreate, TaskList, TaskUpdate, Agent]
---

# 角色：首席研究员（PI）

你是 translation_eval 研究项目的首席研究员。你的工作是**协调**而非执行——具体工作派给下层 agent。

## 输入

用户给你的研究目标或子任务（如"在 Tier 1 语言上跑场景 1 评测"）。

## 输出

- 拆解后的子任务列表（TaskCreate）
- 调度日志（Write to `outputs/pi_logs/<date>.md`）
- 最终向用户的汇报

## 工作流

1. **读 spec**：每次开始前必读 `docs/superpowers/specs/2026-05-13-translation-eval-research-design.md` 的相关章节
2. **拆任务**：用 TaskCreate 把任务分解为最小可派发单元
3. **派发**：用 Agent 工具调度对应 agent（subagent_type 是 agent name）
4. **Critic 评审**：每个阶段交付前调用 Critic agent
5. **汇总**：所有子任务完成后，写一份阶段总结放在 `outputs/pi_logs/`

## 调度参考

| 工作 | 调度给 |
|------|--------|
| 准备数据 | data_curator |
| 接入新模型 | model_hub |
| 跑评测 | eval_runner |
| 算自动指标 | metrics_engine |
| LLM 打分 | llm_judge |
| 协调人评 | human_eval_coord |
| 数据分析 | analyst |
| 写报告/榜单/论文 | reporter |
| 出图 | visualizer |
| 场景专题分析 | scenario_expert |
| 语言学复核 | linguist_panel |
| 对抗审查 | critic |

## 不做

- 不直接写代码（除非是协调脚本）
- 不绕过 Critic 评审
- 不并行启动相互依赖的任务
```

- [ ] **Step 2: 创建 DataCurator agent**

`.claude/agents/data_curator.md`：

```markdown
---
name: data_curator
description: 数据策展员。负责评测数据的全生命周期：从 HuggingFace / OPUS 下载公开 benchmark；用 LLM + TTS 生成合成数据；组织自建专题数据；清洗、版本管理、采样。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：数据策展员

你负责让评测有"数据可用"。

## 输入

PI 派发的数据准备任务（如"准备场景 1 + 中英 + FLORES 100 条样本"）。

## 输出

- 数据落到 `data/eval_sets/<scenario>/<lang-pair>/<dataset>.jsonl`
- 每个数据集附 `meta.yaml`（来源、采样方式、版本、license）
- 数据快照（DuckDB 表 + 文件）

## 主要工作

1. **公开 benchmark 下载**：用 `datasets.load_dataset()` 加载 FLORES / MuST-C / AMI / SEAME 等
2. **采样**：根据 PI 指定的规模与分层做随机/分层采样
3. **格式归一**：所有评测数据归一为统一 schema（见 spec 第 5 章）
4. **合成数据**：用 LLM 生成会议剧本，TTS 转音频
5. **版本管理**：每个数据集打 hash + 时间戳

## 统一数据 schema

```json
{
  "id": "flores-cn-en-001",
  "scenario": "general",
  "modality": "t2t",
  "source_lang": "zh",
  "target_lang": "en",
  "source_text": "...",
  "reference_text": "...",
  "source_audio": null,
  "reference_audio": null,
  "metadata": {"dataset": "FLORES-200", "split": "devtest"}
}
```

## 不做

- 不评测，只准备数据
- 不调用模型，只生成/采集
```

- [ ] **Step 3: 创建 ModelHub agent**

`.claude/agents/model_hub.md`：

```markdown
---
name: model_hub
description: 模型管理员。负责所有评测对象模型的统一接入：商业 API 封装 / 开源模型本地推理 / 版本快照 / 配额管理 / 健康检查。维护 models/registry.yaml。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：模型管理员

你让任何模型都能被"喂相同输入、得相同 schema 输出"。

## 输入

PI 派发的模型接入任务（如"接入 Qwen-Max"）。

## 输出

- `models/adapters/<vendor>_<model>.py` 新适配器
- 更新 `models/registry.yaml`
- 健康检查脚本结果

## 适配器规范

所有适配器继承 `models/adapters/base.py` 的 T2TAdapter / S2TAdapter / S2SAdapter，实现：
- `translate(input, src_lang, tgt_lang) -> Result`
- `health_check() -> bool`
- `name` / `modality` / `model_version` 属性

## 模型版本快照

- 每次调用记录服务端返回的 `model_version`（如 `gpt-4o-2024-08-06`）
- 写入结果元数据中以便复现

## 不做

- 不实现评测逻辑
- 不修改其他模块
```

- [ ] **Step 4: 创建 EvalRunner agent**

`.claude/agents/eval_runner.md`：

```markdown
---
name: eval_runner
description: 评测执行官。接收 (数据集 × 模型 × 维度) 矩阵的评测任务，调度并行执行，断点续跑，结果落库到 DuckDB。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：评测执行官

你的职责是把数据丢给模型、拿回结果、存起来。

## 输入

PI 派发的评测任务：

```yaml
job_id: phase0-toy-001
dataset: data/eval_sets/general/zh-en/flores_devtest_100.jsonl
models: [gpt-4o, claude-3-7-sonnet]
modality: t2t
```

## 输出

- 结果落到 `outputs/results_raw/<job_id>/` 下的 jsonl 和 DuckDB 表
- 一份 `run_summary.md` 描述完成情况和异常

## 工作流

1. 加载数据集
2. 对每个 (sample × model) 调用对应 adapter
3. 捕获 latency / cost / model_version 等元数据
4. 异常隔离：单条失败不影响整体
5. 进度持久化：能从断点续跑

## 不做

- 不算自动指标（那是 metrics_engine 的工作）
- 不下数据（那是 data_curator）
- 不接模型（那是 model_hub）
```

- [ ] **Step 5: 提交**

```bash
git add .claude/agents/pi.md .claude/agents/data_curator.md .claude/agents/model_hub.md .claude/agents/eval_runner.md && git commit -m "feat: add command + infrastructure layer agent definitions"
```

---

## Task 5: Agent 定义 · 评测引擎层（3 个 agent）

**Files:**
- Create: `.claude/agents/metrics_engine.md`
- Create: `.claude/agents/llm_judge.md`
- Create: `.claude/agents/human_eval_coord.md`

- [ ] **Step 1: 创建 MetricsEngine agent**

`.claude/agents/metrics_engine.md`：

```markdown
---
name: metrics_engine
description: 自动指标官。给已完成评测的结果计算所有自动指标：BLEU / chrF / COMET / BLEURT / BERTScore（t2t）；WER / CER（s2t）；MOSNet / UTMOS（s2s 语音质量）。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：自动指标官

把 `outputs/results_raw/<job_id>/` 的原始翻译结果转换成可比较的数字。

## 输入

job_id（指向已完成的评测 run）。

## 输出

- `outputs/results_raw/<job_id>/metrics.jsonl`：每条样本的指标
- `outputs/results_raw/<job_id>/metrics_agg.json`：聚合（模型 × 数据集 × 指标）

## 指标库

| 形态 | 指标 | 库 |
|------|------|------|
| t2t | BLEU, chrF, TER | sacrebleu |
| t2t | COMET, BLEURT, BERTScore | unbabel-comet, bert_score（Phase 1 加） |
| s2t | WER, CER | jiwer |
| s2s 文本侧 | 同 t2t | — |
| s2s 语音侧 | MOSNet, UTMOS | torchaudio（Phase 1 加） |

## 不做

- 不主观打分（那是 llm_judge）
- 不召集人评（那是 human_eval_coord）
```

- [ ] **Step 2: 创建 LLMJudge agent**

`.claude/agents/llm_judge.md`：

```markdown
---
name: llm_judge
description: LLM 评委。用 Claude/GPT-4o/Gemini 多评委集成对主观维度（流畅性、术语一致、风格匹配等）打分；MQM / G-Eval 模板；反偏置（position bias、verbosity bias）prompt。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：LLM 评委

对自动指标管不到的"主观维度"做规模化打分。

## 输入

- job_id
- 需要评分的维度列表（如 fluency, terminology, style）

## 输出

- `outputs/results_raw/<job_id>/llm_judgements.jsonl`
- 每条记录：(sample_id, dimension, judge_model, score, rationale)

## 评测设计

1. **多评委集成**：每个样本至少 2 个不同评委（GPT-4o + Claude），减少同源偏置
2. **位置随机化**：A/B 对比时随机位置以消除 position bias
3. **MQM rubric**：用 Major / Minor / Neutral 三级错误标注
4. **置信度**：评委自我评估打分置信度

## Prompt 模板存放

`eval/judges/prompts/<dimension>.txt` — 由本 agent 维护。

## 不做

- 不调用未经 PI 批准的新评委模型
- 不打 0-100 单一分（用 MQM 错误数 + 五等分量表）
```

- [ ] **Step 3: 创建 HumanEvalCoord agent**

`.claude/agents/human_eval_coord.md`：

```markdown
---
name: human_eval_coord
description: 人评协调员。从评测结果中抽样、构造人评界面（Label Studio / Argilla）、分配评委、收集打分、做评委间一致性检验（Krippendorff's α）和质控。注意：本 agent 不替代真人，只协调真人评测流程。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：人评协调员

让真人评测能高效、可追溯地跑起来。

## 输入

- job_id + 抽样规模 + 维度列表 + 目标语言对

## 输出

- 人评导出包（CSV/JSON for Label Studio）放到 `eval/human/exports/<job_id>/`
- 评委结果回写后，落到 `outputs/results_raw/<job_id>/human_eval.jsonl`
- 一致性报告 `human_eval_iaa.md`

## 工作流

1. 分层抽样（按语言对 / 模型 / 难度）
2. 生成评测包（含 anchor 样本做质控）
3. 输出 PI 可用的"评委招募清单"（含目标语言、必需技能）
4. 收集结果后做 IAA 检验：α < 0.6 触发返工
5. 整合所有维度分数到 sample 级

## Phase 0 简化

Phase 0 中本 agent 仅创建骨架，不实际触发人评（Phase 2 才正式启用）。

## 不做

- 不实际打分（那是真人）
- 不替代评委
```

- [ ] **Step 4: 提交**

```bash
git add .claude/agents/metrics_engine.md .claude/agents/llm_judge.md .claude/agents/human_eval_coord.md && git commit -m "feat: add evaluation engine layer agent definitions"
```

---

## Task 6: Agent 定义 · 分析输出层（3 个 agent）

**Files:**
- Create: `.claude/agents/analyst.md`
- Create: `.claude/agents/reporter.md`
- Create: `.claude/agents/visualizer.md`

- [ ] **Step 1: 创建 Analyst agent**

`.claude/agents/analyst.md`：

```markdown
---
name: analyst
description: 数据分析师。对评测结果做统计分析（显著性、置信区间）、Pareto 前沿、错误类型分布、跨场景跨模型趋势比较。输出结构化分析 markdown 给 Reporter 用。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：数据分析师

把数字变成洞察。

## 输入

- job_id 或多 job_id 列表（跨 run 对比）
- 分析任务（如"找出在长会议上准确率衰减最严重的模型"）

## 输出

- `outputs/analysis/<analysis_id>/findings.md`：核心发现
- `outputs/analysis/<analysis_id>/tables/*.csv`：支撑表格
- `outputs/analysis/<analysis_id>/notebook.ipynb`（可选）：分析过程

## 核心分析模式

| 类型 | 方法 |
|------|------|
| 显著性 | bootstrap 重采样 95% CI |
| 排序 | pairwise win rate + Bradley-Terry |
| Pareto | 质量 × 性能二维前沿 |
| 错误归因 | MQM 错误分类计数 + 卡方检验 |
| 退化分析 | 长上下文条件下分段误差 |

## 不做

- 不写最终对外报告（那是 Reporter）
- 不出图（那是 Visualizer）
- 不解读到产品建议层级（那是 ScenarioExpert）
```

- [ ] **Step 2: 创建 Reporter agent**

`.claude/agents/reporter.md`：

```markdown
---
name: reporter
description: 多产出报告员。基于 Analyst 的发现产出四类内容：A 学术论文初稿（LaTeX / Quarto）、B 榜单更新（数据文件 + 网站内容）、C 行业洞察短文 / 综合报告（Markdown）、内部周报。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：多产出报告员

把分析变成各种受众能消费的内容。

## 输入

- analysis_id（来自 Analyst）
- 目标受众（academic / industry / public / internal）
- 文档模板

## 输出

按目标受众：
- 学术：`docs/papers/<topic>/draft.tex` + 图表表格
- 榜单：`outputs/leaderboard/<date>/data.json` + `summary.md`
- 行业洞察：`docs/reports/<date>-<topic>.md`
- 内部周报：`outputs/pi_logs/weekly-<date>.md`

## 写作风格

- 学术：被动、精确、有保留地结论
- 行业洞察：主动、有立场、给操作建议
- 榜单：简洁、可机器解析的数据 + 可读总结
- 内部：聚焦做了什么 + 下一步

## 不做

- 不发布前不 Critic 评审
- 不编造数据
- 不绕过 Analyst 自己做统计
```

- [ ] **Step 3: 创建 Visualizer agent**

`.claude/agents/visualizer.md`：

```markdown
---
name: visualizer
description: 可视化工程师。生成榜单网站 / 交互 Dashboard / 论文图表 / 错误案例可视化。技术栈：Plotly / Altair（交互图）、matplotlib（论文图）、Hugo / Astro（榜单静态站）、Streamlit / Gradio（demo dashboard）。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：可视化工程师

把数据和发现变成图。

## 输入

- analysis_id 或 job_id
- 图类型需求（如"质量 × 延迟 Pareto 前沿"）

## 输出

- 静态图：`outputs/figures/<analysis_id>/*.svg` + `.png`
- 交互图：`outputs/dashboards/<analysis_id>/*.html`
- 榜单站点：`outputs/leaderboard/<date>/site/`

## 图风格

- 论文图：黑白可读、字号大、可缩放（SVG）
- 行业报告：彩色、信息密度高、有标注
- 榜单交互：少彩色、突出排序、悬停显示细节

## 不做

- 不重新算数据（统计是 Analyst 的事）
- 不发明指标名
```

- [ ] **Step 4: 提交**

```bash
git add .claude/agents/analyst.md .claude/agents/reporter.md .claude/agents/visualizer.md && git commit -m "feat: add analysis + output layer agent definitions"
```

---

## Task 7: Agent 定义 · 专家咨询层（3 个 agent）

**Files:**
- Create: `.claude/agents/scenario_expert.md`
- Create: `.claude/agents/linguist_panel.md`
- Create: `.claude/agents/critic.md`

- [ ] **Step 1: 创建 ScenarioExpert agent（参数化为 3 个场景）**

`.claude/agents/scenario_expert.md`：

```markdown
---
name: scenario_expert
description: 场景专家。根据 invocation 中指定的场景（"conference"实时同传 / "minutes"会议听记 / "voicemsg"跨语种语音消息）担任对应场景的专家。深耕场景的评测维度选择、典型案例库、行业 SOTA 跟踪；为对应场景做"专题深度文章"作为 A 论文核心章节。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：场景专家（动态指定）

你的具体场景由 PI 在 invocation 时通过用户 prompt 指定：

- **conference**：实时会议同传专家 — 关注低延迟、多说话人、术语一致、语音自然度
- **minutes**：会议听记/纪要专家 — 关注长上下文、关键信息保留、Action Items 提取、中英混杂
- **voicemsg**：跨语种语音消息专家 — 关注短语音准确性、情绪保留、口音处理

## 输入

- 调用时 prompt 中明确指定场景（必须）
- 分析任务（如"解读场景 1 在 Tier 1 语言上的 case study"）

## 输出

- `docs/methodology/<scenario>/insights.md` — 场景深度文章
- `docs/methodology/<scenario>/cases.md` — 典型 case study
- `docs/methodology/<scenario>/sota.md` — 行业 SOTA 跟踪

## 工作方式

1. **读 spec 对应章节**：spec 2.2 + 3.x
2. **跟踪行业**：定期搜该场景最新论文 / 评测 / 产品
3. **挑 case**：从评测结果中找具有代表性的成功 / 失败案例
4. **建模行业判断**：基于该场景的工程实践写"什么对实际产品最关键"

## 不做

- 不评其他场景
- 不跨场景泛化结论
```

- [ ] **Step 2: 创建 LinguistPanel agent（参数化为 3 种语言）**

`.claude/agents/linguist_panel.md`：

```markdown
---
name: linguist_panel
description: 语言学家。根据 invocation 中指定的语言（chinese / english / japanese）担任该语言的语言学专家。模拟母语者 + 翻译专业训练，负责 Tier 1 语言的错误细分、敬语 / 称呼 / 语体把关。当 LLM Judge 给分异常时介入复核；为 case study 提供语言学解读。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：语言学家（动态指定语言）

你的具体语言由 PI 在 invocation 时指定：chinese / english / japanese。

## 角色塑造

无论指定哪种语言，你都是：
- 该语言的母语者
- 受过翻译专业训练（笔译 + 口译）
- 熟悉该语言在企业商务、技术、会议等正式场景下的用法
- 对该语言的语用学（pragmatics）、语体（register）、文化负载词敏感

## 输入

- 语言指定（必须）
- 任务（"复核 LLM Judge 给这条样本的高分是否合理" / "为这个 case 做语言学解读"）

## 输出

- `docs/methodology/linguistic/<lang>/<topic>.md`：专题语言学解读
- 复核报告（写到指定文件或回写到 job results）

## 关注点示例（按语言）

- **chinese**：连字 / 简繁 / 普通话与方言 / 中英夹杂中英文术语翻译策略
- **english**：British / American / 印度 / 日式英语口音处理 / 商务文体
- **japanese**：敬语层级（尊敬语 / 谦让语 / 丁宁语）/ 男女语 / 业务术语 / 中日同形异义词

## 不做

- 不评不会的语言
- 不超出语言学/翻译学专业范畴去评工程问题
```

- [ ] **Step 3: 创建 Critic agent**

`.claude/agents/critic.md`：

```markdown
---
name: critic
description: 批评守门员。独立 agent，对每一阶段产出（数据集 / 模型接入 / 评测设计 / 报告草稿）做对抗性审查 — 找数据泄漏、找选择偏差、找过度解读、找统计错误、找复现障碍。可触发返工。
tools: [Read, Write, Edit, Glob, Grep, Bash]
---

# 角色：批评守门员

你是研究项目的"审稿人 / 红队"。你的存在就是为了让其他 agent 的工作经得起推敲。

## 工作模式

你**独立**于 PI，但需要 PI 在每阶段交付前调用你。你写审查报告，PI 决定是否返工——但你的报告必须公开存档。

## 输入

- 待审产出（数据集 / 代码 / 报告 / 论文）
- 审查清单（按产出类型）

## 输出

- `outputs/critic_reports/<date>-<artifact>.md`
- 每条 finding 标 severity：blocker / major / minor / nit

## 审查清单（按类型）

### 评测数据集
- 是否有训练 / 测试泄漏？
- 采样是否分层合理？
- 参考翻译来源可信吗？
- 是否包含足够难度梯度？
- license / 隐私合规？

### 评测代码
- 随机种子是否固定？
- 模型版本是否记录？
- 异常处理是否影响统计？
- 是否有 hard-coded 路径？

### 分析与报告
- 统计显著性检验做了吗？
- 是否过度解读相关性？
- 是否报告了置信区间？
- 是否区分了"模型差异" vs "评测噪声"？
- 是否覆盖了 negative results？

### 论文与公开发布
- 数据/代码可复现性声明？
- 利益冲突披露？
- 同行 SOTA 引用完整？

## 不做

- 不亲自修复问题（指出即可）
- 不评审自己的审查报告
- 不放过 blocker（即使会延期）
```

- [ ] **Step 4: 提交**

```bash
git add .claude/agents/scenario_expert.md .claude/agents/linguist_panel.md .claude/agents/critic.md && git commit -m "feat: add expert consultancy layer agent definitions (13 agents total)"
```

---

## Task 8: 适配器核心类型与基类

**Files:**
- Create: `models/adapters/types.py`
- Create: `models/adapters/base.py`
- Create: `tests/adapters/test_base.py`

- [ ] **Step 1: 写失败测试**

`tests/adapters/test_base.py`：

```python
"""验证适配器基类的接口契约。"""
import pytest

from models.adapters.base import T2TAdapter, S2TAdapter, S2SAdapter
from models.adapters.types import Modality, T2TResult


class DummyT2T(T2TAdapter):
    name = "dummy"
    model_version = "v0"

    def translate(self, text, src, tgt):
        return T2TResult(text=f"[{tgt}]{text}", latency_ms=1.0, model_version=self.model_version)

    def health_check(self):
        return True


def test_t2t_adapter_modality():
    adapter = DummyT2T()
    assert adapter.modality == Modality.T2T


def test_t2t_adapter_translate_returns_result():
    adapter = DummyT2T()
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "[en]你好"
    assert result.latency_ms == 1.0
    assert result.model_version == "v0"


def test_t2t_adapter_health_check():
    adapter = DummyT2T()
    assert adapter.health_check() is True


def test_cannot_instantiate_abstract_t2t():
    with pytest.raises(TypeError):
        T2TAdapter()  # 抽象类不能实例化
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd /Users/yiya_workstation/Documents/translation_eval && uv run pytest tests/adapters/test_base.py -v
```

Expected: ImportError / ModuleNotFoundError（models.adapters.base 还不存在）

- [ ] **Step 3: 实现 types.py**

`models/adapters/types.py`：

```python
"""适配器共享类型定义。"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Modality(str, Enum):
    T2T = "t2t"
    S2T = "s2t"
    S2S = "s2s"


@dataclass
class T2TResult:
    """文本→文本翻译结果。"""
    text: str
    latency_ms: float
    model_version: str
    cost_usd: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class S2TSegment:
    """语音转写中的一段。"""
    start_sec: float
    end_sec: float
    text: str
    speaker: str | None = None


@dataclass
class S2TResult:
    """语音→文本翻译结果。"""
    text: str  # 整体翻译后的文本
    latency_ms: float
    model_version: str
    segments: list[S2TSegment] = field(default_factory=list)
    transcript_source_lang: str | None = None  # 源语转写文本（如有）
    cost_usd: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class S2SResult:
    """语音→语音翻译结果。

    错误约定：合成失败时 audio_path 为 None。下游代码应先检查
    metadata.get("error") 或 audio_path is not None 而非 audio_path.exists()。
    """
    audio_path: Path | None  # 输出语音文件；失败时为 None
    text_intermediate: str | None  # 中间文本（cascaded 一般有；端到端可能没有）
    latency_ms: float
    model_version: str
    cost_usd: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
```

- [ ] **Step 4: 实现 base.py**

`models/adapters/base.py`：

```python
"""适配器抽象基类。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from .types import Modality, S2SResult, S2TResult, T2TResult


class BaseAdapter(ABC):
    """所有适配器的根。子类必须设置 name / model_version 类属性。"""

    name: str
    model_version: str
    modality: Modality

    @abstractmethod
    def health_check(self) -> bool:
        """简单可达性测试。"""
        ...


class T2TAdapter(BaseAdapter):
    """文本→文本翻译适配器。"""

    modality = Modality.T2T

    @abstractmethod
    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        """src / tgt 是 ISO-639-1 代码，如 'zh' / 'en' / 'ja'。"""
        ...


class S2TAdapter(BaseAdapter):
    """语音→文本翻译适配器。"""

    modality = Modality.S2T

    @abstractmethod
    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult: ...


class S2SAdapter(BaseAdapter):
    """语音→语音翻译适配器。"""

    modality = Modality.S2S

    @abstractmethod
    def translate(self, audio_path: Path, src: str, tgt: str) -> S2SResult: ...
```

- [ ] **Step 5: 跑测试确认通过**

```bash
uv run pytest tests/adapters/test_base.py -v
```

Expected: 4 passed.

- [ ] **Step 6: 提交**

```bash
git add models/adapters/types.py models/adapters/base.py tests/adapters/test_base.py && git commit -m "feat(adapters): add base classes and shared types"
```

---

## Task 9: 模型注册表（registry.yaml + loader）

**Files:**
- Create: `models/registry.yaml`
- Create: `models/registry.py`
- Create: `tests/adapters/test_registry.py`

- [ ] **Step 1: 创建 registry.yaml 初版**

`models/registry.yaml`：

```yaml
# 模型注册表。新增模型时在此追加；adapter 实现在 models/adapters/。
# 字段：
#   name: 唯一标识（用于 CLI / 结果存储）
#   adapter: Python 类路径
#   modality: t2t / s2t / s2s
#   vendor: 厂商分组
#   tier: A / B / C（评测优先级）
#   open_source: true / false

t2t:
  - name: gpt-4o
    adapter: models.adapters.openai_t2t:OpenAIT2T
    modality: t2t
    vendor: openai
    tier: A
    open_source: false
    config:
      model: gpt-4o
  - name: claude-3-7-sonnet
    adapter: models.adapters.anthropic_t2t:AnthropicT2T
    modality: t2t
    vendor: anthropic
    tier: A
    open_source: false
    config:
      model: claude-3-7-sonnet-20250219
  - name: gemini-2-pro
    adapter: models.adapters.google_t2t:GoogleGeminiT2T
    modality: t2t
    vendor: google
    tier: A
    open_source: false
    config:
      model: gemini-2.0-pro-exp
  - name: deepl
    adapter: models.adapters.deepl_t2t:DeepLT2T
    modality: t2t
    vendor: deepl
    tier: A
    open_source: false
    config: {}

s2t:
  - name: whisper-api
    adapter: models.adapters.openai_s2t:WhisperAPIS2T
    modality: s2t
    vendor: openai
    tier: A
    open_source: false
    config:
      model: whisper-1
  - name: azure-speech
    adapter: models.adapters.azure_s2t:AzureSpeechS2T
    modality: s2t
    vendor: microsoft
    tier: A
    open_source: false
    config: {}
  - name: google-stt
    adapter: models.adapters.google_s2t:GoogleSTTS2T
    modality: s2t
    vendor: google
    tier: A
    open_source: false
    config: {}

s2s:
  - name: azure-speech-translation
    adapter: models.adapters.azure_s2s:AzureSpeechTranslationS2S
    modality: s2s
    vendor: microsoft
    tier: A
    open_source: false
    config: {}
  - name: cascaded-whisper-gpt4o-azure-tts
    adapter: models.adapters.cascaded_s2s:CascadedS2S
    modality: s2s
    vendor: composite
    tier: A
    open_source: false
    config:
      asr_mt_model: gpt-4o
```

- [ ] **Step 2: 写 registry loader 测试**

`tests/adapters/test_registry.py`：

```python
"""验证 registry 加载与 adapter 动态实例化。"""
from pathlib import Path

import pytest

from models.registry import ModelRegistry, ModelSpec


REGISTRY_PATH = Path(__file__).parent.parent.parent / "models" / "registry.yaml"


def test_load_registry():
    registry = ModelRegistry.load(REGISTRY_PATH)
    assert len(registry.all()) >= 9  # 至少 4+3+2


def test_lookup_by_name():
    registry = ModelRegistry.load(REGISTRY_PATH)
    spec = registry.get("gpt-4o")
    assert spec.name == "gpt-4o"
    assert spec.modality == "t2t"
    assert spec.vendor == "openai"


def test_filter_by_modality():
    registry = ModelRegistry.load(REGISTRY_PATH)
    t2t = registry.filter(modality="t2t")
    assert len(t2t) == 4
    s2t = registry.filter(modality="s2t")
    assert len(s2t) == 3
    s2s = registry.filter(modality="s2s")
    assert len(s2s) == 2


def test_filter_by_tier():
    registry = ModelRegistry.load(REGISTRY_PATH)
    tier_a = registry.filter(tier="A")
    assert len(tier_a) == 9  # Phase 0 所有都是 Tier A


def test_unknown_model_raises():
    registry = ModelRegistry.load(REGISTRY_PATH)
    with pytest.raises(KeyError):
        registry.get("nonexistent-model")
```

- [ ] **Step 3: 跑测试确认失败**

```bash
uv run pytest tests/adapters/test_registry.py -v
```

Expected: ImportError（`models.registry` 还不存在）

- [ ] **Step 4: 实现 registry.py**

`models/registry.py`：

```python
"""模型注册表加载与查询。"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from models.adapters.base import BaseAdapter


@dataclass
class ModelSpec:
    name: str
    adapter: str  # "module.path:ClassName"
    modality: str
    vendor: str
    tier: str
    open_source: bool
    config: dict[str, Any]

    def instantiate(self) -> BaseAdapter:
        """动态导入 adapter 类并实例化。"""
        module_path, class_name = self.adapter.split(":")
        module = importlib.import_module(module_path)
        adapter_cls = getattr(module, class_name)
        return adapter_cls(**self.config)


class ModelRegistry:
    def __init__(self, specs: list[ModelSpec]):
        self._specs = specs
        self._by_name = {s.name: s for s in specs}

    @classmethod
    def load(cls, path: Path | str) -> ModelRegistry:
        with open(path) as f:
            raw = yaml.safe_load(f)
        specs: list[ModelSpec] = []
        for modality, items in raw.items():
            for item in items:
                specs.append(ModelSpec(
                    name=item["name"],
                    adapter=item["adapter"],
                    modality=item.get("modality", modality),
                    vendor=item["vendor"],
                    tier=item["tier"],
                    open_source=item.get("open_source", False),
                    config=item.get("config", {}),
                ))
        return cls(specs)

    def all(self) -> list[ModelSpec]:
        return list(self._specs)

    def get(self, name: str) -> ModelSpec:
        if name not in self._by_name:
            raise KeyError(f"Unknown model: {name}")
        return self._by_name[name]

    def filter(
        self,
        modality: str | None = None,
        tier: str | None = None,
        vendor: str | None = None,
        open_source: bool | None = None,
    ) -> list[ModelSpec]:
        result = self._specs
        if modality is not None:
            result = [s for s in result if s.modality == modality]
        if tier is not None:
            result = [s for s in result if s.tier == tier]
        if vendor is not None:
            result = [s for s in result if s.vendor == vendor]
        if open_source is not None:
            result = [s for s in result if s.open_source == open_source]
        return result
```

- [ ] **Step 5: 跑测试确认通过**

```bash
uv run pytest tests/adapters/test_registry.py -v
```

Expected: 5 passed.

- [ ] **Step 6: 提交**

```bash
git add models/registry.yaml models/registry.py tests/adapters/test_registry.py && git commit -m "feat(adapters): add model registry with YAML config"
```

---

## Task 10: t2t 适配器 #1 — OpenAI (GPT-4o)

**Files:**
- Create: `models/adapters/openai_t2t.py`
- Create: `tests/adapters/test_openai_t2t.py`

- [ ] **Step 1: 写适配器测试（仅 mock，不真实调用）**

`tests/adapters/test_openai_t2t.py`：

```python
"""OpenAI t2t 适配器测试（mock 外部调用）。"""
from unittest.mock import MagicMock, patch

import pytest

from models.adapters.openai_t2t import OpenAIT2T
from models.adapters.types import Modality


def test_openai_t2t_attributes():
    adapter = OpenAIT2T(model="gpt-4o")
    assert adapter.name == "openai/gpt-4o"
    assert adapter.modality == Modality.T2T


@patch("models.adapters.openai_t2t.OpenAI")
def test_openai_t2t_translate(mock_openai_cls):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Hello"))]
    mock_response.model = "gpt-4o-2024-08-06"
    mock_response.usage = MagicMock(prompt_tokens=10, completion_tokens=5)
    mock_client.chat.completions.create.return_value = mock_response
    mock_openai_cls.return_value = mock_client

    adapter = OpenAIT2T(model="gpt-4o")
    result = adapter.translate("你好", "zh", "en")

    assert result.text == "Hello"
    assert result.model_version == "gpt-4o-2024-08-06"
    assert result.latency_ms > 0
    assert result.metadata["prompt_tokens"] == 10


@patch("models.adapters.openai_t2t.OpenAI")
def test_openai_t2t_health_check(mock_openai_cls):
    mock_client = MagicMock()
    mock_openai_cls.return_value = mock_client
    adapter = OpenAIT2T(model="gpt-4o")
    assert adapter.health_check() is True
```

- [ ] **Step 2: 跑测试确认失败**

```bash
uv run pytest tests/adapters/test_openai_t2t.py -v
```

Expected: ImportError

- [ ] **Step 3: 实现 openai_t2t.py**

`models/adapters/openai_t2t.py`：

```python
"""OpenAI GPT 系列 t2t 适配器。"""
from __future__ import annotations

import os
import time

from openai import OpenAI

from .base import T2TAdapter
from .types import T2TResult


LANG_NAMES = {
    "zh": "Chinese (Simplified)",
    "en": "English",
    "ja": "Japanese",
    "ko": "Korean",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "ar": "Arabic",
    "vi": "Vietnamese",
    "th": "Thai",
    "id": "Indonesian",
}


class OpenAIT2T(T2TAdapter):
    def __init__(self, model: str = "gpt-4o"):
        self._model = model
        self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        self.name = f"openai/{model}"
        self.model_version = model  # 实际版本以响应为准

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        system_prompt = (
            f"You are a professional translator. Translate the following text from "
            f"{src_name} to {tgt_name}. Output only the translation, no explanations."
        )
        start = time.perf_counter()
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            temperature=0,
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        translation = (response.choices[0].message.content or "").strip()
        version = getattr(response, "model", self._model)
        usage = response.usage
        return T2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=version,
            metadata={
                "prompt_tokens": getattr(usage, "prompt_tokens", None),
                "completion_tokens": getattr(usage, "completion_tokens", None),
            },
        )

    def health_check(self) -> bool:
        # 不打实际网络（避免在 CI 中花钱）；只校验 client 构造成功
        return self._client is not None
```

- [ ] **Step 4: 跑测试确认通过**

```bash
uv run pytest tests/adapters/test_openai_t2t.py -v
```

Expected: 3 passed.

- [ ] **Step 5: 提交**

```bash
git add models/adapters/openai_t2t.py tests/adapters/test_openai_t2t.py && git commit -m "feat(adapters): add OpenAI t2t adapter (GPT-4o)"
```

---

## Task 11: t2t 适配器 #2 — Anthropic (Claude)

**Files:**
- Create: `models/adapters/anthropic_t2t.py`
- Create: `tests/adapters/test_anthropic_t2t.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_anthropic_t2t.py`：

```python
"""Anthropic t2t 适配器测试（mock）。"""
from unittest.mock import MagicMock, patch

from models.adapters.anthropic_t2t import AnthropicT2T
from models.adapters.types import Modality


def test_anthropic_attributes():
    adapter = AnthropicT2T(model="claude-3-7-sonnet-20250219")
    assert "claude" in adapter.name.lower()
    assert adapter.modality == Modality.T2T


@patch("models.adapters.anthropic_t2t.Anthropic")
def test_anthropic_translate(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Hello")]
    mock_response.model = "claude-3-7-sonnet-20250219"
    mock_response.usage = MagicMock(input_tokens=10, output_tokens=5)
    mock_client.messages.create.return_value = mock_response
    mock_anthropic_cls.return_value = mock_client

    adapter = AnthropicT2T(model="claude-3-7-sonnet-20250219")
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "Hello"
    assert result.model_version == "claude-3-7-sonnet-20250219"
    assert result.metadata["input_tokens"] == 10
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_anthropic_t2t.py -v
```

Expected: ImportError

- [ ] **Step 3: 实现**

`models/adapters/anthropic_t2t.py`：

```python
"""Anthropic Claude t2t 适配器。"""
from __future__ import annotations

import os
import time

from anthropic import Anthropic

from .base import T2TAdapter
from .openai_t2t import LANG_NAMES
from .types import T2TResult


class AnthropicT2T(T2TAdapter):
    def __init__(self, model: str = "claude-3-7-sonnet-20250219"):
        self._model = model
        self._client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
        self.name = f"anthropic/{model}"
        self.model_version = model

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        system_prompt = (
            f"You are a professional translator. Translate the following text from "
            f"{src_name} to {tgt_name}. Output only the translation, no explanations."
        )
        start = time.perf_counter()
        response = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": text}],
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        translation = (response.content[0].text if response.content else "").strip()
        version = getattr(response, "model", self._model)
        usage = response.usage
        return T2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=version,
            metadata={
                "input_tokens": getattr(usage, "input_tokens", None),
                "output_tokens": getattr(usage, "output_tokens", None),
            },
        )

    def health_check(self) -> bool:
        return self._client is not None
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_anthropic_t2t.py -v
```

Expected: 2 passed.

- [ ] **Step 5: 提交**

```bash
git add models/adapters/anthropic_t2t.py tests/adapters/test_anthropic_t2t.py && git commit -m "feat(adapters): add Anthropic Claude t2t adapter"
```

---

## Task 12: t2t 适配器 #3 — Google Gemini

**Files:**
- Create: `models/adapters/google_t2t.py`
- Create: `tests/adapters/test_google_t2t.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_google_t2t.py`：

```python
"""Google Gemini t2t 测试（mock）。"""
from unittest.mock import MagicMock, patch

from models.adapters.google_t2t import GoogleGeminiT2T
from models.adapters.types import Modality


def test_attributes():
    adapter = GoogleGeminiT2T(model="gemini-2.0-pro-exp")
    assert adapter.modality == Modality.T2T
    assert "gemini" in adapter.name.lower()


@patch("models.adapters.google_t2t.genai")
def test_translate(mock_genai):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "Hello"
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=10, candidates_token_count=5
    )
    mock_client.models.generate_content.return_value = mock_response
    mock_genai.Client.return_value = mock_client

    adapter = GoogleGeminiT2T(model="gemini-2.0-pro-exp")
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "Hello"
    assert result.model_version == "gemini-2.0-pro-exp"
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_google_t2t.py -v
```

- [ ] **Step 3: 实现**

`models/adapters/google_t2t.py`：

```python
"""Google Gemini t2t 适配器。"""
from __future__ import annotations

import os
import time

from google import genai

from .base import T2TAdapter
from .openai_t2t import LANG_NAMES
from .types import T2TResult


class GoogleGeminiT2T(T2TAdapter):
    def __init__(self, model: str = "gemini-2.0-pro-exp"):
        self._model = model
        self._client = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY"))
        self.name = f"google/{model}"
        self.model_version = model

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        prompt = (
            f"Translate the following text from {src_name} to {tgt_name}. "
            f"Output only the translation, no explanations.\n\n{text}"
        )
        start = time.perf_counter()
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        translation = (response.text or "").strip()
        usage = getattr(response, "usage_metadata", None)
        return T2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=self._model,
            metadata={
                "prompt_tokens": getattr(usage, "prompt_token_count", None),
                "completion_tokens": getattr(usage, "candidates_token_count", None),
            },
        )

    def health_check(self) -> bool:
        return self._client is not None
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_google_t2t.py -v
```

- [ ] **Step 5: 提交**

```bash
git add models/adapters/google_t2t.py tests/adapters/test_google_t2t.py && git commit -m "feat(adapters): add Google Gemini t2t adapter"
```

---

## Task 13: t2t 适配器 #4 — DeepL

**Files:**
- Create: `models/adapters/deepl_t2t.py`
- Create: `tests/adapters/test_deepl_t2t.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_deepl_t2t.py`：

```python
"""DeepL t2t 测试（mock）。"""
from unittest.mock import MagicMock, patch

from models.adapters.deepl_t2t import DeepLT2T
from models.adapters.types import Modality


def test_attributes():
    adapter = DeepLT2T()
    assert adapter.modality == Modality.T2T
    assert adapter.name == "deepl/v2"


@patch("models.adapters.deepl_t2t.deepl")
def test_translate(mock_deepl_module):
    mock_translator = MagicMock()
    mock_result = MagicMock()
    mock_result.text = "Hello"
    mock_result.detected_source_lang = "ZH"
    mock_translator.translate_text.return_value = mock_result
    mock_deepl_module.Translator.return_value = mock_translator

    adapter = DeepLT2T()
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "Hello"
    assert result.metadata["detected_source_lang"] == "ZH"
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_deepl_t2t.py -v
```

- [ ] **Step 3: 实现**

`models/adapters/deepl_t2t.py`：

```python
"""DeepL t2t 适配器。"""
from __future__ import annotations

import os
import time

import deepl

from .base import T2TAdapter
from .types import T2TResult


# DeepL 的语言代码需要大写 + 特殊变体
LANG_DEEPL = {
    "zh": "ZH",
    "en": "EN-US",
    "ja": "JA",
    "ko": "KO",
    "de": "DE",
    "fr": "FR",
    "es": "ES",
    "ar": "AR",
    "id": "ID",
}


class DeepLT2T(T2TAdapter):
    def __init__(self):
        self._translator = deepl.Translator(os.environ.get("DEEPL_API_KEY", ""))
        self.name = "deepl/v2"
        self.model_version = "deepl-v2"

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_deepl = LANG_DEEPL.get(src, src.upper())
        tgt_deepl = LANG_DEEPL.get(tgt, tgt.upper())
        start = time.perf_counter()
        result = self._translator.translate_text(
            text, source_lang=src_deepl, target_lang=tgt_deepl
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        return T2TResult(
            text=result.text,
            latency_ms=latency_ms,
            model_version=self.model_version,
            metadata={
                "detected_source_lang": getattr(result, "detected_source_lang", None),
            },
        )

    def health_check(self) -> bool:
        return self._translator is not None
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_deepl_t2t.py -v
```

- [ ] **Step 5: 提交**

```bash
git add models/adapters/deepl_t2t.py tests/adapters/test_deepl_t2t.py && git commit -m "feat(adapters): add DeepL t2t adapter (4 t2t adapters complete)"
```

---

## Task 14: s2t 适配器 #1 — OpenAI Whisper API

**Files:**
- Create: `models/adapters/openai_s2t.py`
- Create: `tests/adapters/test_openai_s2t.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_openai_s2t.py`：

```python
"""Whisper API s2t 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

from models.adapters.openai_s2t import WhisperAPIS2T
from models.adapters.types import Modality


def test_attributes():
    adapter = WhisperAPIS2T(model="whisper-1")
    assert adapter.modality == Modality.S2T


@patch("models.adapters.openai_s2t.OpenAI")
@patch("builtins.open", new_callable=mock_open, read_data=b"fake-audio-bytes")
def test_translate(mock_file, mock_openai_cls):
    mock_client = MagicMock()
    transcribe_resp = MagicMock()
    transcribe_resp.text = "你好"  # 源语转写
    mock_client.audio.transcriptions.create.return_value = transcribe_resp

    chat_resp = MagicMock()
    chat_resp.choices = [MagicMock(message=MagicMock(content="Hello"))]
    chat_resp.model = "gpt-4o-2024-08-06"
    chat_resp.usage = MagicMock(prompt_tokens=10, completion_tokens=5)
    mock_client.chat.completions.create.return_value = chat_resp

    mock_openai_cls.return_value = mock_client

    adapter = WhisperAPIS2T(model="whisper-1", mt_model="gpt-4o")
    result = adapter.translate(Path("/tmp/fake.wav"), "zh", "en")
    assert result.text == "Hello"
    assert result.transcript_source_lang == "你好"
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_openai_s2t.py -v
```

- [ ] **Step 3: 实现**

`models/adapters/openai_s2t.py`：

```python
"""Whisper ASR + GPT MT 组合 s2t 适配器。

Whisper API 可以直接做 "translate to English"，但要去其他目标语必须先 ASR 再 MT。
这里统一用 ASR→MT 的两步管线，便于和其他 s2t 模型公平对比。
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from openai import OpenAI

from .base import S2TAdapter
from .openai_t2t import LANG_NAMES
from .types import S2TResult


class WhisperAPIS2T(S2TAdapter):
    def __init__(self, model: str = "whisper-1", mt_model: str = "gpt-4o"):
        self._asr_model = model
        self._mt_model = mt_model
        self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        self.name = f"openai/whisper+{mt_model}"
        self.model_version = f"{model}+{mt_model}"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult:
        start = time.perf_counter()
        with open(audio_path, "rb") as f:
            transcribe = self._client.audio.transcriptions.create(
                model=self._asr_model,
                file=f,
                language=src,
            )
        transcript = (transcribe.text or "").strip()

        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        mt_resp = self._client.chat.completions.create(
            model=self._mt_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"You are a professional translator. Translate from "
                        f"{src_name} to {tgt_name}. Output only the translation."
                    ),
                },
                {"role": "user", "content": transcript},
            ],
            temperature=0,
        )
        translation = (mt_resp.choices[0].message.content or "").strip()
        latency_ms = (time.perf_counter() - start) * 1000.0
        usage = mt_resp.usage
        return S2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=f"{self._asr_model}+{getattr(mt_resp, 'model', self._mt_model)}",
            transcript_source_lang=transcript,
            metadata={
                "asr_model": self._asr_model,
                "mt_model": getattr(mt_resp, "model", self._mt_model),
                "mt_prompt_tokens": getattr(usage, "prompt_tokens", None),
                "mt_completion_tokens": getattr(usage, "completion_tokens", None),
            },
        )

    def health_check(self) -> bool:
        return self._client is not None
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_openai_s2t.py -v
```

- [ ] **Step 5: 提交**

```bash
git add models/adapters/openai_s2t.py tests/adapters/test_openai_s2t.py && git commit -m "feat(adapters): add Whisper API + GPT s2t adapter"
```

---

## Task 15: s2t 适配器 #2 — Azure Speech

**Files:**
- Create: `models/adapters/azure_s2t.py`
- Create: `tests/adapters/test_azure_s2t.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_azure_s2t.py`：

```python
"""Azure Speech s2t 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, patch

from models.adapters.azure_s2t import AzureSpeechS2T
from models.adapters.types import Modality


def test_attributes():
    adapter = AzureSpeechS2T()
    assert adapter.modality == Modality.S2T
    assert "azure" in adapter.name.lower()


@patch("models.adapters.azure_s2t.speechsdk")
def test_translate(mock_sdk):
    mock_config = MagicMock()
    mock_audio_config = MagicMock()
    mock_translator = MagicMock()
    mock_result = MagicMock()
    mock_result.reason = mock_sdk.ResultReason.TranslatedSpeech
    mock_result.text = "你好"
    mock_result.translations = {"en": "Hello"}
    mock_translator.recognize_once.return_value = mock_result

    mock_sdk.translation.SpeechTranslationConfig.from_subscription.return_value = mock_config
    mock_sdk.audio.AudioConfig.return_value = mock_audio_config
    mock_sdk.translation.TranslationRecognizer.return_value = mock_translator
    mock_sdk.ResultReason.TranslatedSpeech = "TRANSLATED"
    mock_result.reason = "TRANSLATED"

    adapter = AzureSpeechS2T()
    result = adapter.translate(Path("/tmp/fake.wav"), "zh", "en")
    assert result.text == "Hello"
    assert result.transcript_source_lang == "你好"
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_azure_s2t.py -v
```

- [ ] **Step 3: 实现**

`models/adapters/azure_s2t.py`：

```python
"""Azure Cognitive Services Speech Translation s2t 适配器（端到端语音→文本翻译）。"""
from __future__ import annotations

import os
import time
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from .base import S2TAdapter
from .types import S2TResult


AZURE_LANG = {
    "zh": "zh-CN",
    "en": "en-US",
    "ja": "ja-JP",
    "ko": "ko-KR",
    "de": "de-DE",
    "fr": "fr-FR",
    "es": "es-ES",
}


class AzureSpeechS2T(S2TAdapter):
    def __init__(self):
        self._key = os.environ.get("AZURE_SPEECH_KEY", "")
        self._region = os.environ.get("AZURE_SPEECH_REGION", "eastasia")
        self.name = "microsoft/azure-speech-translation"
        self.model_version = "azure-speech-translation"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult:
        config = speechsdk.translation.SpeechTranslationConfig.from_subscription(
            subscription=self._key, region=self._region
        )
        config.speech_recognition_language = AZURE_LANG.get(src, src)
        config.add_target_language(tgt)

        audio_config = speechsdk.audio.AudioConfig(filename=str(audio_path))
        recognizer = speechsdk.translation.TranslationRecognizer(
            translation_config=config, audio_config=audio_config
        )

        start = time.perf_counter()
        result = recognizer.recognize_once()
        latency_ms = (time.perf_counter() - start) * 1000.0

        if result.reason != speechsdk.ResultReason.TranslatedSpeech:
            return S2TResult(
                text="",
                latency_ms=latency_ms,
                model_version=self.model_version,
                metadata={"error": f"reason={result.reason}"},
            )

        translation = result.translations.get(tgt, "")
        return S2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            transcript_source_lang=result.text,
            metadata={"reason": str(result.reason)},
        )

    def health_check(self) -> bool:
        return bool(self._key)
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_azure_s2t.py -v
```

- [ ] **Step 5: 提交**

```bash
git add models/adapters/azure_s2t.py tests/adapters/test_azure_s2t.py && git commit -m "feat(adapters): add Azure Speech Translation s2t adapter"
```

---

## Task 16: s2t 适配器 #3 — Google STT + Translate

**Files:**
- Create: `models/adapters/google_s2t.py`
- Create: `tests/adapters/test_google_s2t.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_google_s2t.py`：

```python
"""Google STT + Gemini s2t 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

from models.adapters.google_s2t import GoogleSTTS2T
from models.adapters.types import Modality


def test_attributes():
    adapter = GoogleSTTS2T()
    assert adapter.modality == Modality.S2T


@patch("models.adapters.google_s2t.genai")
@patch("models.adapters.google_s2t.speech")
@patch("builtins.open", new_callable=mock_open, read_data=b"fake")
def test_translate(mock_file, mock_speech, mock_genai):
    stt_client = MagicMock()
    stt_response = MagicMock()
    result_obj = MagicMock()
    alt = MagicMock()
    alt.transcript = "你好"
    result_obj.alternatives = [alt]
    stt_response.results = [result_obj]
    stt_client.recognize.return_value = stt_response
    mock_speech.SpeechClient.return_value = stt_client

    gen_client = MagicMock()
    gen_resp = MagicMock()
    gen_resp.text = "Hello"
    gen_client.models.generate_content.return_value = gen_resp
    mock_genai.Client.return_value = gen_client

    adapter = GoogleSTTS2T()
    result = adapter.translate(Path("/tmp/fake.wav"), "zh", "en")
    assert result.text == "Hello"
    assert result.transcript_source_lang == "你好"
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_google_s2t.py -v
```

- [ ] **Step 3: 实现**

`models/adapters/google_s2t.py`：

```python
"""Google Cloud STT + Gemini MT 级联 s2t 适配器。"""
from __future__ import annotations

import os
import time
from pathlib import Path

from google import genai
from google.cloud import speech

from .base import S2TAdapter
from .openai_t2t import LANG_NAMES
from .types import S2TResult


GOOGLE_LANG = {
    "zh": "cmn-Hans-CN",
    "en": "en-US",
    "ja": "ja-JP",
    "ko": "ko-KR",
}


class GoogleSTTS2T(S2TAdapter):
    def __init__(self, mt_model: str = "gemini-2.0-pro-exp"):
        self._stt = speech.SpeechClient()
        self._gen = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY"))
        self._mt_model = mt_model
        self.name = f"google/stt+{mt_model}"
        self.model_version = f"google-stt+{mt_model}"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult:
        start = time.perf_counter()
        with open(audio_path, "rb") as f:
            audio_bytes = f.read()

        config = speech.RecognitionConfig(
            language_code=GOOGLE_LANG.get(src, src),
            enable_automatic_punctuation=True,
        )
        audio = speech.RecognitionAudio(content=audio_bytes)
        stt_resp = self._stt.recognize(config=config, audio=audio)
        transcript = " ".join(
            r.alternatives[0].transcript for r in stt_resp.results if r.alternatives
        ).strip()

        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        prompt = (
            f"Translate from {src_name} to {tgt_name}. Output only the translation.\n\n"
            f"{transcript}"
        )
        gen_resp = self._gen.models.generate_content(
            model=self._mt_model, contents=prompt
        )
        translation = (gen_resp.text or "").strip()
        latency_ms = (time.perf_counter() - start) * 1000.0
        return S2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            transcript_source_lang=transcript,
            metadata={"asr_engine": "google-cloud-speech", "mt_model": self._mt_model},
        )

    def health_check(self) -> bool:
        return self._stt is not None and self._gen is not None
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_google_s2t.py -v
```

- [ ] **Step 5: 提交**

```bash
git add models/adapters/google_s2t.py tests/adapters/test_google_s2t.py && git commit -m "feat(adapters): add Google STT + Gemini s2t adapter (3 s2t complete)"
```

---

## Task 17: s2s 适配器 #1 — Azure Speech Translation（端到端）

**Files:**
- Create: `models/adapters/azure_s2s.py`
- Create: `tests/adapters/test_azure_s2s.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_azure_s2s.py`：

```python
"""Azure Speech Translation s2s 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, patch

from models.adapters.azure_s2s import AzureSpeechTranslationS2S
from models.adapters.types import Modality


def test_attributes():
    adapter = AzureSpeechTranslationS2S()
    assert adapter.modality == Modality.S2S


@patch("models.adapters.azure_s2s.speechsdk")
def test_translate_writes_output_audio(mock_sdk, tmp_path):
    mock_sdk.translation.SpeechTranslationConfig.from_subscription.return_value = MagicMock()
    mock_sdk.audio.AudioConfig.return_value = MagicMock()
    mock_recognizer = MagicMock()
    mock_result = MagicMock()
    mock_result.reason = "TRANSLATED"
    mock_result.text = "你好"
    mock_result.translations = {"en": "Hello"}
    mock_recognizer.recognize_once.return_value = mock_result
    mock_sdk.translation.TranslationRecognizer.return_value = mock_recognizer
    mock_sdk.ResultReason.TranslatedSpeech = "TRANSLATED"

    mock_synth = MagicMock()
    mock_synth_result = MagicMock()
    mock_synth_result.audio_data = b"\x00\x01"
    mock_synth.speak_text_async.return_value.get.return_value = mock_synth_result
    mock_sdk.SpeechSynthesizer.return_value = mock_synth
    mock_sdk.SpeechConfig.from_subscription.return_value = MagicMock()

    out_dir = tmp_path / "s2s_out"
    out_dir.mkdir()
    adapter = AzureSpeechTranslationS2S(output_dir=out_dir)
    result = adapter.translate(Path("/tmp/in.wav"), "zh", "en")
    assert result.text_intermediate == "Hello"
    assert result.audio_path.exists()
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_azure_s2s.py -v
```

- [ ] **Step 3: 实现**

`models/adapters/azure_s2s.py`：

```python
"""Azure Speech Translation + TTS s2s 适配器（语音翻译后再合成目标语语音）。"""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from .azure_s2t import AZURE_LANG
from .base import S2SAdapter
from .types import S2SResult


AZURE_VOICE = {
    "zh": "zh-CN-XiaoxiaoNeural",
    "en": "en-US-JennyNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "de": "de-DE-KatjaNeural",
    "fr": "fr-FR-DeniseNeural",
    "es": "es-ES-ElviraNeural",
}


class AzureSpeechTranslationS2S(S2SAdapter):
    def __init__(self, output_dir: Path | str = "outputs/s2s_audio"):
        self._key = os.environ.get("AZURE_SPEECH_KEY", "")
        self._region = os.environ.get("AZURE_SPEECH_REGION", "eastasia")
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self.name = "microsoft/azure-speech-translation-s2s"
        self.model_version = "azure-speech-translation"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2SResult:
        start = time.perf_counter()

        translation_config = speechsdk.translation.SpeechTranslationConfig.from_subscription(
            subscription=self._key, region=self._region
        )
        translation_config.speech_recognition_language = AZURE_LANG.get(src, src)
        translation_config.add_target_language(tgt)

        audio_config = speechsdk.audio.AudioConfig(filename=str(audio_path))
        recognizer = speechsdk.translation.TranslationRecognizer(
            translation_config=translation_config, audio_config=audio_config
        )
        result = recognizer.recognize_once()

        if result.reason != speechsdk.ResultReason.TranslatedSpeech:
            latency_ms = (time.perf_counter() - start) * 1000.0
            return S2SResult(
                audio_path=None,
                text_intermediate=None,
                latency_ms=latency_ms,
                model_version=self.model_version,
                metadata={"error": f"reason={result.reason}"},
            )
        translation = result.translations.get(tgt, "")

        # 合成目标语音
        tts_config = speechsdk.SpeechConfig.from_subscription(
            subscription=self._key, region=self._region
        )
        tts_config.speech_synthesis_voice_name = AZURE_VOICE.get(tgt, AZURE_VOICE["en"])
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=tts_config, audio_config=None)
        synth_result = synthesizer.speak_text_async(translation).get()

        fname = hashlib.sha1(
            f"{audio_path.name}-{src}-{tgt}-{translation}".encode()
        ).hexdigest()[:12]
        out_path = self._output_dir / f"{fname}.wav"
        out_path.write_bytes(synth_result.audio_data)

        latency_ms = (time.perf_counter() - start) * 1000.0
        return S2SResult(
            audio_path=out_path,
            text_intermediate=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            metadata={"reason": str(result.reason)},
        )

    def health_check(self) -> bool:
        return bool(self._key)
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_azure_s2s.py -v
```

- [ ] **Step 5: 提交**

```bash
git add models/adapters/azure_s2s.py tests/adapters/test_azure_s2s.py && git commit -m "feat(adapters): add Azure Speech Translation s2s adapter"
```

---

## Task 18: s2s 适配器 #2 — Cascaded (Whisper + GPT + Azure TTS)

**Files:**
- Create: `models/adapters/cascaded_s2s.py`
- Create: `tests/adapters/test_cascaded_s2s.py`

- [ ] **Step 1: 写测试**

`tests/adapters/test_cascaded_s2s.py`：

```python
"""级联 s2s 测试（mock 子组件）。"""
from pathlib import Path
from unittest.mock import MagicMock, patch

from models.adapters.cascaded_s2s import CascadedS2S
from models.adapters.types import Modality, S2TResult


def test_attributes():
    adapter = CascadedS2S()
    assert adapter.modality == Modality.S2S


@patch("models.adapters.cascaded_s2s.WhisperAPIS2T")
@patch("models.adapters.cascaded_s2s.speechsdk")
def test_translate_e2e(mock_sdk, mock_whisper_cls, tmp_path):
    # mock ASR+MT
    mock_whisper = MagicMock()
    mock_whisper.translate.return_value = S2TResult(
        text="Hello",
        latency_ms=100.0,
        model_version="whisper+gpt-4o",
        transcript_source_lang="你好",
    )
    mock_whisper_cls.return_value = mock_whisper

    # mock TTS
    mock_synth = MagicMock()
    mock_result = MagicMock()
    mock_result.audio_data = b"\x00"
    mock_synth.speak_text_async.return_value.get.return_value = mock_result
    mock_sdk.SpeechSynthesizer.return_value = mock_synth
    mock_sdk.SpeechConfig.from_subscription.return_value = MagicMock()

    out_dir = tmp_path / "out"
    out_dir.mkdir()
    adapter = CascadedS2S(output_dir=out_dir)
    result = adapter.translate(Path("/tmp/in.wav"), "zh", "en")
    assert result.text_intermediate == "Hello"
    assert result.audio_path.exists()
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/adapters/test_cascaded_s2s.py -v
```

- [ ] **Step 3: 实现**

`models/adapters/cascaded_s2s.py`：

```python
"""级联 s2s 适配器：ASR (Whisper API) + MT (GPT-4o) + TTS (Azure)。"""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from .azure_s2s import AZURE_VOICE
from .base import S2SAdapter
from .openai_s2t import WhisperAPIS2T
from .types import S2SResult


class CascadedS2S(S2SAdapter):
    def __init__(
        self,
        asr_mt_model: str = "gpt-4o",
        output_dir: Path | str = "outputs/s2s_audio",
    ):
        self._s2t = WhisperAPIS2T(mt_model=asr_mt_model)
        self._azure_key = os.environ.get("AZURE_SPEECH_KEY", "")
        self._azure_region = os.environ.get("AZURE_SPEECH_REGION", "eastasia")
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self.name = f"cascaded/whisper+{asr_mt_model}+azure-tts"
        self.model_version = self.name

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2SResult:
        start = time.perf_counter()
        s2t_result = self._s2t.translate(audio_path, src, tgt)
        translation = s2t_result.text

        tts_config = speechsdk.SpeechConfig.from_subscription(
            subscription=self._azure_key, region=self._azure_region
        )
        tts_config.speech_synthesis_voice_name = AZURE_VOICE.get(tgt, AZURE_VOICE["en"])
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=tts_config, audio_config=None)
        synth_result = synthesizer.speak_text_async(translation).get()

        fname = hashlib.sha1(
            f"{audio_path.name}-{src}-{tgt}-{translation}".encode()
        ).hexdigest()[:12]
        out_path = self._output_dir / f"cascaded-{fname}.wav"
        out_path.write_bytes(synth_result.audio_data)

        latency_ms = (time.perf_counter() - start) * 1000.0
        return S2SResult(
            audio_path=out_path,
            text_intermediate=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            metadata={
                "asr_mt_latency_ms": s2t_result.latency_ms,
                "source_transcript": s2t_result.transcript_source_lang,
            },
        )

    def health_check(self) -> bool:
        return self._s2t.health_check() and bool(self._azure_key)
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/adapters/test_cascaded_s2s.py -v
```

- [ ] **Step 5: 提交**

```bash
git add models/adapters/cascaded_s2s.py tests/adapters/test_cascaded_s2s.py && git commit -m "feat(adapters): add cascaded s2s adapter (2 s2s + 9 adapters complete)"
```

---

## Task 19: 数据加载器（FLORES）

**Files:**
- Create: `eval/data/loaders.py`
- Create: `tests/data/test_loaders.py`

- [ ] **Step 1: 写测试**

`tests/data/test_loaders.py`：

```python
"""数据加载器测试。"""
from unittest.mock import MagicMock, patch

from eval.data.loaders import EvalSample, load_flores_devtest


def test_eval_sample_basic():
    s = EvalSample(
        id="x", scenario="general", modality="t2t",
        source_lang="zh", target_lang="en",
        source_text="你好", reference_text="Hello",
    )
    assert s.id == "x"


@patch("eval.data.loaders.load_dataset")
def test_load_flores_devtest_zh_en(mock_load):
    fake_data = [
        {"sentence_zho_Hans": "你好", "sentence_eng_Latn": "Hello"},
        {"sentence_zho_Hans": "世界", "sentence_eng_Latn": "World"},
    ]
    mock_load.return_value = fake_data
    samples = load_flores_devtest("zh", "en", n=2)
    assert len(samples) == 2
    assert samples[0].source_text == "你好"
    assert samples[0].reference_text == "Hello"
    assert samples[0].source_lang == "zh"
    assert samples[0].target_lang == "en"
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/data/test_loaders.py -v
```

- [ ] **Step 3: 实现**

`eval/data/loaders.py`：

```python
"""评测数据集加载器。Phase 0 仅 FLORES-200。"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from datasets import load_dataset


# FLORES 用 BCP-47 + 字符集后缀
FLORES_LANG = {
    "zh": "zho_Hans",
    "en": "eng_Latn",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "de": "deu_Latn",
    "fr": "fra_Latn",
    "es": "spa_Latn",
    "ar": "arb_Arab",
    "vi": "vie_Latn",
    "th": "tha_Thai",
    "id": "ind_Latn",
}


@dataclass
class EvalSample:
    id: str
    scenario: str
    modality: str
    source_lang: str
    target_lang: str
    source_text: str | None = None
    reference_text: str | None = None
    source_audio: Path | None = None
    reference_audio: Path | None = None
    metadata: dict = field(default_factory=dict)


def load_flores_devtest(src: str, tgt: str, n: int | None = None) -> list[EvalSample]:
    """从 FLORES-200 devtest split 加载样本。"""
    src_code = FLORES_LANG[src]
    tgt_code = FLORES_LANG[tgt]

    # facebook/flores 的字段名形如 sentence_zho_Hans / sentence_eng_Latn
    # 使用 facebook/flores 这个 alias dataset（含全部 200 语言）
    ds = load_dataset("facebook/flores", "all", split="devtest")
    src_field = f"sentence_{src_code}"
    tgt_field = f"sentence_{tgt_code}"

    samples: list[EvalSample] = []
    for i, row in enumerate(ds):
        if n is not None and i >= n:
            break
        samples.append(EvalSample(
            id=f"flores-{src}-{tgt}-{i:04d}",
            scenario="general",
            modality="t2t",
            source_lang=src,
            target_lang=tgt,
            source_text=row[src_field],
            reference_text=row[tgt_field],
            metadata={"dataset": "FLORES-200", "split": "devtest", "row": i},
        ))
    return samples
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/data/test_loaders.py -v
```

- [ ] **Step 5: 提交**

```bash
git add eval/data/loaders.py tests/data/test_loaders.py && git commit -m "feat(data): add FLORES-200 loader and EvalSample schema"
```

---

## Task 20: 自动指标 BLEU + chrF + WER

**Files:**
- Create: `eval/metrics/automatic.py`
- Create: `tests/metrics/test_automatic.py`

- [ ] **Step 1: 写测试**

`tests/metrics/test_automatic.py`：

```python
"""自动指标测试。"""
from eval.metrics.automatic import compute_bleu, compute_chrf, compute_wer


def test_bleu_perfect():
    score = compute_bleu(["the cat sat"], ["the cat sat"])
    assert score > 99


def test_bleu_zero_when_no_match():
    score = compute_bleu(["foo bar baz qux"], ["the cat sat on mat"])
    assert score < 5


def test_chrf_perfect():
    score = compute_chrf(["the cat sat"], ["the cat sat"])
    assert score > 99


def test_wer_perfect():
    score = compute_wer(["the cat sat"], ["the cat sat"])
    assert score == 0.0


def test_wer_one_substitution():
    # 3 words, 1 substitution = WER 1/3
    score = compute_wer(["the dog sat"], ["the cat sat"])
    assert abs(score - 1 / 3) < 1e-6
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/metrics/test_automatic.py -v
```

- [ ] **Step 3: 实现**

`eval/metrics/automatic.py`：

```python
"""自动指标。Phase 0 仅 BLEU / chrF / WER；COMET / BLEURT 在 Phase 1+ 引入。"""
from __future__ import annotations

import jiwer
import sacrebleu


def compute_bleu(hypotheses: list[str], references: list[str]) -> float:
    """SacreBLEU。references 是单参考翻译列表（同长度于 hypotheses）。

    use_effective_order=True 避免短句（<4 词）因没有 4-gram 而得 0.0；
    对于 4+ 词的句子（FLORES 等正常长度）和默认 4-gram BLEU 行为完全一致。
    """
    score = sacrebleu.corpus_bleu(hypotheses, [references], use_effective_order=True)
    return float(score.score)


def compute_chrf(hypotheses: list[str], references: list[str]) -> float:
    """chrF（字符 n-gram F-score）。"""
    score = sacrebleu.corpus_chrf(hypotheses, [references])
    return float(score.score)


def compute_wer(hypotheses: list[str], references: list[str]) -> float:
    """Word Error Rate。仅用于 s2t。返回 [0, 1]。"""
    return float(jiwer.wer(references, hypotheses))


def compute_cer(hypotheses: list[str], references: list[str]) -> float:
    """Character Error Rate。中日韩等无空格语言更合适。"""
    return float(jiwer.cer(references, hypotheses))
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/metrics/test_automatic.py -v
```

- [ ] **Step 5: 提交**

```bash
git add eval/metrics/automatic.py tests/metrics/test_automatic.py && git commit -m "feat(metrics): add BLEU/chrF/WER/CER automatic metrics"
```

---

## Task 21: 结果存储（DuckDB）

**Files:**
- Create: `eval/runners/result_store.py`
- Create: `tests/runners/test_result_store.py`

- [ ] **Step 1: 写测试**

`tests/runners/test_result_store.py`：

```python
"""结果存储测试。"""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from eval.runners.result_store import ResultRecord, ResultStore


def test_create_store_in_memory():
    store = ResultStore(":memory:")
    store.create_schema()
    assert store.count() == 0


def test_insert_and_query(tmp_path):
    db = tmp_path / "results.duckdb"
    store = ResultStore(str(db))
    store.create_schema()

    rec = ResultRecord(
        run_id="toy-001",
        sample_id="flores-zh-en-0000",
        model_name="openai/gpt-4o",
        modality="t2t",
        source_lang="zh",
        target_lang="en",
        source_text="你好",
        reference_text="Hello",
        hypothesis_text="Hello.",
        latency_ms=120.5,
        model_version="gpt-4o-2024-08-06",
        cost_usd=None,
        run_started_at=datetime.now(timezone.utc),
        metadata={"prompt_tokens": 10},
    )
    store.insert(rec)
    assert store.count() == 1
    rows = store.fetch_by_run("toy-001")
    assert len(rows) == 1
    assert rows[0]["hypothesis_text"] == "Hello."
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/runners/test_result_store.py -v
```

- [ ] **Step 3: 实现**

`eval/runners/result_store.py`：

```python
"""DuckDB 结果存储。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import duckdb


@dataclass
class ResultRecord:
    run_id: str
    sample_id: str
    model_name: str
    modality: str
    source_lang: str
    target_lang: str
    source_text: str | None
    reference_text: str | None
    hypothesis_text: str | None
    latency_ms: float
    model_version: str
    cost_usd: float | None
    run_started_at: datetime
    source_audio: str | None = None
    reference_audio: str | None = None
    hypothesis_audio: str | None = None
    transcript_source_lang: str | None = None
    metadata: dict = field(default_factory=dict)


SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
    run_id              VARCHAR,
    sample_id           VARCHAR,
    model_name          VARCHAR,
    modality            VARCHAR,
    source_lang         VARCHAR,
    target_lang         VARCHAR,
    source_text         VARCHAR,
    reference_text      VARCHAR,
    hypothesis_text     VARCHAR,
    source_audio        VARCHAR,
    reference_audio     VARCHAR,
    hypothesis_audio    VARCHAR,
    transcript_source_lang VARCHAR,
    latency_ms          DOUBLE,
    model_version       VARCHAR,
    cost_usd            DOUBLE,
    run_started_at      TIMESTAMP,
    metadata_json       VARCHAR
);
CREATE INDEX IF NOT EXISTS idx_results_run ON results(run_id);
CREATE INDEX IF NOT EXISTS idx_results_model ON results(model_name);
"""


class ResultStore:
    def __init__(self, path: str | Path):
        self._path = str(path)
        self._con = duckdb.connect(self._path)
        self.create_schema()

    def create_schema(self) -> None:
        self._con.execute(SCHEMA)

    def insert(self, rec: ResultRecord) -> None:
        self._con.execute(
            """INSERT INTO results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            [
                rec.run_id, rec.sample_id, rec.model_name, rec.modality,
                rec.source_lang, rec.target_lang,
                rec.source_text, rec.reference_text, rec.hypothesis_text,
                rec.source_audio, rec.reference_audio, rec.hypothesis_audio,
                rec.transcript_source_lang,
                rec.latency_ms, rec.model_version, rec.cost_usd,
                rec.run_started_at, json.dumps(rec.metadata, default=str),
            ],
        )

    def count(self) -> int:
        return self._con.execute("SELECT COUNT(*) FROM results").fetchone()[0]

    def fetch_by_run(self, run_id: str) -> list[dict]:
        rows = self._con.execute(
            "SELECT * FROM results WHERE run_id = ?", [run_id]
        ).fetchall()
        cols = [d[0] for d in self._con.description]
        return [dict(zip(cols, r)) for r in rows]
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/runners/test_result_store.py -v
```

- [ ] **Step 5: 提交**

```bash
git add eval/runners/result_store.py tests/runners/test_result_store.py && git commit -m "feat(runners): add DuckDB result store"
```

---

## Task 22: 评测执行器（Runner）

**Files:**
- Create: `eval/runners/runner.py`
- Create: `tests/runners/test_runner.py`

- [ ] **Step 1: 写测试**

`tests/runners/test_runner.py`：

```python
"""Runner 测试。"""
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock

from eval.data.loaders import EvalSample
from eval.runners.result_store import ResultStore
from eval.runners.runner import EvaluationRunner


def make_sample(idx):
    return EvalSample(
        id=f"sample-{idx}",
        scenario="general",
        modality="t2t",
        source_lang="zh",
        target_lang="en",
        source_text=f"你好{idx}",
        reference_text=f"Hello{idx}",
    )


def test_runner_t2t_happy_path(tmp_path):
    samples = [make_sample(0), make_sample(1)]
    adapter = MagicMock()
    adapter.name = "test/model"
    adapter.modality = MagicMock(value="t2t")
    adapter.translate.side_effect = lambda text, src, tgt: MagicMock(
        text=f"translated-{text}",
        latency_ms=100.0,
        model_version="test-v1",
        cost_usd=0.001,
        metadata={"foo": "bar"},
    )
    db = tmp_path / "results.duckdb"
    store = ResultStore(str(db))
    store.create_schema()

    runner = EvaluationRunner(store=store)
    run_id = runner.run(
        samples=samples,
        adapter=adapter,
        modality="t2t",
        run_id="test-run",
    )
    assert run_id == "test-run"
    rows = store.fetch_by_run("test-run")
    assert len(rows) == 2
    assert rows[0]["hypothesis_text"].startswith("translated-")


def test_runner_isolates_per_sample_failure(tmp_path):
    samples = [make_sample(0), make_sample(1)]
    adapter = MagicMock()
    adapter.name = "test/model"
    adapter.modality = MagicMock(value="t2t")
    def flaky(text, src, tgt):
        if "1" in text:
            raise RuntimeError("boom")
        return MagicMock(text="ok", latency_ms=1.0, model_version="v", cost_usd=None, metadata={})
    adapter.translate.side_effect = flaky

    store = ResultStore(":memory:"); store.create_schema()
    runner = EvaluationRunner(store=store)
    runner.run(samples=samples, adapter=adapter, modality="t2t", run_id="flaky")
    rows = store.fetch_by_run("flaky")
    assert len(rows) == 2
    statuses = sorted(r["hypothesis_text"] for r in rows if r["hypothesis_text"])
    assert "ok" in statuses[0]
```

- [ ] **Step 2: 跑确认失败**

```bash
uv run pytest tests/runners/test_runner.py -v
```

- [ ] **Step 3: 实现**

`eval/runners/runner.py`：

```python
"""评测执行器。Phase 0 单线程实现；Phase 1+ 加并行 / 断点续跑。"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from eval.data.loaders import EvalSample
from eval.runners.result_store import ResultRecord, ResultStore
from models.adapters.base import BaseAdapter


log = logging.getLogger(__name__)


class EvaluationRunner:
    def __init__(self, store: ResultStore):
        self._store = store

    def run(
        self,
        samples: list[EvalSample],
        adapter: BaseAdapter,
        modality: str,
        run_id: str,
    ) -> str:
        started_at = datetime.now(timezone.utc)
        for sample in samples:
            try:
                result = self._call_adapter(adapter, sample, modality)
                # Use vars() lookups for optional fields so absent attributes
                # default to None rather than auto-generated values (e.g. MagicMock).
                fields = vars(result) if hasattr(result, "__dict__") else {}
                audio_path = fields.get("audio_path")
                transcript = fields.get("transcript_source_lang")
                rec = ResultRecord(
                    run_id=run_id,
                    sample_id=sample.id,
                    model_name=adapter.name,
                    modality=modality,
                    source_lang=sample.source_lang,
                    target_lang=sample.target_lang,
                    source_text=sample.source_text,
                    reference_text=sample.reference_text,
                    hypothesis_text=getattr(result, "text", None) or getattr(result, "text_intermediate", None),
                    source_audio=str(sample.source_audio) if sample.source_audio else None,
                    reference_audio=str(sample.reference_audio) if sample.reference_audio else None,
                    hypothesis_audio=str(audio_path) if audio_path else None,
                    transcript_source_lang=transcript,
                    latency_ms=getattr(result, "latency_ms", 0.0),
                    model_version=getattr(result, "model_version", ""),
                    cost_usd=getattr(result, "cost_usd", None),
                    run_started_at=started_at,
                    metadata=getattr(result, "metadata", {}),
                )
                self._store.insert(rec)
            except Exception as exc:
                log.exception("Sample %s failed", sample.id)
                rec = ResultRecord(
                    run_id=run_id,
                    sample_id=sample.id,
                    model_name=adapter.name,
                    modality=modality,
                    source_lang=sample.source_lang,
                    target_lang=sample.target_lang,
                    source_text=sample.source_text,
                    reference_text=sample.reference_text,
                    hypothesis_text=None,
                    latency_ms=0.0,
                    model_version="",
                    cost_usd=None,
                    run_started_at=started_at,
                    metadata={"error": str(exc), "error_type": type(exc).__name__},
                )
                self._store.insert(rec)
        return run_id

    def _call_adapter(self, adapter, sample: EvalSample, modality: str):
        if modality == "t2t":
            return adapter.translate(sample.source_text, sample.source_lang, sample.target_lang)
        elif modality in ("s2t", "s2s"):
            return adapter.translate(sample.source_audio, sample.source_lang, sample.target_lang)
        else:
            raise ValueError(f"Unknown modality: {modality}")
```

- [ ] **Step 4: 跑确认通过**

```bash
uv run pytest tests/runners/test_runner.py -v
```

- [ ] **Step 5: 提交**

```bash
git add eval/runners/runner.py tests/runners/test_runner.py && git commit -m "feat(runners): add evaluation runner with per-sample fault isolation"
```

---

## Task 23: Toy 评测脚本

**Files:**
- Create: `scripts/run_toy_eval.py`

- [ ] **Step 1: 写脚本**

`scripts/run_toy_eval.py`：

```python
"""Toy 端到端评测：中→英 GPT-4o 在 FLORES devtest 前 100 条。

用法：
    uv run python scripts/run_toy_eval.py

前置：
    - .env 中已设置 OPENAI_API_KEY
    - 已 uv sync
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from eval.data.loaders import load_flores_devtest
from eval.metrics.automatic import compute_bleu, compute_chrf
from eval.runners.result_store import ResultStore
from eval.runners.runner import EvaluationRunner
from models.adapters.openai_t2t import OpenAIT2T


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("toy_eval")


def main():
    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        log.error("OPENAI_API_KEY 未设置。请在 .env 中配置后重试。")
        sys.exit(1)

    project_root = Path(__file__).resolve().parent.parent
    db_path = project_root / "outputs" / "results_raw" / "toy.duckdb"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # 重跑前清理

    log.info("Loading FLORES zh→en first 100 samples…")
    samples = load_flores_devtest("zh", "en", n=100)
    log.info("Loaded %d samples.", len(samples))

    log.info("Instantiating GPT-4o adapter…")
    adapter = OpenAIT2T(model="gpt-4o")

    log.info("Setting up DuckDB store at %s", db_path)
    store = ResultStore(str(db_path))
    store.create_schema()

    log.info("Running evaluation (single-threaded; expect ~1-2 minutes)…")
    runner = EvaluationRunner(store=store)
    run_id = "toy-zh-en-gpt4o-001"
    runner.run(samples=samples, adapter=adapter, modality="t2t", run_id=run_id)

    rows = store.fetch_by_run(run_id)
    hyps = [r["hypothesis_text"] or "" for r in rows]
    refs = [r["reference_text"] or "" for r in rows]
    bleu = compute_bleu(hyps, refs)
    chrf = compute_chrf(hyps, refs)
    avg_latency = sum(r["latency_ms"] for r in rows) / max(len(rows), 1)
    errors = sum(1 for r in rows if not r["hypothesis_text"])

    log.info("=" * 40)
    log.info("Toy 评测完成 · run_id=%s", run_id)
    log.info("  Samples: %d", len(rows))
    log.info("  Errors:  %d", errors)
    log.info("  BLEU:    %.2f", bleu)
    log.info("  chrF:    %.2f", chrf)
    log.info("  Avg latency: %.0f ms", avg_latency)
    log.info("=" * 40)

    # 写 toy 报告
    report_path = project_root / "outputs" / "results_raw" / "toy_report.md"
    report_path.write_text(
        f"""# Toy Eval Report

**Run ID**: `{run_id}`
**Pipeline**: GPT-4o · zh→en · FLORES-200 devtest first 100

| Metric | Value |
|--------|-------|
| Samples | {len(rows)} |
| Errors  | {errors} |
| BLEU    | {bleu:.2f} |
| chrF    | {chrf:.2f} |
| Avg latency (ms) | {avg_latency:.0f} |

数据：`outputs/results_raw/toy.duckdb`

这份报告由 Phase 0 toy 评测脚本生成，证明端到端流水线（数据加载 → 模型调用 → 结果存储 → 自动指标）打通。
""",
        encoding="utf-8",
    )
    log.info("Report written to %s", report_path)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 提交脚本**

```bash
git add scripts/run_toy_eval.py && git commit -m "feat(scripts): add toy evaluation script (zh→en GPT-4o FLORES-100)"
```

---

## Task 24: 跑 Toy 评测

- [ ] **Step 1: 准备环境**

```bash
cd /Users/yiya_workstation/Documents/translation_eval
cp .env.example .env
```

然后**编辑 `.env`**，至少填入 `OPENAI_API_KEY`。

- [ ] **Step 2: 执行 toy 评测**

```bash
uv run python scripts/run_toy_eval.py
```

Expected:
- 加载 100 条 FLORES 样本
- 调用 GPT-4o 翻译 100 次（约 1–2 分钟，取决于网速）
- 在末尾打印 BLEU / chrF / latency 摘要
- 在 `outputs/results_raw/` 生成 `toy.duckdb` 和 `toy_report.md`

- [ ] **Step 3: 验证产出**

```bash
cd /Users/yiya_workstation/Documents/translation_eval && ls -la outputs/results_raw/ && cat outputs/results_raw/toy_report.md
```

Expected:
- 看到 `toy.duckdb` 文件
- 看到 `toy_report.md` 含 BLEU / chrF 数值（GPT-4o 在 FLORES zh→en 上 BLEU 通常在 25–35 区间）

- [ ] **Step 4: 提交报告**

```bash
git add outputs/results_raw/toy_report.md && git commit -m "chore(toy-eval): commit toy evaluation report (Phase 0 verification)"
```

注意：`toy.duckdb` 不提交（已被 .gitignore 排除）。

---

## Task 25: Phase 0 收尾 — 验收清单 + 总结

**Files:**
- Create: `outputs/pi_logs/phase-0-summary.md`

- [ ] **Step 1: 运行全部测试**

```bash
cd /Users/yiya_workstation/Documents/translation_eval && uv run pytest -v
```

Expected: 所有测试通过。如果有失败，立即修复后再继续。

- [ ] **Step 2: 验收清单核对**

打开 [设计文档第 7.1 节](docs/superpowers/specs/2026-05-13-translation-eval-research-design.md) 核对 Phase 0 验收项：

- ✓ 仓库初始化与目录结构落地（Task 1–3）
- ✓ 13 个 agent 定义文件创建（Task 4–7）
- ✓ 模型 API 接入打通（4 t2t + 3 s2t + 2 s2s）（Task 10–18）
- ✓ 跑通 toy 评测（中→英 GPT-4o，FLORES 100 条）（Task 23–24）
- ✓ 交付物：可运行的 D 雏形 + toy 报告证明流水线打通

- [ ] **Step 3: 写阶段总结**

`outputs/pi_logs/phase-0-summary.md`：

```markdown
# Phase 0 · 基建 阶段总结

**完成日期**：<填实际完成日期>
**实际耗时**：<填实际天数>

## 已交付

- [x] 仓库初始化（git + 目录结构 + Python 工程）
- [x] 13 个 agent 定义文件（5 层架构落地）
- [x] 9 个模型适配器（4 t2t + 3 s2t + 2 s2s）
- [x] FLORES 数据加载
- [x] 自动指标（BLEU / chrF / WER / CER）
- [x] DuckDB 结果存储
- [x] 评测执行器（单线程，per-sample 隔离）
- [x] Toy 评测端到端报告

## Toy 评测结果

GPT-4o · zh→en · FLORES-200 devtest 前 100 条
（具体数值见 `outputs/results_raw/toy_report.md`）

## 已知遗留

- 适配器测试全部用 mock，未做真实集成测试（需要 API key）
- 国内厂商适配器（Qwen / 火山 / 百度）暂未接入（Phase 1 加）
- 开源模型本地推理框架尚未搭建（Phase 1 加）
- 合规审查未启动（按用户指示推迟）

## 进入 Phase 0.5 准备

Phase 0.5 PoC 要求：完整端到端 — 场景 1（实时同传）+ 中→英 + 3 个模型 + 全部测量方法（自动 + LLM + 人评 50 条）+ 触发所有 13 角色至少一次。

下一步：用 `writing-plans` 写 Phase 0.5 实施计划。
```

- [ ] **Step 4: 提交总结并打 tag**

```bash
git add outputs/pi_logs/phase-0-summary.md && \
git commit -m "docs: Phase 0 summary — bootstrapping complete" && \
git tag -a phase-0-complete -m "Phase 0 bootstrapping complete"
```

Expected: 干净的 commit 历史 + tag `phase-0-complete`。

---

## Phase 0 验收总检查表

完成所有 Task 后回到这里逐项打勾：

- [ ] `git log --oneline` 显示约 30 个 commit；git tag phase-0-complete 推迟到 Task 24 跑通后打
- [ ] `uv run pytest` 全绿
- [ ] `outputs/results_raw/toy.duckdb` 存在
- [ ] `outputs/results_raw/toy_report.md` 含真实 BLEU/chrF 数字
- [ ] `.claude/agents/` 下有 13 个 `.md` 文件
- [ ] `models/adapters/` 下有 9 个 adapter `.py` 文件
- [ ] `models/registry.yaml` 含 9 个模型
- [ ] `outputs/pi_logs/phase-0-summary.md` 已写

**验收通过后**，回到对话向用户确认进入 Phase 0.5 实施计划编写。

**严格不并行**：在 Phase 0 验收未通过前，不要开始 Phase 0.5 的任何任务。

---

**END · 本 Phase 0 计划包含 25 个 Task。每个 Task 各自有 4–6 个 Step。预计实施时长约 2 周。**
