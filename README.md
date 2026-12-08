# de-ai-tone-surgery

[![Python Unit Tests](https://github.com/xenogenesis13/de-ai-tone-surgery/actions/workflows/ci.yml/badge.svg)](https://github.com/xenogenesis13/de-ai-tone-surgery/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)

**中文文本去 AI 语气规则引擎（零依赖 Python CLI 门禁 + `pytest` 单元测试）与 Agent Skill**

市面上常见的“去 AI 味”往往只删几个表层词，却留下满篇**对话分号、解释性破折号、三连顿号排比、二分对仗壳、超 75 字单口工作汇报体**。本项目针对大模型在标点、句式与对白节奏上的深层机器指纹，提供零外部依赖的 Python 命令行扫描门禁（支持退出码校验与 `--json` 结构化报告输出）及配套 `SKILL.md` 规范。

---

## 零依赖 Python CLI 量化门禁（Python 3.8+）

```bash
# 位置参数直接扫描（支持多文件与严格模式）
python scripts/check_ai_tone.py chapters/ch01.md chapters/ch02.md --strict

# 兼容 --files 参数并输出结构化 JSON（便于接入 CI / 自动化流水线）
python scripts/check_ai_tone.py --files chapters/ch01.md --json
```

### 自动检测与精准行号定位规则
- **标点指纹门禁**：对话引号内分号 `；`（硬阈值 `0`）、叙述分号（`≤ 1`）、非打断型破折号 `——`（`0` 容忍，自动区分口语打断型）、感叹号总数（`≤ 12`）与两字塑料感叹尾音；
- **句式骨架门禁**：二分对照壳（`不是…而是` / `看似…实则` / `与其说…不如说` 等）、三连顿号排比（`≤ 1`）；
- **对白节奏与密度门禁**：单段超 75 汉字单口汇报体（`0`）、对话书面公文词（`0`）、显性明喻密度告警（`--strict` 升级为硬门禁）。

---

## 单元测试与 CI

```bash
pytest -v
```

`tests/test_check_ai_tone.py` 覆盖全部 9 类规则边界、严格模式、位置参数 / `--files` 兼容性、`--json` 输出及 CLI 退出码（`0` / `1`），并通过 GitHub Actions 在 Python 3.10 / 3.11 / 3.12 上自动回归验证。

---

## 安装作为 Agent Skill

```bash
git clone https://github.com/xenogenesis13/de-ai-tone-surgery.git ~/.gemini/config/skills/de-ai-tone-surgery
# 或 Claude Code / Codex：
git clone https://github.com/xenogenesis13/de-ai-tone-surgery.git ~/.claude/skills/de-ai-tone-surgery
```

## License

MIT License
