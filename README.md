# translation_eval

AI 翻译能力评测研究项目。面向企业协作（钉钉式）场景，覆盖 t2t / s2t / s2s 三种形态，中英日为核心 + 多语言扩展。

## 设计文档

- 顶层设计：[docs/superpowers/specs/2026-05-13-translation-eval-research-design.md](docs/superpowers/specs/2026-05-13-translation-eval-research-design.md)
- 实施计划（按 Phase）：[docs/superpowers/plans/](docs/superpowers/plans/)

> **注**：项目处于 Phase 0 启动阶段，以下步骤将在 Phase 0 完成后可用。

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
