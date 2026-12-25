# 开源项目 / 命令 / Skill 能力映射

原文复用的开源项目：BMAD Method、Spec Kit、Task Master AI、Superpowers（Greenfield 体系）；Brownfield 体系额外引入 OpenSpec、GStack、GSD Core、Compound Engineering、Matt Pocock Skills、Agent Skills。

> 命令名以各项目官方文档为准；本文标注的 OpenSpec 命令集已通过官方文档核实。工具缺失时走 `brownfield-workflow` 的降级路径，不降低工程约束等级。

## OpenSpec（需求变更管理核心，已核实命令集）

| 命令 | 作用 |
|---|---|
| `/opsx:explore [topic]` | 在提交变更前梳理想法、调查问题、明确需求；零风险思考伙伴，读代码库、比较方案 |
| `/opsx:propose` | 一步创建变更并生成全部规划制品 |
| `/opsx:apply` | 实施变更中的任务 |
| `/opsx:update` | 修订变更的规划产物并保持协调 |
| `/opsx:verify` | 校验实现是否与制品匹配；归档前运行可发现产物与实现偏差 |
| `/opsx:sync [change-name]` | 将增量规格智能合并进主 specs（不归档）；归档时会按需提示 |
| `/opsx:archive [change-name]` | 检查产物与任务完成度，同步增量规格，归档到 `changes/archive/YYYY-MM-DD-<name>/` |
| `/opsx:new` + `/opsx:continue` | 扩展工作流，逐步控制产物创建 |
| `/opsx:ff` | 一次性创建所有规划制品 |
| `/opsx:bulk-archive` | 批量归档并处理规格冲突 |
| `/opsx:onboard` | 完整工作流引导教程 |

默认快捷路径：`explore → propose → apply → archive`（think → agree → build → record）。

**优化补充**：原文只列出 explore/propose/sync/archive；`apply`、`verify`、`update` 补齐了「实施 + 实现与制品一致性校验」的闭环，其中 `/opsx:verify` 正好可用于 P08 的规格一致性检查。

## 按阶段的工具组合

| 阶段 | 核心工具 | 关键 Skill / Command |
|---|---|---|
| P01 | BMAD + Agent Skills + Matt Pocock | `bmad-project-context`、`source-driven-development`、`context-engineering`、`doubt-driven-development`、`grill-with-docs` |
| P02 | Matt Pocock + Agent Skills + BMAD | `improve-codebase-architecture`、`api-and-interface-design`、`documentation-and-adrs`、`context-engineering` |
| P03 | Agent Skills + Superpowers + GStack + CI | `test-driven-development`、`ci-cd-and-automation`、`performance-optimization`、`security-and-hardening`、`git-workflow-and-versioning`、`/qa-only`、GitHub Actions |
| P04 | Matt Pocock + OpenSpec + Superpowers | `grill-me`、`grill-with-docs`、`/opsx:explore`、`brainstorming`、`/office-hours` |
| P05 | OpenSpec + Matt Pocock + Agent Skills + GStack | `/opsx:explore`、`improve-codebase-architecture`、`api-and-interface-design`、`deprecation-and-migration`、`security-and-hardening`、`performance-optimization`、`doubt-driven-development`、`/plan-eng-review` |
| P06 | OpenSpec + Superpowers + Task Master | `/opsx:explore`、`/opsx:propose`、`writing-plans`、`planning-and-task-breakdown`；`analyze-complexity`、`expand`、`validate-dependencies`、`next_task`、`set_task_status` |
| P07 | Superpowers + Agent Skills + GSD Core | `using-git-worktrees`、`writing-plans`、`executing-plans`、`subagent-driven-development`、`test-driven-development`、`systematic-debugging`、`verification-before-completion`、`incremental-implementation`、`code-simplification`、`context-engineering`、`git-workflow-and-versioning`；`gsd-discuss-phase`、`gsd-plan-phase`、`gsd-execute-phase`、Verify Phase、Ship Phase |
| P08 | Superpowers + GStack + Agent Skills + GitHub Actions | `requesting-code-review`、`/review`、`code-review-and-quality`、`/qa-only`、`/qa`、`browser-testing-with-devtools`、`accessibility-engineering` |
| P09 | GStack + OpenSpec + Agent Skills + CI/CD | `/gstack-ship`、`git-workflow-and-versioning`、`shipping-and-launch`、`ci-cd-and-automation`、`observability-and-instrumentation`、`/opsx:sync`、`/opsx:archive`、`set_task_status` |
| P10 | Compound Engineering + Agent Skills + Superpowers | `/ce-compound`、`documentation-and-adrs`、`context-engineering`、`writing-skills`、`bmad-project-context` |

## 本 skill 自带的确定性脚本（不依赖上述任何项目）

| 脚本 | 替代/补强 |
|---|---|
| `load_rules.py` | 把「读取项目级规范与目录级 rules」变成只读、带指纹自校验的发现报告；支持 monorepo 继承仓库根规范、`{a,b}`/目录 `--paths`、`repo_rule_dirs` 提示 |
| `grade_task.py` | 把 C/R 分级与路由从人工判断变成可复现计算（报告必填，缺失规范自动抬风险；冲突确认持久化到 `.brownfield/rule-priority.json`，规则变化即失效） |
| `init_layout.py` | 幂等生成全部产物骨架 |
| `capture_baseline.py` | 把 P03 的「运行基线」变成结构化、可比对的数据；自动探测 npm / pytest / go / cargo / make / Maven / Gradle / dotnet / Django；输出摘要前剔除时间戳、耗时等易变 token |
| `check_regression.py` | 把「非退化质量门禁」变成 CI 可调用的退出码；默认根取基线 `environment.root`，支持内建 Maven/JUnit、Gradle、.NET、Go 失败格式 |
| `checkpoint.py` | 把 P07 的 Worktree 与分阶段恢复变成可重复操作；`--root` 为子包时自动解析到 git 仓库根 |
