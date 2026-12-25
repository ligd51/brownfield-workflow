# 规范加载协议：项目级 AGENTS.md / CLAUDE.md 与目录级 rules

面向历史项目时，「先读规范」不能只是一句提示：AI 可能漏读子目录的 `AGENTS.md`、把 `.claude/rules/` 里无关模块的规则全部塞进上下文、或在规范不存在时自行编造一套约束。本协议把**发现**做成确定性程序，把**内容加载**留给按需读取，把**缺失**转成风险信号。

## 1. 为什么用脚本发现

| 原则 | 落地 |
|---|---|
| 铁律 3：能通过程序强制执行的规则不依靠 Prompt | `load_rules.py` 只读扫描并输出结构化报告，可接 CI/Hooks，结果可复现 |
| Progressive Disclosure | 默认只输出**路径与元数据**，AI 再按需 `Read` 相关文件；`--include-content` 仅供一次性导出 |
| 上下文控制 | `--paths` 只加载与本次变更相关的目录级规则，避免全仓规范淹没任务上下文 |
| 单一事实源 | 报告可由 `grade_task.py --rules-report` 直接消费，缺口自动传导到分级 |

发现与执行分离：脚本**不解释、不合并、不推断规则内容**，只回答「哪些规范存在、对哪些路径生效、哪些缺失、哪些可能冲突」。

## 2. 分层与优先级

| 层 | 来源 | 生效范围 |
|---|---|---|
| L3 项目级 | `AGENTS.md`、`CLAUDE.md`、`.claude/CLAUDE.md`、`.github/copilot-instructions.md`、历史遗留 `.cursorrules` / `.windsurfrules` | 全仓库 |
| L3 仓库级（继承） | git 仓库根目录的 `AGENTS.md` / `CLAUDE.md`：`--root` 是子包（monorepo）时自动继承，报告中 `path` 形如 `../../AGENTS.md`，标记 `inherited: true` | 整个仓库，优先级低于子包本地规范 |
| L3 用户级（可选） | `~/.claude/CLAUDE.md`，需 `--include-user` | 当前用户跨项目；默认关闭以保证可复现 |
| L2 目录/模块级 | `.claude/rules/**/*.md`、`.cursor/rules/**/*.mdc`（**递归含子目录**；frontmatter `paths` / `globs` / `alwaysApply`） | 指定 glob 或全仓库 |
| L2 嵌套级 | `--paths` 祖先目录链上的 `AGENTS.md` / `CLAUDE.md`（含 `--root` 与 git 根之间的中间目录） | 该子目录及下属 |

**优先级（就近覆盖）**：`order` 由 `specificity` 排序得出，越大越具体、冲突时优先：L3 本地（0）→ 用户级（5，仅 `--include-user` 时出现）→ 继承的仓库级 L3（10）→ `alwaysApply` 目录规则（20）→ 带 `paths`/`globs` 的目录规则（30）→ 嵌套规则（40+ 目录深度）→ 祖先目录嵌套规则（60+ 距 `--root` 层数）。目录级规则若与项目级冲突，以更具体的为准，但**必须显式报出并人工确认，不得静默合并或由 AI 自行取舍**。

脚本只做**结构性冲突**检测（同层多来源、同生效范围多份规则）；语义冲突不自动判定，因为启发式误报比漏报更危险。报告中的 `conflicts` 是待澄清项，不是结论。判定细则：
- **同目录**存在多份项目级规范且**内容不同** → 报冲突（如 `AGENTS.md` + 内容不同的 `CLAUDE.md`）。
- 内容完全相同（团队常见的复制）或为软链接指向同一文件 → 只加载一次，**不报冲突**。
- 不同目录（仓库根 + 子包）的项目级规范 → 属继承层级，按优先级覆盖，不报冲突。
- git 根存在 `.claude/rules` / `.cursor/rules` 但 `--root` 是子包时，其 frontmatter 路径相对仓库根、无法与子包相对路径可靠匹配，脚本**不自动加载**，而是列入 `repo_rule_dirs` 提醒人工读取。

## 3. 标准加载协议（每次任务第一步）

```
# 启动检查：不带 --paths（此时还不知道改动范围，全量盘点）
python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --out .brownfield/rules-report.json

# P05 确定改动范围后：带 --paths 重跑，加载该路径上的目录级约束
python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --paths src/api/handler.py \
    --out .brownfield/rules-report.json
```

`BROWNFIELD_SCRIPTS` 是主 skill `scripts/` 的绝对路径，`PROJECT_ROOT` 是目标项目根；不要 `cd` 进 skill 目录。`--out` 相对 `--root` 解析，其余脚本的输入路径建议用绝对路径。

