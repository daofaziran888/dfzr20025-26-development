"""开采方案领域服务。

方案以「申请号」串起在途经办：多个经办人可在同一申请号下续办同一件未办方案，
并共享同一份储量补件。续办时读取评估使用历史，判断原材料仍可用还是需要补评，
并把实际作出的审批决定持久保存。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.services.reserve import now_stamp, snapshot_credential
from app.store import store

# 续办审批决定。
DECISION_CONTINUE = "原材料仍可用，准予继续办理"
DECISION_SUPPLEMENTED = "补评有效，凭新材料继续办理"
DECISION_WAIT = "原储量凭据已撤回，待补评后继续办理"


class PlanService(BaseModuleService):
    MODULE = "plan"
    ENTITY = "开采方案"
    OPERATION_TERM = "提交确认"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "矿区编号", "申请号", "方案编号", "开采方式", "设计产能", "设计年限",
        "编制单位", "审核状态", "经办人",
    ]
    REQUIRED_FIELDS = ["矿区编号", "方案编号", "开采方式"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"提交确认": "待确认", "提交开采方案": "已确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        rows = store.rows(self.MODULE)
        application_no = str(values.get("申请号") or "").strip()
        if application_no and any(row.get("申请号") == application_no for row in rows):
            return None, [f"申请号 {application_no} 已被其他方案占用"]
        entry, missing = super()._create_entry(values)
        if entry is None:
            return None, missing
        # 申请号是在途续办与补件同步的锚点，登记即持久保存。
        entry["申请号"] = application_no or f"APP-P{entry['id']:04d}"
        entry["经办人"] = values.get("经办人")
        entry["reserve_usage"] = []
        entry["审批决定"] = []
        entry["储量凭据失效"] = False
        return entry, []

    def link_reserve(self, plan_id: int, reserve_id: int, *,
                     application_no: str | None = None,
                     handler: str | None = None) -> tuple[dict[str, Any] | None, str]:
        """把储量凭据挂到方案上，记录评估使用历史与申请号、在途经办。"""
        with store.edit("plan"):
            plan = store.find(self.MODULE, plan_id)
            if plan is None:
                return None, f"{self.ENTITY} {plan_id} 不存在或已归档"
            if not plan.get("pending"):
                return None, "方案已确认，不能再改挂储量凭据"
            reserve = store.find("reserve", reserve_id)
            if reserve is None:
                return None, f"储量评估 {reserve_id} 不存在或已归档"
            if reserve.get("status") != "已确认":
                return None, "该储量凭据不是有效（已确认）状态，不能作为方案依据"
            if any(use.get("reserve_id") == reserve_id
                   for use in plan.get("reserve_usage", [])):
                return None, "该储量凭据已在本方案的使用历史中，不能重复挂接"

            requested = str(application_no or "").strip()
            if requested:
                clash = next(
                    (row for row in store.rows(self.MODULE)
                     if row["id"] != plan_id and row.get("申请号") == requested),
                    None,
                )
                if clash is not None:
                    return None, f"申请号 {requested} 已属于方案 {clash['id']}"
                plan["申请号"] = requested
            if handler:
                plan["经办人"] = handler
            plan.setdefault("reserve_usage", []).append({
                **snapshot_credential(reserve),
                "事件": "挂接使用",
                "时间": now_stamp(),
                "经办人": plan.get("经办人"),
                "申请号": plan.get("申请号"),
            })
            return plan, "储量凭据已挂接，申请号与在途经办已记录"

    def renew_decision(self, plan_id: int, *, decision: str | None = None,
                       handler: str | None = None
                       ) -> tuple[dict[str, Any] | None, str]:
        """续办：读取评估使用历史决定原材料是否可用，并持久保存审批决定。"""
        with store.edit(self.MODULE):
            plan = store.find(self.MODULE, plan_id)
            if plan is None:
                return None, f"{self.ENTITY} {plan_id} 不存在或已归档"
            if not plan.get("pending"):
                return None, "方案已确认，续办请走凭据留档查询而非重新决定"
            if handler:
                # 另一个经办人返回同一未办方案：在途经办可换人，申请号保持不变。
                plan["经办人"] = handler

            history = plan.get("reserve_usage", [])
            latest = None
            for use in history:
                reserve = store.find("reserve", use.get("reserve_id"))
                if reserve is not None:
                    latest = reserve
            if latest is None:
                expected = DECISION_WAIT
                basis = "方案尚无储量凭据使用记录"
            elif latest.get("status") == "已确认":
                if any(use.get("事件") == "补评同步" for use in history):
                    expected = DECISION_SUPPLEMENTED
                    basis = f"原凭据撤回后已补评，新材料编号 {latest.get('材料编号')} 有效"
                else:
                    expected = DECISION_CONTINUE
                    basis = f"原材料 {latest.get('材料编号')} 仍为有效凭据"
            else:
                expected = DECISION_WAIT
                basis = f"原材料 {latest.get('材料编号')} 已撤回，尚未同步补评"

            if decision and decision != expected:
                return None, f"实际决定与评估使用历史不符，应为：{expected}"
            record = {
                "时间": now_stamp(),
                "经办人": plan.get("经办人"),
                "申请号": plan.get("申请号"),
                "决定": expected,
                "依据": basis,
            }
            plan.setdefault("审批决定", []).append(record)
            return plan, f"审批决定已保存：{expected}"

    def credentials(self, plan_id: int) -> dict[str, Any] | None:
        """审批接口重新进入旧记录时，返回当时已使用的储量凭据与决定留档。"""
        plan = store.find(self.MODULE, plan_id)
        if plan is None:
            return None
        used = []
        for use in plan.get("reserve_usage", []):
            reserve = store.find("reserve", use.get("reserve_id"))
            current_status = reserve.get("status") if reserve else "凭据已归档"
            used.append({
                **use,
                "凭据当前状态": current_status,
            })
        return {
            "plan_id": plan_id,
            "申请号": plan.get("申请号"),
            "方案编号": plan.get("方案编号"),
            "经办人": plan.get("经办人"),
            "plan_status": plan.get("status"),
            "在途": bool(plan.get("pending")),
            "储量凭据失效": bool(plan.get("储量凭据失效")),
            "已使用储量凭据": used,
            "审批决定留档": plan.get("审批决定", []),
        }
