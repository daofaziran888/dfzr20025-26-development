from pydantic import BaseModel, ConfigDict, Field


class Intake(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class ZoneInput(Intake):
    '登记矿区基本信息与许可证。'
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='矿区名称',
        min_length=1,
    )
    field_3: str = Field(
        alias='矿种',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='矿区面积',
        default=None,
    )
    field_5: str | None = Field(
        alias='所在地区',
        default=None,
    )
    field_6: str | None = Field(
        alias='许可证号',
        default=None,
    )
    field_7: str | None = Field(
        alias='负责人',
        default=None,
    )


class ReserveInput(Intake):
    '管理各矿区的储量评估报告。'
    field_0: str | None = Field(
        alias='材料编号',
        default=None,
    )
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='矿种',
        min_length=1,
    )
    field_3: str = Field(
        alias='探明储量',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='可采储量',
        default=None,
    )
    field_5: str | None = Field(
        alias='评估日期',
        default=None,
    )
    field_6: str | None = Field(
        alias='评估机构',
        default=None,
    )
    field_7: str | None = Field(
        alias='有效期',
        default=None,
    )


class PlanInput(Intake):
    '登记审核各矿区开采设计方案。'
    field_0: str | None = Field(
        alias='申请号',
        default=None,
    )
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='方案编号',
        min_length=1,
    )
    field_3: str = Field(
        alias='开采方式',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='设计产能',
        default=None,
    )
    field_5: str | None = Field(
        alias='设计年限',
        default=None,
    )
    field_6: str | None = Field(
        alias='编制单位',
        default=None,
    )
    field_7: str | None = Field(
        alias='审核状态',
        default=None,
    )
    field_8: str | None = Field(
        alias='经办人',
        default=None,
    )


class SafetyInput(Intake):
    '记录安全审查结果与整改要求。'
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='审查日期',
        min_length=1,
    )
    field_3: str = Field(
        alias='审查项目',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='审查结论',
        default=None,
    )
    field_5: str | None = Field(
        alias='整改项',
        default=None,
    )
    field_6: str | None = Field(
        alias='审查员',
        default=None,
    )
    field_7: str | None = Field(
        alias='完成期限',
        default=None,
    )


class EnvReviewInput(Intake):
    '记录环保审查与整改跟踪。'
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='审查日期',
        min_length=1,
    )
    field_3: str = Field(
        alias='影响等级',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='审查结论',
        default=None,
    )
    field_5: str | None = Field(
        alias='整改项',
        default=None,
    )
    field_6: str | None = Field(
        alias='审查机构',
        default=None,
    )
    field_7: str | None = Field(
        alias='状态',
        default=None,
    )


class EquipAuditInput(Intake):
    '矿山设备安全验收记录。'
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='设备名称',
        min_length=1,
    )
    field_3: str = Field(
        alias='规格型号',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='验收日期',
        default=None,
    )
    field_5: str | None = Field(
        alias='验收结论',
        default=None,
    )
    field_6: str | None = Field(
        alias='验收人',
        default=None,
    )
    field_7: str | None = Field(
        alias='备注',
        default=None,
    )


class DispatchInput(Intake):
    '记录每次审批派发与回执。'
    field_1: str = Field(
        alias='派发时间',
        min_length=1,
    )
    field_2: str = Field(
        alias='接收端',
        min_length=1,
    )
    field_3: str = Field(
        alias='任务类型',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='任务编号',
        default=None,
    )
    field_5: str | None = Field(
        alias='租约到期',
        default=None,
    )
    field_6: str | None = Field(
        alias='回执状态',
        default=None,
    )
    field_7: str | None = Field(
        alias='记录员',
        default=None,
    )


class EndpointInput(Intake):
    '注册各审批端的回调地址与协议。'
    field_1: str = Field(
        alias='端名称',
        min_length=1,
    )
    field_2: str = Field(
        alias='端类型',
        min_length=1,
    )
    field_3: str = Field(
        alias='回调地址',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='协议版本',
        default=None,
    )
    field_5: str | None = Field(
        alias='负责人',
        default=None,
    )
    field_6: str | None = Field(
        alias='注册日期',
        default=None,
    )
    field_7: str | None = Field(
        alias='在线状态',
        default=None,
    )


class RouteInput(Intake):
    '定义消息按类型路由的规则。'
    field_1: str = Field(
        alias='规则名称',
        min_length=1,
    )
    field_2: str = Field(
        alias='消息类型',
        min_length=1,
    )
    field_3: str = Field(
        alias='目标端',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='优先级',
        default=None,
    )
    field_5: str | None = Field(
        alias='是否启用',
        default=None,
    )
    field_6: str | None = Field(
        alias='创建人',
        default=None,
    )
    field_7: str | None = Field(
        alias='备注',
        default=None,
    )


class RetryInput(Intake):
    '配置任务失败重试策略。'
    field_1: str = Field(
        alias='策略名称',
        min_length=1,
    )
    field_2: str = Field(
        alias='最大重试',
        min_length=1,
    )
    field_3: str = Field(
        alias='退避间隔',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='超时秒数',
        default=None,
    )
    field_5: str | None = Field(
        alias='适用场景',
        default=None,
    )
    field_6: str | None = Field(
        alias='创建人',
        default=None,
    )
    field_7: str | None = Field(
        alias='状态',
        default=None,
    )


class QuotaInput(Intake):
    '管理各端调用配额与并发。'
    field_1: str = Field(
        alias='端名称',
        min_length=1,
    )
    field_2: str = Field(
        alias='每日限额',
        min_length=1,
    )
    field_3: str = Field(
        alias='并发上限',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='已用量',
        default=None,
    )
    field_5: str | None = Field(
        alias='重置周期',
        default=None,
    )
    field_6: str | None = Field(
        alias='创建人',
        default=None,
    )
    field_7: str | None = Field(
        alias='备注',
        default=None,
    )


