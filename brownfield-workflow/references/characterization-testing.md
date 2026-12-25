# 特征测试工作流（Characterization Testing）

> 按需专项工作流，用于 **P03 建立基线之后、任何重构或改动存量代码之前**；也可在 P07 单 Task 闭环里对局部模块补做。**不是独立 skill**，不改 `stage_docs`、Level 分级、脚本退出码，也不新增脚本。

## 0. 定义与边界

Michael Feathers 的定义：**遗留代码 = 没有测试的代码**（与年龄无关）。特征测试的**判定基准（oracle）是代码当前的实际行为，不是正确行为**——记录 what *is*，不是 what *should be*。它属于 test-*around* 现有行为，不是 test-*first* 设计新行为；先织网，再改代码。

三条边界：

1. **只在准备改动的区域建网**，不试图先给整个遗留系统补测试（「start where you need to change code, not everywhere」）。
2. **不证明正确性**：现有行为可能本身就是 Bug。可疑行为如实记录并上报，由人决定是 bug 还是 feature；修复是**另一次独立变更**，要有自己的测试与业务方确认（呼应 `references/constraints.md` 的「把历史 Bug 当成应有行为固化」反模式）。
3. **与基线的分工**：`capture_baseline.py` 采集 Build/Lint/Test 等检查命令的**结构化输出**，`check_regression.py` 比对具体失败用例与错误位置；特征测试锁定的是**具体业务行为**（输入 → 输出）。两者互补，`check_regression.py` 通过**不能代替**特征测试网变绿。

## 1. 四个阶段（缺一不可，尤其第 4 阶段）

### 1.1 找 seam（先找观察点）

Feathers 的定义：**seam 是无需改动该处代码即可改变程序行为的位置**；配套的 **enabling point** 是选择采用哪种行为的地方（注入依赖、包装调用、子类覆盖、模块/链接期替换都是常见 seam）。测特征测试时选**仍能覆盖即将改动代码的最高边界（pinch point）**——一个函数、模块、HTTP 端点或 CLI 调用，避免依赖即将被搬动的内部结构。「最高且仍有意义」是社区选择边界的经验原则，不是 Feathers 原文定义。

- 边界太宽 → 慢且噪声大；太窄 → 只锁住无关细节，漏掉真正被依赖的行为。
- 若代码因直连时钟 / 网络 / 数据库 / 全局状态而无法独立运行，那是**要破的依赖，不是深入测试的理由**：注入依赖、包装调用、子类覆盖、模块替换，让代码跑在可控的 harness 下。
- 用项目**锁定的工具链或包装器**运行测试（如项目 wrapper / devenv / nix shell），保证每次「红/绿」含义一致。

**完成判据**：能从测试中调用目标并观察输出，且不依赖不可控的实时时钟、网络或数据存储。

### 1.2 捕获 oracle

- Feathers 配方：把代码放进测试框架，写一个**明知会失败**的断言，让失败信息给出真实输出，再把观察到的值回填为期望值。首次运行的 approval 测试必然因缺少 `.approved` 文件而变红，产生 `.received` 文件，人工核对后批准。
- **宽输出**（渲染页面、大对象图、生成文件、报表）不要手抄：整体捕获为 **golden master / approval snapshot**，approved 输出作为**随仓库提交的 fixture**。按技术栈选 ApprovalTests、Jest/Vitest snapshot、syrupy、pytest golden 等。**这些与下文的覆盖率命令都只是可选示例**，按项目已有测试栈决定；本 skill 的 6 个脚本仅用 Python 标准库，不引入 pip 第三方依赖。
- 如实记录**看起来像 Bug 的行为**，不要顺手修正或把它归一化成「期望值」。断言让你意外时，停下来标记为 bug-or-feature 决策，交给人。

**完成判据**：测试变绿，且所有期望值来自代码真实输出而非你认为它「应该」输出什么。

### 1.3 钉住角落（覆盖与确定性）

- 一个用例只锁一条路径：用**分支覆盖**（如 `coverage run --branch -m pytest`）看改动区域哪些分支没走到，再补输入组合；组合过多时抽样，有随机成分则**固定种子**使抽样可复现（社区做法，非本 skill 强制工具）。
- **固定所有非确定性**：冻结时钟、固定 RNG 种子与集合顺序、stub 网络与生成 ID。
- **清洗噪声**：时间戳、自增 ID、临时路径、耗时、地址在比较前替换为占位符（scrubber），而不是删掉整个字段。未清洗的网会频繁误报，团队最终学会无视红色——这与 `capture_baseline.py` 稳定化输出摘要是同一原则。
- 对**改动区域**的覆盖率以「足够支撑即将进行的变更」为准，风险越高要求越高。

**完成判据**：改动区域分支被覆盖、输出确定性、连续两次运行全绿。

### 1.4 故意把代码改坏，验证这张网（最常被跳过，必做）

在**隔离环境**（Worktree 或未提交的副本）里给被测代码埋一个小 bug（把阈值 `>` 改成 `>=`、某档结果 +1），运行特征测试：**至少要有一条变红**。若仍全绿，说明输入从未触及该分支 → 回 §1.3 补边界值，再撤销这个 bug。撤销后用 `git diff` 核对改动已完全消失，**禁止提交该 bug**，也不把它计入任何 Checkpoint。

这一步验证的是**测试有效性**，与 `check_regression.py` 判定退化、`checkpoint.py` 恢复版本是不同职责；它是让 AI 在后续修改中拿到可信「通过/失败」信号的前提。

### 1.5 分叉：纯重构 vs 有意行为变更