1. **发现**：执行上述命令（无 `--paths` 时为 P02 全量盘点，输出会提示 `none -> full inventory`）。
2. **加载**：`Read` 报告 `loaded` 中与本次任务相关的文件；项目级全读，目录级按 `applies_to` / `paths_patterns` 选读。文件很大时先看 `lines` / `bytes` 决定读取范围。
3. **冲突处理**：`conflicts` 非空时先向人确认优先级，确认结果写入 `docs/onboarding/unknowns.md` 或对应 rules 文件，再动代码；`grade_task.py` 在未确认时直接拒绝（退出码 2）。确认时传 `--ack-conflicts`：结果会持久化到 `$PROJECT_ROOT/.brownfield/rule-priority.json`（含冲突签名、冲突列表、项目级文件优先级顺序、确认人与时间），**同一组冲突之后无需每次重复确认**；规则文件内容或冲突集合一旦变化，签名失效，自动要求重新确认。该文件应随仓库提交，让团队共享同一个人工决定。若 `--root` 是子包，确认文件落在子包自己的 `.brownfield/` 下。
4. **留证**：`--out` 报告作为本次任务的证据产物；缺失与降级动作据此可追溯。
5. **分级联动**（`--rules-report` 必填）：

   ```
   python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C2 -r R2 --root "$PROJECT_ROOT" \
       --rules-report "$PROJECT_ROOT/.brownfield/rules-report.json" --json
   ```

按需取内容的两种方式：

```
python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --paths src/api --json
python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --include-content --json
```

## 3.1 报告自校验（防止伪造、过期、跨项目复用）

报告含 `schema=1`、`generated_at`、`root`、`project_files`（根目录各 L3 文件的 sha256 或 `missing`，**外加继承的祖先规范文件**，键为 `../AGENTS.md` 这类相对路径）、`rule_files`、`fingerprint`（root + 上述哈希 + 归一化 `paths`）、`unconfirmed`、`conflicts`、`repo_rule_dirs`。`grade_task.py --rules-report` 会用 `--root` **重算** `project_files` 与 `fingerprint` 并校验 `root` / `schema` / `generated_at` / `suggested_min_risk`（白名单 R2..R4），不一致即退出码 2。因此：省略报告、`{}`、伪造 `bump=false`、改动规范（含仓库根继承规范）后不重跑、拿别的项目报告套用，都会直接失败。

`conflicts` 非空时需人工确认：首次显式传 `--ack-conflicts`（写入 `.brownfield/rule-priority.json`），之后签名一致即自动视为已确认；签名不一致或文件无效时退出码 2 要求重新确认。`unconfirmed` 非空与 `risk.bump=true` 等价（见第 5 节）。`grade_task.py` 会调用 `load_rules.build_report()` **重跑一次发现**并比对 `risk.bump` / `unconfirmed` / `conflicts` / `fingerprint` / `rule_files`，因此手改报告里的判定字段无效；目录级 rules 与继承规范文件的哈希也已纳入 `fingerprint`，改动后必须重跑 `load_rules.py`。

`check_regression.py --out` 产出的 gate 证据（含 `verdict`、`generated_at`、两份基线的 `path`/`sha256`、`git_head`、`checks_compared`、`regressions`）由 `checkpoint.py commit --gate-passed --gate-evidence` 逐项校验并重算基线哈希、强制 `git_head` 等于当前 HEAD，防止「自证通过」；干净工作区不会产出 `gate_passed` 记录。

## 4. 相关性过滤规则

- `--paths` 给本次任务**预期改动的文件或目录**（相对项目根）。**两阶段**：启动检查不带（全量盘点 + `risk.bump`），P05 产出改动范围后由 `git diff --name-only` 得到路径再带 `--paths` 重跑；不要在还不知道改动范围时填占位符。传入绝对路径或含 `..` 的路径会被 `resolve` 归一化到项目内相对路径，越界路径跳过并告警；Windows 反斜杠写法会归一为 POSIX 路径；**Git Bash / MSYS 风格的 `/d/dir/file` 会映射为 `D:/dir/file` 盘符路径**再归一化（越界仍拒绝并告警）。
- frontmatter 解析对真实存量文件容错：UTF-8 **BOM**（Windows 旧编辑器）、`alwaysApply: True/Yes/1` 大小写、单/双引号标量、行内与 YAML 块列表（`- 项`）都按预期解析；无结束 `---` 的文件 fail-open 为 `alwaysApply` 并 stderr 告警。glob 支持 `**`、`{a,b}`，并容忍 `./` 前缀（如 `./src/**`）。
- 项目级规范**始终加载**；`--root` 位于 git 仓库子目录（monorepo 子包）时，仓库根的 `AGENTS.md` / `CLAUDE.md` 与中间祖先目录的嵌套规范按继承加载（`inherited: true`），仓库根的规范可避免「子包无规范」的误判抬级。
- 目录级规则：无 `paths`/`globs` 或 `alwaysApply: true` → 视为全局规则加载（这些规则全部出现属**预期行为**）；有约束 → 逐条 glob 匹配任一 `--paths`（支持 `**` 与 `{a,b}` 花括号，如 Cursor 常见的 `src/**/*.{ts,tsx}`）；`--paths` 给的是目录时按 glob 的静态前缀保守匹配（宁可多载不漏载）。若希望模块规则按路径加载，需在其 frontmatter 补 `paths`，模板默认不带该字段。
- 嵌套 `AGENTS.md` / `CLAUDE.md`：只扫描 `--paths` 的祖先目录链，不做全仓递归（`--root` 之外的祖先只到 git 仓库根为止）。
- `repo_rule_dirs`：git 仓库根存在但未自动加载的 `.claude/rules` / `.cursor/rules`，路径相对仓库根，需人工读取确认。
- 事实来源 `fact_sources` 只报告**存在性**（`package.json`、CI、Lint、测试配置等），是「可以去哪里核实」的线索，**不是规则**。必须先读过后才能写进规范文件。

