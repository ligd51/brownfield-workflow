# Assets 模板索引

`init_layout.py` 会自动复制标有 [auto] 的模板到项目根；标有 [manual] 的按阶段手动复制并填写占位符。

## 项目级规范 [auto]

| 模板 | 目标 | 阶段 |
|---|---|---|
| `AGENTS.md.tpl` | `AGENTS.md`（L3 全局约束） | P02 |
| `CLAUDE.md.tpl` | `CLAUDE.md` | P02 |
| `config.example.json` | `.brownfield/config.json` | P03 |
| `rules/*.md.tpl` | `.claude/rules/*.md`（L2 模块级） | P02 |

`rules/*.md.tpl` 默认不带 frontmatter `paths`：`load_rules.py` 会将其视为 `alwaysApply`（全仓生效）。项目确认模块实际路径后，可在生成的文件头部补 `---` / `paths: [src/xxx/**]` 块，之后才会按 `--paths` 过滤加载；未确认前不要猜路径。

`AGENTS.md.tpl`、`CLAUDE.md.tpl` 生成的**项目级文件**带 `[待确认]` / `approved: false` 时，`load_rules.py` 会列入 `unconfirmed`，在维护者核对并删除该行前不计入已批准规范，`risk.bump` 保持 true；`rules/*.tpl` 的同类标记只用于提示维护者核对，L2 目录级规则不参与 `unconfirmed` 判定（`load_rules.py` 只对项目级文件与祖先继承规范做该判定）。`config.example.json` 的 `checks` 默认为空，`capture_baseline.py` 会自动探测常见构建/测试命令（`package.json`、`pyproject.toml`、`go.mod`、`Cargo.toml`、`Makefile`、`pom.xml`、`build.gradle*`、`*.sln`/`*.csproj`、`manage.py`、`mix.exs`；探测到的命令不可用记为 `unknown`，无任何探测结果则拒绝生成空基线）；确认项目实际命令后再填入 `checks`（不要在模板里硬编码 npm 命令，否则非 Node 项目会生成无效基线）；失败用例格式非默认覆盖时（如自定义脚本、老式日志格式）在对应 check 里配 `failure_pattern`（捕获组只取稳定标识，如测试名或 `文件:行`，不要带时间/耗时）。规则 `conflicts` 的人工确认会写入 `.brownfield/rule-priority.json`，应与本文件一并提交。

## 接管与架构 [auto]

`docs/onboarding/*.md.tpl`（5 个）、`docs/architecture/*.md.tpl`（3 个 [auto]；另有 1 个 [manual] ADR 模板见下）→ P01–P02。

## 基线与门禁 [auto]

`docs/engineering/*.md.tpl`（4 个）→ P03；`ci/*.yml.tpl`（2 个）→ `.github/workflows/`。

## 变更分析 [auto]

`docs/change/*.md.tpl`（6 个）→ P05 产物：change-impact / technical-design / regression-plan / rollback-plan / db-change-plan / review-loop-log。`db-change-plan.md` 在涉及数据库、字段、索引、回填、迁移或 SQL 改写时填写，规范见 `references/database-changes.md`；`review-loop-log.md` 在 P07/P08 走「审查 → 修复 → 再审查」有界循环时一行一轮填写，规范见 `references/bounded-review-loop.md`。二者都不是规范文件，`load_rules.py` 不会加载它们。

## 架构决策 [manual]

| 模板 | 目标 | 阶段 |
|---|---|---|
| `docs/architecture/adr.md.tpl` | `docs/architecture/adr/NNNN-<主题>.md` | P02 / P10 |

`init_layout.py` 只建 `docs/architecture/adr/` 目录，不生成 ADR 文件；按序号复制模板并手动填写 `{{PROJECT}}` / `{{DATE}}`、状态、背景、决策、后果与合规检查。`assets/docs/architecture/` 下另外 3 个 `*.md.tpl` 属 [auto]，由脚本生成 `system-overview` / `module-map` / `technical-debt`。

## OpenSpec 增量变更 [manual]

复制到 `openspec/changes/<change-name>/` 后填写占位符：

| 模板 | 目标文件 | 职责 |
|---|---|---|
| `openspec/proposal.md.tpl` | `proposal.md` | 为什么需要此次变更 |
| `openspec/design.md.tpl` | `design.md` | 如何实现以及技术影响 |
| `openspec/tasks.md.tpl` | `tasks.md` | 具体开发任务 |
| `openspec/spec.md.tpl` | `specs/<capability>/spec.md` | 新增/修改/删除的功能规范 |

占位符：`{{PROJECT}}`、`{{DATE}}`、`{{CHANGE_NAME}}`、`{{CAPABILITY}}`、`{{REQUIREMENT_NAME}}`、`{{SCENARIO_NAME}}`。`init_layout.py` 只替换前两个，其余需手动填写。
