# AI 翻译能力评测研究 · 总体设计

**版本**：v1.0  
**日期**：2026-05-13  
**作者**：研究项目发起人 + Claude（结构整理）  
**状态**：待用户审阅

---

## 阅读说明

本文档按**总分结构**自顶向下组织：
- 第 1 章给出项目最高层愿景与定位
- 第 2–5 章分解评测对象、框架、模型清单、数据策略
- 第 6 章定义执行该研究的"研究团队 Agent 架构"
- 第 7–9 章给出时间线、产出规格、目录结构
- 第 10–11 章列出风险与下一步

执行时**严格按阶段顺序**（Phase 0 → 0.5 → 1 → 2 → 3），不跨阶段并行。

---

## 1. 项目愿景与定位（总）

### 1.1 一句话定义

**面向企业协作（钉钉式）场景，对 AI 翻译能力做系统性、可复现的多维度评测，输出"评测平台 + 学术报告 + 公开榜单 + 行业洞察"四类产物。**

### 1.2 四大产出（ABCD）

| 代号 | 产出 | 受众 | 形态 |
|------|------|------|------|
| **A** | 学术研究报告/论文 | 学术社区 | ACL/EMNLP（NLP）+ INTERSPEECH/ICASSP（语音）双向投稿 + arXiv 预印本 |
| **B** | 公开 Benchmark / 榜单 | 开发者、AI 从业者 | 季度更新的交互式榜单网站，HuggingFace 数据集发布 |
| **C** | 行业洞察 / 选型报告 | 企业用户、决策者 | 季度行业短报告 + 年度综合报告 |
| **D** | 评测平台 / 工具基础设施 | 评测自身 + 开源社区 | 开源代码仓库，标准化评测流水线 |

四类产出不是并列项目，而是 **一套基础设施 (D) 产出三类内容 (A/B/C)** 的链式关系。

### 1.3 核心约束与价值主张

| 约束 | 价值主张 |
|------|---------|
| 聚焦企业协作场景（非泛通用翻译） | 业界缺乏针对"会议/听记/语音消息"的系统性评测 |
| 中英日为核心（非偏 SOTA 小语种） | 切中钉钉/AI 听记/A1 实际用户需求 |
| 三轴正交评测（质量×性能×鲁棒性） | 给行业洞察提供"Pareto Front 视图"，而非单一排序 |
| 评测数据/代码/Prompt 全公开 | 可复现 → 学术信誉 + 长期维护 |
| 强调中英夹杂、方向不对称、长上下文 | 钉钉特色场景，业界 benchmark 几乎没人专门做 |

### 1.4 明确排除

- 通用领域翻译评测（已有 FLORES/WMT 等）不重做
- A1 智能硬件的远场拾音/混响等声学问题（属于硬件/声学团队）
- 钉钉 IM 文本翻译、长文档/邮件翻译（二期可扩展）

---

## 2. 评测对象与范围（分 1：scope）

### 2.1 翻译形态

| 代号 | 形态 | 典型产品对应 |
|------|------|--------------|
| **t2t** | 文本 → 文本 | 纪要翻译、文档翻译 |
| **s2t** | 语音 → 文本 | 实时字幕、会议转写翻译、语音消息转文本 |
| **s2s** | 语音 → 语音 | 实时同传、语音消息互译 |

### 2.2 应用场景（聚焦三个）

**场景 ① 实时会议同传**（s2s + s2t 实时字幕）
- 典型产品：A1 设备 / Web 会议跨语种实时翻译
- 关键诉求：低延迟、多人/重叠说话、口音鲁棒、术语一致、语音自然度

**场景 ② 会议听记 / 纪要翻译**（s2t → t2t）
- 典型产品：钉钉 AI 听记跨语生成纪要
- 关键诉求：长会议转写、关键信息保留（Action Items / 决议）、术语一致、中英混杂处理

**场景 ⑤ 跨语种语音消息**（s2t / s2s 短音频）
- 典型产品：钉钉聊天中跨语语音消息
- 关键诉求：短语音准确性、情绪/语气保留、口音处理

