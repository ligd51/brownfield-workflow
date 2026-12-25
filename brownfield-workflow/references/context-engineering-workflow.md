# 上下文工程工作流：真实规范、架构还原与上下文固化

> 按需专项工作流，由 `SKILL.md` 在对应阶段加载，**不是独立 skill**。覆盖「给存量项目写真实 `AGENTS.md`」「架构还原与决策记录」「上下文固化与保鲜」。不改 `stage_docs`、Level 分级、脚本退出码，也不新增阶段。

## 0. 边界与三个明确不做

1. **不拆成多个 skill**：这些能力属于同一任务在 P01/P02/P10 的不同环节。单包 SSOT + Progressive Disclosure + 铁律 2（同一任务只允许一个主执行编排器）决定了它们只能是 `references/` 里按需加载的规范，且**按当前 Task 相关性择一或只读相关小节**。
2. **不让 AI「自动生成真实约定」**：AI 只能产出**事实候选**，真实约定必须经项目维护者确认。这与 `references/rules-loading.md` §5「绝不臆造规范」一致；`load_rules.py` 的 `unconfirmed` / `risk.bump` 是程序保障。
3. **不把 `AGENTS.md` 写成百科**：`agents.md` 官方定位是「README for agents」，OpenAI 建议**简短、准确**（约 10–20 条是社区经验值，非官方硬性规定）；Codex 从 git 根向当前目录逐层拼接，`project_doc_max_bytes` 默认 **32 KiB**，达到上限即停止添加文件，且 `AGENTS.override.md` 与更近目录的文件优先。写太长会被截断、被覆盖或因过时失效。

术语纪律：本包 `L0–L4` 是流程等级，三层规范 `L1–L3`、六级验证 `L1–L6` 是另两套编号，本篇不混用。

## 1. 规则类：给存量项目写一份真实 `AGENTS.md`

### 1.1 事实来源白名单（可核查才允许进入规范）

| 允许 | 明确禁止 |
|---|---|
| `load_rules.py` 报告的 `fact_sources`（存在性线索，**读文件核实后**才可写） | 仅凭 README 描述性文字、目录名、模块名猜测 |
| CI 工作流、Lint / 类型 / 测试配置与 lockfile（包管理器、版本、命令） | 「业界通用最佳实践」直接抄进项目规范 |
| `git log` / `blame` 反映的真实演进与兼容妥协 | AI 推断的「看起来像风格」的规则 |
| 已有 `.claude/rules/`、接口契约与返回结构、生产故障记录、ADR | 无法判定对错的模糊要求（如「写高质量代码」） |
| `docs/onboarding/unknowns.md` 中**已确认**的隐性约束 | 未确认、`[待确认]`、验证状态为「未验证」的条目 |

### 1.2 六步流程：发现 → 提取 → 判定化 → 人确认 → 写回 → 验证生效

1. **发现**：`load_rules.py --root ... --out .brownfield/rules-report.json` 全量盘点，再 `grade_task.py --rules-report`（缺规范时已自动抬到 ≥R2）。
2. **提取**：逐条填事实候选表，每条必须有 `约定 | 证据（文件:行 或命令） | 可判定性 | 生效范围 | 确认人`。证据不可核查的一律进 `unknowns.md`，不写规范。
3. **判定化**：把候选写成能给出「通过/违反」的条目，至少覆盖五类（与 `agents.md` 官方建议一致）：构建/测试/检查命令、目录与修改边界、依赖与技术栈版本、禁止事项、`Done when` 完成标准。可加 `## Code Review Rules` 写审查重点（格式问题交给 CI）。示例：`写高质量代码` → `修改 *.ts 后必须运行 pnpm typecheck；不得用 any 绕过类型错误`。
4. **人确认**：`assets/AGENTS.md.tpl` 生成的骨架带 `[待确认]` 与 `approved: false`，维护者核对并删除该行后才计入已批准规范；`load_rules.py` 会把它列入 `unconfirmed`，`risk.bump` 保持 true（见 `assets/TEMPLATES.md`）。
5. **就近分层**：根 `AGENTS.md` 只放全局少量条目；模块约束放子目录 `AGENTS.md` 或 `.claude/rules/*.md`（补 frontmatter `paths` 才会按 `--paths` 过滤）。**注意程序保障的边界**：`load_rules.py` 的 `unconfirmed` 判定**只覆盖项目级文件与祖先继承规范**，子目录 `AGENTS.md` 与 L2 目录规则不参与；它们必须**显式人工核对 + 重跑 `load_rules.py` 看 `applies_to` / `order`**，不能依赖 `approved` 标记自动放行。同范围冲突由 `conflicts` 暴露，人工确认后用 `grade_task.py --ack-conflicts` 持久化到 `.brownfield/rule-priority.json`，不得静默合并。
6. **验证生效**（最常被跳过）：重跑 `load_rules.py` 看 `fingerprint` 变化与 `unconfirmed` 是否清空；`grade_task.py --rules-report ... --json` 看 `risk.bump` 是否转 false；用宿主自带方式核对指令链（如 Codex 的 `codex --ask-for-approval never "Summarize the current instructions."`）。**写进文件 ≠ 被智能体读到**。

