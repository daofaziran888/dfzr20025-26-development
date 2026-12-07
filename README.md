# 矿产资源开采审批调度服务

接收矿区登记、开采方案与安全核查请求，分配可过期的审批租约并核对回执。

运行 `make setup` 安装依赖，`make run` 启动服务。OpenAPI 规范位于 `/openapi.json`，交互式接口文档位于 `/docs`。运行 `make test` 检查服务契约。

```sh
curl http://127.0.0.1:8000/api/health
curl -X POST http://127.0.0.1:8000/api/dispatch/jobs -H 'Content-Type: application/json' -d '{"reference":"RADIO-017","message":"发送排期"}'
curl -X POST http://127.0.0.1:8000/api/dispatch/claim -H 'Content-Type: application/json' -d '{"worker":"node-01"}'
curl http://127.0.0.1:8000/api/dispatch/jobs
```

用领取响应中的 `id` 与 `token` 向 `POST /api/dispatch/jobs/{id}/ack` 发送完成回执。租约有效期为 60 秒。重复投递相同编号及内容会返回原记录，编号冲突或租约失效返回 HTTP 409。数据保存在 `backend/runtime/`。`POST /api/intake/{模块}` 按各模块的字段契约登记资料。

## 储量凭据撤回与开采方案续办

储量评估以「材料编号」作为凭据身份，开采方案以「申请号」串起在途经办，相关结果全部持久落库。

- `POST /api/reserve-workflow/reserves/{id}/withdraw`：撤回登记。冻结原评估机构、数值、日期等事实，保留评估使用历史，并登记受影响方案的继续办理依据。已确认旧方案引用的事实不变；在途未办方案保留在途经办与申请号，仅标记待补评。重复撤回返回 HTTP 409。
- `POST /api/reserve-workflow/reserves/{id}/reissue`：评估机构更正并补发。补评生成新材料编号的独立凭据，占用任何既有材料编号都会被拒绝，新评估不会覆盖旧材料；同一申请号下的在途方案自动同步有效补件。
- `POST /api/reserve-workflow/plans/{id}/link-reserve`：把有效储量凭据挂接到方案，记录申请号、在途经办与当时凭据快照。
- `POST /api/reserve-workflow/plans/{id}/renew-decision`：续办时读取评估使用历史，判定「原材料仍可用」「待补评」或「补评有效凭新材料办理」，与历史不符的决定会被拒绝，实际决定持久保存；另一经办人返回同一未办方案时申请号不变。
- `GET /api/reserve-workflow/plans/{id}/credentials`：审批接口重新进入旧记录时，显示当时已使用的储量凭据快照及当前状态、审批决定留档。
- `GET /api/reserve-workflow/reserves/{id}/usage`：查询评估使用历史、撤回登记与补评补发记录。

通用动作入口 `POST /api/reserve/{id}/actions` 的「撤回记录」同样走撤回登记流程；补评不得复用旧材料编号，重复撤回不会让新评估覆盖旧材料。