### 2.3 语言对分层

**Tier 1 · 深度评测**（全维度 + 人评 + case study）
- 中 ⇄ 英
- 中 ⇄ 日
- 英 ⇄ 日

**Tier 2 · 标准评测**（核心维度 + 自动评 + 抽样人评）
- 中 ⇄ 韩、中 ⇄ 越、中 ⇄ 泰、中 ⇄ 印尼
- 英 ⇄ 德、英 ⇄ 法、英 ⇄ 西
- 英 ⇄ 阿

**Tier 3 · 能力探针**（小样本 + 仅自动指标）
- 俄、葡、土、波兰、荷兰、马来、孟加拉、乌尔都、僧伽罗等

### 2.4 特别专题维度

- **方向不对称**：同一语对的两个方向（如中→日 vs 日→中）单独评，因敬语/称呼等系统性差异
- **中英夹杂 → 单一目标语**：钉钉特色场景（"这个 deadline 我们 push 到 Q3" → 纯日文），业界 benchmark 罕见

---

## 3. 评测框架（分 2：methodology）

### 3.1 三轴正交评测

#### 轴 1 · 质量 Quality（翻得对不对、好不好）

| 维度 | 说明 |
|------|------|
| 1.1 准确性 | 语义保真度，错译/漏译/幻觉 |
| 1.2 流畅性 | 目标语自然度，语法地道度 |
| 1.3 术语一致性 | 同一会议内术语翻译稳定 |
| 1.4 关键信息保留 | 数字/日期/人名/Action Items/决议 |
| 1.5 语体/风格匹配 | 正式/口语；敬语；称呼 |
| 1.6 文化适应性 | 称谓、隐喻、本地化 |
| 1.7 韵律/情感（仅 s2s） | 语速、停顿、语气、情绪迁移 |
| 1.8 说话人辨识（仅 s2t/s2s） | 多人对话中"谁说了什么" |
| 1.9 隐私合规标签 | 数据出境、本地部署可行性（横向报告） |
| 1.10 可解释性 / 错误可定位 | 错误是否可追溯到模型/数据层 |

#### 轴 2 · 性能 Performance（快不快、贵不贵、稳不稳）

| 维度 | 说明 |
|------|------|
| 2.1 首字延迟 | 同传感知关键 |
| 2.2 端到端延迟 | 完整音频段从输入到输出 |
| 2.3 吞吐量 | 每分钟处理音频/字符量 |
| 2.4 成本 | $/分钟音频 或 $/千 token |
| 2.5 稳定性 | 长会议（1–3 小时）不退化、不崩溃 |
| 2.6 资源开销 | 自部署模型的 GPU/内存占用 |

#### 轴 3 · 鲁棒性 Robustness（乱了能不能扛）

| 维度 | 说明 |
|------|------|
| 3.1 口音/方言 | 中文带方言、印度英语、日式英语等 |
| 3.2 背景噪声 | 会议室回声、键盘声、电话音质 |
| 3.3 多说话人/重叠 | 两人同时讲、抢话、远近声场 |
| 3.4 长上下文 | 3 小时会议跨上下文一致性 |
| 3.5 中英夹杂 | 钉钉专题 |
| 3.6 领域漂移 | 技术/法务/财务/医疗等 |
| 3.7 低资源方向 | 日→泰、阿→韩等小语种交叉对 |

### 3.2 测量方法

| 方法 | 工具 / 指标 | 占比 | 适用 |
|------|-------------|------|------|
| **自动指标** | BLEU, chrF, COMET, BLEURT, BERTScore, WER, CER, MOSNet, UTMOS | 60% | 规模大、低成本 |
| **LLM 评判** | GPT-4o / Claude / Gemini 多评委集成；MQM/G-Eval 模板 | 25% | 中等规模、可给理由 |
| **人工评测** | 母语者 MQM 打分 + 专业译员错误标注；Krippendorff's α 一致性 | 15% | 质量金标 |
| **A/B 偏好** | 两两对比、Chatbot Arena 式偏好（嵌入榜单系统）| — | 用于榜单排序 |

