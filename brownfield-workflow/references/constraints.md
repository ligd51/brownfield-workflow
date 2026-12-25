# 三层工程规范、全局约束与反模式

## 1. 隐性约束：历史项目复杂性的真正来源

复杂性往往不只来自代码规模，更来自大量没有被明确记录的隐性约束：

- 为什么某个模块采用了看似不合理的实现方式？
- 为什么某个 API 不能修改返回的数据结构？
- 为什么某段看似重复的逻辑不能直接删除？
- 为什么某个数据库字段必须保留？
- 为什么某些功能之间存在特殊的调用顺序？

这些约束可能来自历史业务需求、系统兼容性、架构决策或曾出现过的生产故障。AI 若无法充分理解，就可能在解决一个问题的同时引入新问题。→ 记入 `docs/onboarding/unknowns.md` 并优先澄清。

## 2. 三层工程规范

| 层级 | 实现方式 | 核心职责 |
|---|---|---|
| L1 工具强制约束 | Hooks、CI、Lint、Tests | 自动检查与驳回违规修改 |
| L2 模块级规范 | 目录 Rules、AGENTS.md | 定义不同模块的开发约束 |
| L3 项目级规范 | CLAUDE.md、AGENTS.md | 全局原则与工作流路由 |

模块级 rules 示例（全栈 AI 应用）：`.claude/rules/{frontend,backend,database,agent-runtime,security,testing}.md`，模板见 `assets/rules/`。

分层发现、`--paths` 相关性过滤、就近覆盖、冲突暴露与**规范缺失时的降级**见 `references/rules-loading.md`（由 `load_rules.py` 确定性执行）。

**能够通过程序强制执行的规则，不应该只依靠 Prompt 约束 AI。** Skills 负责指导 AI 正确工作，确定性程序负责验证 AI 的工作结果。

## 3. 全局工程约束（项目级规则应至少包含）

1. 不得擅自修改公共 API。
2. 不得未经确认改变核心架构。
3. 不得在功能开发中引入无关重构。
4. 不得通过删除测试掩盖问题。
5. 不得降低现有安全约束。
6. 每个独立开发阶段必须进行验证。
7. 出现未经批准的功能退化时，必须停止推进。

配合 GitHub 分支保护与必需状态检查，让部分规则成为无法随意绕过的质量门禁。

## 4. 反模式清单

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 未建基线就改代码 | 无法区分历史遗留问题与新增问题 | P03 先采集基线 |
| 只比较错误数量 | 掩盖「旧错消失、新错出现」 | 比对具体失败用例、错误位置、测试环境 |
| 仅凭 README / 少数文件下结论 | 误解历史约束 | 源码 + Git 历史 + `grill-with-docs` 澄清 |
| 立即重构发现的架构问题 | 引入无关变更 | 先记 `technical-debt.md`，按收益风险择机治理 |
| 把历史 Bug 当成应有行为固化 | 错误被 Characterization Test 保护下来 | 明确本次需求是否允许修正 |
| 同一任务启动多个完整工作流 | 重复规划、任务列表冲突 | 单一主执行编排器 |
| OpenSpec / Task Master / 其他框架各维护一份任务列表 | 状态不一致 | 单一任务事实源 |
| 功能开发中顺带重构 | 范围失控 | 只修复当前问题 |
| 删除/跳过测试让 CI 变绿 | 掩盖退化 | 修复实现或回退 |
| 依赖 Prompt 约束可执行规则 | 约束可被绕过 | Hooks / CI / Lint |
| 认为 Git 能恢复一切 | 数据与外部状态失配 | 独立数据备份、隔离环境、回退机制 |
| 直接 `DROP COLUMN` / 未确认 instant 条件就在大表 `ADD ... NOT NULL` | 旧版本报错、历史数据不可逆丢失、可能重写表与长锁 | expand → migrate → contract，分批回填与副本演练（见 `references/database-changes.md` §3.1） |
| 没看 `EXPLAIN` / 性能基线就加索引或改 SQL | 写放大、优化器选错、伪优化 | 执行计划与耗时前后对比 + 观察期 |
| 迁移脚本与代码同一发布单元 / 只备份不验证恢复 | 灰度期双向不兼容、回退时才发现备份不可用 | 发布顺序解耦、隔离环境演练恢复 |
| 配置、开关、依赖版本顺带变更 | 回滚只回代码、范围失控 | 单独 Task，纳入十维影响与回退计划（见 `references/critical-engineering.md`） |
| 靠 AI 主观判断「变快了」 | 伪优化 | 可比较的 Benchmark 基线 |
| 凭 AI 宣称完成就交付 | 规格与实现漂移 | 六级验证 + 独立审查 + `/opsx:verify` |
| 经验沉淀只写文档 | 同样问题反复发生 | 优先落到 Tests / Hooks / CI / Rules / Skills |
| 每次任务重新分析整个仓库 | 上下文浪费 | 首次接管后只读相关上下文 |
| AI 凭 README 自动生成「项目约定」并直接执行 | 编造权威、掩盖隐性约束 | 事实候选 + 人确认 + 验证生效（见 `references/context-engineering-workflow.md` §1） |
| `AGENTS.md` 堆成百科 / 写进文件不重跑发现脚本 | 被截断、冲突、实际没被加载 | 短根指针 + 按需 docs 树 + 重跑 `load_rules.py` |
| 特征测试没「故意埋 bug 验网」就相信全绿 | 测试什么也没保护 | 四阶段闭环（见 `references/characterization-testing.md` §1.4） |
| 架构只写文档不落可执行检查 | 图腐烂、边界靠自觉 | fitness function 落 L1（见 `references/context-engineering-workflow.md` §2.5） |
| 无上限 / 无完成宣告的「审查-修复」自动循环 | 无限跑、越修越烂、掩盖退化 | 有界循环 + 收敛判据 + 人工升级（见 `references/bounded-review-loop.md`） |

## 5. 五项增强能力对照

| 能力 | 落地位置 |
|---|---|
| Codebase Understanding 代码库理解 | P01、`docs/onboarding/` |
| Context Engineering 工程上下文建设 | P02、三层规范、`docs/architecture/` |
| Change Impact Analysis 变更影响分析 | P05、十维影响清单 |
| Regression Governance 非退化与回归验证 | P03 基线、`check_regression.py`、P08 六级验证 |
| Checkpoint Management 版本保存与故障恢复 | P07、`checkpoint.py`、rollback plan |

## 6. Greenfield 与 Brownfield 对照（用于确认场景）

| 对比维度 | Greenfield 从零开发 | Brownfield 历史项目 |
|---|---|---|
| 初始输入 | 原始产品构想 | 已有代码仓库 |
| 产品需求 | 正向设计 | 理解与增量变更 |
| 系统架构 | 主动设计 | 还原与演进 |
| 技术选型 | 自主选择 | 兼容现有技术栈 |
| 功能规格 | 从零建立 | 按需补充与维护 |
| 开发重点 | 实现新功能 | 实现变更并保护旧功能 |
| 测试重点 | 验证功能正确性 | 功能验证与回归测试 |
| 核心风险 | 产品与架构设计失误 | 功能退化与兼容性破坏 |
| 工程目标 | 建设系统 | **安全演进系统** |
