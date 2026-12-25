# 十个研发阶段：步骤、产物与门禁

三条主线：**A 初始化与接管**（首次执行，后续按需更新）、**B 增量研发**（每次任务循环）、**C 交付与持续演进**（任务完成后执行）。

全局流程：

```
Existing Codebase → 项目扫描与理解 → 架构还原与上下文建设 → 测试基线与工程约束
  ──────────────── → 新需求 / Bug / 重构任务 → 任务识别与风险分级
  → 变更影响分析 → 增量规格与实施计划 → 隔离开发与阶段验证
  → 回归测试与代码审查 → 版本交付与规格归档 → 工程经验沉淀 → 下一轮研发
```

> 门禁原则：**阶段门禁未通过不得进入下一阶段**。每个门禁必须给出可核查的证据（文件路径、命令输出、脚本退出码），不接受「AI 宣称已完成」。

---

## A. 初始化与接管

### P01 代码库扫描与项目理解（CODEBASE SCANNING）

核心工具：BMAD Method + Agent Skills + Matt Pocock Skills。

- Step 1 扫描仓库：`bmad-project-context`，结合代码、配置、文档、运行脚本分析十类对象：
  项目定位、技术栈、目录结构、系统入口、业务流程、数据流、外部依赖、工程环境、Git 历史、已知问题。
- Step 2 验证结论：`source-driven-development`（基于真实源码与依赖文档）、`context-engineering`（组织工程上下文）、`doubt-driven-development`（验证不确定结论）。结合 `git log` / `blame` / `diff` 分析重要代码演进。**不能仅凭 README 或某几个文件就认为理解了整个项目。**
- Step 3 澄清历史业务需求：`grill-with-docs`，对不明确的业务逻辑、历史设计决策、特殊约束追问。

产物：`docs/onboarding/{project-overview,codebase-map,tech-stack,development-environment,unknowns}.md`

门禁：AI 已能定位核心功能代码、解释主要业务链路、识别构建与测试方式，并明确哪些信息尚未验证。**本阶段原则上只分析，不修改业务代码。**

### P02 架构还原与工程上下文建设（ARCHITECTURE RESTORATION）

核心工具：Matt Pocock Skills + Agent Skills + BMAD Method。目标是**架构还原，不是架构重构**。

- Step 1 `improve-codebase-architecture`：模块职责与边界、模块依赖、业务逻辑与基础设施耦合、公共/内部接口、可测试性、潜在技术债务。发现架构问题不意味着立即解决，先记录，待后续任务涉及该模块时按收益与风险决定治理。
- Step 2 `api-and-interface-design` / `documentation-and-adrs` / `context-engineering`：还原接口契约与历史架构决策，重点记录无法从代码获得的信息（技术选型原因、业务限制、兼容性要求），建立分层工程上下文。
- Step 3 建立三层工程规范（L1 Hooks/CI/Lint/Tests、L2 目录 Rules/AGENTS.md、L3 项目级 CLAUDE.md/AGENTS.md）。

产物：`AGENTS.md`、`CLAUDE.md`、`docs/architecture/{system-overview,module-map,technical-debt}.md`（`init_layout.py` 生成），`api-contracts/`、`adr/`（目录）。`domain-model.md`、`data-flow.md`、具体 ADR 与契约清单**只在能减少不确定性时按需补写**，不由脚本生成；ADR 模板见 `assets/docs/architecture/adr.md.tpl`。真实 `AGENTS.md` 的事实提取与「验证生效」流程、C4 视角与架构适应度函数见 `references/context-engineering-workflow.md` §1–§2。

门禁：三层规范已建立；不重复记录代码中已明确存在的信息。文档不需机械全量生成，价值在于减少后续不确定性。

### P03 测试基线与质量门禁建设（TEST BASELINE）

核心工具：Agent Skills + Superpowers + GStack + CI/CD。**最重要的基础环节之一。**

- Step 1 建立项目运行基线：Build、Type Check、Lint、Unit Test、Integration Test、E2E Test、API Contract、Performance、Security、Git。复用 `test-driven-development`、`ci-cd-and-automation`、`performance-optimization`、`security-and-hardening`、`git-workflow-and-versioning`、`/qa-only`、GitHub Actions。
- Step 2 为无测试的历史代码补充 **Characterization Testing**：理解现有逻辑 → 收集代表性输入 → 记录当前输出 → 编写现有行为测试 → 确认在原始代码上通过 → 执行重构 → 重新运行相同测试。
  - 踩坑：现有行为不一定都是正确行为。若某历史行为本身是 Bug，需明确此次需求是否允许修正它。
  - 完整四阶段（找 seam / 捕获 oracle / 钉住角落 / **故意埋 bug 验网**）、纯重构与有意行为变更的分叉、门禁证据清单见 `references/characterization-testing.md`。