人评 15% 重点投在 Tier 1 语言 + 中英夹杂专题 + Phase 3 论文核心实验。

### 3.3 设计原则

1. **绝对分 + 相对排序双视图**：榜单需相对，行业洞察需绝对
2. **质量 × 性能 Pareto 视图**：行业选型不是单一排名
3. **错误类型分类（MQM）**：学术论文与 case study 需结构化错误
4. **每个场景一张评测画像**：不强求所有维度通用
5. **数据 / 代码 / Prompt 全公开可复现**

---

## 4. 评测对象模型清单（分 3：targets）

### 4.1 t2t · 文本翻译

| Tier | 国际商业 | 国内商业 | 开源 |
|------|---------|---------|------|
| **A 必评** | GPT-4o, Claude Sonnet/Opus 最新, Gemini 2.x Pro, DeepL | 通义 Qwen-Max, 豆包/Doubao, 火山翻译, 百度翻译 | Qwen2.5-72B-Instruct, Llama 3.1-70B, DeepSeek-V3 |
| **B 标准** | GPT-4o-mini, Claude Haiku, Gemini Flash, Google Translate, MS Translator | 腾讯翻译君, 讯飞, 有道 | NLLB-200, Madlad-400, Qwen2.5-7B |
| **C 探针** | — | — | ChatGLM, Yi, Mistral, Mixtral |

### 4.2 s2t · 语音转写翻译

| Tier | 国际商业 | 国内商业 | 开源 |
|------|---------|---------|------|
| **A 必评** | OpenAI Whisper API, Azure Speech, Google STT, Gemini Audio | 通义听悟, 火山 RTC ASR, 讯飞, Doubao-ASR | Whisper-large-v3, SenseVoice, Qwen2-Audio |
| **B 标准** | AWS Transcribe, Speechmatics, AssemblyAI | 百度, 腾讯, 网易有道 | Paraformer, FireRedASR, FunASR |
| **C 探针** | — | — | NVIDIA Canary, Distil-Whisper, Moonshine |

两种 pipeline 必须分别评且对比：**级联**（ASR → MT 任意组合） vs **端到端**（如 Qwen2-Audio, SeamlessM4T）。

### 4.3 s2s · 语音同传/消息

| Tier | 国际商业 | 国内商业 | 开源 |
|------|---------|---------|------|
| **A 必评** | Azure Speech Translation, ElevenLabs（级联） | 阿里通义同声传译, 火山实时翻译, 讯飞同传 | SeamlessM4T v2, Qwen2-Audio + TTS |
| **B 标准** | Google Translate（音频）, AWS | 腾讯同传, 百度同传 | StreamSpeech, SimulSpeech, PaddleSpeech-S2S |
| **C 探针** | — | — | 新发布开源 s2s（动态加入） |

### 4.4 规模与扩展

- Tier A 合计约 30 个模型；加 Tier B 50–60 个
- 持续运营阶段每季度由 PI 评审是否纳入新发布模型

---

## 5. 数据策略（分 4：input）

### 5.1 公开 Benchmark 复用（~50%）

- **t2t 通用**：FLORES-200, WMT, OPUS-100, NTREX-128
- **s2t 同传/讲座**：MuST-C, IWSLT, CoVoST2, Europarl-ST
- **s2t 会议**：AMI, ICSI
- **s2t 同传中英**：BSTC, GigaST
- **中英夹杂**：SEAME, ASCEND, TalCS
- **多口音/方言**：Common Voice, AISHELL-1/3, JTubeSpeech
- **多语短句**：FLEURS, VoxPopuli

### 5.2 合成数据（~30%）

- LLM 生成多说话人商务会议剧本（多语版本配套）
- TTS（Azure / ElevenLabs / CosyVoice）转音频
- 噪声叠加做鲁棒性测试
- 5–10% 抽样人工校验

### 5.3 自建专题数据（~20%）

- 真实业务会议录音（3–5 场，每场 30–60 分钟，多说话人 + 多语）
- 关键信息密集测试集（200 条）
- 钉钉化术语集
- 真实语音消息（志愿者贡献，授权后使用）

