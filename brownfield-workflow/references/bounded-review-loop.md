# 有界「审查 → 修复 → 再审查」循环（P07 / P08）

> 按需专项工作流，挂在 P07 单 Task 闭环与 P08 独立审查之后。**不是独立 skill**，不改 `stage_docs`、Level 分级、脚本退出码，也不新增脚本。

## 0. 为什么是「有界」而不是无限自动循环

公认参考：**Ralph Wiggum / Ralph Loop**（Geoffrey Huntley 的「Ralph is a Bash loop」；Anthropic 官方 Claude Code 插件）机制是同一 prompt 反复喂给智能体、Stop hook 拦截退出、文件改动与 git 历史在迭代间保留，让智能体依据测试失败与既往尝试自我修正。**官方插件提供** `--max-iterations`（有限上限）与 `--completion-promise`（逐字匹配的完成宣告）两项保险丝，并明确禁止「为了脱身而输出假的完成宣告」；`--stall-window`（连续 N 轮无编辑/重复输出即停）与 `BLOCKED` 升级写法来自**社区修复分支 / 社区 skill**，显式完成准则与卡住时交人工则是本 skill 自有的追加要求。

存量工程还要叠加本 skill 的硬约束：

- 铁律 2 **同一任务只允许一个主执行编排器** → 循环只能作为**当前阶段的验证子过程**，不能注册成第二套编排器、不能重复规划/拆解任务。
- 铁律 5 **未经批准的功能退化立即停止推进**、铁律 6 **不得删/跳测试掩盖问题** → 修复轮必须过非退化门禁，且修复引入的新问题要能回退。
- 已有 `checkpoint.py` 提供可恢复点，`check_regression.py --out` 提供绑定 HEAD 的 gate 证据，`requesting-code-review` / `code-review-and-quality` 提供独立审查。

**结论**：本包提供**有界循环规范 + 留证模板**，可选用 Ralph Loop 或 Superpowers 的验证/审查命令作为实现，但不改变 `ROUTES` / `stage_docs`、不新增编排器、不新增脚本。无界的「自动循环」在存量工程里会烧 token、越修越烂、掩盖退化，不属于高效方案。

## 1. 循环定义

**状态**：轮次 `r`；审查发现集合 `F_r`（按 P08 八方向：需求/范围/架构/行为兼容/接口兼容/数据安全/测试充分性/可维护性，标记 `[阻断]` 或 `[建议]`）；门禁证据 `G_r`；本次变更允许范围 `S`（以本轮起点 `<base>` 为界，用 `git diff --name-only <base>..HEAD` 得已提交文件；另用不带 base 的 `git diff --name-only` 与 `git diff --cached --name-only` 查未暂存/已暂存改动，`git status --porcelain` 查 untracked 文件）。**只用不带 base 的 `git diff --name-only`**：修复提交后它会返回空，范围判据将恒真。

**执行性质**：本循环是**规范 + 留证表**，由 AI 按本节执行、由人复核；收敛判据、轮次上限与 stall 判定不是脚本强制门禁。程序强制的只有 `check_regression.py` 的基线与证据校验、`checkpoint.py` 的 `--gate-passed` 校验。

每轮严格按 6 步：

1. **独立审查**：对当前 diff 做独立审查，视角与上一轮不同（换审查者/换检查方向），不复用上一轮结论充数。输出 `F_r`；未采纳的 `[建议]` 项登记到 `docs/onboarding/unknowns.md` 或 `docs/architecture/technical-debt.md`，不静默丢弃。
2. **收敛预检**：`F_r` 无 `[阻断]`、且上一轮证据 `G_{r-1}`（`r=1` 时为进入循环前的门禁证据）通过、且无新增退化，才允许做收敛核对；**真正退出**须在第 4 步产出本轮 `G_r` 后满足下方收敛判据四项，再输出**完成宣告**（文字明确，不靠「我觉得完成了」）。
3. **修复**：只改 `F_r` 相关文件，最小必要修改；不得顺手重构无关模块、不得删除或跳过测试、不得改测试期望值来「洗白」（呼应 `references/constraints.md` 反模式）。
4. **确定性门禁**：重新采集基线并比对，产出 `G_r`：

   ```
   python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "$PROJECT_ROOT" --out "$PROJECT_ROOT/.brownfield/baseline-vN.json"
   python "$BROWNFIELD_SCRIPTS/check_regression.py" \
       --before "$PROJECT_ROOT/.brownfield/baseline-v0.json" \
       --after "$PROJECT_ROOT/.brownfield/baseline-vN.json" --out "$PROJECT_ROOT/.brownfield/gates/vN.json"
   ```

   `--out` 相对当前工作目录解析，示例统一用绝对路径避免与 `--root` 不一致。`check_regression.py` 非零退出即**本轮失败**：按铁律 5 停止推进，用 `checkpoint.py restore --label <...> --yes` 回到上一通过的 Checkpoint（工作区有未提交改动时才考虑 `--force`），把失败写入留证后进入人工升级或下一轮更小步修复。
