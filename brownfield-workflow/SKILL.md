---
name: brownfield-workflow
description: 面向历史项目（Brownfield）的 AI Coding 工程化工作流总入口，单包自带全部阶段指令与确定性脚本。当需要在已有代码仓库上做需求开发、Bug 修复、重构、性能优化、接口变更、系统迁移，或新建表、历史表增删字段、索引与 SQL 优化、数据回填迁移，或需要为存量项目写真实 AGENTS.md 规范、还原架构与写 ADR、固化工程上下文、给无测试代码补特征测试、走审查-修复-再审查有界循环，且需要先理解存量系统、控制变更影响、防止功能退化并可恢复时使用。负责任务分级、按 Level 自动路由 P01–P10 阶段指令、质量门禁与 Checkpoint 管理；也用于首次接管历史项目或建立非退化研发体系。
metadata:
  display_name: Brownfield 研发工作流
  display_description: 面向历史项目的 AI Coding 工程化工作流总入口：任务分级、按 Level 自动路由阶段指令、规范加载、非退化基线与门禁、Checkpoint 恢复。
agent_created: true
---

# Brownfield 研发工作流（总入口）

## 目的

把「从零开发」的研发思路切换为「安全演进存量系统」。核心不是让 AI 更快生成代码，而是让每次变更**可执行、可验证、可恢复**。

五项增强能力贯穿全程：代码库理解、工程上下文建设、变更影响分析、非退化与回归验证、版本保存与故障恢复。

## 何时使用

- 首次接入一个已开发数月/数年的历史项目
- 在已有代码库上收到新需求、Bug、重构、性能优化、接口变更、迁移任务
- 需要判断「该走完整流程还是轻量流程」
- 需要阻止 AI 破坏公共 API、核心架构、既有安全约束或已有功能
- 需要新建表、给历史表增删字段、加/删索引、数据回填或改写慢查询 SQL
- 需要为存量项目写一份真实 `AGENTS.md`、还原架构/写 ADR、固化并保鲜工程上下文
- 需要给无测试的历史代码补特征测试，或让审查发现的问题走有界修复循环

不适用于全新项目从零搭建（Greenfield）。

## 铁律（违反即停止推进）

1. **先理解，后修改**：未完成接管基线前，不修改业务代码。
2. **同一任务只允许一个主执行编排器**：常规任务用 Superpowers，长周期跨 Session 任务可用 GSD Core；OpenSpec 只负责需求规格与变更记录。禁止多套框架重复规划、拆解、调度同一任务。
3. **能够通过程序强制执行的规则，不依靠 Prompt 约束**：Skills 指导 AI 正确工作，确定性程序验证 AI 的工作结果。
4. **不比较错误数量，比较具体失败用例、错误位置与测试环境**。
5. **出现未经批准的功能退化，立即停止推进**，修复或回退到上一个通过的 Checkpoint。
6. **不得通过删除/跳过测试掩盖问题；不得在功能开发中引入无关重构**。
7. **Git 只恢复代码**：数据库迁移、生产数据、外部系统状态需要独立备份、隔离环境与回退机制。

## 启动检查（每次任务第一步）

命令统一约定：`BROWNFIELD_SCRIPTS` = 本 skill 的 `scripts/` **绝对路径**，`PROJECT_ROOT` = 目标项目根绝对路径。所有脚本都用 `--root "$PROJECT_ROOT"`，不要 `cd` 进 skill 目录。本 skill 自带全部脚本、references 与模板，**单目录即可运行**，无跨 skill 依赖。

1. 加载工程规范（确定性发现，不靠 Prompt）：

   ```
   python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --out .brownfield/rules-report.json
   ```

   启动阶段**不带 `--paths`**（此时还不知道改动范围，先全量盘点）；P05 确定改动范围后用 `--paths <实际改动文件>` 重跑。报告列出 L3 项目级 `AGENTS.md`/`CLAUDE.md` 与 L2 目录级 rules（`order` 越大越具体，冲突时优先），并带 `schema`/`fingerprint`/`project_files` 供分级脚本自校验。只读 `loaded` 中与本次任务相关的文件；`conflicts` 非空先人工确认优先级，不静默合并，确认后以 `grade_task.py --ack-conflicts` 持久化到 `.brownfield/rule-priority.json`（同一冲突集不再重复询问，规则文件一改自动失效）。`--root` 为 monorepo 子包时自动继承仓库根规范（`inherited: true`，`path` 形如 `../../AGENTS.md`）；`repo_rule_dirs` 列出的仓库根 rules 不自动加载，需人工读取。**规范不存在或只有未确认骨架时按 `references/rules-loading.md` 第 5 节降级**：铁律 + 七条最低基线立即生效、缺失登记 `unknowns.md`、骨架标 `[待确认]`、门禁不降级，绝不臆造规范。