## 5. 规范不存在时的最优降级

**核心判断**：在 Brownfield 项目里，缺少规范文件不等于「没有约束」，而是**隐性历史约束不可考**——正是 `constraints.md` 第 1 节所说的最大风险来源。因此绝不「生成一份漂亮的空模板就算建立规范」，也不因缺失而放宽流程。

按顺序执行（报告 `fallback` 字段与文本输出会逐条给出）：

1. **最低基线立即生效**：`brownfield-workflow` 铁律 + `minimum_baseline` 七条全局工程约束。无需任何文件，不得以「项目没有规范」为由绕过。
2. **提升风险而非降低约束**：`risk.bump = true` 时 `grade_task.py --rules-report` 自动把 R 抬到至少 **R2**，任务至少走 L2（影响分析 + 增量规格 + 门禁）。这是程序强制，不依赖 Prompt 自觉。
3. **显式登记未知**：缺失项写入 `docs/onboarding/unknowns.md`，`--out` 报告留证。未知被记录下来，才有机会被后续澄清。
4. **路由接管**：加载 `references/stage-onboarding.md` 的 P02；先 `init_layout.py --dry-run` 预览骨架，人工确认后才生成。模板生成的 `AGENTS.md` / `CLAUDE.md` / `.claude/rules/*.md` 自带 `[待确认]` 与 `approved: false`，**不得当作已批准规范执行**；`load_rules.py` 会把它们列入 `unconfirmed`，`risk.bump` 保持 true，直到维护者核对并删除该行。这一步由程序保证，不依赖 AI 自觉。
5. **只用可核查事实填充**：从 `fact_sources` 读取 CI / Lint / 测试配置、`git log` / `blame`、接口契约还原事实；无法确定的部分保持 `[待确认]`，由人确认。
6. **门禁不降级**：基线采集、非退化判定、Checkpoint、回归验证照常执行。呼应主 skill 降级路径：工具/文档缺失降低的是自动化程度，不是工程约束等级。

若项目级规范存在但**目录级 rules 缺失**（`risk.bump = false`），只给 `risk.notes` 提示「跨模块改动需人工确认模块约束」，不强行抬高等级——避免过度工程化。

**明确不做**：不凭 README / 目录名猜测约束；不批量生成占位模板冒充规范；不把 `.claude/rules/` 里无关模块的规则塞进上下文；不因「规范里有矛盾」就自行选择一方。

## 6. 与各阶段的对应

| 阶段 | 用法 |
|---|---|
| 启动检查 | `load_rules.py --paths ... --out ...` → `grade_task.py --rules-report ...` |
| P01/P02 接管 | 无 `--paths` 全量盘点；缺失按第 5 节降级；冲突登记 `unknowns.md` |
| P05 影响分析 | 用 `--paths` 重跑，确认改动路径上所有目录级约束 |
| P07 单 Task 闭环 | 「检查全局工程规则」即核对报告 `loaded` 与 `conflicts`，而非凭记忆 |
| P08/P10 沉淀 | 新确认的模块约束落回 `.claude/rules/`，全局约束落回 `AGENTS.md`（见 `phases.md` P10） |

## 7. 反模式

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 只读根目录 `CLAUDE.md` | 漏掉子目录 `AGENTS.md` 与模块 rules | 用脚本 + `--paths` 发现嵌套链 |
| 一次读取全部 rules | 上下文膨胀，无关规则干扰判断 | 相关性过滤 + 按需 `Read` |
| 无规范时 AI 自行总结一套「项目约定」 | 编造权威，掩盖隐性约束 | 最低基线 + 风险抬高 + `unknowns.md` |
| 自动生成模板后直接当规范执行 | 未经确认的规则被当成铁律 | 标 `[待确认]` + 人工确认 |
| 发现冲突自行取舍 | 悄悄破坏历史约束 | 暴露 `conflicts`，人工确认 |
| 因缺规范跳过基线/门禁 | 退化不可发现 | 门禁不降级 |
| 把 `fact_sources` 当作规则 | 从配置文件存在性推断出错误约束 | 读文件核实后再写规范 |
| monorepo 子包内直接当「无规范」处理 | 仓库根 `AGENTS.md` 被忽略，误抬等级或凭空生成子包规范 | 用子包 `--root` 运行即可继承仓库根规范；`repo_rule_dirs` 人工读取 |
| 每次任务重复手工确认同一冲突 | 流程被卡住，或为省事跳过 `--ack-conflicts` 校验 | `--ack-conflicts` 持久化到 `.brownfield/rule-priority.json`，随仓库提交共享 |
