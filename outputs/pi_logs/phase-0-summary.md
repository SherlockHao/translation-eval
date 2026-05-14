# Phase 0 · 基建 阶段总结

**完成日期**：2026-05-14
**实际耗时**：在单会话内通过 9 个分组（Group 1–9）完成 Tasks 1–23 + Task 25。Task 24（实际跑 toy 评测）等用户提供 OPENAI_API_KEY 后执行。

## 已交付

- [x] 仓库初始化（git + 目录结构 + Python 工程，使用 uv 管理依赖）
- [x] 13 个 agent 定义文件（5 层架构：指挥/基础设施/评测引擎/分析输出/专家咨询）
- [x] 9 个模型适配器
  - t2t (4)：OpenAI GPT-4o, Anthropic Claude, Google Gemini, DeepL
  - s2t (3)：Whisper API+GPT 级联, Azure Speech Translation, Google STT+Gemini 级联
  - s2s (2)：Azure Speech Translation 端到端, Cascaded (Whisper+GPT+Azure TTS)
- [x] FLORES 数据加载器
- [x] 自动指标（BLEU/chrF/WER/CER）
- [x] DuckDB 结果存储（自动建表）
- [x] 评测执行器（单线程，per-sample 故障隔离）
- [x] Toy 评测脚本（中→英 GPT-4o FLORES 100 条）
- [ ] **Toy 评测实际执行**（Task 24 - 等用户提供 OPENAI_API_KEY 后跑）

## 测试覆盖

44 个单元测试全部通过；`env -i` 干净环境下也全部通过（无隐藏 env 依赖，autouse fixture 注入 dummy keys 让 SDK 客户端 `__init__` 凭证校验通过）。

## Toy 评测结果

待 Task 24 执行后填写。脚本路径：`scripts/run_toy_eval.py`。

## 已知遗留 / 下阶段处理

- **数据合规审查**：按用户指示在 Phase 0 推迟，进入 Phase 1 前需要补
- **国内厂商适配器**（通义/豆包/火山/百度/讯飞）：Phase 1 加
- **开源模型本地推理框架**：Phase 1 加（vLLM / llama.cpp）
- **集成测试**：所有适配器测试均 mock SDK；无实际 API 集成测试。Phase 1 应该加 nightly 集成测试（gated by API keys 是否在环境中）
- **MQM 评分 / LLM-as-Judge**：Phase 1+
- **人评工具链**：Phase 2
- 详细 Phase 1 计划见 spec 第 7 章

## 风险跟踪（评审中发现，已记录）

1. Empty `Path()` sentinel issue —— 已通过 Group 7 修复 (`S2SResult.audio_path: Path | None`)
2. `**_kwargs` 在 `CascadedS2S` 中 —— 已通过 Group 7 修复（删除）
3. JSON 序列化遇 Path 崩 —— 已通过 Group 8 修复 (`json.dumps(..., default=str)`)
4. ResultStore 不自动建表 —— 已通过 Group 8 修复 (`__init__` 调用 `create_schema`)
5. BLEU 短句返 0 —— 已通过 Group 8 修复 (`use_effective_order=True`)
6. SDK 客户端 eager construction 让测试需 env vars —— 已通过 Group 5 修复 (`conftest.py` autouse fixture)
7. registry.yaml 与 CascadedS2S 签名不匹配 —— 已通过 Group 4 修复
8. 项目布局让 scripts 无法 import models —— 已通过 Group 2 修复 (hatchling packages 列表)

## 进入 Phase 0.5 准备

Phase 0.5 PoC 要求：完整端到端 —— 场景 1（实时同传）+ 中→英 + 3 个模型 + 全部测量方法（自动 + LLM + 人评 50 条）+ 触发所有 13 角色至少一次。

**前置**：Task 24 必须先跑通。

下一步：用 `writing-plans` 写 Phase 0.5 实施计划。

## Git 提交历史（Phase 0 全部）

运行 `git log --oneline` 获取完整列表。本阶段共 31 个 commit（不含本次一致性修复）。

## 致谢

研究范围与方法：用户（钉钉 AI 听记 + A1 产品方向）
顶层设计与计划：协作生成（spec + plan markdown）
实现执行：subagent-driven development（每组：implementer + spec review + code-quality review + 必要修复）