2. 检查接管产物是否存在：`docs/onboarding/`、`docs/architecture/`、`docs/engineering/testing-baseline.md`。
   - 缺失 → 自动加载 `references/stage-onboarding.md`（P01–P03）完成只读接管，完成后回到启动检查再继续。
   - 存在 → 只读取与本次任务相关的上下文，不重新分析整个仓库。
3. 计算研发约束等级并确定流程路由（`--rules-report` **必填**，程序会重算指纹校验报告，伪造/过期/跨项目一律拒绝）：

   ```
   python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C2 -r R2 --root "$PROJECT_ROOT" \
       --rules-report "$PROJECT_ROOT/.brownfield/rules-report.json" --json
   ```

   C/R 按 `references/grading-and-routing.md` 判定；报告标记无已批准规范时，风险自动抬到至少 R2。存在规则冲突时首次需人工确认并追加 `--ack-conflicts`（写入 `.brownfield/rule-priority.json`，之后同签名自动放行）。

## 任务分级与路由

复杂度 C0–C4 与风险 R0–R4 为两个独立维度，`Level = max(Complexity, Risk)`。完整定义见 `references/grading-and-routing.md`，工具映射见 `references/tooling-map.md`。注意：本表 `L0–L4` 是流程等级；三层工程规范的 `L1–L3`、六级验证的 `L1–L6` 是另两套独立编号，勿混。

| Level | 流程 | 自动加载的阶段指令 |
|---|---|---|
| L0 | 直接修改 + 基础验证 | 无需 |
| L1 | 专项 Skill + 局部测试 + 提交 | `references/stage-implement.md` |
| L2 | 影响分析 + 增量规格 + Plan + TDD + Review | `stage-change.md` → `stage-implement.md` → `stage-deliver.md`（均在 `references/`） |
| L3 | 影响分析 + 方案审批 + 分阶段验证 | `stage-change.md` → `stage-implement.md` → `stage-deliver.md`（均在 `references/`） |
| L4 | 完整技术方案 + 项目级调度 + 迁移与回退计划 | 同 L3 三份 + Workflow E |

**自动路由**：4 份阶段指令只在 `references/stage-*.md`，不注册为独立 skill、不响应原始任务请求。启动检查发现接管产物缺失 → 先加载 `references/stage-onboarding.md`，完成后回到启动检查；其余按上表 Level 逐份加载，**只加载当前阶段那一份**，通过该阶段门禁后再读下一份（Progressive Disclosure），不得一次性把四份全灌进上下文，也不得跳过启动检查直接进阶段。`grade_task.py --json` 的 `stage_docs` 就是上表对应的待加载顺序（不含由启动检查第 2 步单独决定的 `stage-onboarding.md` 接管分支）；每通过一份的门禁，再读 `stage_docs` 的下一项，不提前加载。

```
python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C2 -r R2 --root "$PROJECT_ROOT" \
    --rules-report "$PROJECT_ROOT/.brownfield/rules-report.json"
python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C1 -r R3 --root "$PROJECT_ROOT" \
    --rules-report "$PROJECT_ROOT/.brownfield/rules-report.json" --json
```

L2 及以上必须按 `references/grading-and-routing.md` 中的专项 Workflow（A–E）选择能力组合，不得每次重新生成 PRD、架构文档和完整实施计划。

**专项加载（按需，不改上面的阶段顺序、不改 `stage_docs`、不改 Level）**：`references/` 下除 4 份阶段指令外还有 2 份专项规范与 3 份专项工作流。全部遵守 Progressive Disclosure —— **按当前 Task 相关性择一或只读相关小节，不得一次全灌进上下文**。下表只列主要触发时机，完整挂点见各文档末尾的挂点表。