### 5.4 六大专题测试集（核心发布物）

| 编号 | 专题 | 规模 |
|------|------|------|
| ① | 长上下文会议一致性 | 30 场 1–2 小时会议 |
| ② | 中英夹杂 → 单一目标语 | 500 条精选 |
| ③ | 业务关键信息保留 | 200 条密集数字/名字/日期 |
| ④ | 多说话人 diarization + 翻译 | 10 场多说话人会议 |
| ⑤ | 方向不对称压力测试 | 双向同内容对比 |
| ⑥ | 口音/噪声鲁棒性扫描 | 变量扫描矩阵 |

这六个数据集本身就是 B 榜单 + A 论文的核心数据贡献，独立发布到 HuggingFace。

### 5.5 规模估算

| 切片 | 数量 |
|------|------|
| Tier 1（3 对 × 3 场景，每 cell 200–500 条） | ~4500 |
| Tier 2（7 对 × 3 场景，每 cell 100–200 条） | ~4200 |
| Tier 3（10 对 × 1 场景，每 cell 30–50 条） | ~500 |
| 专题数据集 | ~2000 |
| **合计** | **~11000 条** |

### 5.6 合规与隐私（待定）

- 当前阶段不预设合规约束；进入 Phase 1 之前需补充：
  - 真实数据使用边界
  - 志愿者授权模板
  - 公开/内部数据双版本策略

---

## 6. 研究团队 Agent 架构（分 5：organization）

### 6.1 协作模式总览

```
                    ┌────────────────┐
                    │  PI 首席研究员 │
                    └────────┬───────┘
                             │ 任务派发 / 进度协调
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
   [基础设施层]         [评测引擎层]         [分析输出层]
   ② DataCurator       ⑤ MetricsEngine     ⑧ Analyst
   ③ ModelHub          ⑥ LLMJudge          ⑨ Reporter
   ④ EvalRunner        ⑦ HumanEvalCoord    ⑩ Visualizer
        │                    │                    │
        └────────────────────┼────────────────────┘
                             │
                    [专家咨询团 · dynamic spawn]
                    ⑪ ScenarioExpert × 3
                    ⑫ LinguistPanel × 3
                    ⑬ Critic（贯穿每阶段守门）
```

### 6.2 第 1 层 · 指挥协调

**① PI · Principal Investigator**
- 职责：总协调 / 项目规划 / 进度跟踪 / 决策仲裁 / 任务派发
- 工具：TaskCreate, TaskList, Agent 调用其他所有 agent
- 输出：研究日志 + 阶段总结

### 6.3 第 2 层 · 基础设施（3 个 agent）

**② DataCurator**
- 数据全生命周期：公开下载 / 合成生成 / 自建组织 / 清洗 / 版本管理
- 工具：HuggingFace datasets, OPUS, TTS API（Azure/ElevenLabs/CosyVoice）, DVC

**③ ModelHub**
- 模型统一接入：商业 API 封装 / 开源本地推理 / 版本快照 / 配额管理
- 工具：OpenAI/Anthropic/Google/阿里/火山 SDK 一层封装；vLLM/llama.cpp；Docker

**④ EvalRunner**
- 评测任务编排：N 维矩阵并行执行、断点续跑、结果落库
- 工具：Celery/Prefect, PostgreSQL/DuckDB, MLflow/W&B

### 6.4 第 3 层 · 评测引擎（3 个 agent）

**⑤ MetricsEngine**
- 自动指标：BLEU/chrF/COMET/BLEURT/BERTScore/WER/CER/MOSNet/UTMOS
- 工具：sacrebleu, unbabel-comet, bert-score, jiwer

**⑥ LLMJudge**
- 多 LLM 评委集成（GPT-4o + Claude + Gemini）+ MQM/G-Eval 模板 + 反偏置 prompt

**⑦ HumanEvalCoord**
- 人评样本抽样 / 评测界面 / 评委分配 / 一致性检验
- 工具：Label Studio / Argilla / Prolific 接口

