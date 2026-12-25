# 任务分级、流程路由与五种专项工作流

## 1. 任务类型 → 首选能力入口

收到新任务先判断类型，不直接启动完整研发工作流，不每次重新生成 PRD、架构文档和完整实施计划。

| 任务类型 | 首选 Skill / Command | 来源 |
|---|---|---|
| 需求不明确 | `grill-me` | Matt Pocock |
| 已有业务需求澄清 | `grill-with-docs` | Matt Pocock |
| 新功能开发 | `/opsx:explore` | OpenSpec |
| 功能方案探索 | `brainstorming` | Superpowers |
| Bug 修复 | `systematic-debugging` | Superpowers |
| 架构重构 | `improve-codebase-architecture` | Matt Pocock |
| 性能优化 | `performance-optimization` | Agent Skills |
| 接口变更 | `api-and-interface-design` | Agent Skills |
| 安全治理 | `security-and-hardening` | Agent Skills |
| 系统迁移 | `deprecation-and-migration` | Agent Skills |
| 重大产品需求 | `/office-hours`、PRD 工作流 | GStack、BMAD |

## 2. 复杂度与风险：两个独立维度

| 等级 | 任务复杂度 C |
|---|---|
| C0 | 文案、样式等微小修改 |
| C1 | 简单功能或局部 Bug |
| C2 | 独立功能模块 |
| C3 | 跨模块复杂开发 |
| C4 | 系统级架构改造 |

| 等级 | 变更风险 R |
|---|---|
| R0 | 不影响核心业务 |
| R1 | 影响局部功能 |
| R2 | 影响公共接口或核心业务 |
| R3 | 涉及权限、数据或生产稳定性 |
| R4 | 高影响、难以恢复的变更 |

**Level = max(Complexity, Risk)**。例：修改一行数据库迁移代码，实现复杂度低但风险高，仍需严格研发约束。

**专项风险判定口径**：涉及数据库 schema / 字段增删 / 索引 / 数据回填 / 迁移脚本的任务，P04 判 **R3 起步**；大表在线 DDL、删字段、跨服务数据迁移判 **R4**，即使实现复杂度低也不得降为 L0/L1（详见 `references/database-changes.md`）。`grade_task.py` 不自动识别 schema 变更，只按 `-c/-r` 与规范报告自校验/抬 ≥R2，因此必须显式传 `-r R3` / `-r R4` 并把 `--json` 证据路径记入 `docs/change/db-change-plan.md`；否则会落到 L2，缺少 `technical-design` / `rollback-plan` 等产物。配置与开关、契约兼容、并发幂等等非数据库关键约束的判定见 `references/critical-engineering.md`。

「分级机制」是自定义的工程治理方案，不是某个开源项目的原生标准；价值在于同时避免简单任务过度工程化与复杂任务缺少必要约束。用 `scripts/grade_task.py` 计算，避免人工判断漂移。

## 3. Level → 流程

| Level | 推荐研发流程 | 必做产物 |
|---|---|---|
| L0 | 直接修改 + 基础验证 | 基础验证记录 |
| L1 | 专项 Skill + 局部测试 + 提交 | 局部测试、原子提交 |
| L2 | OpenSpec + Plan + TDD + Review | 增量规格、实施计划、Review |
| L3 | 影响分析 + 方案审批 + 分阶段验证 | change-impact、technical-design、regression/rollback plan、Checkpoint 链 |
| L4 | 完整技术方案 + 项目级调度 + 迁移与回退计划 | L3 全部 + 迁移方案 + 灰度/回退预案 |

## 4. 五种专项工作流（日常不执行全部十阶段）

### Workflow A：常规 Bug 修复（核心组合 Superpowers）

```
systematic-debugging → 复现问题 → 定位根因
  → test-driven-development → 编写失败测试 → 最小范围修复
  → verification-before-completion → 相关回归测试 → Git Commit
```

核心原则：**只修复当前问题，不顺带进行无关重构。**

### Workflow B：增量功能开发（核心组合 OpenSpec + Superpowers）

```
grill-with-docs → /opsx:explore（变更影响分析）→ /opsx:propose
  → writing-plans → using-git-worktrees
  → TDD + Incremental Implementation
  → Review + Regression + CI → OpenSpec Archive
```

历史项目中最主要的功能开发工作流。

### Workflow C：架构重构（Matt Pocock Skills + Agent Skills + Superpowers）

```
improve-codebase-architecture → 模块耦合与依赖分析
  → Characterization Tests → api-and-interface-design → /plan-eng-review
  → 分阶段重构 → 每阶段验证与版本提交 → 完整回归测试 → 更新 ADR
```

核心原则：**在没有明确行为变更需求的情况下，重构应该保持原有可观察行为。**

### Workflow D：性能优化（Agent Skills + Superpowers）

```
performance-optimization → 建立 Benchmark 基线 → Profiling
  → 定位真实性能瓶颈 → 制定优化方案 → 最小化实施
  → 重新 Benchmark → 功能回归测试 → 沉淀优化经验
```

必须使用可比较的测量结果，不依靠 AI 主观判断代码是否变快。

### Workflow E：大型系统迁移（OpenSpec + Task Master + GSD Core + Agent Skills）

```
deprecation-and-migration → 技术方案设计 → 兼容性与迁移方案
  → OpenSpec 变更管理 → Task Master 任务依赖分析
  → GSD Core 分阶段执行 → 数据验证与回归测试
  → 灰度发布 → 部署验证与回退准备
```

## 5. 编排器唯一性

常规任务使用 Superpowers；长周期复杂任务可用 GSD Core；OpenSpec 主要承担需求规格与变更记录。**不要同时启动多个完整工作流，让它们重复规划、拆解和调度相同任务。**

按需加载的专项规范 / 专项工作流（见 `SKILL.md` 的「专项加载」表）属于**当前阶段内的规范与证据清单**，不改变本文件的 C/R 判定、`Level = max(Complexity, Risk)`、`ROUTES` / `stage_docs` / `artifacts`，也不构成第二套编排器。