class LeaseInput(Intake):
    '管理任务租约生命周期。'
    field_1: str = Field(
        alias='任务编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='租约时长',
        min_length=1,
    )
    field_3: str = Field(
        alias='领取时间',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='到期时间',
        default=None,
    )
    field_5: str | None = Field(
        alias='领取端',
        default=None,
    )
    field_6: str | None = Field(
        alias='是否续约',
        default=None,
    )
    field_7: str | None = Field(
        alias='状态',
        default=None,
    )


class CallbackInput(Intake):
    '接收确认各端任务回执。'
    field_1: str = Field(
        alias='任务编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='回执端',
        min_length=1,
    )
    field_3: str = Field(
        alias='回执时间',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='回执结果',
        default=None,
    )
    field_5: str | None = Field(
        alias='详情摘要',
        default=None,
    )
    field_6: str | None = Field(
        alias='接收时间',
        default=None,
    )
    field_7: str | None = Field(
        alias='确认状态',
        default=None,
    )


class AuditInput(Intake):
    '记录所有关键操作审计日志。'
    field_1: str = Field(
        alias='操作时间',
        min_length=1,
    )
    field_2: str = Field(
        alias='操作端',
        min_length=1,
    )
    field_3: str = Field(
        alias='操作类型',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='操作对象',
        default=None,
    )
    field_5: str | None = Field(
        alias='操作详情',
        default=None,
    )
    field_6: str | None = Field(
        alias='操作人',
        default=None,
    )
    field_7: str | None = Field(
        alias='结果',
        default=None,
    )


class BlacklistInput(Intake):
    '管理违规企业黑名单。'
    field_1: str = Field(
        alias='企业名称',
        min_length=1,
    )
    field_2: str = Field(
        alias='列入原因',
        min_length=1,
    )
    field_3: str = Field(
        alias='列入日期',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='列入人',
        default=None,
    )
    field_5: str | None = Field(
        alias='解除条件',
        default=None,
    )
    field_6: str | None = Field(
        alias='解除日期',
        default=None,
    )
    field_7: str | None = Field(
        alias='状态',
        default=None,
    )


class StatsInput(Intake):
    '审批数据统计与趋势。'
    field_1: str = Field(
        alias='统计日期',
        min_length=1,
    )
    field_2: str = Field(
        alias='指标名称',
        min_length=1,
    )
    field_3: str = Field(
        alias='指标值',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='环比变化',
        default=None,
    )
    field_5: str | None = Field(
        alias='统计口径',
        default=None,
    )
    field_6: str | None = Field(
        alias='数据来源',
        default=None,
    )
    field_7: str | None = Field(
        alias='备注',
        default=None,
    )


class ViolationInput(Intake):
    '管理矿区违规行为记录。'
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='违规类型',
        min_length=1,
    )
    field_3: str = Field(
        alias='发现日期',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='处罚决定',
        default=None,
    )
    field_5: str | None = Field(
        alias='整改要求',
        default=None,
    )
    field_6: str | None = Field(
        alias='执行状态',
        default=None,
    )
    field_7: str | None = Field(
        alias='记录员',
        default=None,
    )


class RenewalInput(Intake):
    '采矿许可证到期续期管理。'
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='许可证号',
        min_length=1,
    )
    field_3: str = Field(
        alias='到期日期',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='申请日期',
        default=None,
    )
    field_5: str | None = Field(
        alias='审核状态',
        default=None,
    )
    field_6: str | None = Field(
        alias='续期年限',
        default=None,
    )
    field_7: str | None = Field(
        alias='经办人',
        default=None,
    )


class ProductionInput(Intake):
    '登记每日开采量生产情况。'
    field_1: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_2: str = Field(
        alias='开采矿量',
        min_length=1,
    )
    field_3: str = Field(
        alias='生产日期',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='设备运转',
        default=None,
    )
    field_5: str | None = Field(
        alias='事故次数',
        default=None,
    )
    field_6: str | None = Field(
        alias='值班员',
        default=None,
    )
    field_7: str | None = Field(
        alias='备注',
        default=None,
    )


class IndicatorInput(Intake):
    '各矿区生产安全环保指标。'
    field_1: str = Field(
        alias='统计日期',
        min_length=1,
    )
    field_2: str = Field(
        alias='矿区编号',
        min_length=1,
    )
    field_3: str = Field(
        alias='生产指标',
        min_length=1,
    )
    field_4: str | None = Field(
        alias='安全指标',
        default=None,
    )
    field_5: str | None = Field(
        alias='环保指标',
        default=None,
    )
    field_6: str | None = Field(
        alias='达标情况',
        default=None,
    )
    field_7: str | None = Field(
        alias='备注',
        default=None,
    )


PAYLOADS = {
    'zone': ZoneInput,
    'reserve': ReserveInput,
    'plan': PlanInput,
    'safety': SafetyInput,
    'env_review': EnvReviewInput,
    'equip_audit': EquipAuditInput,
    'dispatch': DispatchInput,
    'endpoint': EndpointInput,
    'route': RouteInput,
    'retry': RetryInput,
    'quota': QuotaInput,
    'lease': LeaseInput,
    'callback': CallbackInput,
    'audit': AuditInput,
    'blacklist': BlacklistInput,
    'stats': StatsInput,
    'violation': ViolationInput,
    'renewal': RenewalInput,
    'production': ProductionInput,
    'indicator': IndicatorInput,
}