### 6.5 第 4 层 · 分析输出（3 个 agent）

**⑧ Analyst**
- 统计分析 / Pareto 前沿 / 错误类型分布 / 跨场景趋势
- 工具：pandas/polars, scipy.stats, bootstrap

**⑨ Reporter**
- 多产出：A 论文初稿 / B 榜单更新 / C 行业洞察 / 内部周报
- 工具：LaTeX, Quarto, Markdown 模板

**⑩ Visualizer**
- 榜单网站 / 交互 Dashboard / 论文图表 / case 可视化
- 工具：Plotly/Altair, Streamlit/Gradio, Hugo/Astro

### 6.6 第 5 层 · 专家咨询团（dynamic spawn）

**⑪ ScenarioExpert × 3**
- 分别负责场景 1（同传）/ 2（听记）/ 5（语音消息）
- 维度选择、案例库、行业 SOTA 跟踪；A 论文核心章节撰写

**⑫ LinguistPanel × 3**
- 中 / 英 / 日 各一位语言学家（提示词模拟母语者 + 翻译专业训练）
- LLM Judge 异常时介入复核；为 case study 提供语言学解读

**⑬ Critic · 批评守门员**
- 独立 agent，每阶段交付前做对抗性审查：找数据泄漏、选择偏差、过度解读
- 可触发返工；权限独立于 PI

### 6.7 Agent 实现细节

- 每个 agent 是一个 markdown 文件 + YAML frontmatter，存放 `.claude/agents/`
- 每个 agent 定义：name、description、tools 白名单、系统提示词
- PI 用 `Agent` 工具调度（subagent_type 字段指定角色名）
- 长期数据落盘 `data/`，结果落 `outputs/results_raw/`，状态/任务用 TaskCreate

---

## 7. 时间线与里程碑（分 6：timeline）

执行**严格顺序**：Phase 0 → 0.5 → 1 → 2 → 3 → 持续运营。前一阶段未完成不进入下一阶段。

### 7.1 Phase 0 · 基建（2 周）

- 仓库初始化与目录结构落地
- 13 个 agent 定义文件创建
- 模型 API 接入打通（至少 4 个 t2t、3 个 s2t、2 个 s2s）
- 跑通 toy 评测（中→英 GPT-4o，FLORES 100 条）
- **交付物**：可运行的 D 雏形 + toy 报告证明流水线打通

### 7.2 Phase 0.5 · PoC（2–3 周，新增）

- 一条完整端到端验证：场景 1 + 中→英 + 3 个模型 + 全部测量方法（自动+LLM+人评 50 条）
- 验证 Reporter 产出格式
- 验证 Critic 工作流
- **交付物**：一份完整迷你报告，所有 13 角色至少触发一次

### 7.3 Phase 1 · MVP（6–8 周）

- Tier 1 语言（中⇄英、中⇄日、英⇄日）
- 场景 1（实时同传）
- 自动指标 + LLM 评委（暂不全量人评）
- Tier A 子集（每形态 5–6 个模型）
- **交付物**：第一份内部榜单 v0.1 + 技术博客

### 7.4 Phase 2 · 全管线（8–10 周）

- 引入 Tier 1 抽样人评
- 加入场景 2（听记）+ 场景 5（语音消息）
- 扩展到 Tier 2 语言 + Tier A 全模型
- 首批专题数据集（专题 ②③ 优先）发布
- **交付物**：公开榜单 v1.0（产出 B）+ 行业洞察 v1（产出 C）+ 评测平台开源初版（产出 D）

### 7.5 Phase 3 · 深度专题（8–12 周）

- 六个专题全部深挖
- Tier 3 语言探针
- 论文撰写 + Critic + LinguistPanel 同行评审
- **交付物**：学术论文初稿（产出 A，ACL/EMNLP + INTERSPEECH/ICASSP 双向投）+ 榜单 v2.0 + 完整行业报告

### 7.6 持续运营 · 季度更新

- 新模型加入（GPT-5 / Claude 5 / 国产新模型）
- 季度榜单刷新 + 短报告
- 年度综合报告

