---
name: brownfield-implement
description: 历史项目 Phase 07 隔离开发与分阶段验证。当开始按已批准的实施计划写代码，需要建立 Git Worktree 隔离环境、执行单 Task 的 TDD 闭环、运行非退化门禁、建立分阶段 Checkpoint 并在失败时停止推进或恢复时使用。也用于常规 Bug 修复与增量功能开发的执行阶段。 本 skill 由 brownfield-workflow 分级路由后进入，不单独响应原始任务请求。
agent_created: true
---

# 隔离开发与分阶段验证（P07）

## 目的

核心不是尽快生成代码，而是**以可控的小步迭代完成任务**。详细步骤与门禁见 `../brownfield-workflow/references/phases.md`。

## 前置

- 已通过 P05/P06 门禁，且 `Level >= L1`
- 已加载 `brownfield-workflow` 的铁律
- 检查 `docs/engineering/testing-baseline.md` 与 `.brownfield/baseline-v0.json`
- 已有 `.brownfield/rules-report.json`；`conflicts` 非空时先人工确认优先级

## Step 1 建立隔离环境

```
python "$BROWNFIELD_SCRIPTS/checkpoint.py" --root "$PROJECT_ROOT" worktree --name <change-name>
# worktree 命令会输出后续需带 --root "<worktree 路径>" 的完整命令
```

或复用 `using-git-worktrees` + `git-workflow-and-versioning` 建立分支、提交与版本规范。复杂任务必须隔离，减少不同任务间的文件修改冲突。

## Step 2 单 Task 执行闭环（每个可独立验证的阶段都跑，不集中到最后）

```
读取任务与验收标准
  → 确认现有实现与测试基线
  → 建立 Worktree / Checkpoint
  → 编写或补充测试（TDD）
  → 执行最小必要修改
  → 运行新增功能测试
  → 运行相关回归测试
  → 检查全局工程规则
  → 通过？ 否：定位 / 修复 / 回退    是：Git Commit → 下一任务
```

闭环中的「检查全局工程规则」= 核对 `load_rules.py` 报告的 `loaded` / `conflicts` / `minimum_baseline`，不凭记忆；改动路径变化时用 `--paths` 重跑（见 `../brownfield-workflow/references/rules-loading.md`）。

确定性门禁（推荐每个 Task 执行一次）：

```
python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "$PROJECT_ROOT" --out .brownfield/baseline-vN.json
python "$BROWNFIELD_SCRIPTS/check_regression.py" \
    --before "$PROJECT_ROOT/.brownfield/baseline-v0.json" \
    --after "$PROJECT_ROOT/.brownfield/baseline-vN.json" --out .brownfield/gates/vN.json
```

`check_regression.py` 非零退出即**停止推进**，按 `brownfield-workflow` 铁律修复或恢复。

## Step 3 分阶段 Checkpoint

```
V0 原始版本（基线已记录） → V1 接口与数据结构（验证通过）
  → V2 核心逻辑（验证通过） → V3 模块集成（验证失败）
  → 停止推进 → 修复问题，或恢复至 V2
```

```
python "$BROWNFIELD_SCRIPTS/checkpoint.py" --root "$PROJECT_ROOT" commit \
    --label "V2 core logic" --gate-passed --gate-evidence .brownfield/gates/vN.json
python "$BROWNFIELD_SCRIPTS/checkpoint.py" --root "$PROJECT_ROOT" list
python "$BROWNFIELD_SCRIPTS/checkpoint.py" --root "$PROJECT_ROOT" restore --label "V2 core logic"
```

即使后续出现严重问题，也保留前面已验证通过的成果。

**踩坑**：Git 版本管理只能恢复代码。数据库迁移、生产数据修改、外部系统状态变化，需要独立的数据备份、隔离环境和回退机制；`restore` 前必须确认这些状态不会因此失配。

## Step 4 能力组合与编排器约束

执行期复用 `writing-plans` / `executing-plans` / `subagent-driven-development` / `test-driven-development` / `systematic-debugging` / `verification-before-completion`（Superpowers），以及 `incremental-implementation` / `code-simplification` / `context-engineering` / `git-workflow-and-versioning`（Agent Skills）。

**同一任务只允许一个主执行编排器**：常规任务用 Superpowers；跨多 Session、大量上下文、多阶段的长周期任务可用 GSD Core（`gsd-discuss-phase` → `gsd-plan-phase` → `gsd-execute-phase` → Verify Phase → Ship Phase）。OpenSpec 只承担需求规格与变更记录。禁止同时启动多个完整工作流重复规划、拆解、调度。

## 门禁

全部任务通过各自验收标准；`check_regression.py` 通过；无未经批准的额外修改；Checkpoint 链完整可追溯。之后进入 `brownfield-deliver`（P08）。