| 情形 | 做法 |
|---|---|
| **纯重构**（行为必须不变） | 特征测试保持绿且**不改动**。变红 = 意外改变了行为 → 回退到更小的一步，禁止「顺手把期望值改成新结果」。特征测试与改动**分开提交**。 |
| **有意行为变更** | 在**同一 commit** 中更新受影响的期望值或重新批准 golden master，让 diff 明确显示哪段行为移动了，供审查者核对；并单独补描述新行为的测试。 |
| **修历史 Bug** | 另起一次独立变更，有自己的测试与业务方确认；不要混在补特征测试的提交里。 |

若后续升级/重构打破了一条「不打算动」的特征测试，那条红灯就是现成的诊断反馈循环，按 `SKILL.md` 铁律 5 停止推进并定位。

## 2. 与既有流程 / 脚本的挂点

| 环节 | 用法 | 证据 |
|---|---|---|
| P03 基线门禁前 | 在 `tests/characterization/` 建网，§1.4 验网通过后才允许进入 P04 | 测试文件、approved fixture、覆盖报告 |
| `capture_baseline.py` | **在 P03 采集 `baseline-v0.json` 之前**，经人工批准的独立变更把特征测试命令写进 `.brownfield/config.json` 的 `checks`（格式见 `assets/config.example.json`），再重捕 v0 并同步 CI 保护文件。**Task 循环内不改 config**：新测试并入既有 check 命令或用同一测试运行器 | `.brownfield/baseline-v0.json`、`assets/ci/ci.yml.tpl` |
| `check_regression.py` | 每次 Task 闭环比对具体失败用例/错误位置；特征测试红 → 具体失败用例出现在 gate 证据中 | `.brownfield/gates/vN.json` |
| `checkpoint.py` | 每个 V 点（V0 原始版本 → V1 → …）保留已验证成果；网破时 `restore` 到上一通过点 | Checkpoint 链、`--gate-evidence` |
| P07 Step 2 / P08 L4 Regression | 单 Task 闭环跑相关特征测试；P08 按风险做完整回归 | `references/stage-implement.md`、`references/stage-deliver.md` |

**为什么不能中途改 `checks`**：`check_regression.py` 会校验 `config_sha256` 与 `checks_signature`，before/after 不一致判为 `check_config_drift` / `check_command_drift`（退化），当前 config 与 before 基线不符更会直接 `rc=2`；`assets/ci/ci.yml.tpl` 还用 `git diff --exit-code` 保护 `.brownfield/config.json`，PR 内改它会被驳回。所以 config 变更只能是**建立基线前**或**显式重捕 v0 并留证**的独立动作，不能夹在 P07 修复轮里。注意 `assets/ci/ci.yml.tpl` 的 guard 是**无条件**的：独立变更若确实需要改 config / v0，须在 guard 生效前完成，或由管理员按分支保护例外流程处理（保留旧 v0 留档、同步更新保护文件、在 `change-impact.md` 留证），不要指望普通 PR 能通过 guard。

**保持不变**：`grade_task.py` 的 `ROUTES` / `stage_docs` / `artifacts`、6 个脚本的行为与退出码、`init_layout.py` 的既有目录与模板（本轮新增的 `review-loop-log.md.tpl` 已纳入 `FILES`）。本篇是可执行规范 + 证据清单，不新增确定性脚本。

### 门禁证据清单（按下表填写，并把命令 / 证据路径同步到生成的 `docs/engineering/quality-gates.md`）

| 检查项 | 命令 | 证据路径 | 结果 |
|---|---|---|---|
| seam 可控（无实时依赖） | 指定 harness 命令 | TODO | TODO |
| oracle 来自真实输出 | 首次失败 → 批准记录 | TODO | TODO |
| 改动区域分支覆盖 | 项目覆盖率命令（带分支） | TODO | TODO |
| 非确定性已固定 / 噪声已清洗 | 连续两次运行 | TODO | TODO |
| **埋 bug 验网至少一条变红**（隔离环境 + `git diff` 核对撤销） | 改动 → 运行 → 撤销 → `git diff` | TODO | TODO |
| 命令已在 P03 采 v0 前进入 `checks`（或本轮明确不改 config 并留证） | `capture_baseline.py` / `check_regression.py` | TODO | TODO |

## 3. 门禁

§1.1–§1.4 全部完成且有证据、网连续两次绿、特征测试命令已在**采集 v0 前**进入 `checks` 并能在 `check_regression.py` 中体现（若中途新增测试，须并入既有 check 或显式重捕 v0 并同步 CI 保护文件）；未完成则**不得对该区域做重构或无测试覆盖的行为变更**（`SKILL.md` 铁律 1、3）。本门禁由规范与留证表约束，程序强制部分只有 `check_regression.py` 与 `checkpoint.py` 的证据校验。

## 4. 反模式

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 补特征测试时顺手修 Bug | 可疑行为变更被隐藏，可能有下游依赖 | 独立变更 + 业务方确认 |
| 未验网就相信全绿 | 测试什么也没保护 | §1.4 故意埋 bug |
| 不清洗时间戳/随机 ID | flaky，团队学会忽略红灯 | scrubber / 固定种子 |
| 只测整个系统入口或只测琐碎细节 | 慢且噪声大，或漏掉被依赖行为 | 选最高且仍有意义的 seam |
| 靠 `check_regression.py` 通过就宣称行为没变 | 检查命令可能与业务行为无关 | 特征测试网变绿 |
| 纯重构时改期望值让测试变绿 | 行为被静默改变 | 保持绿且不改；有意变更同 commit 更新 |
| 在 P07 修复轮里改 `.brownfield/config.json` 的 `checks` | `config_sha256` / `checks_signature` 漂移被判退化，CI 的 `git diff --exit-code` 驳回 | 采 v0 前配置；之后并入既有 check 或显式重捕 v0 并同步 CI 保护文件 |