总计：v1.0 公开发布约 24–32 周（含 Phase 0.5），之后持续。

---

## 8. 产出物详细规格（分 7：deliverables）

### 8.1 产出 D · 评测平台

- 开源仓库（MIT 或 Apache 2.0）
- 模块化：data, models, eval, analysis, outputs
- 命令行接口 + 配置文件驱动
- 完整文档 + Quickstart

### 8.2 产出 A · 学术论文

- **目标会议**：ACL/EMNLP（NLP 主流）+ INTERSPEECH/ICASSP（语音方向）双向投
- **预印本**：arXiv 早发
- **核心贡献**：
  - 面向企业协作场景的评测方法学
  - 六大专题数据集
  - 中英夹杂 + 方向不对称的系统性发现
  - LLM-as-Judge 在翻译评测中的有效性边界

### 8.3 产出 B · 公开榜单

- 网站形式（静态站 + JSON API）
- 多视图：质量榜、性能榜、Pareto 视图、场景视图
- 季度更新 + 模型上新审核机制
- HuggingFace 数据集挂载

### 8.4 产出 C · 行业洞察

- 季度短报告（5–10 页）：本季模型表现速览
- 年度综合报告（30–50 页）：场景深度分析 + 选型指南
- 受众：企业 CTO/产品决策者，非技术语言
- 多语版本（中/英）

---

## 9. 项目目录结构（分 8：file organization）

```
translation_eval/
├── docs/
│   ├── superpowers/specs/     # 设计文档 + 后续阶段 spec
│   ├── reports/               # 行业洞察（产出 C）
│   ├── papers/                # 学术论文草稿（产出 A）
│   └── methodology/           # 评测方法学说明
├── data/
│   ├── public/                # FLORES / MuST-C / AMI 等镜像
│   ├── synthetic/             # LLM 合成 + TTS 数据
│   ├── curated/               # 自建专题数据
│   └── eval_sets/             # 评测样本（按 场景/语言对 组织）
├── models/
│   ├── adapters/              # 各家 API 统一适配器
│   ├── local/                 # 自部署模型配置
│   └── registry.yaml          # 模型总注册表
├── eval/
│   ├── runners/               # 评测执行器
│   ├── metrics/               # 自动指标
│   ├── judges/                # LLM 评委
│   └── human/                 # 人评工具与界面
├── analysis/
│   ├── stats/
│   └── viz/
├── outputs/
│   ├── leaderboard/           # B 榜单
│   └── results_raw/           # 评测原始结果（按 run_id）
├── .claude/
│   └── agents/                # 13 个 agent 定义文件
├── .superpowers/              # brainstorm/plans 工作目录
└── README.md
```

---

## 10. 风险与开放问题

| 风险 / 问题 | 缓解 / 处理 |
|-------------|-------------|
| 数据合规（真实数据使用、志愿者授权、双层版本） | Phase 1 开始前补充合规规范 |
| 大规模评测算力（特别是 s2s + 长会议） | Phase 0 评估 GPU 预算；优先用商业 API 替代自部署做热身 |
| 模型版本快照管理（API 模型悄然升级） | ModelHub 强制记录 API 调用时模型版本 + 时间戳 |
| 人评招募与质控（Tier 1 母语者 + 专业译员） | Phase 2 前建立稳定供应商关系 |
| LLM-as-Judge 偏置（position bias / 同源 bias） | 多评委集成 + 位置随机化 + 抽样人评对照 |
| 持续运营成本（季度更新人力） | 自动化优先；专家 dynamic spawn 减少常驻成本 |
| 学术投稿与公开发布的时序冲突 | 数据集 / 论文 / 榜单分阶段公开，避免审稿期撞车 |

---

## 11. 下一步

1. **本设计文档通过用户审阅** → 进入 Phase 0 实施
2. 用 `writing-plans` 技能写 **Phase 0 实施计划**
3. Phase 0 完成后逐阶段写下一份计划，**严格顺序执行**

---

**END · 本文档为研究项目顶层蓝图，后续每个 Phase 都有独立的实施计划文档。**
