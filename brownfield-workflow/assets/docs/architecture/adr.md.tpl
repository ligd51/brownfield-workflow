# ADR-NNNN：<决策标题> — {{PROJECT}}

> [manual] 由 `assets/docs/architecture/adr.md.tpl` 复制到 `docs/architecture/adr/NNNN-<主题>.md` 后填写；`{{PROJECT}}` / `{{DATE}}` 需手动替换。规范见 `references/context-engineering-workflow.md` §2.4。

- 日期：{{DATE}}
- 状态：Proposed / Accepted / Superseded（被 ADR-XXXX 取代）
- 涉及模块 / 边界：TODO
- 确认人：TODO

## 背景与约束

只写无法从代码直接获得的信息：触发这次决策的业务限制、兼容性要求、历史故障、外部契约、当时可选方案与取舍依据。每条事实带证据（文件:行、命令输出、事故记录、需求编号）。

## 决策

明确的一句话结论，以及随之成立的边界（哪些必须遵守、哪些明确不做）。

## 后果

- 正面：TODO
- 负面 / 需持续承担的成本：TODO
- 后续任务必须遵守的约束：TODO（可自动判定的转 L1，见 `references/context-engineering-workflow.md` §2.5）

## 合规检查

| 检查项 | 命令 / 位置 | 结果 |
|---|---|---|
| 决策仍成立的前提 | TODO | TODO |
| 边界未被破坏（依赖方向 / 契约 / 结构） | TODO | TODO |

无法自动判定的检查项写入 `docs/onboarding/unknowns.md` 并在相关任务启动时复核；被取代的 ADR 不删除，只改状态并注明取代者。
