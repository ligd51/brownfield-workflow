# Tasks: {{CHANGE_NAME}}

> 每个任务必须可独立执行、独立验证，含修改范围、依赖、验收标准、版本提交节点。
> 单一任务事实源：不要让 Task Master / 其他框架同时维护另一份冲突列表。

| Task | 开发内容 | 修改范围 | 依赖 | 阶段验收标准 | Checkpoint |
|---|---|---|---|---|---|
| 01 | 补充现有行为测试 | TODO | - | 原有执行行为可验证 | V1 |
| 02 | 定义数据结构 | TODO | 01 | 保持历史数据兼容 | V1 |
| 03 | 核心实现 | TODO | 02 | 新增功能测试通过 | V2 |
| 04 | 异常处理 | TODO | 03 | 异常场景测试通过 | V3 |
| 05 | 系统集成 | TODO | 04 | 功能验收 + 回归测试通过 | V4 |

执行闭环见 `references/stage-implement.md`；每 Task 通过 `check_regression.py` 后才允许 `checkpoint.py commit --gate-passed`。
