# 需求分级、影响分析与增量规格（P04–P06）

> 由 `brownfield-workflow` 分级路由后加载，不单独响应原始任务请求。文中路径均相对 skill 根目录；命令约定见 `SKILL.md` 的「启动检查」。
## 目的

回答两个问题：**这个任务该走多重的流程**，以及**改这些代码之后还会影响哪些功能**。详细步骤与门禁见 `references/phases.md`。

## P04 需求理解与任务分级

1. 先按任务类型选能力入口，不直接启动完整研发工作流。映射表见 `references/tooling-map.md`：需求不明确 `grill-me`、业务澄清 `grill-with-docs`、新功能 `/opsx:explore`、方案探索 `brainstorming`、Bug `systematic-debugging`、架构重构 `improve-codebase-architecture`、性能优化 `performance-optimization`、接口变更 `api-and-interface-design`、安全治理 `security-and-hardening`、系统迁移 `deprecation-and-migration`、重大产品需求 `/office-hours` + PRD。
2. 把**复杂度 C0–C4** 与**变更风险 R0–R4** 作为两个独立维度，取 `Level = max(C, R)`：

```
python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C1 -r R3 --root "$PROJECT_ROOT" \
    --rules-report "$PROJECT_ROOT/.brownfield/rules-report.json" --json
```

`--rules-report` 必填且程序会重算指纹校验；无已批准项目级规范（或只有未确认骨架）时风险自动抬到至少 R2。P05 确定改动范围后用 `python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --paths <实际改动文件> --out .brownfield/rules-report.json` 重跑，确认改动路径上的目录级约束（见 `references/rules-loading.md`）。

3. 按 Level 匹配流程（L0 直接修改 / L1 专项 Skill / L2 OpenSpec+Plan+TDD+Review / L3 影响分析+方案审批+分阶段验证 / L4 完整方案+项目级调度+迁移与回退计划），并从 `references/grading-and-routing.md` 选专项 Workflow A–E。

改一行数据库迁移代码虽然复杂度低，但风险高，仍须严格约束。分级价值在于同时避免简单任务过度工程化与复杂任务缺少约束。

## P05 变更影响分析与技术方案

必须覆盖十个维度：直接影响、上游影响、下游影响、接口影响、数据影响、状态影响（缓存/Session/Checkpoint）、性能影响、安全影响、测试影响、回退影响。

1. 用 `/opsx:explore` 探索需求与现有实现；用 `improve-codebase-architecture` 分析架构边界与依赖、`api-and-interface-design` 分析接口兼容性、`deprecation-and-migration` 设计迁移兼容、`security-and-hardening` / `performance-optimization` 分析专项影响、`doubt-driven-development` 验证关键结论。
2. L3/L4 需 `/plan-eng-review` 完整技术评审，并明确回归测试与回退方案。
3. 产出 `change-impact.md`、`technical-design.md`、`regression-plan.md`、`rollback-plan.md`；也可统一写入 OpenSpec 的 `design.md` 以避免重复文档。
4. **专项按需加载**：涉及新建表、字段增删/改类型、索引、SQL 改写、数据回填或迁移脚本时，读 `references/database-changes.md` 并产出 `docs/change/db-change-plan.md`（模板 `assets/docs/change/db-change-plan.md.tpl`），同时填实 `rollback-plan.md` 的数据库回退项；涉及配置与特性开关、契约兼容与弃用、并发幂等与缓存一致性、可观测性、依赖供应链、时间/编码/精度语义时读 `references/critical-engineering.md`，把相关项补进十维影响与 `regression-plan.md`。二者不改变 `stage_docs` 顺序、Level 分级，也不新增阶段或脚本。

**门禁**：变更范围、接口兼容性、核心风险与验证方式明确后才进入实施。

## P06 增量规格与实施计划

以 **OpenSpec** 作为需求变更管理核心，通过一次次增量变更逐步完善已有系统的功能规范，而不是重建完整规格。

```
openspec/changes/<change-name>/
├── proposal.md   # 为什么需要此次变更
├── design.md     # 如何实现以及技术影响
├── tasks.md      # 具体开发任务
└── specs/<capability>/spec.md  # 新增/修改/删除的功能规范
```

1. `/opsx:explore` → `/opsx:propose` 创建变更；模板在 `assets/openspec/`。
2. `writing-plans` + `planning-and-task-breakdown` 拆解为**可独立执行、独立验证**的任务。每个任务必须写明修改范围、依赖关系、验收标准、版本提交节点。
3. 仅在大量并行任务、多 Agent 或多变更依赖时引入 Task Master（`analyze-complexity` / `expand` / `validate-dependencies` / `next_task` / `set_task_status`）。
4. **不要让 OpenSpec、Task Master 和其他框架同时独立维护相互冲突的任务列表**。

补充：归档前用 `/opsx:verify` 校验实现与制品是否一致，`/opsx:update` 修订规划产物，`/opsx:apply` 执行变更任务。这三条是 `references/tooling-map.md` 中经官方文档核实的命令。

**门禁**：任务清单有验收标准，且已确认 `docs/engineering/testing-baseline.md` 基线可用。

**下一份**：门禁通过后加载 `references/stage-implement.md`（P07），仍只加载这一份；顺序同 `grade_task.py` 的 `stage_docs`。
