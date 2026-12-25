# 回归、交付与经验沉淀（P08–P10）

> 由 `brownfield-workflow` 分级路由后加载，不单独响应原始任务请求。文中路径均相对 skill 根目录；命令约定见 `SKILL.md` 的「启动检查」。
## 目的

从系统层面验证本次变更是否引入新问题，并保证**代码、需求规格、项目任务与实际交付状态一致**。详细步骤与门禁见 `references/phases.md`。

## P08 完整回归测试与质量审查

1. 按任务风险与影响范围选择**六级验证**中的层级，不盲目全跑：L1 Static Check（Lint/类型/依赖）、L2 Unit、L3 Integration、L4 Regression（原有功能与接口兼容性）、L5 E2E、L6 Non-functional（性能/安全/稳定性）。
2. 用确定性脚本复核非退化：

```
python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "$PROJECT_ROOT" --out .brownfield/baseline-final.json
python "$BROWNFIELD_SCRIPTS/check_regression.py" \
    --before "$PROJECT_ROOT/.brownfield/baseline-v0.json" \
    --after "$PROJECT_ROOT/.brownfield/baseline-final.json" --out .brownfield/gates/final.json
```

3. 独立代码审查（`requesting-code-review` / `/review` / `code-review-and-quality`）。不只判断新增代码是否正确，还需检查八个方向：需求一致性、范围一致性、架构一致性、行为兼容性、接口兼容性、数据安全、测试充分性、可维护性。若审查出现 `[阻断]` 项，按 `references/bounded-review-loop.md` 走**有界**「审查 → 修复 → 再审查」循环：默认 ≤3 轮、每轮对修复 diff 与全部阻断项复审查、`check_regression.py` 过门禁、一行一轮记入 `docs/change/review-loop-log.md`；达到上限或 stall 输出阻塞清单交人工，不输出假完成宣告。
4. Web 应用执行真实用户路径测试（`/qa-only`、`/qa`、`browser-testing-with-devtools`）；按需 `performance-optimization`、`security-and-hardening`、`accessibility-engineering`。
5. 建立**全局规则自动驳回机制**：把可自动验证的约束转成 Git Hooks / 测试 / CI 规则，配合分支保护与必需状态检查。模板见 `assets/ci/`。

```
Agent 提交代码 → Hooks / CI 强制检查 → 违反全局约束？ 是：驳回 → 否：代码审查 → 允许合并
```

Skills 负责指导 AI 正确工作，确定性程序负责验证 AI 的工作结果。

## P09 版本交付与规格归档

```
功能验收与回归测试 → 更新相关功能规格 → 生成变更说明 → 提交 PR
→ CI 检查与审批 → 合并代码 → 版本发布与部署后验证
→ OpenSpec 变更归档 → 更新任务状态
```

能力：`/gstack-ship`、`git-workflow-and-versioning`、`shipping-and-launch`、`ci-cd-and-automation`、`observability-and-instrumentation`、`/opsx:sync`、`/opsx:archive`、`set_task_status`。

生产环境还需关注发布后错误率、业务成功率、响应延迟与回退触发条件。**不能仅凭 AI 宣称任务完成，就认为软件已成功交付。** DB / 配置 / 契约类变更的发布后验证与观察期口径见 `references/database-changes.md` §5 与 `references/critical-engineering.md` §4；观察期未满不得进入清理/收缩阶段。

## P10 工程经验沉淀与体系更新

1. `/ce-compound` 把重要经验写入 `docs/solutions/{architecture,debugging,performance,security,best-practices}/`，记录问题现象、根本原因、解决方案、验证结果、预防机制。
2. 按经验类型选择沉淀形式，优先级从「运行时可判定」到「文档」：

| 经验类型 | 沉淀方式 |
|---|---|
| 可自动判断的功能问题 | 自动化测试 |
| 可自动判断的规范问题 | Lint、Hooks、CI |
| 特定模块的开发限制 | 目录级 Rules |
| 全局工程约束 | AGENTS.md |
| AI 经常遗漏的工作步骤 | Workflow |
| 可重复执行的专业任务 | Skills |
| 重要架构决策 | ADR |
| 复杂 Bug 的解决方法 | 工程知识文档 |

3. 形成闭环：研发出现问题 → 根因分析 → 方案验证 → `ce-compound` → 更新工程知识 → 更新 Rules/Skills/Workflow → 补充 Tests/Hooks/CI → 下一轮研发自动复用。

新确认的模块约束写回 `.claude/rules/`、全局约束写回 `AGENTS.md` 后，用 `load_rules.py` 复核生效范围；下一轮启动检查才会真正读到它们（见 `references/rules-loading.md`）。上下文升级链、ADR、`fingerprint` 绑定与过期项回 `unknowns.md` 重判的保鲜动作见 `references/context-engineering-workflow.md` §3——**写进文件不等于被读到**，这也是「固化」类流程的验收点。

真正有价值的经验沉淀，不只是生成更多文档，而是**减少后续重复问题的发生**。

## 门禁

六级验证按风险选择且通过、独立审查无阻断项、CI 状态检查通过、规格与任务状态已同步、发布后监控与回退条件明确。完成后进入下一轮研发（回到 `SKILL.md` 启动检查）。
