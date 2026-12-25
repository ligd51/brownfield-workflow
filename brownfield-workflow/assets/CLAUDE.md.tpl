# CLAUDE.md — {{PROJECT}}

> [待确认] 由 init_layout.py 从模板生成，approved: false。经项目维护者核对并删除本行后，才视为已批准规范。

## 场景

本项目为存量系统（Brownfield）。目标不是「正确建设系统」，而是「安全演进系统」：理解已有系统、遵守历史工程约束、避免破坏原有功能。

## 开始前

1. 读取本文件与 `AGENTS.md`，以及相关的 `.claude/rules/*.md`。
2. 检查 `docs/onboarding/`、`docs/architecture/`、`docs/engineering/testing-baseline.md` 是否存在；缺失则先执行接管。
3. 只读取与当前任务相关的上下文，不重新分析整个仓库。

## 硬性约束

见 `AGENTS.md` 的全局原则。能通过程序强制执行的规则不依靠 Prompt：CI、Lint、Hooks、Tests 会自动驳回违规修改。

## 隐性约束

`docs/onboarding/unknowns.md` 记录了无法从代码获得的约束（历史业务需求、兼容性、架构决策、生产故障）。改动相关模块前必须核实，不确定时使用 `grill-with-docs` 澄清。

## 完成定义

不接受「AI 宣称已完成」。每个阶段门禁需要可核查证据：产物文件、命令输出、`check_regression.py` 退出码、Checkpoint 记录。
