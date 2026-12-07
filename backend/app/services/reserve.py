"""储量评估领域服务。

在通用模块骨架之上实现储量凭据的撤回登记与补评补发：

- 撤回记录：冻结凭据事实（评估机构、数值、日期），保留评估使用历史，
  登记受影响方案的继续办理依据；已确认方案引用的事实始终保留原评估，
  在途未办方案保留经办人与申请号，仅被标记为需补评。
- 补评补发：撤回的评估可由评估机构更正并补发，生成新材料编号的新凭据；
  新凭据编号不得与任何既有材料编号冲突，重复撤回/补发不会覆盖旧材料。
- 同一申请号下的在途方案由另一个经办人返回时，可同步到同一份有效补件。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from app.services.base import BaseModuleService
from app.store import store

# 已确认（旧）方案引用凭据时固定的凭据状态：即使凭据后来被撤回，
# 已确认方案快照里仍显示当时的有效状态。
SNAPSHOT_STATUS_CONFIRMED = "已确认"
WITHDRAWN_STATUS = "已撤回"


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def snapshot_credential(reserve: dict[str, Any]) -> dict[str, Any]:
    """截取凭据事实快照，供方案在引用当时留档。"""
    return {
        "reserve_id": reserve["id"],
        "材料编号": reserve.get("材料编号"),
        "矿区编号": reserve.get("矿区编号"),
        "矿种": reserve.get("矿种"),
        "探明储量": reserve.get("探明储量"),
        "可采储量": reserve.get("可采储量"),
        "评估日期": reserve.get("评估日期"),
        "评估机构": reserve.get("评估机构"),
        "有效期": reserve.get("有效期"),
        "记录时状态": SNAPSHOT_STATUS_CONFIRMED,
    }


class ReserveService(BaseModuleService):
    MODULE = "reserve"
    ENTITY = "储量评估"
    OPERATION_TERM = "提交确认"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "材料编号", "矿区编号", "矿种", "探明储量", "可采储量",
        "评估日期", "评估机构", "有效期",
    ]
    REQUIRED_FIELDS = ["矿区编号", "矿种", "探明储量"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"提交确认": "待确认", "提交储量评估": "已确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        rows = store.rows(self.MODULE)
        material_no = str(values.get("材料编号") or "").strip()
        if not material_no:
            material_no = f"RES-MAT-{max((int(row.get('id', 0)) for row in rows), default=0) + 1:04d}"
        # 材料编号是凭据身份：任何新材料都不得占用旧材料编号，
        # 因此重复撤回后的补评不能覆盖到旧材料编号。
        if any(row.get("材料编号") == material_no for row in rows):
            return None, [f"材料编号 {material_no} 已存在，不能覆盖既有储量凭据"]
        entry, missing = super()._create_entry(values)
        if entry is None:
            return None, missing
        entry["材料编号"] = material_no
        return entry, []

    # ------------------------------------------------------------------ 撤回
    def withdraw(self, entry_id: int, reason: str | None = None,
                 operator: str | None = None) -> tuple[dict[str, Any] | None, str]:
        with store.edit(self.MODULE):
            reserve = store.find(self.MODULE, entry_id)
            if reserve is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if reserve.get("status") == WITHDRAWN_STATUS:
                return None, "该储量评估已撤回，不能重复撤回"
            if reserve.get("status") != "已确认":
                return None, "仅已确认的储量评估可以撤回"

            affected = [
                row for row in store.rows("plan")
                if any(use.get("reserve_id") == entry_id for use in row.get("reserve_usage", []))
            ]
            frozen_facts = snapshot_credential(reserve)
            affected_plans = []
            for plan in affected:
                affected_plans.append({
                    "plan_id": plan["id"],
                    "申请号": plan.get("申请号"),
                    "方案编号": plan.get("方案编号"),
                    "经办人": plan.get("经办人"),
                    "plan_status": plan.get("status"),
                    "在途": bool(plan.get("pending")),
                })

            registration = {
                "type": "撤回登记",
                "时间": now_stamp(),
                "撤回原因": reason or "评估机构更正，原凭据撤回",
                "登记人": operator or "评估人员",
                "原材料编号": reserve.get("材料编号"),
                "凭据事实快照": frozen_facts,
                "受影响方案": affected_plans,
                "处理结果": "撤回已登记，在途方案保留申请号与在途经办并等待补评",
            }
            reserve.setdefault("withdrawals", []).append(registration)
            reserve["status"] = WITHDRAWN_STATUS
            reserve["pending"] = True
            reserve["abnormal"] = True
        # 方案模块在另一个事务里更新，避免与储量事务互相嵌套。
        self._mark_plans_after_withdrawal(entry_id, operator)
        return reserve, "储量评估已撤回登记，评估使用历史与受影响方案依据已保留"

    def _mark_plans_after_withdrawal(self, reserve_id: int, operator: str | None) -> None:
        with store.edit("plan"):
            for plan in store.rows("plan"):
                if not any(use.get("reserve_id") == reserve_id
                           for use in plan.get("reserve_usage", [])):
                    continue
                plan["储量凭据失效"] = True
                if plan.get("pending"):
                    # 在途未办方案：保留在途经办与申请号，仅挂起等待补件。
                    plan["abnormal"] = True
                    plan.setdefault("reserve_usage", []).append({
                        "reserve_id": reserve_id,
                        "材料编号": next(
                            (use.get("材料编号") for use in plan.get("reserve_usage", [])
                             if use.get("reserve_id") == reserve_id),
                            None,
                        ),
                        "事件": "凭据撤回",
                        "时间": now_stamp(),
                        "登记人": operator or "评估人员",
                        "处理依据": "原评估撤回，保留在途经办与申请号，补评后按原申请号同步",
                    })
                else:
                    # 已确认旧方案：引用事实冻结，不被撤回改写。
                    plan.setdefault("reserve_usage", []).append({
                        "reserve_id": reserve_id,
                        "事件": "凭据撤回（已确认方案事实保留）",
                        "时间": now_stamp(),
                        "登记人": operator or "评估人员",
                        "处理依据": "方案确认时引用的原评估机构、数值和日期保持不变",
                    })

    # ------------------------------------------------------------------ 补评
    def reissue(self, entry_id: int, values: dict[str, Any], operator: str | None = None
                ) -> tuple[dict[str, Any] | None, str]:
        with store.edit(self.MODULE):
            source = store.find(self.MODULE, entry_id)
            if source is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if source.get("status") != WITHDRAWN_STATUS:
                return None, "仅已撤回的储量评估可以补评补发"

            material_no = str(values.get("材料编号") or "").strip()
            existing = {row.get("材料编号") for row in store.rows(self.MODULE)}
            if material_no and material_no in existing:
                return None, f"材料编号 {material_no} 已存在，补评不能覆盖旧材料编号"

            corrected = {
                field: values.get(field, source.get(field))
                for field in ("矿区编号", "矿种", "探明储量", "可采储量",
                              "评估日期", "评估机构", "有效期")
            }
            if material_no:
                corrected["材料编号"] = material_no
            new_entry, missing = self._create_entry(corrected)
            if new_entry is None:
                return None, "；".join(missing)
            new_entry["status"] = "已确认"
            new_entry["pending"] = False
            new_entry["abnormal"] = False
            new_entry["reissued_from"] = entry_id

            registration = {
                "type": "补评补发",
                "时间": now_stamp(),
                "登记人": operator or "评估人员",
                "原材料编号": source.get("材料编号"),
                "新材料编号": new_entry.get("材料编号"),
                "新凭据id": new_entry["id"],
                "处理结果": "评估机构更正并补发，新材料编号独立留档，不覆盖旧材料",
            }
            source.setdefault("reissues", []).append(registration)
            source.setdefault("withdrawals", [])  # 历史记录持久保留
            new_id = new_entry["id"]
            new_snapshot = snapshot_credential(new_entry)
        # 在途方案按同一申请号同步有效补件（跨模块事务）。
        self._sync_reissue_to_plans(entry_id, new_id, new_snapshot, operator)
        return new_entry, "补评已补发，受影响在途方案已按同一申请号同步有效补件"

    def _sync_reissue_to_plans(self, old_id: int, new_id: int,
                               new_snapshot: dict[str, Any], operator: str | None) -> None:
        with store.edit("plan"):
            for plan in store.rows("plan"):
                linked = any(use.get("reserve_id") == old_id
                             for use in plan.get("reserve_usage", []))
                if not linked or not plan.get("pending"):
                    # 已确认旧方案继续引用原评估事实，不接收补评覆盖。
                    continue
                if any(use.get("reserve_id") == new_id for use in plan.get("reserve_usage", [])):
                    continue
                plan["储量凭据失效"] = False
                plan["abnormal"] = False
                plan.setdefault("reserve_usage", []).append({
                    **new_snapshot,
                    "事件": "补评同步",
                    "时间": now_stamp(),
                    "登记人": operator or "评估人员",
                    "处理依据": "同一申请号下同步有效补件，在途经办不变",
                })

    # ------------------------------------------------------------------ 查询
    def usage_history(self, entry_id: int) -> dict[str, Any] | None:
        reserve = store.find(self.MODULE, entry_id)
        if reserve is None:
            return None
        plans = [
            {
                "plan_id": plan["id"],
                "申请号": plan.get("申请号"),
                "方案编号": plan.get("方案编号"),
                "经办人": plan.get("经办人"),
                "plan_status": plan.get("status"),
                "在途": bool(plan.get("pending")),
                "使用记录": [
                    use for use in plan.get("reserve_usage", [])
                    if use.get("reserve_id") == entry_id
                ],
            }
            for plan in store.rows("plan")
            if any(use.get("reserve_id") == entry_id
                   for use in plan.get("reserve_usage", []))
        ]
        return {
            "reserve": reserve,
            "撤回登记": reserve.get("withdrawals", []),
            "补评补发": reserve.get("reissues", []),
            "评估使用历史": plans,
        }