| 触发条件 | 加载时机 | 文档 |
|---|---|---|
| 数据库/SQL/索引/字段增删/数据迁移 | P05 | `references/database-changes.md` |
| 配置开关、契约兼容、并发幂等、可观测性、依赖供应链、时间/编码/精度构成主要风险 | P05 | `references/critical-engineering.md` 相关小节 |
| 为存量项目写真实 `AGENTS.md`、架构还原与 ADR、上下文固化与保鲜 | P01/P02/P05/P10 | `references/context-engineering-workflow.md` 相关小节 |
| 给无测试历史代码补特征测试、重构前锁行为 | P03 / P07 局部 | `references/characterization-testing.md` |
| 独立审查后有阻断项需修复并复审查 | P07 / P08 | `references/bounded-review-loop.md` |

3 份「专项工作流」只是**按需规范 + 证据清单**：不注册为独立 skill、不新增阶段或脚本、不改变 `grade_task.py` 的 `ROUTES` / `artifacts`，也不与铁律 2 的单一主执行编排器冲突。外部工具（Ralph Loop、Superpowers、ApprovalTests 等）缺失时按降级路径用自带脚本与 `assets/` 模板执行同一套流程。

## 三条主线 / 十个阶段

| 主线 | 阶段 | 阶段指令 |
|---|---|---|
| A 初始化与接管（首次执行，后续按需更新） | P01 代码库扫描与项目理解、P02 架构还原与工程上下文、P03 测试基线与质量门禁 | `references/stage-onboarding.md` |
| B 增量研发（每次任务循环） | P04 需求理解与任务分级、P05 变更影响分析与技术方案、P06 增量规格与实施计划、P07 隔离开发与分阶段验证 | `references/stage-change.md`、`references/stage-implement.md` |
| C 交付与持续演进 | P08 完整回归与质量审查、P09 版本交付与规格归档、P10 工程经验沉淀与体系更新 | `references/stage-deliver.md` |

每阶段的目标、步骤、交付产物与**阶段门禁**见 `references/phases.md`。门禁未通过不得进入下一阶段。

## 确定性能力（`scripts/`）

采用单一事实源：脚本、references 与模板全部集中在本 skill 一个目录内，阶段指令只作为 `references/stage-*.md` 由本 SKILL.md 路由加载，无跨 skill 相对引用、无重复副本。

| 脚本 | 作用 | 典型时机 |
|---|---|---|
| `scripts/load_rules.py` | 只读发现 L3/L2 规范、按 `--paths` 过滤、输出缺失/冲突/事实来源与风险建议 | 任务启动（第一步） |
| `scripts/grade_task.py` | 计算 Level；`--rules-report` 在无项目级规范时自动抬高 R | 任务启动 |
| `scripts/init_layout.py` | 幂等生成 `docs/`、`openspec/`、`.claude/rules/`、`.github/workflows/` 骨架 | P01–P03 |
| `scripts/capture_baseline.py` | 运行配置的检查命令，采集 Build/TypeCheck/Lint/Test/Performance 基线到 JSON | P03、每个 Checkpoint |
| `scripts/check_regression.py` | 比对两次基线，按具体失败用例/错误位置判定退化，退出码即门禁 | 每个 Task 闭环、P08 |
| `scripts/checkpoint.py` | 建立 Git Worktree、记录/列出/恢复 Checkpoint | P07 |

推荐闭环：

```
capture_baseline.py --root "$PROJECT_ROOT" --out .brownfield/baseline-v0.json
   → 执行最小必要修改
   → capture_baseline.py --root "$PROJECT_ROOT" --out .brownfield/baseline-v1.json
   → check_regression.py --before "$PROJECT_ROOT/.brownfield/baseline-v0.json" \
       --after "$PROJECT_ROOT/.brownfield/baseline-v1.json" --out .brownfield/gates/v1.json
   → 通过则 checkpoint.py commit --gate-passed --gate-evidence <gate 文件>；失败则 restore
```

`--gate-passed` 必须配 `--gate-evidence`（`check_regression.py --out` 产物）；程序会校验证据必备字段、重算两份基线 sha256、强制 `git_head` 等于当前 HEAD，干净工作区不产生 gate-passed 记录，不能自证。`capture_baseline.py` 通过 `.brownfield/config.json` 读取项目自定义检查命令；`checks` 为空时自动探测常见构建/测试命令（npm / pytest / go / cargo / make / Maven / Gradle / dotnet / Django 等），探测失败标记为 `unknown`、无可用检查则拒绝生成空基线。输出摘要前会剔除时间戳、耗时、地址、临时路径等易变 token，避免非确定性输出误报 `output_drift`；内建 Maven/JUnit、Gradle、.NET、Go 失败格式，其他格式在 check 里用 `failure_pattern` 指定（捕获组只取稳定标识）。`check_regression.py` 未传 `--root` 时取 before 基线的 `environment.root`；`checkpoint.py` 的 `--root` 可为仓库子目录，自动解析到 git 仓库根。配置格式见 `assets/config.example.json`。

