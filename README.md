# de-ai-tone-surgery

**中文小说去 AI 语气与活人对白手术技能（Agent Skill）+ 零依赖 Python 量化检测门禁**

市面上常见的“去 AI 味”往往只删了“瞳孔骤缩、倒吸凉气”几个表层词，却留下满篇**对话分号、解释性破折号、三连顿号排比、二分对仗壳、80 字单口工作汇报体**。本技能直击大模型在标点、句式与对白节奏上的底层机器指纹，并提供开箱即用的 Python 自动化量化门禁脚本。

---

## 核心手术规则（四刀切净深层 AI 味）

1. **标点指纹硬手术**：对话引号内分号 `；` 严格清零；非打断用途的长破折号 `——` 全章 `≤ 2`；感叹号脱水并封杀 `, 省心！` / `, 搞定！` 等塑料尾音。
2. **句式骨架手术**：打碎 `不是…而是`、`看似…实则`、`与其说…不如说` 等二分对仗壳，封杀三连顿号排比（`A、B、C`）与格言口诀收尾。
3. **对白活人手术**：禁止角色单段念超 75 字“满分汇报稿”，强制拆成有来有回的交谈回合；按身份锁死词汇库，禁止外勤/糙汉吐书面成语（`何必兴师动众` / `毋庸置疑` / `不言而喻` 等）。
4. **断尾求生手术**：逐段裁切段尾替读者总结意义、拔高氛围的旁白说教句，控制明喻密度并清理感知滤镜词。

---

## 零依赖 Python 量化扫描脚本（Python 3.8+）

```bash
python scripts/check_ai_tone.py chapters/ch01.md chapters/ch02.md --strict
```

自动检测并定位行号：
- 引号内分号（硬阈值 `0`）与叙述分号（`≤ 1`）
- 非打断破折号 `——`（`≤ 2`）
- 感叹号总数（`≤ 12`）与两字抖机灵收尾
- 三连顿号排比（`≤ 1`）
- 单段超 75 汉字单口汇报体（`0`）
- 对话内书面成语/公文词与二分对照壳（`0`）

---

## 安装作为 Agent Skill

```bash
git clone https://github.com/xenogenesis13/de-ai-tone-surgery.git ~/.gemini/config/skills/de-ai-tone-surgery
# 或 Claude Code / Codex：
git clone https://github.com/xenogenesis13/de-ai-tone-surgery.git ~/.claude/skills/de-ai-tone-surgery
```

## License

MIT License
