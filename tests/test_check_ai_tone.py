import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_ai_tone.py"
sys.path.insert(0, str(ROOT / "scripts"))

import check_ai_tone as cat  # noqa: E402


class TestCheckAiTone(unittest.TestCase):
    def test_clean_human_passage_passes(self):
        text = (
            "天擦黑的时候，老周把门闩插上，顺手吹灭了油灯。\n"
            "“明天赶早走？”阿青坐在门槛上问。\n"
            "“不等天亮就动身。”老周点点头，把包袱往墙根靠了靠。\n"
        )
        res = cat.analyze_text(text, strict=True)
        self.assertEqual(res["fail_count"], 0)
        self.assertEqual(res["hard_issues"], [])
        self.assertEqual(res["warnings"], [])

    def test_dialogue_semicolon_zero_tolerance(self):
        text = "“先去北口打听；再去西市买米。”他压低声音说。"
        res = cat.analyze_text(text)
        self.assertEqual(res["fail_count"], 1)
        self.assertEqual(len(res["details"]["dialogue_semicolons"]), 1)

    def test_narration_semicolon_threshold(self):
        one_semi = "雨越下越大；街上的灯陆续灭了。"
        two_semi = "雨越下越大；街上的灯灭了。\n风吹得窗纸直响；屋里冷得发抖。"
        self.assertEqual(cat.analyze_text(one_semi)["fail_count"], 0)
        self.assertEqual(cat.analyze_text(two_semi)["fail_count"], 1)

    def test_interrupt_dash_allowed_but_explanatory_dash_rejected(self):
        interrupt = "“别过去，前面有——”他话音未落，门外就响了。"
        explanatory = "这只铜锁——也就是他爹留下的旧物——已经锈死了。"
        self.assertEqual(cat.analyze_text(interrupt)["fail_count"], 0)
        self.assertGreaterEqual(cat.analyze_text(explanatory)["fail_count"], 1)

    def test_binary_shell_and_formal_dialogue_detected(self):
        text = "这不是巧合，而是早有预谋。\n“毋庸置疑，我们不能轻举妄动。”"
        res = cat.analyze_text(text)
        self.assertEqual(len(res["details"]["binary_hits"]), 1)
        self.assertEqual(len(res["details"]["formal_hits"]), 2)
        self.assertEqual(res["fail_count"], 2)

    def test_long_monologue_and_excl_gimmick_detected(self):
        long_speech = "“" + "这件事我从头到尾都查清楚了现在把每一步细节都汇报给你听" * 4 + "”"
        gimmick = "“把账本烧了，省心！”"
        self.assertEqual(len(cat.analyze_text(long_speech)["details"]["long_monologues"]), 1)
        self.assertEqual(len(cat.analyze_text(gimmick)["details"]["excl_gimmicks"]), 1)

    def test_triple_enumeration_limit(self):
        text = "桌上摆着茶杯、酒壶、筷子。\n柜里塞满棉袄、草鞋、雨笠。"
        res = cat.analyze_text(text)
        self.assertEqual(len(res["details"]["triple_enums"]), 2)
        self.assertEqual(res["fail_count"], 1)

    def test_strict_mode_treats_simile_warning_as_failure(self):
        text = "他像石头一样站着，脸仿佛白纸，眼宛如寒星。"
        non_strict = cat.analyze_text(text, strict=False)
        strict = cat.analyze_text(text, strict=True)
        self.assertEqual(non_strict["fail_count"], 0)
        self.assertEqual(len(non_strict["warnings"]), 1)
        self.assertEqual(strict["fail_count"], 1)

    def test_cli_positional_and_json_output(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            clean_file = tmp_path / "clean.md"
            clean_file.write_text("“走吧。”他推开门。\n", encoding="utf-8")
            proc_ok = subprocess.run(
                [sys.executable, str(SCRIPT), str(clean_file), "--json"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc_ok.returncode, 0)
            payload = json.loads(proc_ok.stdout)
            self.assertEqual(payload["total_fail"], 0)

            bad_file = tmp_path / "bad.md"
            bad_file.write_text("“毋庸置疑；这不对。”\n", encoding="utf-8")
            proc_fail = subprocess.run(
                [sys.executable, str(SCRIPT), "--files", str(bad_file), "--json"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc_fail.returncode, 1)
            payload_fail = json.loads(proc_fail.stdout)
            self.assertGreaterEqual(payload_fail["total_fail"], 2)


if __name__ == "__main__":
    unittest.main()