### 1.3 判定化检查表（每条规则都要能回答）

- 违反时，是**哪条命令 / 哪个文件 / 哪个人**能发现？（不能回答 → 移入 `docs/` 或 `unknowns.md`）
- 生效范围与例外是什么？是否已有 CI/Hook 能自动判定？（能 → 按铁律 3 落 L1，别只写 Prompt）
- 是否与更近目录的 `AGENTS.md` 或目录 rules 冲突？

### 1.4 反模式

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| AI 凭 README 生成一份「项目约定」 | 编造权威，掩盖隐性约束 | 事实候选 + 人确认 + `[待确认]` |
| 把 `fact_sources` 存在性当规则 | 从配置文件存在推出错误约束 | 读文件核实后再写 |
| `AGENTS.md` 堆到几百行 | 被 32 KiB 截断、规则互相冲突、过时 | 短根文件 + 按需 docs 树 |
| 生成后不重跑 `load_rules.py` | 规范没生效，风险未回落 | 第 6 步验证生效 |
| 目录 rules 不写 `paths` 却期望按路径加载 | 全仓生效或漏载 | 确认模块路径后补 frontmatter |

## 2. 架构类：还原、决策记录与可执行约束

### 2.1 只还原，不重构

P02 已定：目标是**架构还原**，发现的问题记 `docs/architecture/technical-debt.md`，待后续任务涉及该模块时按收益与风险治理。不在接管阶段改架构。

### 2.2 最小产物集（与 `init_layout.py` 对齐）

- `init_layout.py` 自动生成 `docs/architecture/{system-overview,module-map,technical-debt}.md`，并建 `api-contracts/`、`adr/` 两个目录。
- `domain-model.md`、`data-flow.md`、具体 ADR 与契约清单**只在能减少后续不确定性时按需补写**，不由脚本生成（`references/phases.md` P02 的产物清单是「可产出上限」，不是必交清单）。
- 不重复记录代码已明确表达的信息；文档价值在于减少不确定性，不在于数量。

### 2.3 用 C4 当视角，不当文档数量

C4（Context / Container / Component / Code）提供分层抽象：优先写清**系统上下文与容器边界**、外部依赖与数据流；Component 级只在改动频繁处记录；Code 级通常不必写（应由代码与类型表达）。业界公认做法是 **docs-like-code**：Markdown / Mermaid / PlantUML / Structurizr DSL 随仓库版本化，diff 可审、能进上下文窗口，避免「图腐烂」。

### 2.4 ADR：把「为什么」固化下来

- 模板 `assets/docs/architecture/adr.md.tpl` 为 **[manual]**，按序号复制到 `docs/architecture/adr/NNNN-<主题>.md` 填写。
- 必备：状态（Proposed / Accepted / Superseded）、背景与约束、决策、后果（正面/负面/需遵守项）、**合规检查方式**、证据与日期。
- 触发：单向门决策（协议字段语义、账务数据结构、结算边界）、跨团队契约冻结、绞杀者切换、技术选型妥协。已 Superseded 的 ADR 不删，标注被谁取代。

### 2.5 架构适应度函数（fitness function）

演进式架构的公认做法：把架构边界变成**客观、可自动执行的完整性检查**，而不是口头约定。按技术栈选 ArchUnit / NetArchTest / dependency-cruiser / import-linter / Spectral / Spring Modulith 等（均属可选外部工具，本 skill 不依赖），或一条 CI 中的依赖方向检查脚本，落到 **L1 工具强制约束**（呼应铁律 3）。例：`ui/** 不得 import infra/**`、公共 API 返回结构快照比对。

**执行点**：检查落在项目自己的 CI / Hooks（由 `assets/ci/` 模板派生的工作流，或已批准的 `.brownfield/config.json` 的 `checks`），在 **P08 的 CI 状态检查与必需状态检查**中生效；本 skill **不新增脚本**，也不把它塞进 `grade_task.py` 的 `artifacts`。若要中途新增/修改检查命令，按 `references/characterization-testing.md` §2 的 config 漂移口径处理（先重捕基线并同步 CI 保护文件），不能夹在修复轮里。这是把「架构一致性」从 P08 人工审查八方向之一升级为门禁的方式。

### 2.6 门禁

