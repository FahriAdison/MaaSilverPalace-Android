"""Offline unit tests for MaaSilverPalace-Android (zero ADB, zero network)."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

HAS_CV_AND_MAA = all(importlib.util.find_spec(m) is not None for m in ("numpy", "cv2", "maa"))


class TestPurePythonModules(unittest.TestCase):
    def test_safety_redlines_and_event_blocklist(self) -> None:
        from agent.safety import is_blocked_event_tab, is_redline_text

        self.assertIsNotNone(is_redline_text(["Tambahkan Waktu Luang"]))
        self.assertIsNotNone(is_redline_text(["Beli Jon's Pizza"]))
        self.assertIsNotNone(is_blocked_event_tab(["Merengkuh Gemintang"]))
        self.assertIsNotNone(is_blocked_event_tab(["Debut Rekan"]))
        self.assertIsNone(is_blocked_event_tab(["Deduksi 14 Hari"]))

    def test_verify_repo_roi_walker(self) -> None:
        from scripts.verify_repo import _walk_rois

        node = {"recognition": {"type": "And", "param": {"all_of": [{"recognition": {"param": {"roi": [10, 20, 30, 40]}}}]}}}
        hits = _walk_rois(node, "test")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][1], [10, 20, 30, 40])


@unittest.skipUnless(HAS_CV_AND_MAA, "numpy/cv2/maa tidak tersedia pada interpreter ini")
class TestCvAndMaaDependentModules(unittest.TestCase):
    def test_config_example_loads_auto_stage(self) -> None:
        from agent.config import load_config

        cfg = load_config(PROJECT_ROOT / "config.example.json")
        self.assertEqual(cfg.coffee_stage, 0)
        self.assertTrue(cfg.mask_uid)
        self.assertTrue(cfg.save_report_json)
        self.assertNotIn("farm", cfg.enabled_tasks)
        self.assertNotIn("coffee", cfg.enabled_tasks)

    def test_report_formatter_includes_guards_and_metrics(self) -> None:
        from agent.report import format_run_summary

        class _FakeResult:
            name = "gambit"
            ok = True
            elapsed_s = 17.8
            message = "succeeded"
            error_shot = None
            nodes_hit = ["SP_Refill_Cancel"]

        summary = format_run_summary(
            [_FakeResult()],
            {"waktu_luang": "87/300", "gambit_summary": "mode=advisor", "explore_summary": "klaim 2 (Felix 20%, UMI Branch Quarter 20%)"},
            total_elapsed_s=17.8,
        )
        self.assertIn("RefillCancelGuard", summary)
        self.assertIn("Eksplorasi Kota (milestone)", summary)
        self.assertIn("87/300", summary)

    def test_gambit_poker_evaluator(self) -> None:
        from agent.gambit import evaluate_best_hand

        self.assertEqual(evaluate_best_hand(["AS", "KS", "QS", "JS", "10S", "2D"])[0], "Straight Flush")
        self.assertEqual(evaluate_best_hand(["KH", "KD", "KC", "4S", "4H"])[0], "Full House")
        self.assertEqual(evaluate_best_hand(["2H", "5H", "8H", "JH", "KH", "3C"])[0], "Flush")
        self.assertEqual(evaluate_best_hand(["AS", "2D", "3C", "4H", "5S"])[0], "Straight")
        self.assertEqual(evaluate_best_hand(["9S", "9D", "4C", "4H", "2S"])[0], "Two Pair")

    def test_privacy_mask_is_non_mutating(self) -> None:
        import numpy as np
        from agent.privacy import mask_uid_region

        raw = np.full((720, 1280, 3), 255, dtype=np.uint8)
        masked = mask_uid_region(raw, enabled=True)
        self.assertEqual(masked[700, 100].tolist(), [0, 0, 0])
        self.assertEqual(raw[700, 100].tolist(), [255, 255, 255])

    def test_coffeehouse_and_farming_parsers(self) -> None:
        from agent.coffeehouse import parse_cost, parse_free_time
        from agent.farming import parse_vitality, pick_claim_multiplier, plan_stage_budgets, resolve_tier_start
        from agent.tasks import find_ready_roam_milestone, parse_stamina_text
        import numpy as np

        self.assertEqual(parse_free_time(["86/300"]), (86, 300))
        self.assertEqual(parse_free_time(["861300"]), (86, 300))
        self.assertEqual(parse_cost(["Biaya 9"]), 9)
        self.assertEqual(plan_stage_budgets("both", 240), [("Combat Training", 120), ("Motive Analysis", 120)])
        self.assertEqual(pick_claim_multiplier(60, 120), 2)
        self.assertEqual(pick_claim_multiplier(30, 120), 1)
        self.assertEqual(pick_claim_multiplier(60, 45), 1)
        self.assertEqual(resolve_tier_start("auto", [1, 2, 3]), 3)
        self.assertEqual(parse_vitality(["240/240"]), 240)
        self.assertEqual(parse_stamina_text("180/240"), (180, 240))
        self.assertIsNone(find_ready_roam_milestone(np.zeros((720, 1280, 3), dtype=np.uint8)))

    def test_inspect_screen_roi_stats(self) -> None:
        import numpy as np
        from tools.inspect_screen import parse_roi, roi_color_stats

        roi = parse_roi("10,20,40,30")
        self.assertEqual(roi, (10, 20, 40, 30))
        # BGR solid blue (255, 0, 0)
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        img[20:50, 10:50] = (255, 0, 0)
        stats = roi_color_stats(img, roi)
        self.assertEqual(stats["B"]["mean"], 255.0)
        self.assertEqual(stats["R"]["mean"], 0.0)
        self.assertEqual(stats["V"]["max"], 255.0)
        with self.assertRaises(ValueError):
            roi_color_stats(img, (90, 90, 20, 20))

    def test_burst_capture_diff_rois(self) -> None:
        import numpy as np
        from tools.burst_capture import compute_diff_rois

        f0 = np.zeros((120, 160, 3), dtype=np.uint8)
        f1 = f0.copy()
        f1[30:60, 50:90] = (255, 255, 255)
        f2 = f1.copy()
        res = compute_diff_rois([f0, f1, f2], threshold=20, min_area=25)
        self.assertEqual(res["peak_pair"], [0, 1])
        self.assertEqual(res["union_roi"], [50, 30, 40, 30])
        self.assertGreater(res["total_changed_pct"], 0.0)

    def test_explore_milestone_state_and_badge_detection(self) -> None:
        import cv2
        import numpy as np
        from agent.explore import (
            BADGE_TEMPLATE_PATH,
            MILESTONE_CY,
            classify_milestone_state,
            find_ready_milestone_centers,
            find_ready_subarea_slots,
        )

        # Synthetic detail frame: 20% bright white (ready), 40% blue-gray dim (claimed), 60%/80% dark (locked)
        det = np.zeros((720, 1280, 3), dtype=np.uint8)
        det[MILESTONE_CY - 16 : MILESTONE_CY + 16, 204 - 16 : 204 + 16] = (240, 240, 240)
        det[MILESTONE_CY - 20 : MILESTONE_CY + 20, 328 - 20 : 328 + 20] = (65, 50, 30)  # high S, low p90 -> claimed
        det[MILESTONE_CY - 20 : MILESTONE_CY + 20, 452 - 20 : 452 + 20] = (90, 80, 70)  # mid p90, low S -> locked
        self.assertEqual(classify_milestone_state(det, 204), "ready")
        self.assertEqual(classify_milestone_state(det, 328), "claimed")
        self.assertEqual(classify_milestone_state(det, 452), "locked")
        ready = find_ready_milestone_centers(det)
        self.assertEqual(ready, [("20%", 204, MILESTONE_CY)])

        # Synthetic overview frame with real explore_gift_badge.png pasted onto slot (col=1, row=0) only
        tmpl = cv2.imread(str(BADGE_TEMPLATE_PATH), cv2.IMREAD_COLOR)
        self.assertIsNotNone(tmpl)
        ov = np.full((720, 1280, 3), 235, dtype=np.uint8)  # bright sky everywhere (tests sky immunity!)
        th, tw = tmpl.shape[:2]
        ov[102 : 102 + th, 931 : 931 + tw] = tmpl
        slots = find_ready_subarea_slots(ov, tmpl)
        self.assertEqual(len(slots), 1)
        self.assertEqual((slots[0][0], slots[0][1]), (1, 0))
        self.assertGreaterEqual(slots[0][2], 0.68)

        # Plain bright sky without badge produces 0 hits
        empty_sky = np.full((720, 1280, 3), 235, dtype=np.uint8)
        self.assertEqual(find_ready_subarea_slots(empty_sky, tmpl), [])

    def test_recovery_v2_order_and_back_arrow_template(self) -> None:
        import json
        import cv2

        common = json.loads((PROJECT_ROOT / "assets" / "resource" / "pipeline" / "common.json").read_text(encoding="utf-8"))
        nxt = common["SP_ReturnToHome_Loop"]["next"]
        i_peng = nxt.index("[JumpBack]SP_Pengumuman_Close")
        i_filt = nxt.index("[JumpBack]SP_MapFilter_Close")
        i_back = nxt.index("[JumpBack]SP_BackArrow_Close")
        i_home = nxt.index("[JumpBack]SP_ReturnWorld_HomeIcon")
        self.assertLess(i_peng, i_home)
        self.assertLess(i_filt, i_home)
        self.assertLess(i_back, i_home)
        arrow = cv2.imread(str(PROJECT_ROOT / "assets" / "resource" / "image" / "ui_back_arrow.png"), cv2.IMREAD_COLOR)
        self.assertIsNotNone(arrow)

    def test_partner_kado_block_and_red_dot_detection(self) -> None:
        import cv2
        import numpy as np
        from agent.partner import AVATAR_SLOT_Y, find_imbalan_reward_dots, find_red_dot_avatars, is_forbidden_partner_tap

        # Hard-block Kado coordinates & label
        self.assertTrue(is_forbidden_partner_tap(715, 100))
        self.assertTrue(is_forbidden_partner_tap(200, 300, "Beri Kado"))
        self.assertFalse(is_forbidden_partner_tap(96, 225, "Imbalan"))

        # Circular red dot on slot 1 (y=232) detected; elongated red hair bar rejected
        img = np.zeros((720, 1280, 3), dtype=np.uint8)
        cv2.circle(img, (1210, AVATAR_SLOT_Y[1] - 24), 6, (20, 20, 240), thickness=-1)
        cv2.rectangle(img, (1200, AVATAR_SLOT_Y[2] - 42), (1232, AVATAR_SLOT_Y[2] - 35), (20, 20, 240), thickness=-1)
        hits = find_red_dot_avatars(img)
        self.assertEqual([h[0] for h in hits], [1])

        # Imbalan reward red dot inside x=360..620, y=165..620 returns offset icon center
        cv2.circle(img, (410, 205), 5, (15, 15, 240), thickness=-1)
        rt = find_imbalan_reward_dots(img)
        self.assertEqual(rt, [(388, 227)])

    def test_progress_parsers(self) -> None:
        from agent.progress import parse_brainstorm, parse_business_dev, parse_stage_plan

        self.assertEqual(parse_stage_plan(["Fase 1", "Kegiatan Diselesaikan", "5/7", "100", "20000"]), "Fase 1 5/7 (+100 Crystal)")
        self.assertIn("Hilbert's Hotel", parse_business_dev(["Pengembangan Bisnis", "Hilbert's Hotel", "Package Locator"]))
        br = parse_brainstorm(["Brainstorm", "14hr 19i", "121", "*1Z130", "Hipotesis 10"])
        self.assertIn("14hr19j", br)
        self.assertIn("0/21,12/30", br)
        self.assertIn("Hipotesis 10", br)

    def test_revelation_hud_hard_block_and_pipeline_clicks(self) -> None:
        import json
        from agent.safety import SAFE_OVERWORLD_SHORTCUTS, is_forbidden_hud_tap

        # Hard-block rejects Revelation icon center (909, 44) & margins
        self.assertTrue(is_forbidden_hud_tap(909, 44))
        self.assertTrue(is_forbidden_hud_tap(920, 44))
        self.assertTrue(is_forbidden_hud_tap(880, 10))
        # All whitelisted Overworld shortcuts remain allowed
        for name, (sx, sy) in SAFE_OVERWORLD_SHORTCUTS.items():
            self.assertFalse(is_forbidden_hud_tap(sx, sy), f"shortcut {name} salah terblokir")

        # Audit all Overworld-anchored Click targets in pipelines against Revelation zone
        for pf in sorted((PROJECT_ROOT / "assets" / "resource" / "pipeline").glob("*.json")):
            data = json.loads(pf.read_text(encoding="utf-8"))
            for nname, body in data.items():
                reco = body.get("recognition", {})
                if reco.get("type") == "TemplateMatch" and reco.get("param", {}).get("template") == "hud_attack_core.png":
                    tgt = body.get("action", {}).get("param", {}).get("target")
                    if isinstance(tgt, list) and len(tgt) == 4:
                        cx, cy = tgt[0] + tgt[2] // 2, tgt[1] + tgt[3] // 2
                        self.assertFalse(is_forbidden_hud_tap(cx, cy), f"{pf.name}:{nname} klik zona Revelation ({cx},{cy})")

    def test_audit_equestrian_dot_and_pola_counter(self) -> None:
        import cv2
        import numpy as np
        from agent.audit import count_pola_ten_crystal_rows, has_equestrian_red_dot

        blank = np.zeros((720, 1280, 3), dtype=np.uint8)
        self.assertFalse(has_equestrian_red_dot(blank))
        cv2.circle(blank, (310, 214), 6, (15, 15, 240), thickness=-1)
        self.assertTrue(has_equestrian_red_dot(blank))

        items = [
            ([1025, 200, 25, 20], "10"),
            ([1025, 206, 25, 20], "10"),  # duplicate close y ignored
            ([1025, 290, 25, 20], "10"),
            ([1025, 380, 25, 20], "1O"),  # OCR O fallback
            ([1025, 470, 25, 20], "10"),
            ([1025, 560, 25, 20], "10"),
        ]
        self.assertEqual(count_pola_ten_crystal_rows(items), 5)

    def test_redline_table_and_safe_event_tabs(self) -> None:
        from agent.safety import is_redline_text, is_safe_event_tab
        from scripts.verify_repo import REQUIRED_REDLINE_LABELS

        for lbl in REQUIRED_REDLINE_LABELS:
            self.assertIsNotNone(is_redline_text([lbl]), f"label redline tidak tertangkap: {lbl}")
        self.assertTrue(is_safe_event_tab("Deduksi 14 Hari"))
        self.assertFalse(is_safe_event_tab("Deduksi 14 Hari Revelation"))
        self.assertFalse(is_safe_event_tab("Merengkuh Gemintang"))
        self.assertFalse(is_safe_event_tab("Event Tidak Dikenal"))

    def test_partner_dismiss_overlay_fail_closed_and_safe_click(self) -> None:
        import numpy as np
        from agent.logger import RunLogger
        from agent.partner import PartnerSafeCheckAction

        class _FakeJob:
            def __init__(self, img=None):
                self._img = img
            def wait(self):
                return self
            def get(self):
                return self._img

        class _FakeCtrl:
            def __init__(self, img):
                self.img = img
                self.clicks = []
            def post_screencap(self):
                return _FakeJob(self.img)
            def post_click(self, x, y):
                self.clicks.append((x, y))
                return _FakeJob()

        class _FakeItem:
            def __init__(self, text):
                self.box = [400, 300, 100, 30]
                self.text = text

        class _FakeDetail:
            def __init__(self, texts):
                self.all_results = [_FakeItem(t) for t in texts]

        class _FakeCtx:
            def __init__(self, texts):
                self.texts = texts
            def run_recognition(self, _name, _img, _param):
                return _FakeDetail(self.texts)

        action = PartnerSafeCheckAction(RunLogger())
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)

        # 1. Unknown modal -> fail-closed, 0 clicks
        ctrl1 = _FakeCtrl(frame)
        self.assertFalse(action._dismiss_overlay(ctrl1, _FakeCtx(["Dialog Misterius"])))
        self.assertEqual(ctrl1.clicks, [])

        # 2. Modal containing redline/Kado -> fail-closed, 0 clicks
        ctrl2 = _FakeCtrl(frame)
        self.assertFalse(action._dismiss_overlay(ctrl2, _FakeCtx(["Diperoleh", "Beri Kado"])))
        self.assertEqual(ctrl2.clicks, [])

        # 3. Clean reward overlay -> clicks (640, 600) once via _safe_click
        ctrl3 = _FakeCtrl(frame)
        self.assertTrue(action._dismiss_overlay(ctrl3, _FakeCtx(["Diperoleh", "Tekan area kosong untuk menutup."])))
        self.assertEqual(ctrl3.clicks, [(640, 600)])

    def test_refill_cancel_matrix_and_read_reco_unknown(self) -> None:
        import numpy as np
        from agent.logger import RunLogger
        from agent.tasks import FreeTimeReadReco, StaminaReadReco
        from scripts.verify_repo import check_refill_matrix

        ok, msg = check_refill_matrix()
        self.assertTrue(ok, msg)

        class _Argv:
            image = np.zeros((720, 1280, 3), dtype=np.uint8)

        class _EmptyCtx:
            def run_recognition(self, _n, _i, _p):
                return type("D", (), {"all_results": []})()

        metrics: dict[str, str] = {}
        sr = StaminaReadReco(RunLogger(), metrics).analyze(_EmptyCtx(), _Argv())
        fr = FreeTimeReadReco(RunLogger(), metrics).analyze(_EmptyCtx(), _Argv())
        self.assertEqual(sr.detail["status"], "unknown")
        self.assertEqual(fr.detail["status"], "unknown")
        self.assertEqual(metrics["vitality"], "unknown")
        self.assertEqual(metrics["waktu_luang"], "unknown")

    def test_coffee_and_farming_anti_false_success(self) -> None:
        import numpy as np
        from agent.coffeehouse import CoffeeConfig, CoffeeSessionLoopAction
        from agent.farming import DAILY_TRIAL_VITALITY_ROI, FarmAjangUjiAction
        from agent.logger import RunLogger

        # DAILY_TRIAL_VITALITY_ROI stops strictly left of '+' (~1033)
        self.assertLessEqual(DAILY_TRIAL_VITALITY_ROI[0] + DAILY_TRIAL_VITALITY_ROI[2], 1030)

        class _Job:
            def __init__(self, img=None):
                self._img = img
                self.succeeded = img is not None
            def wait(self):
                return self
            def get(self):
                return self._img

        class _Ctrl:
            def __init__(self, img):
                self.img = img
            def post_screencap(self):
                return _Job(self.img)
            def post_click(self, _x, _y):
                return _Job(self.img)

        class _Ctx:
            def __init__(self, texts, ctrl=None):
                self.texts = texts
                self.tasker = type("T", (), {"controller": ctrl})()
            def run_recognition(self, _n, _i, _p):
                items = [type("I", (), {"box": [80, 80, 40, 20], "score": 0.9, "text": t})() for t in self.texts]
                return type("D", (), {"all_results": items, "best_result": items[0] if items else None})()

        bright_lobby = np.full((720, 1280, 3), 200, dtype=np.uint8)
        ctrl = _Ctrl(bright_lobby)
        # Cost OCR failure -> fail-closed (no assumed 4/6 fallback!)
        act = CoffeeSessionLoopAction(RunLogger(), CoffeeConfig(stage=1, max_runs=1, skip_reward=True))
        ok_start, _ft, cost = act._select_stage(_Ctx(["80/300"], ctrl), ctrl)
        self.assertFalse(ok_start)
        self.assertEqual(cost, 0)

        # Even with skip_reward=True, free_time < cost must refuse start
        act2 = CoffeeSessionLoopAction(RunLogger(), CoffeeConfig(stage=1, max_runs=1, skip_reward=True))
        ok2, ft2, cost2 = act2._select_stage(_Ctx(["3/300", "Biaya 9"], ctrl), ctrl)
        self.assertFalse(ok2)
        self.assertEqual((ft2, cost2), (3, 9))

        # Farm unreadable Vitality returns False (not silent True)
        farm = FarmAjangUjiAction(RunLogger(), metrics={})
        self.assertFalse(farm.run(_Ctx([], ctrl), None))
        self.assertEqual(farm.metrics["vitality"], "unknown")

    def test_audit_progress_gambit_config_and_cli_overrides(self) -> None:
        import json
        import tempfile
        from pathlib import Path
        from agent.audit import count_pola_ten_crystal_rows
        from agent.config import load_config
        from agent.gambit import evaluate_best_hand_checked
        from agent.progress import parse_stage_plan

        # audit: accepts '10 Crystal', rejects '100'
        self.assertEqual(
            count_pola_ten_crystal_rows([([1010, 200, 60, 20], "10 Crystal"), ([1010, 290, 40, 20], "100")]),
            1,
        )
        # progress: no false-positive '+100 Crystal' from 1000 / 100% / 50/100 / 100hr
        self.assertNotIn("Crystal", parse_stage_plan(["Fase 1", "5/7", "1000", "100%", "50/100", "100hr"]))
        self.assertIn("(+100 Crystal)", parse_stage_plan(["Fase 1", "5/7", "100", "20000"]))
        # gambit confidence gate
        self.assertEqual(evaluate_best_hand_checked(["AS", "KS"], [0.99, 0.40]), ("unknown", []))
        self.assertEqual(evaluate_best_hand_checked(["BAD"]), ("unknown", []))
        self.assertEqual(evaluate_best_hand_checked(["AS", "KS"], [0.95, 0.96])[0], "High Card")

        # config parsing for partner/progress/audit + default coffee_stage=0
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cfg.json"
            p.write_text(
                json.dumps({
                    "no_launch": True,
                    "coffee": {"skip_reward": True},
                    "partner": {"max_avatars": 3, "check_outing": False},
                    "progress": {"enabled": True},
                    "audit": {"enabled": True},
                }),
                encoding="utf-8",
            )
            cfg = load_config(p)
            self.assertEqual(cfg.coffee_stage, 0)
            self.assertEqual(cfg.partner_max_avatars, 3)
            self.assertFalse(cfg.partner_check_outing)
            self.assertTrue(cfg.progress_enabled)
            self.assertTrue(cfg.audit_enabled)

        # CLI BooleanOptionalAction override: --no-no-launch / --no-coffee-skip-reward
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("--no-launch", action=argparse.BooleanOptionalAction, default=None)
        ap.add_argument("--coffee-skip-reward", action=argparse.BooleanOptionalAction, default=None)
        ns = ap.parse_args(["--no-no-launch", "--no-coffee-skip-reward"])
        self.assertIs(ns.no_launch, False)
        self.assertIs(ns.coffee_skip_reward, False)


if __name__ == "__main__":
    unittest.main()
