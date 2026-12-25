# 审查-修复-再审查循环留证 — {{PROJECT}}

> P07 / P08 有界循环，一行一轮。规范见 `references/bounded-review-loop.md`；{{DATE}} 由 `init_layout.py` 生成，任务开始时填写任务名与允许范围 `S`。

- 任务：TODO
- 允许范围 `S`（本轮起点 `<base>`；`git diff --name-only <base>..HEAD` 核对已提交文件，不带 base 的 `git diff --name-only` / `--cached` 核对未暂存/已暂存改动，`git status --porcelain` 核对 untracked）：TODO
- 轮次上限：3（L3/L4 放宽到 5 时在此写明理由：TODO）
- 完成宣告文字：TODO（逐字核对，不得为脱身伪造）

| 轮次 | 独立审查发现 F（八方向，标 [阻断]/[建议]） | 本轮修复（文件 / 最小改动） | 门禁命令 | 证据路径 | 结果（rc / 是否 restore） | 复审查结论 | 收敛判定 |
|---|---|---|---|---|---|---|---|
| 1 | TODO | TODO | `check_regression.py` | TODO | TODO | TODO | 未收敛 |
| 2 | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| 3 | TODO | TODO | TODO | TODO | TODO | TODO | TODO |

## 收敛核对（退出前逐项打勾）

- [ ] 独立审查无 `[阻断]` 项
- [ ] `check_regression.py` rc=0，gate 证据 `git_head` 等于当前 HEAD
- [ ] `git diff --name-only <base>..HEAD` + 不带 base 的 `git diff --name-only` / `--cached` + `git status --porcelain` 核对均落在 `S` 内，无未经批准的额外修改
- [ ] 完成宣告文字已输出且逐字一致
- [ ] 轮次未超上限；无未记录的 `restore`

## 人工升级（达到上限 / stall / 范围外阻断项时填写）

| 触发条件 | 已尝试方案 | 当前证据 | 需要人决定的点 |
|---|---|---|---|
| TODO | TODO | TODO | TODO |

反复出现的 `[阻断]` 项按 `references/context-engineering-workflow.md` §3.2 升级为 Tests / Hooks / CI / Rules，避免下一轮重复。
