# 隔离开发与分阶段验证（P07）

> 由 `brownfield-workflow` 分级路由后加载，不单独响应原始任务请求。文中路径均相对 skill 根目录；命令约定见 `SKILL.md` 的「启动检查」。
## 目的

核心不是尽快生成代码，而是**以可控的小步迭代完成任务**。详细步骤与门禁见 `references/phases.md`。

## 前置

- 已通过 P05/P06 门禁，且 `Level >= L1`
- 已按 `SKILL.md` 加载铁律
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

闭环中的「检查全局工程规则」= 核对 `load_rules.py` 报告的 `loaded` / `conflicts` / `minimum_baseline`，不凭记忆；改动路径变化时用 `--paths` 重跑（见 `references/rules-loading.md`）。

局部修复若出现审查阻断项，按 `references/bounded-review-loop.md` 走**有界**「审查 → 修复 → 再审查」循环（默认 ≤3 轮、每轮留证到 `docs/change/review-loop-log.md`、门禁失败即 `restore`）；它只是本阶段验证子过程，不新增编排器。无测试区域先按 `references/characterization-testing.md` 建特征测试网。

确定性门禁（推荐每个 Task 执行一次）：

```
python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "$PROJECT_ROOT" --out .brownfield/baseline-vN.json
python "$BROWNFIELD_SCRIPTS/check_regression.py" \
    --before "$PROJECT_ROOT/.brownfield/baseline-v0.json" \
    --after "$PROJECT_ROOT/.brownfield/baseline-vN.json" --out .brownfield/gates/vN.json
```

`check_regression.py` 非零退出即**停止推进**，按 `SKILL.md` 铁律修复或恢复。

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

**踩坑**：Git 版本管理只能恢复代码。数据库迁移、生产数据修改、外部系统状态变化，需要独立的数据备份、隔离环境和回退机制；`restore` 前必须确认这些状态不会因此失配。涉及 schema / 索引 / 回填的每个 Task，按 `references/database-changes.md` §5 的门禁清单额外做数据对账（行数/空值率/校验和、双写对账）与执行计划前后对比；`check_regression.py` 通过**不能代替** DB 门禁。发布顺序遵循 expand → migrate → contract，迁移脚本先于依赖它的代码发布，清理旧结构放到观察期之后。

## Step 4 能力组合与编排器约束

执行期复用 `writing-plans` / `executing-plans` / `subagent-driven-development` / `test-driven-development` / `systematic-debugging` / `verification-before-completion`（Superpowers），以及 `incremental-implementation` / `code-simplification` / `context-engineering` / `git-workflow-and-versioning`（Agent Skills）。

**同一任务只允许一个主执行编排器**：常规任务用 Superpowers；跨多 Session、大量上下文、多阶段的长周期任务可用 GSD Core（`gsd-discuss-phase` → `gsd-plan-phase` → `gsd-execute-phase` → Verify Phase → Ship Phase）。OpenSpec 只承担需求规格与变更记录。禁止同时启动多个完整工作流重复规划、拆解、调度。

## 门禁

全部任务通过各自验收标准；`check_regression.py` 通过；无未经批准的额外修改；Checkpoint 链完整可追溯。若本阶段走过有界修复循环，还需满足 `references/bounded-review-loop.md` 的收敛判据四项并完成 `docs/change/review-loop-log.md` 留证。之后加载 `references/stage-deliver.md`（P08）。