5. **再审查**：必须对**本轮修复的 diff + 上轮全部 `[阻断]` 项**重新独立审查，而不是只重跑测试。审查无阻断才算本轮闭环。
6. **留证**：在 `docs/change/review-loop-log.md` 一行一轮记录（模板 `assets/docs/change/review-loop-log.md.tpl`），含轮次、发现、修复、命令、证据路径、结果、收敛判定。

### 收敛判据（必须同时满足）

| 判据 | 核查方式 |
|---|---|
| 独立审查无 `[阻断]` 项 | 本轮审查记录写入留证表 |
| 非退化门禁通过 | `check_regression.py` rc=0，`--out` 的 gate 证据 `git_head` 等于当前 HEAD |
| 范围一致 | `git diff --name-only <base>..HEAD` + 不带 base 的 `git diff --name-only` / `--cached` + `git status --porcelain`（untracked）核对均落在 `S` 内 |
| 完成宣告 | 明确文字输出，可被逐字核对 |

### 有界条件（保险丝）

- **轮次上限默认 ≤3**；L3/L4 可放宽到 5，但须在留证表里写明理由。
- **stall 判定**：连续 2 轮 `F_r` 相同且无文件改动、或门禁连续失败 → 立即停止。
- **人工升级**：达到上限 / stall / 出现无法在 `S` 内解决的阻断项时，输出阻塞清单（已尝试方案、当前证据、建议的人工决策点），**不得输出假完成宣告脱身**。
- 每轮必须有可回退点（Checkpoint 或干净工作区），且**不与其它循环并行**（铁律 2）。

## 2. 与既有流程 / 脚本的挂点

| 环节 | 用法 | 证据 |
|---|---|---|
| P07 Step 2 单 Task 闭环 | 局部修复轮：审查 → 修复 → 复审查，过 `check_regression.py` 才 Git Commit | `references/stage-implement.md`、`.brownfield/gates/vN.json` |
| P08 独立审查之后 | 系统级循环：八方向审查 + 六级验证按风险选择 | `references/stage-deliver.md`、`docs/change/review-loop-log.md` |
| `checkpoint.py` | 每轮修复前留 Checkpoint；门禁失败 `restore --label <...> --yes`（脏工作区才加 `--force`） | Checkpoint 链、`--gate-passed --gate-evidence` |
| P10 经验沉淀 | 反复出现的 `[阻断]` 项升级为 Tests / Hooks / CI / Rules | `references/phases.md` P10、`references/context-engineering-workflow.md` §3.2 |

外部实现可选用 Superpowers 的 `requesting-code-review` / `verification-before-completion`，或 Ralph Loop 插件的 `--max-iterations` + `--completion-promise`；**本 skill 不依赖它们**，缺失时按上表用自有脚本与模板执行同样的有界流程（`SKILL.md` 降级路径）。

**保持不变**：`grade_task.py` 的 `ROUTES` / `stage_docs` / `artifacts`、Level 路由表、6 个脚本的退出码。

## 3. 门禁

收敛判据四项全部满足且有留证；轮次未超上限；无未记录的 `restore`；若发生人工升级，阻塞清单已交给人且未越过 P08 门禁继续推进。

## 4. 反模式

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 无上限 / 无完成宣告的自动循环 | 无限跑、烧 token、错上加错 | 有限轮次 + 完成宣告 + stall + 人工升级 |
| 把循环做成第二套编排器 | 重复规划、任务列表冲突 | 只作阶段内验证子过程（铁律 2） |
| 修复轮只重跑测试不做独立复审查 | 审查发现未真正闭环 | 对修复 diff + 上轮阻断项重新审查 |
| 靠删测试 / 改期望值让门禁变绿 | 掩盖退化 | 修复实现或 `restore` |
| 为脱身输出假完成宣告 | 未完成被当成完成 | 阻塞清单 + 人工升级 |
| 每轮不留证 | 无法判断收敛、无法审计 | `review-loop-log.md` 一行一轮 |
| 修复引入退化仍继续下一轮 | 债务叠加 | `check_regression.py` rc≠0 即停止推进 |
| 用不带 base 的 `git diff --name-only` 核对范围 `S` | 修复提交后返回空，范围判据恒真 | `git diff --name-only <base>..HEAD` + `--cached` + untracked |
