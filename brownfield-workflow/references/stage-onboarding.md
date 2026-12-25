# 历史项目初始化与接管（P01–P03）

> 由 `brownfield-workflow` 分级路由后加载，不单独响应原始任务请求。文中路径均相对 skill 根目录；命令约定见 `SKILL.md` 的「启动检查」。
## 目的

在动代码之前建立对存量系统的基本认识、工程约束与非退化基线。详细步骤与门禁见 `references/phases.md`。

## 前置

先按 `SKILL.md` 的铁律与启动检查执行，并读取 `references/tooling-map.md` 选择可用工具。未安装外部项目时按 `SKILL.md` 的降级路径执行。

## P01 代码库扫描与项目理解

1. 扫描仓库（BMAD：`bmad-project-context`；或 `git log` / `blame` / `diff` + 配置文件 + 运行脚本），覆盖十类对象：项目定位、技术栈、目录结构、系统入口、业务流程、数据流、外部依赖、工程环境、Git 历史、已知问题。
2. 验证分析结论（`source-driven-development`、`context-engineering`、`doubt-driven-development`）。**不得仅凭 README 或少数文件就认为理解了项目**。
3. 澄清历史业务约束（`grill-with-docs`）：不合理的实现方式、不可改的 API 返回结构、看似重复但不能删的逻辑、必须保留的字段、特殊调用顺序。把无法从代码获得的信息记入 `unknowns.md`。

**门禁**：能定位核心功能代码、解释主要业务链路、识别构建与测试方式，并明确哪些信息尚未验证。

## P02 架构还原与工程上下文

目标是**架构还原，不是架构重构**。发现的问题先记录到 `technical-debt.md`，待后续任务涉及该模块时再按收益与风险决定是否治理。

1. 分析模块职责与边界、依赖关系、业务与基础设施耦合、公共/内部接口、可测试性（`improve-codebase-architecture`）。
2. 还原接口契约与历史架构决策（`api-and-interface-design`、`documentation-and-adrs`、`context-engineering`），重点记录技术选型原因、业务限制、兼容性要求。
3. 建立三层工程规范：L1 Hooks/CI/Lint/Tests、L2 目录 rules/AGENTS.md、L3 项目级 CLAUDE.md/AGENTS.md。能通过程序强制执行的规则不写成 Prompt。
   - 先 `python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --out .brownfield/rules-report.json` 全量盘点；加载协议与缺失降级见 `references/rules-loading.md`。
   - 规范缺失 = 隐性约束不可考：铁律 + 七条最低基线立即生效，缺失登记 `unknowns.md`，`init_layout.py --dry-run` 预览后人工确认再生成，产物标 `[待确认]`，不得臆造或当作已批准规范。
   - **写真实 `AGENTS.md`**：按 `references/context-engineering-workflow.md` §1 做「事实候选 → 判定化 → 人确认 → 写回 → 重跑 `load_rules.py` 验证生效」，不是把模板当规范，也不凭 README 臆造。上下文入口用短根文件 + 按需 `docs/` 树（§3.1）。

4. 架构决策与边界：重要决策按 `assets/docs/architecture/adr.md.tpl` 写 ADR；能把模块边界自动判定的检查落到 L1（fitness function）。C4 分层视角、最小产物集与腐烂防护见 `references/context-engineering-workflow.md` §2。

`docs/architecture/` 文档不必机械全量生成，只记录能减少后续不确定性的内容，不重复代码已明确表达的信息。

## P03 测试基线与质量门禁

这是最重要的一环：修改前不知道系统原本状态，修改后就无法区分历史遗留问题与新增问题。

1. 生成骨架并采集基线：

```
python "$BROWNFIELD_SCRIPTS/init_layout.py" --root "$PROJECT_ROOT"
python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "$PROJECT_ROOT" --out .brownfield/baseline-v0.json
```

2. 基线覆盖 Build、Type Check、Lint、Unit/Integration/E2E Test、API Contract、Performance、Security、Git 版本。配置见 `assets/config.example.json`。`capture_baseline.py` 在 `checks` 为空时会自动探测常见构建/测试命令（npm / pytest / go / cargo / make / Maven / Gradle / dotnet / Django 等）；探测不到或探测命令在本机不可用时以 `unknown` 记录（**不视为通过**），此时按项目真实命令补全 `.brownfield/config.json` 的 `checks`，失败输出非默认格式时补 `failure_pattern`（捕获组只取测试名/位置等稳定标识）。
3. 为无测试的历史代码补充 **Characterization Testing（现有行为特征测试）**：理解现有逻辑 → 收集代表性输入 → 记录当前输出 → 编写现有行为测试 → 确认在原始代码上通过 → 才允许重构。
   - **踩坑**：现有行为不一定是正确行为。若某历史行为本身是 Bug，需明确本次需求是否允许修正。
   - 完整流程见 `references/characterization-testing.md`：找 seam → 捕获 oracle → 钉住角落（分支覆盖 / 固定非确定性 / 清洗噪声）→ **故意埋 bug 验网**；纯重构与有意行为变更分叉处理。其特征测试命令须在**采集 `baseline-v0.json` 之前**写入 `.brownfield/config.json` 的 `checks` 并重捕基线、同步 CI 保护文件；Task 循环内不改 config（否则触发 `check_regression.py` 的 `config_sha256` / `checks_signature` 漂移与 CI 的 `git diff --exit-code` 驳回）。
4. 建立**非退化**门禁：不要求修复全部历史问题，但必须防止新增问题。用 `check_regression.py` 比对具体失败用例、错误位置、测试环境，而非只比数量。

**门禁**：基线文件、`known-failures.md`、`quality-gates.md` 与 CI 工作流齐备，`check_regression.py` 能在当前仓库跑通；无测试区域须完成 `references/characterization-testing.md` 的四阶段闭环（含故意埋 bug 验网）并填写门禁证据清单，否则不得对该区域做重构或无测试覆盖的行为变更。

## 产物

```
docs/onboarding/{project-overview,codebase-map,tech-stack,development-environment,unknowns}.md
docs/architecture/{system-overview,module-map,technical-debt}.md（domain-model / data-flow 与 ADR 按需补写）
docs/architecture/{api-contracts/,adr/}
docs/engineering/{testing-baseline,known-failures,performance-baseline,quality-gates}.md
tests/{characterization/,unit/,integration/,e2e/}
.github/workflows/{ci.yml,regression.yml}
AGENTS.md  CLAUDE.md  .claude/rules/*.md
.brownfield/{config.json,baseline-v0.json}
```

模板位于 `assets/`。接管完成后，后续每次开发只读取相关上下文并针对当前任务补充信息，不重新分析整个项目。

**路由回环**：P03 门禁通过后**回到 `SKILL.md` 的启动检查**（重跑 `load_rules.py` 与 `grade_task.py`），再按 `stage_docs` 进入下一份阶段指令；不得从 P03 直接跳到 P04。
