#!/usr/bin/env python3
"""
通用中文文本去 AI 语气量化检测门禁 (check_ai_tone.py)
零外部依赖（Python 3.8+），支持结构化 JSON 输出与 CI 退出码门禁，检测：
1. 引号对话内分号（硬阈值 0）与叙述分号（<=1）
2. 破折号滥用（<=2，并自动区分口语打断型 vs 解释/转折型破折号）
3. 感叹号密度（<=12）与“，省心！/，搞定！”两字塑料尾音
4. 三连顿号排比（<=1）
5. 单口超长汇报段（单段引号对话纯汉字 > 75）
6. 对话内书面成语/公文词、二分对照壳、显性明喻密度
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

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


def analyze_text(text: str, name: str = "<memory>", strict: bool = False) -> Dict[str, Any]:
    lines = text.splitlines()
    hard_issues: List[str] = []
    warnings: List[str] = []

    dialogue_semicolons = []
    narration_semicolons = []
    em_dashes = []
    triple_enums = []
    long_monologues = []
    formal_hits = []
    excl_gimmicks = []
    binary_hits = []

    for lineno, line in enumerate(lines, 1):
        dialogues = DIALOGUE_RE.findall(line)
        line_without_dialogue = DIALOGUE_RE.sub("", line)

        for d in dialogues:
            if "；" in d:
                dialogue_semicolons.append({"line": lineno, "snippet": d[:50]})
            d_len = han_len(d)
            if d_len > 75:
                long_monologues.append({"line": lineno, "length": d_len, "snippet": d[:45]})
            for ban in DIALOGUE_FORMAL_BANS:
                if ban in d:
                    formal_hits.append({"line": lineno, "term": ban, "snippet": d[:50]})
            if EXCL_GIMMICK_RE.search(d):
                excl_gimmicks.append({"line": lineno, "snippet": d[-25:]})

        if "；" in line_without_dialogue:
            narration_semicolons.append({"line": lineno, "snippet": line.strip()[:50]})

        for m in re.finditer(r"——", line):
            after = line[m.end():m.end() + 2]
            is_interrupt = bool(re.match(r"^[！？?!]?”", after))
            em_dashes.append({"line": lineno, "interrupt": is_interrupt, "snippet": line.strip()[:55]})

        for m in TRIPLE_ENUM_RE.finditer(line):
            triple_enums.append({"line": lineno, "match": m.group(0)})

        for pat in BINARY_SHELLS:
            for m in re.finditer(pat, line):
                binary_hits.append({"line": lineno, "match": m.group(0)})

    total_excl = text.count("！")
    total_similes = len(SIMILE_RE.findall(text))
    total_han = han_len(text)
    non_interrupt_dashes = [x for x in em_dashes if not x["interrupt"]]
    simile_cap = max(2, total_han // 500)

    if dialogue_semicolons:
        hard_issues.append(f"对话内分号(；)={len(dialogue_semicolons)} (要求 0)")
    if len(narration_semicolons) > 1:
        hard_issues.append(f"叙述分号(；)={len(narration_semicolons)} (要求 <=1)")
    if len(em_dashes) > 2 or non_interrupt_dashes:
        hard_issues.append(
            f"破折号(——)={len(em_dashes)}，其中非打断型={len(non_interrupt_dashes)} (要求 <=2 且无解释/转折破折号)"
        )
    if total_excl > 12:
        hard_issues.append(f"感叹号(！)={total_excl} (要求 <=12)")
    if excl_gimmicks:
        hard_issues.append(f"两字感叹号抖机灵={len(excl_gimmicks)}")
    if len(triple_enums) > 1:
        hard_issues.append(f"三连顿号排比={len(triple_enums)} (要求 <=1)")
    if long_monologues:
        hard_issues.append(f"单口超75字汇报段={len(long_monologues)} (要求 0)")
    if formal_hits:
        hard_issues.append(f"对话书面成语/公文词={len(formal_hits)}")
    if binary_hits:
        hard_issues.append(f"二分对照壳={len(binary_hits)}")
    if total_similes > simile_cap:
        warnings.append(f"明喻密度偏高({total_similes}次，建议 <= {simile_cap})")

    fail_count = len(hard_issues) + (len(warnings) if strict else 0)
    return {
        "file": name,
        "total_han": total_han,
        "fail_count": fail_count,
        "hard_issues": hard_issues,
        "warnings": warnings,
        "details": {
            "dialogue_semicolons": dialogue_semicolons,
            "narration_semicolons": narration_semicolons,
            "em_dashes": em_dashes,
            "total_excl": total_excl,
            "excl_gimmicks": excl_gimmicks,
            "triple_enums": triple_enums,
            "long_monologues": long_monologues,
            "formal_hits": formal_hits,
            "binary_hits": binary_hits,
            "total_similes": total_similes,
            "simile_cap": simile_cap,
        },
    }


def print_report(res: Dict[str, Any]) -> None:
    d = res["details"]
    print(f"\n=== {res['file']} ({res['total_han']} 汉字) ===")

    if d["dialogue_semicolons"]:
        for item in d["dialogue_semicolons"]:
            print(f"  [FAIL] 对话分号 L{item['line']}: {item['snippet']}...")
    else:
        print("  [PASS] 对话内分号(；): 0")

    if len(d["narration_semicolons"]) > 1:
        for item in d["narration_semicolons"]:
            print(f"  [FAIL] 叙述分号 L{item['line']}: {item['snippet']}...")
    else:
        print(f"  [PASS] 叙述分号(；): {len(d['narration_semicolons'])}")

    non_int = [x for x in d["em_dashes"] if not x["interrupt"]]
    if len(d["em_dashes"]) > 2 or non_int:
        for item in d["em_dashes"]:
            tag = "打断" if item["interrupt"] else "解释/转折"
            print(f"  [FAIL] 破折号({tag}) L{item['line']}: {item['snippet']}...")
    else:
        print(f"  [PASS] 破折号(——): {len(d['em_dashes'])}")

    if d["total_excl"] > 12:
        print(f"  [FAIL] 感叹号过多: {d['total_excl']} (上限 12)")
    else:
        print(f"  [PASS] 感叹号(！): {d['total_excl']}")

    for item in d["excl_gimmicks"]:
        print(f"  [FAIL] 塑料感叹尾音 L{item['line']}: ...{item['snippet']}")

    if len(d["triple_enums"]) > 1:
        for item in d["triple_enums"]:
            print(f"  [FAIL] 三连顿号 L{item['line']}: {item['match']}")
    else:
        print(f"  [PASS] 三连顿号排比: {len(d['triple_enums'])}")

    if d["long_monologues"]:
        for item in d["long_monologues"]:
            print(f"  [FAIL] 单口长汇报({item['length']}字) L{item['line']}: {item['snippet']}...")
    else:
        print("  [PASS] 单口超75字汇报段: 0")

    if d["formal_hits"]:
        for item in d["formal_hits"]:
            print(f"  [FAIL] 对话书面词「{item['term']}」L{item['line']}: {item['snippet']}...")
    else:
        print("  [PASS] 对话书面成语/公文词: 0")

    if d["binary_hits"]:
        for item in d["binary_hits"]:
            print(f"  [FAIL] 二分对照壳 L{item['line']}: {item['match']}")
    else:
        print("  [PASS] 二分对照壳: 0")

    if d["total_similes"] > d["simile_cap"]:
        print(f"  [WARN] 显性明喻(像…/仿佛/宛如): {d['total_similes']} (建议 <= {d['simile_cap']})")
    else:
        print(f"  [PASS] 显性明喻密度: {d['total_similes']} (建议 <= {d['simile_cap']})")


def audit_file(path: Path, strict: bool, emit_json: bool = False) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    res = analyze_text(text, name=path.name, strict=strict)
    if not emit_json:
        print_report(res)
    return res


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="中文文本去 AI 语气量化检测脚本（零依赖 CLI 门禁）")
    parser.add_argument("paths", nargs="*", help="待检测文本文件路径（支持位置参数）")
    parser.add_argument("--files", nargs="+", default=[], help="待检测文本文件路径（兼容 --files 参数）")
    parser.add_argument("--strict", action="store_true", help="严格模式：将明喻密度告警也计入失败退出码")
    parser.add_argument("--json", dest="emit_json", action="store_true", help="以结构化 JSON 格式输出扫描结果")
    args = parser.parse_args(argv)

    targets = list(args.paths) + list(args.files)
    if not targets:
        parser.error("请至少提供一个待检测文件路径（位置参数或 --files）。")

    reports = [audit_file(Path(f), args.strict, emit_json=args.emit_json) for f in targets]
    total_fail = sum(r["fail_count"] for r in reports)

    if args.emit_json:
        print(json.dumps({"total_fail": total_fail, "reports": reports}, ensure_ascii=False, indent=2))
    else:
        print(f"\n>>> AI 语气硬缺陷汇总: {total_fail}")

    return 1 if total_fail > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