## 三层工程规范

- **L1 工具强制约束**：Hooks / CI / Lint / Tests，自动驳回违规修改。
- **L2 模块级规范**：目录 rules、`AGENTS.md`，定义不同模块的开发约束。
- **L3 项目级规范**：`CLAUDE.md`、`AGENTS.md`（兼容遗留 `.cursorrules` / `.windsurfrules`），全局原则与工作流路由。

**加载协议**（分层、就近覆盖、相关性过滤、缺失降级、门禁联动）见 `references/rules-loading.md`；全局工程约束清单与反模式见 `references/constraints.md`；模板见 `assets/AGENTS.md.tpl`、`assets/CLAUDE.md.tpl`、`assets/rules/`。

规范缺失是**隐性历史约束不可考的高风险信号**，不是「没有约束」：最低基线立即生效、风险自动抬升、骨架标 `[待确认]` 且**未确认骨架不计入已批准规范**（`load_rules.py` 的 `unconfirmed`），不得凭 README 臆造规范，也不得因此跳过基线与门禁。**写进文件不等于被读到**：为存量项目提取真实约定、批准并验证生效的流程见 `references/context-engineering-workflow.md` §1；架构决策记录与可执行架构约束见 §2；上下文保鲜见 §3。

## 资源索引

- `references/phases.md` — 十阶段详细步骤、产物清单、阶段门禁
- `references/grading-and-routing.md` — C/R 分级、L0–L4 流程、五种专项 Workflow（A–E）
- `references/tooling-map.md` — 开源项目 / 命令 / Skill 能力映射（含已验证的 OpenSpec 命令集）
- `references/constraints.md` — 三层规范、全局约束、反模式与踩坑提示
- `references/rules-loading.md` — 规范加载协议与规范缺失时的降级策略
- `references/database-changes.md` — 新建表、历史表增删字段、索引/SQL 优化、迁移与回退、DB 门禁
- `references/critical-engineering.md` — 配置/开关、契约兼容、并发幂等、缓存一致性、可观测性、依赖供应链、数据语义
- `references/context-engineering-workflow.md` — 真实 `AGENTS.md` 事实提取、架构还原/ADR/fitness function、上下文固化与保鲜
- `references/characterization-testing.md` — 特征测试四阶段（seam / oracle / 钉角落 / 埋 bug 验网）与门禁挂点
- `references/bounded-review-loop.md` — 有界「审查 → 修复 → 再审查」循环、收敛判据与留证
- `references/stage-onboarding.md` — P01–P03 首次接管（只分析，不改业务代码）
- `references/stage-change.md` — P04–P06 分级、影响分析、增量规格
- `references/stage-implement.md` — P07 隔离开发、门禁与 Checkpoint
- `references/stage-deliver.md` — P08–P10 验证、交付与经验沉淀
- `assets/` — 全部文档、规范、OpenSpec 变更、CI 工作流模板

## 降级路径

未安装 BMAD / OpenSpec / Superpowers / GStack 等外部项目时，不阻塞流程：用 `git log` / `blame` / `diff` 做代码演进分析，用 `assets/` 模板手工维护增量规格，用本 skill 的脚本完成基线与门禁。**工具缺失降低的是自动化程度，不是工程约束等级**——L3/L4 任务的审批、影响分析、回退计划仍然必须执行。3 份专项工作流同样不依赖外部实现：无 ApprovalTests / Structurizr / Ralph Loop 等工具时，用自有脚本、`tests/characterization/` 与 `assets/docs/change/review-loop-log.md.tpl` 的留证表执行等价流程，门禁要求不降低。

CI 模板要求脚本随仓库落地（项目级副本）且首次接管必须替换两处 TODO；`baseline-v0.json` 与 `config.json` 由 `git diff --exit-code` 保护，防止 PR 自改基线洗白退化。