能定位模块职责与边界、说明主要外部依赖、列出已确认的历史决策（ADR 或 `unknowns.md` 结论）；至少一条架构约束落成 L1 可判定检查，或明确写出为何只能文档化。

## 3. 上下文固化类：入口、升级链与保鲜

### 3.1 渐进披露入口

公认模式：**一个短根文件带指针，加一棵按需读取的 `docs/` 树**，而不是把所有知识塞进一个巨型规则文件。根 `AGENTS.md` 的「上下文位置」段指向：`docs/onboarding/`（接管事实）、`docs/architecture/`（边界与决策）、`docs/engineering/`（基线与门禁）、`openspec/changes/`（变更记录）、`docs/solutions/`（经验）。AI 每次任务只读相关部分，不重新分析整个仓库。

### 3.2 升级链（P10 经验沉淀的落点）

```
unknowns.md 已确认的隐性约束
  → 模块限制：.claude/rules/*.md 或子目录 AGENTS.md
  → 全局约束：根 AGENTS.md
  → 可自动判定：Tests / Hooks / CI / Lint（优先级最高）
  → 重要决策：ADR
  → 复杂 Bug 解法：docs/solutions/
```

每轮 P10 至少把一条经验落到「运行时可判定」形式；只写文档要说明原因（与 `references/phases.md` P10 门禁一致）。

### 3.3 保鲜（防上下文腐烂）

- **绑定（证据新鲜度，不是语义正确性）**：`load_rules.py` 报告的 `fingerprint` 含规范文件哈希，`grade_task.py --rules-report` 会重算；规范改了不重跑，分级直接 `rc=2`。gate 证据含 `git_head` 与基线 sha256，`checkpoint.py` 会强制 `git_head` 等于当前 HEAD。这些只能证明**证据与某个提交/规范版本一致**，**不能自动判定文档语义是否已经过时**；语义新鲜度仍要靠下面的来源、日期与人工复核。
- **来源**：文档中的事实必须带证据与日期；过期项回到 `unknowns.md` 标「未验证」重判，不静默删除也不继续当约束用。
- **复核**：每次写回后重跑 `load_rules.py` 确认生效范围（`applies_to` / `order` / `inherited`）；每次任务结束核对根 `AGENTS.md` 是否仍简短、无互相冲突条目、未被 `AGENTS.override.md` 意外覆盖。
- **触发式更新**：下一轮启动检查读到新规范，`grade_task.py` 的 `risk.bump` 回落才说明固化真正生效。

### 3.4 门禁

新确认约束已落回 `AGENTS.md` / `.claude/rules/` / ADR / CI 之一；`load_rules.py` 复核生效范围通过；`unknowns.md` 状态与文档结论一致；无「写了但没被加载」的悬空规范。

## 4. 挂点（不改的东西）

| 阶段 | 加载本节 | 证据 |
|---|---|---|
| P01 扫描 / P02 接管 | §1.1–§1.3 提取真实约定；§2 架构还原与 ADR；§3.1 入口 | `fact_sources` 候选表、`unknowns.md`、`load_rules.py` 报告 |
| P05 影响分析 | §2.5 架构约束是否受本次改动影响 | `change-impact.md` 十维清单 |
| P07 单 Task 闭环 | §3.3 写回后重跑 `--paths` 报告 | `.brownfield/rules-report.json` |
| P08 CI 状态检查 | §2.5 架构适应度函数在 CI / Hooks 中实际执行 | CI 检查结果、`assets/ci/` 派生工作流 |
| P08 / P10 沉淀 | §3.2 升级链、§3.3 保鲜 | `docs/solutions/`、`AGENTS.md` 变更、ADR |

**保持不变**：`grade_task.py` 的 `ROUTES` / `stage_docs` / `artifacts`、`SKILL.md` 的 Level 路由表、6 个脚本的退出码。本篇只提供按需规范与证据清单，不新增确定性脚本。

## 5. 反模式速查

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 把这三类拆成独立 skill / workflow | 多编排器、重复规划、`/` 面板多入口 | 单包 + 按需 `references/` |
| 自动生成 AGENTS.md 后直接执行 | 未经确认的规则被当成铁律 | `[待确认]` + 人确认 + 验证生效 |
| 接管阶段顺手重构架构 | 范围失控、破坏历史兼容 | 只还原，问题记 `technical-debt.md` |
| 架构只写文档不落可执行检查 | 图腐烂、约束靠自觉 | fitness function 落 L1 |
| 上下文写完不再核对 | AI 读到过时规范 | fingerprint / 重跑发现 / 触发式更新 |
| 把所有知识塞进根 `AGENTS.md` | 超 32 KiB 被截断、冲突 | 短根指针 + 按需 docs 树 |