- Step 3 建立**非退化**质量门禁：不必修复全部历史问题，但必须防止新增问题。示例（非实际数据）：通过测试 126→132（增加）、失败测试 3→3（核对是否原有失败）、TypeScript 错误 5→7（存在退化）、Lint 错误 8→8（核对具体错误）、P95 延迟 150→180ms（评估性能退化）。
  - **真正的质量门禁不能只比较错误数量，还需比较具体失败用例、错误位置和测试环境。**

产物：`docs/engineering/{testing-baseline,known-failures,performance-baseline,quality-gates}.md`、`tests/{characterization,unit,integration,e2e}/`、`.github/workflows/{ci.yml,regression.yml}`。

门禁：基线可复现采集，`check_regression.py` 能在本仓库跑通并返回明确结论；无测试区域按 `references/characterization-testing.md` 完成四阶段闭环（含故意埋 bug 验网）与门禁证据清单，特征测试命令须在采 v0 前进入 `checks`，否则不得对该区域做重构或无测试覆盖的行为变更。

---

## B. 增量研发与变更执行

### P04 需求理解与任务分级（TASK CLASSIFICATION）

核心工具：Matt Pocock Skills + OpenSpec + Superpowers。先判断任务类型，再选能力入口，不直接启动完整工作流。详见 `grading-and-routing.md` 与 `tooling-map.md`。

复杂度与风险为独立维度，`Level = max(Complexity, Risk)`。

门禁：任务类型、Level、专项 Workflow 已确定，且已确认接管产物存在。

### P05 变更影响分析与技术方案设计（IMPACT ANALYSIS）

核心工具：OpenSpec + Matt Pocock Skills + Agent Skills + GStack。核心问题：修改这些代码之后还会影响哪些其他功能？

十个影响维度：直接影响、上游影响、下游影响、接口影响、数据影响、状态影响（缓存/Session/Checkpoint）、性能影响、安全影响、测试影响、回退影响。

普通任务只使用相关专项 Skills；跨模块或高风险任务需 `/plan-eng-review` 完整技术评审并明确回归与回退方案。

产物：`change-impact.md`、`technical-design.md`、`regression-plan.md`、`rollback-plan.md`（也可统一写入 OpenSpec `design.md`）；涉及 schema/SQL/索引/字段增删/数据回填时另出 `db-change-plan.md`（见 `references/database-changes.md`），并填实 `rollback-plan.md` 的数据回退项。配置与开关、契约兼容与弃用、并发幂等与缓存一致性、可观测性、依赖供应链、时间/编码/精度语义按 `references/critical-engineering.md` 补进十维影响与回归计划；两者均为按需加载，不新增阶段或脚本。

门禁：变更范围、接口兼容性、核心风险和验证方式明确后才进入正式实施。

### P06 增量规格与实施计划（INCREMENTAL SPEC）

核心工具：OpenSpec + Superpowers + Task Master AI。以 OpenSpec 为需求变更管理核心，通过增量变更逐步完善已有系统规范。

- `/opsx:explore` / `/opsx:propose` 创建 `openspec/changes/<name>/{proposal.md,design.md,tasks.md,specs/<cap>/spec.md}`。
- `writing-plans` + `planning-and-task-breakdown` 拆解为可独立执行、独立验证的任务，每个任务含修改范围、依赖、验收标准、版本提交节点。
- 仅在大量并行任务、多 Agent 或多变更依赖时引入 Task Master（`analyze-complexity`、`expand`、`validate-dependencies`、`next_task`、`set_task_status`）。
- 不要让多套框架同时独立维护相互冲突的任务列表。

示例任务拆解（为 AI Agent 平台增加断点恢复）：补充现有 Runtime 测试 / 定义 Checkpoint 数据结构 / 实现状态持久化 / 实现断点恢复逻辑 / 接入异常处理 / 系统集成，各自带阶段验收标准。

门禁：任务清单有明确验收标准，且测试基线可用。

### P07 隔离开发与分阶段验证（ISOLATED DEVELOPMENT）

核心工具：Superpowers + Agent Skills + GSD Core。核心是可控小步迭代。

- `using-git-worktrees` + `git-workflow-and-versioning` 建立隔离环境。
- 单 Task 执行闭环：读取任务与验收标准 → 确认现有实现与测试基线 → 建立 Worktree/Checkpoint → 编写或补充测试 → 最小必要修改 → 运行新增功能测试 → 运行相关回归测试 → 检查全局工程规则 → 通过则 Git Commit 进入下一任务，否则定位/修复/回退。
- 分阶段 Checkpoint：V0 原始版本 → V1 接口与数据结构 → V2 核心逻辑 → V3 模块集成（失败则停止推进，修复或恢复 V2）。
  - 踩坑：Git 只能恢复代码；数据库迁移、生产数据、外部系统状态需独立备份、隔离环境与回退机制。结构/回填/切读/清理拆成独立 Task，按 expand → migrate → contract 分步发布；DB 门禁（数据对账、执行计划前后对比、回退脚本演练）见 `references/database-changes.md` §5，不得以代码门禁结果代替。
