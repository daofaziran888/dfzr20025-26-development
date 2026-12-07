"""储量评估撤回/补评与开采方案续办的专用工作流接口。

这些接口在通用资源路由之外承载带业务规则的动作，保证撤回登记、补评补发、
同申请号补件同步与审批决定都持久落库。
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas import (
    ActionResult,
    LinkReservePayload,
    ReissuePayload,
    RenewDecisionPayload,
    WithdrawPayload,
)
from app.services import service_for

router = APIRouter(prefix="/api/reserve-workflow", tags=["储量凭据工作流"])


def _require(module: str):
    service = service_for(module)
    if service is None:
        raise HTTPException(status_code=404, detail=f"未知业务模块：{module}")
    return service


@router.post("/reserves/{reserve_id}/withdraw", response_model=ActionResult)
def withdraw_reserve(reserve_id: int, payload: WithdrawPayload) -> ActionResult:
    service = _require("reserve")
    entry, message = service.withdraw(
        reserve_id, reason=payload.reason, operator=payload.operator)
    if entry is None:
        raise HTTPException(status_code=409, detail=message)
    return ActionResult(ok=True, message=message, entry=entry)


@router.post("/reserves/{reserve_id}/reissue", response_model=ActionResult)
def reissue_reserve(reserve_id: int, payload: ReissuePayload) -> ActionResult:
    service = _require("reserve")
    entry, message = service.reissue(reserve_id, payload.values, operator=payload.operator)
    if entry is None:
        raise HTTPException(status_code=409, detail=message)
    return ActionResult(ok=True, message=message, entry=entry)


@router.get("/reserves/{reserve_id}/usage")
def reserve_usage(reserve_id: int) -> dict:
    service = _require("reserve")
    result = service.usage_history(reserve_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"储量评估 {reserve_id} 不存在或已归档")
    return result


@router.post("/plans/{plan_id}/link-reserve", response_model=ActionResult)
def link_plan_reserve(plan_id: int, payload: LinkReservePayload) -> ActionResult:
    service = _require("plan")
    entry, message = service.link_reserve(
        plan_id, payload.reserve_id,
        application_no=payload.application_no, handler=payload.handler)
    if entry is None:
        raise HTTPException(status_code=409, detail=message)
    return ActionResult(ok=True, message=message, entry=entry)


@router.post("/plans/{plan_id}/renew-decision", response_model=ActionResult)
def renew_plan(plan_id: int, payload: RenewDecisionPayload) -> ActionResult:
    service = _require("plan")
    entry, message = service.renew_decision(
        plan_id, decision=payload.decision, handler=payload.handler)
    if entry is None:
        raise HTTPException(status_code=409, detail=message)
    return ActionResult(ok=True, message=message, entry=entry)


@router.get("/plans/{plan_id}/credentials")
def plan_credentials(plan_id: int) -> dict:
    service = _require("plan")
    result = service.credentials(plan_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"开采方案 {plan_id} 不存在或已归档")
    return result
