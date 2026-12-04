#!/usr/bin/env python3
"""
通用中文小说去 AI 语气量化检测门禁 (check_ai_tone.py)
配合 de-ai-tone-surgery (SKILL.md) 使用，扫描：
1. 引号对话内分号（0容忍）与全章叙述分号（<=1）
2. 破折号滥用（<=2，并标出疑似解释/转折破折号）
3. 感叹号密度（<=12）与“，省心！/，多清静！”两字抖机灵收尾
4. 三连顿号排比（<=1）
5. 单口超长汇报段（单段引号对话纯汉字 > 75）
6. 对话内书面成语/公文词、二分对照壳、高频“像……似的”比喻密度
"""

import argparse
import re
import sys
from pathlib import Path

DIALOGUE_FORMAL_BANS = [
    "何必兴师动众", "兴师动众", "毋庸置疑", "不言而喻", "显而易见",
    "轻举妄动", "迫在眉睫", "言下之意", "换言之", "归根结底",
    "众所周知", "总而言之", "不可否认", "某种意义上", "恰恰相反",
    "依我之见", "正如你所说", "无异于",
]

BINARY_SHELLS = [
    r"不是[^，。！？\n]{1,16}，而是",
    r"看似[^，。！？\n]{1,16}，实则",
    r"与其说[^，。！？\n]{1,16}，不如说",
    r"不仅[^，。！？\n]{1,16}，而且",
    r"不仅[^，。！？\n]{1,16}，更",
]

EXCL_GIMMICK_RE = re.compile(r"[，,]\s*(?:省心|清静|多清静|痛快|搞定|完事|省事|稳妥|利索|轻松|干脆|齐活)！$")
TRIPLE_ENUM_RE = re.compile(r"[\u4e00-\u9fff]{1,6}、[\u4e00-\u9fff]{1,6}、[\u4e00-\u9fff]{1,6}")
DIALOGUE_RE = re.compile(r"“([^”]+)”")
SIMILE_RE = re.compile(r"(?:像是?|仿佛|宛如)[\u4e00-\u9fff]{2,16}")