- 长周期任务用 GSD Core（`gsd-discuss-phase` / `gsd-plan-phase` / `gsd-execute-phase` / Verify Phase / Ship Phase）。**同一任务只允许一个主执行编排器。**

门禁：全部 Task 通过验收标准、非退化门禁通过、Checkpoint 链完整。

---

## C. 软件交付与持续演进

### P08 完整回归测试与质量审查（REGRESSION & REVIEW）

核心工具：Superpowers + GStack + Agent Skills + GitHub Actions。

- 六级验证按需选择：L1 Static Check、L2 Unit、L3 Integration、L4 Regression、L5 E2E、L6 Non-functional。
- 独立代码审查：`requesting-code-review` / `/review` / `code-review-and-quality`，覆盖需求一致性、范围一致性、架构一致性、行为兼容性、接口兼容性、数据安全、测试充分性、可维护性八方向。
- 真实用户路径测试：`/qa-only`、`/qa`、`browser-testing-with-devtools`；专项按需 `performance-optimization`、`security-and-hardening`、`accessibility-engineering`。
- 全局规则自动驳回：Hooks/CI 强制检查 → 违反则驳回 → 否则进入代码审查与合并；配合 GitHub 分支保护与必需状态检查。

门禁：按风险选择的验证层级全部通过；独立审查无阻断项；CI 状态检查通过。审查有 `[阻断]` 项时按 `references/bounded-review-loop.md` 走有界「审查 → 修复 → 再审查」循环（≤3 轮、每轮复审查与留证、门禁失败即 `restore`），收敛判据四项全满足才算通过；达到上限或 stall 交人工升级，不得越过本门禁。DB / 配置 / 契约类变更还需完成数据对账、执行计划回归对比、发布后指标观察与回退阈值核对（见 `references/database-changes.md` §5、`references/critical-engineering.md` §4）。

### P09 版本交付与规格归档（DELIVERY & ARCHIVE）

核心工具：GStack + OpenSpec + Agent Skills + CI/CD。保证代码、规格、任务与交付状态一致。

完整流程：功能验收与回归测试 → 更新相关功能规格 → 生成变更说明 → 提交 PR → CI 检查与审批 → 合并代码 → 版本发布与部署后验证 → OpenSpec 变更归档 → 更新任务状态。

生产环境需关注发布后错误率、业务成功率、响应延迟与回退触发条件。不能仅凭 AI 宣称完成就认为成功交付。

门禁：规格已同步、变更已归档、任务状态已更新、发布后监控与回退条件明确。

### P10 工程经验沉淀与体系持续改进（COMPOUND ENGINEERING）

核心工具：Compound Engineering + Agent Skills + Superpowers。若 Agent 曾遇到复杂问题并找到经验证方案，下一次不应重新花费大量上下文探索同一问题。

- `/ce-compound` 写入 `docs/solutions/{architecture,debugging,performance,security,best-practices}/`，记录问题现象、根本原因、解决方案、验证结果、预防机制。
- 经验 → 能力形式：复杂 Bug 解法→工程知识文档；模块开发限制→目录级 Rules；全局约束→AGENTS.md；可重复专业任务→Skills；AI 常遗漏步骤→Workflow；可自动判断的功能问题→自动化测试；可自动判断的规范问题→Lint/Hooks/CI；重要架构决策→ADR。
- 复用 `documentation-and-adrs`、`context-engineering`、`writing-skills`、`bmad-project-context` 完成持续更新。
- 闭环：研发出现问题 → 根因分析 → 方案验证 → `ce-compound` → 更新工程知识 → 更新 Rules/Skills/Workflow → 补充 Tests/Hooks/CI → 下一轮自动复用。
- 上下文固化与保鲜（升级链、`fingerprint` 绑定、过期项回 `unknowns.md` 重判、写回后重跑 `load_rules.py` 验证生效）见 `references/context-engineering-workflow.md` §3；反复出现的审查阻断项按 `references/bounded-review-loop.md` §2 升级为 Tests / Hooks / CI / Rules。

门禁：本次新增经验至少落入一种「运行时可判定」形式（Tests/Hooks/CI）或明确说明为何只能文档化。真正有价值的经验沉淀是减少后续重复问题，而非生成更多文档。
