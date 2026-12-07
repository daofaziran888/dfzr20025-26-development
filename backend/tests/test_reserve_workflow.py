"""储量评估撤回/补评与开采方案续办工作流的持久化契约测试。

覆盖需求要点：
1. 撤回登记保留评估使用历史与受影响方案的继续办理依据；
2. 审批接口重新进入旧记录时显示当时已使用的储量凭据；
3. 撤回与补评结果持久保存，另一经办人可凭同一申请号同步有效补件；
4. 已确认旧方案保留原评估机构、数值和日期；
5. 在途未办方案保留在途经办与申请号；
6. 重复撤回不能让新评估覆盖旧材料编号；
7. 续办读取评估使用历史决定原材料可用或需补评，并保存实际审批决定。
"""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.services import service_for
from app.services.plan import (
    DECISION_CONTINUE,
    DECISION_SUPPLEMENTED,
    DECISION_WAIT,
)
from app.store import store


class ReserveWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.db_path = Path(self.temp) / "workbench.sqlite3"
        self.enterContext(patch.dict(os.environ, {"WORKBENCH_DB": str(self.db_path)}))
        store.reset_for_runtime()
        self.reserve = service_for("reserve")
        self.plan = service_for("plan")

    # -- 工具 -------------------------------------------------------------
    def create_reserve(self, material_no: str | None = None, **overrides):
        values = {
            "矿区编号": "ZONE-TEST", "矿种": "测试矿",
            "探明储量": "100万吨", "可采储量": "60万吨",
            "评估日期": "2026-01-01", "评估机构": "原评估机构",
            "有效期": "2026-01-01至2031-01-01",
        }
        if material_no:
            values["材料编号"] = material_no
        values.update(overrides)
        entry, missing = self.reserve.create_entry(values)
        self.assertFalse(missing, missing)
        # 登记后确认，成为可被方案引用、可被撤回的有效凭据。
        entry, _ = self.reserve.run_action(entry["id"], "提交储量评估")
        self.assertEqual(entry["status"], "已确认")
        return entry

    def create_plan(self, application_no: str | None = None, handler: str = "经办人甲",
                    **overrides):
        values = {
            "矿区编号": "ZONE-TEST", "方案编号": f"PLAN-T-{application_no or 'X'}",
            "开采方式": "地下开采", "经办人": handler,
        }
        if application_no:
            values["申请号"] = application_no
        values.update(overrides)
        entry, missing = self.plan.create_entry(values)
        self.assertFalse(missing, missing)
        return entry

    # -- 1. 撤回登记保留使用历史与办理依据 --------------------------------
    def test_withdraw_keeps_usage_history_and_basis(self):
        reserve = self.create_reserve(material_no="MAT-A")
        plan = self.create_plan(application_no="APP-1", handler="经办人甲")
        entry, msg = self.plan.link_reserve(plan["id"], reserve["id"], handler="经办人甲")
        self.assertIsNotNone(entry, msg)
        self.assertEqual(entry["申请号"], "APP-1")

        withdrawn, msg = self.reserve.withdraw(reserve["id"], reason="机构数据更正",
                                               operator="评估员钱")
        self.assertIsNotNone(withdrawn, msg)
        self.assertEqual(withdrawn["status"], "已撤回")

        registration = withdrawn["withdrawals"][-1]
        self.assertEqual(registration["type"], "撤回登记")
        self.assertEqual(registration["原材料编号"], "MAT-A")
        # 撤回登记中保留凭据事实与受影响方案的继续办理依据。
        self.assertEqual(registration["凭据事实快照"]["评估机构"], "原评估机构")
        self.assertEqual(registration["凭据事实快照"]["探明储量"], "100万吨")
        affected = registration["受影响方案"][0]
        self.assertEqual(affected["申请号"], "APP-1")
        self.assertEqual(affected["经办人"], "经办人甲")
        self.assertTrue(affected["在途"])

        history = self.reserve.usage_history(reserve["id"])
        self.assertEqual(history["评估使用历史"][0]["申请号"], "APP-1")
        self.assertTrue(
            any(u["事件"].startswith("凭据撤回") for u in
                history["评估使用历史"][0]["使用记录"])
        )

    # -- 2. 重新进入旧记录显示当时已使用的凭据 ----------------------------
    def test_credentials_view_shows_snapshot_used_at_the_time(self):
        reserve = self.create_reserve(material_no="MAT-B")
        plan = self.create_plan(application_no="APP-2")
        self.plan.link_reserve(plan["id"], reserve["id"])
        # 方案确认后，再撤回凭据：旧方案看到的仍是确认当时的事实。
        self.plan.run_action(plan["id"], "提交开采方案")
        self.reserve.withdraw(reserve["id"])

        view = self.plan.credentials(plan["id"])
        self.assertFalse(view["在途"])
        used = view["已使用储量凭据"][0]
        self.assertEqual(used["材料编号"], "MAT-B")
        self.assertEqual(used["记录时状态"], "已确认")
        self.assertEqual(used["评估机构"], "原评估机构")
        # 当前凭据已撤回，但旧方案的快照事实不变。
        self.assertEqual(used["凭据当前状态"], "已撤回")

    # -- 3. 撤回与补评持久保存，同申请号由另一经办人同步补件 --------------
    def test_reissue_persists_and_syncs_by_application_number(self):
        reserve = self.create_reserve(material_no="MAT-C")
        plan = self.create_plan(application_no="APP-3", handler="经办人甲")
        self.plan.link_reserve(plan["id"], reserve["id"], handler="经办人甲")
        self.reserve.withdraw(reserve["id"])

        # 另一经办人返回同一未办方案：申请号不变、在途经办可换人。
        waiting, _ = self.plan.renew_decision(plan["id"], handler="经办人乙")
        self.assertEqual(waiting["经办人"], "经办人乙")
        self.assertEqual(waiting["申请号"], "APP-3")
        self.assertEqual(waiting["审批决定"][-1]["决定"], DECISION_WAIT)

        # 评估机构更正并补发评估（在经办人乙续办期间发生）。
        new_entry, msg = self.reserve.reissue(
            reserve["id"],
            {"评估机构": "更正后机构", "探明储量": "110万吨", "评估日期": "2026-06-01"},
            operator="评估员孙",
        )
        self.assertIsNotNone(new_entry, msg)
        self.assertNotEqual(new_entry["材料编号"], "MAT-C")
        self.assertEqual(new_entry["status"], "已确认")

        # 持久化：重新从存储读取，撤回登记与补评记录仍在。
        reloaded = self.reserve.get_entry(reserve["id"])
        self.assertEqual(reloaded["status"], "已撤回")
        self.assertEqual(reloaded["withdrawals"][-1]["type"], "撤回登记")
        self.assertEqual(reloaded["reissues"][-1]["新凭据id"], new_entry["id"])

        # 同申请号在途方案已同步有效补件，且在途经办保持为经办人乙。
        plan_row = self.plan.get_entry(plan["id"])
        self.assertFalse(plan_row["储量凭据失效"])
        self.assertEqual(plan_row["经办人"], "经办人乙")
        self.assertEqual(plan_row["申请号"], "APP-3")
        self.assertTrue(any(u.get("事件") == "补评同步" and
                            u.get("reserve_id") == new_entry["id"]
                            for u in plan_row["reserve_usage"]))

        decided, _ = self.plan.renew_decision(plan["id"], handler="经办人乙")
        self.assertEqual(decided["审批决定"][-1]["决定"], DECISION_SUPPLEMENTED)

    # -- 4. 已确认旧方案保留原评估机构、数值和日期 ------------------------
    def test_confirmed_plan_keeps_original_facts_after_reissue(self):
        reserve = self.create_reserve(material_no="MAT-D")
        plan = self.create_plan(application_no="APP-4")
        self.plan.link_reserve(plan["id"], reserve["id"])
        self.plan.run_action(plan["id"], "提交开采方案")

        self.reserve.withdraw(reserve["id"])
        new_entry, _ = self.reserve.reissue(
            reserve["id"],
            {"评估机构": "更正后机构", "探明储量": "999万吨", "评估日期": "2027-01-01"},
        )

        view = self.plan.credentials(plan["id"])
        used = view["已使用储量凭据"][0]
        self.assertEqual(used["评估机构"], "原评估机构")
        self.assertEqual(used["探明储量"], "100万吨")
        self.assertEqual(used["评估日期"], "2026-01-01")
        # 补评不应进入已确认旧方案的使用历史。
        self.assertFalse(
            any(u.get("reserve_id") == new_entry["id"] for u in view["已使用储量凭据"])
        )

    # -- 5. 在途方案撤回后保留在途经办与申请号 ----------------------------
    def test_pending_plan_keeps_handler_and_application_number(self):
        reserve = self.create_reserve(material_no="MAT-E")
        plan = self.create_plan(application_no="APP-5", handler="在途经办人")
        self.plan.link_reserve(plan["id"], reserve["id"])
        self.reserve.withdraw(reserve["id"])

        row = self.plan.get_entry(plan["id"])
        self.assertTrue(row["pending"])
        self.assertEqual(row["申请号"], "APP-5")
        self.assertEqual(row["经办人"], "在途经办人")
        self.assertTrue(row["储量凭据失效"])

    # -- 6. 重复撤回与材料编号保护 ----------------------------------------
    def test_repeat_withdraw_and_material_number_protection(self):
        reserve = self.create_reserve(material_no="MAT-F")
        self.reserve.withdraw(reserve["id"])
        again, msg = self.reserve.withdraw(reserve["id"])
        self.assertIsNone(again)
        self.assertIn("不能重复撤回", msg)

        # 补评不得复用任何既有材料编号。
        blocked, msg = self.reserve.reissue(
            reserve["id"], {"材料编号": "MAT-F", "探明储量": "120万吨"})
        self.assertIsNone(blocked)
        self.assertIn("不能覆盖旧材料编号", msg)

        new_entry, msg = self.reserve.reissue(
            reserve["id"], {"材料编号": "MAT-F-2", "探明储量": "120万吨"})
        self.assertIsNotNone(new_entry, msg)
        self.assertEqual(new_entry["材料编号"], "MAT-F-2")
        # 旧材料仍独立留档，未被新评估覆盖。
        old = self.reserve.get_entry(reserve["id"])
        self.assertEqual(old["材料编号"], "MAT-F")
        self.assertEqual(old["status"], "已撤回")

        # 通用登记入口同样拒绝重复材料编号。
        dup, missing = self.reserve.create_entry(
            {"矿区编号": "Z", "矿种": "m", "探明储量": "1", "材料编号": "MAT-F-2"})
        self.assertIsNone(dup)
        self.assertTrue(missing)

    # -- 7. 续办读取使用历史并持久保存审批决定 ----------------------------
    def test_renewal_uses_history_and_persists_decisions(self):
        reserve = self.create_reserve(material_no="MAT-G")
        plan = self.create_plan(application_no="APP-6")
        # 未挂接任何凭据：续办结论应为等待补件。
        none_plan, _ = self.plan.renew_decision(plan["id"])
        self.assertEqual(none_plan["审批决定"][-1]["决定"], DECISION_WAIT)

        self.plan.link_reserve(plan["id"], reserve["id"])
        ok_plan, _ = self.plan.renew_decision(plan["id"])
        self.assertEqual(ok_plan["审批决定"][-1]["决定"], DECISION_CONTINUE)

        # 与历史不符的决定必须被拒绝，实际决定以历史判断为准并落库。
        bad, msg = self.plan.renew_decision(plan["id"], decision=DECISION_SUPPLEMENTED)
        self.assertIsNone(bad)
        self.assertIn("与评估使用历史不符", msg)

        self.reserve.withdraw(reserve["id"])
        wait_plan, _ = self.plan.renew_decision(plan["id"])
        self.assertEqual(wait_plan["审批决定"][-1]["决定"], DECISION_WAIT)

        self.reserve.reissue(reserve["id"], {"探明储量": "130万吨"})
        final, _ = self.plan.renew_decision(plan["id"])
        self.assertEqual(final["审批决定"][-1]["决定"], DECISION_SUPPLEMENTED)
        # 实际作出的决定全部持久留档；与历史不符的那次被拒绝、未落库。
        self.assertEqual(
            [d["决定"] for d in final["审批决定"]],
            [DECISION_WAIT, DECISION_CONTINUE, DECISION_WAIT, DECISION_SUPPLEMENTED],
        )

    # -- 8. 通用动作入口对储量撤回同样走撤回登记 --------------------------
    def test_generic_action_route_uses_withdrawal_registration(self):
        from app.routers.resource import run_action
        from app.schemas import ActionPayload

        reserve = self.create_reserve(material_no="MAT-H")
        plan = self.create_plan(application_no="APP-7")
        self.plan.link_reserve(plan["id"], reserve["id"])

        result = run_action("reserve", reserve["id"],
                            ActionPayload(action="撤回记录", remark="路由层撤回"))
        self.assertTrue(result.ok)
        self.assertEqual(result.entry["status"], "已撤回")
        # 经通用动作入口撤回同样留下撤回登记和受影响方案依据。
        self.assertEqual(result.entry["withdrawals"][-1]["撤回原因"], "路由层撤回")
        affected_plan = self.plan.get_entry(plan["id"])
        self.assertTrue(affected_plan["储量凭据失效"])
        self.assertEqual(affected_plan["申请号"], "APP-7")

    def test_application_number_uniqueness_and_auto_generation(self):
        plan_a = self.create_plan(application_no="APP-DUP")
        clash, missing = self.plan.create_entry(
            {"矿区编号": "Z", "方案编号": "P2", "开采方式": "x", "申请号": "APP-DUP"})
        self.assertIsNone(clash)
        self.assertTrue(missing)

        auto, missing = self.plan.create_entry(
            {"矿区编号": "Z", "方案编号": "P3", "开采方式": "x"})
        self.assertFalse(missing, missing)
        self.assertTrue(auto["申请号"].startswith("APP-P"))

        # 挂接时也不能占用其他方案的申请号。
        reserve = self.create_reserve(material_no="MAT-I")
        refused, msg = self.plan.link_reserve(
            auto["id"], reserve["id"], application_no="APP-DUP")
        self.assertIsNone(refused)
        self.assertIn("已属于方案", msg)
        # 原方案申请号未被改动。
        self.assertEqual(self.plan.get_entry(auto["id"])["申请号"], auto["申请号"])

    def test_link_rejects_inactive_reserve_and_duplicate_link(self):
        reserve = self.create_reserve(material_no="MAT-J")
        plan = self.create_plan(application_no="APP-8")
        ok, msg = self.plan.link_reserve(plan["id"], reserve["id"])
        self.assertIsNotNone(ok, msg)
        dup, msg = self.plan.link_reserve(plan["id"], reserve["id"])
        self.assertIsNone(dup)
        self.assertIn("不能重复挂接", msg)

        self.reserve.withdraw(reserve["id"])
        other = self.create_plan(application_no="APP-9")
        refused, msg = self.plan.link_reserve(other["id"], reserve["id"])
        self.assertIsNone(refused)
        self.assertIn("不是有效", msg)


if __name__ == "__main__":
    unittest.main()