def han_len(s: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", s))


def audit_file(path: Path, strict: bool) -> int:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    hard_issues = []
    warnings = []

    dialogue_semicolons = []
    narration_semicolons = []
    em_dashes = []
    triple_enums = []
    long_monologues = []
    formal_hits = []
    excl_gimmicks = []
    binary_hits = []

    for lineno, line in enumerate(lines, 1):
        # Extract dialogues on this line
        dialogues = DIALOGUE_RE.findall(line)
        line_without_dialogue = DIALOGUE_RE.sub("", line)

        for d in dialogues:
            if "；" in d:
                dialogue_semicolons.append((lineno, d[:50]))
            if han_len(d) > 75:
                long_monologues.append((lineno, han_len(d), d[:45]))
            for ban in DIALOGUE_FORMAL_BANS:
                if ban in d:
                    formal_hits.append((lineno, ban, d[:50]))
            if EXCL_GIMMICK_RE.search(d):
                excl_gimmicks.append((lineno, d[-25:]))

        if "；" in line_without_dialogue:
            narration_semicolons.append((lineno, line.strip()[:50]))

        for m in re.finditer(r"——", line):
            # Interruption typically ends with ——！” or ——？” or ——”
            after = line[m.end():m.end() + 2]
            is_interrupt = bool(re.match(r"^[！？?!]?”", after))
            em_dashes.append((lineno, is_interrupt, line.strip()[:55]))

        for m in TRIPLE_ENUM_RE.finditer(line):
            triple_enums.append((lineno, m.group(0)))

        for pat in BINARY_SHELLS:
            for m in re.finditer(pat, line):
                binary_hits.append((lineno, m.group(0)))

    total_excl = text.count("！")
    total_similes = len(SIMILE_RE.findall(text))
    total_han = han_len(text)
    non_interrupt_dashes = [x for x in em_dashes if not x[1]]

    print(f"\n=== {path.name} ({total_han} 汉字) ===")

    if dialogue_semicolons:
        hard_issues.append(f"对话内分号(；)={len(dialogue_semicolons)} (要求 0)")
        for ln, snippet in dialogue_semicolons:
            print(f"  [FAIL] 对话分号 L{ln}: {snippet}...")
    else:
        print("  [PASS] 对话内分号(；): 0")

    if len(narration_semicolons) > 1:
        hard_issues.append(f"叙述分号(；)={len(narration_semicolons)} (要求 <=1)")
        for ln, snippet in narration_semicolons:
            print(f"  [FAIL] 叙述分号 L{ln}: {snippet}...")
    else:
        print(f"  [PASS] 叙述分号(；): {len(narration_semicolons)}")

    if len(em_dashes) > 2 or non_interrupt_dashes:
        hard_issues.append(f"破折号(——)={len(em_dashes)}，其中非打断型={len(non_interrupt_dashes)} (要求 <=2 且无解释/转折破折号)")
        for ln, is_int, snippet in em_dashes:
            tag = "打断" if is_int else "解释/转折"
            print(f"  [FAIL] 破折号({tag}) L{ln}: {snippet}...")
    else:
        print(f"  [PASS] 破折号(——): {len(em_dashes)}")

    if total_excl > 12:
        hard_issues.append(f"感叹号(！)={total_excl} (要求 <=12)")
        print(f"  [FAIL] 感叹号过多: {total_excl} (上限 12)")
    else:
        print(f"  [PASS] 感叹号(！): {total_excl}")

    if excl_gimmicks:
        hard_issues.append(f"两字感叹号抖机灵={len(excl_gimmicks)}")
        for ln, snippet in excl_gimmicks:
            print(f"  [FAIL] 塑料感叹尾音 L{ln}: ...{snippet}")

    if len(triple_enums) > 1:
        hard_issues.append(f"三连顿号排比={len(triple_enums)} (要求 <=1)")
        for ln, grp in triple_enums:
            print(f"  [FAIL] 三连顿号 L{ln}: {grp}")
    else:
        print(f"  [PASS] 三连顿号排比: {len(triple_enums)}")

    if long_monologues:
        hard_issues.append(f"单口超75字汇报段={len(long_monologues)} (要求 0)")
        for ln, length, snippet in long_monologues:
            print(f"  [FAIL] 单口长汇报({length}字) L{ln}: {snippet}...")
    else:
        print("  [PASS] 单口超75字汇报段: 0")

    if formal_hits:
        hard_issues.append(f"对话书面成语/公文词={len(formal_hits)}")
        for ln, ban, snippet in formal_hits:
            print(f"  [FAIL] 对话书面词「{ban}」L{ln}: {snippet}...")
    else:
        print("  [PASS] 对话书面成语/公文词: 0")

    if binary_hits:
        hard_issues.append(f"二分对照壳={len(binary_hits)}")
        for ln, grp in binary_hits:
            print(f"  [FAIL] 二分对照壳 L{ln}: {grp}")
    else:
        print("  [PASS] 二分对照壳: 0")

    simile_cap = max(2, total_han // 500)
    if total_similes > simile_cap:
        warnings.append(f"明喻密度偏高({total_similes}次，建议 <= {simile_cap})")
        print(f"  [WARN] 显性明喻(像…一样/似的/般): {total_similes} (建议 <= {simile_cap})")
    else:
        print(f"  [PASS] 显性明喻密度: {total_similes} (建议 <= {simile_cap})")

    return len(hard_issues) + (len(warnings) if strict else 0)


def main():
    parser = argparse.ArgumentParser(description="中文小说去 AI 语气量化检测脚本")
    parser.add_argument("--files", nargs="+", required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    total_fail = 0
    for f in args.files:
        total_fail += audit_file(Path(f), args.strict)

    print(f"\n>>> AI 语气硬缺陷汇总: {total_fail}")
    sys.exit(1 if total_fail > 0 else 0)


if __name__ == "__main__":
    main()
