# Brownfield AI Coding Skills

面向历史项目的 AI Coding 工程化工作流：让每次变更可执行、可验证、可恢复。仓库地址：https://github.com/ligd51/brownfield-workflow（MIT License）。

## 结构

```
brownfield-workflow/     唯一入口（单 skill 包），51 文件
├── SKILL.md            铁律、启动检查、分级路由、自动加载阶段指令、降级路径
├── references/         11 份（7 份细节文档 + 4 份阶段指令 stage-*.md）
├── scripts/            6 个确定性脚本
└── assets/             33 个模板（规范/文档/OpenSpec/CI）
```

51 个 skill 文件 = 1 × `SKILL.md` + 11 references + 6 scripts + 33 assets。P01–P10 的 4 份阶段指令作为 `references/stage-*.md` 由主入口自动路由，**不是独立 skill**。按需加载的两份专项规范：`references/database-changes.md`（新建表、字段增删、索引/SQL、迁移与 DB 门禁）与 `references/critical-engineering.md`（配置/开关、契约兼容、并发幂等、可观测性、依赖供应链）。

## 安装

把 `brownfield-workflow/` 复制到 `~/.workbuddy/skills/`（用户级）或目标项目的 `.workbuddy/skills/`（项目级）；也可在「专家·技能·连接器 → 技能 → 添加技能 → 上传技能」导入单个 zip。**单目录即可运行**：脚本、references 与模板全在包内，无跨 skill 依赖。

CI 需要项目级副本随仓库落地，并首次替换 `assets/ci/*.tpl` 中两处 `TODO`（默认 `exit 1`）。

## 跨平台安装

遵循开放 Agent Skills 标准（`SKILL.md` + `name`/`description`），同一个包可直接装进多数智能体，无需 GitHub 账号或 token。

运行依赖：6 个脚本仅用 Python 标准库（建议 Python 3.9+，需 `python` 在 PATH）；`npx` / Node 只用于安装这一步。机器上没检测到智能体时，显式指定 `-a <agent>`（或 `-a '*'`）更稳。

| 平台 | 安装 |
|---|---|
| Codex / OpenCode / Trae / Cursor / Claude Code | `npx skills add ligd51/brownfield-workflow --skill brownfield-workflow -y`；指定多个智能体用重复 `-a`（如 `-a codex -a opencode`，不要用逗号），`-g` 装到用户级 |
| 手动复制 | Codex：`.agents/skills/` 或 `~/.agents/skills/`；OpenCode：`.opencode/skills/` 或 `~/.config/opencode/skills/`；Trae：`~/.trae/skills/`（国内版 `~/.trae-cn/skills/`） |
| Trae / TRAE Work | 设置 › 技能与指令，上传 `brownfield-workflow-doubao.zip` |
| 豆包开放平台 | `open.doubao.com` 控制台 → 创建技能 → 选发布范围 → 上传 `brownfield-workflow-doubao.zip` → 提交审核 |

豆包独立技能要求 `SKILL.md` 在 ZIP 根目录且 frontmatter 带 `metadata.display_name`/`display_description`（已内置）；公开上架需企业资质认证，技能名全平台唯一。豆包侧 6 个 Python 脚本是随包辅助资源，门禁能否实际执行取决于宿主本地运行时或「插件 + CLI 连接器」。

## 使用

在输入框输入 `/` 选择 `brownfield-workflow`（**唯一入口**），随后填写自然语言需求和项目路径；也可直接描述需求，由 `description` 自动匹配触发。`SKILL.md` 按启动检查与 `Level` 自动逐份加载 `references/stage-*.md`（接管产物缺失先加载 `stage-onboarding.md`；L1 加载 `stage-implement.md`；L2+ 按 change → implement → deliver 顺序），**无需手动选择阶段**。

例：`/brownfield-workflow 接管 D:/code/legacy-shop 这个存量工程，先做只读盘点与基线，不改业务代码`

生效标志：AI 先跑启动检查（`load_rules.py` 生成 `.brownfield/rules-report.json` → `grade_task.py --rules-report`），再按 Level 路由阶段。没有这一步说明技能未启用，去技能页「已安装」检查开关。

## 命令约定

`BROWNFIELD_SCRIPTS` = 主 skill 的 `scripts/` 绝对路径，`PROJECT_ROOT` = 目标项目根。所有脚本带 `--root "$PROJECT_ROOT"`，不要 `cd` 进 skill 目录。

## 脚本（退出码即门禁）

| 脚本 | 作用 | 退出码 |
|---|---|---|
| `load_rules.py` | 发现 L3/L2 规范、`--paths` 过滤、继承去重、冲突、带指纹的报告 | 0 / 2 |
| `grade_task.py` | 算 `Level=max(C,R)`；`--rules-report` 必填并重算自校验；无已批准规范抬到 ≥R2 | 0 / 2 |
| `init_layout.py` | 幂等生成 19 目录 + 28 模板，不覆盖已有文件，支持 `--dry-run` | 0 / 2 |
| `capture_baseline.py` | 采集结构化基线，自动探测多语言命令，稳定化输出摘要 | 0 / 2 |
| `check_regression.py` | 比对失败用例/错误位置/指标容差，`--out` 产出 gate 证据 | **0 通过 / 1 退化 / 2 错误** |
| `checkpoint.py` | `worktree` / `commit` / `list` / `restore`；`--gate-passed` 必配 `--gate-evidence` | 0 / 1 / 2 |

`unknown` 不视为通过；Worktree 与 Checkpoint 状态写在仓库兄弟目录，保持工作树干净。细节见 `brownfield-workflow/SKILL.md` 与 `references/`。

## 首次接入最小命令

```
python "$BROWNFIELD_SCRIPTS/load_rules.py" --root "$PROJECT_ROOT" --out .brownfield/rules-report.json
python "$BROWNFIELD_SCRIPTS/grade_task.py" -c C2 -r R2 --root "$PROJECT_ROOT" \
    --rules-report "$PROJECT_ROOT/.brownfield/rules-report.json" --json
python "$BROWNFIELD_SCRIPTS/init_layout.py" --root "$PROJECT_ROOT" --dry-run
python "$BROWNFIELD_SCRIPTS/init_layout.py" --root "$PROJECT_ROOT"
python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "$PROJECT_ROOT" --out .brownfield/baseline-v0.json
python "$BROWNFIELD_SCRIPTS/checkpoint.py" --root "$PROJECT_ROOT" worktree --name <change-name>
python "$BROWNFIELD_SCRIPTS/capture_baseline.py" --root "$PROJECT_ROOT" --out .brownfield/baseline-vN.json
python "$BROWNFIELD_SCRIPTS/check_regression.py" -b "$PROJECT_ROOT/.brownfield/baseline-v0.json" \
    -a "$PROJECT_ROOT/.brownfield/baseline-vN.json" --out .brownfield/gates/vN.json
python "$BROWNFIELD_SCRIPTS/checkpoint.py" --root "$PROJECT_ROOT" commit \
    --label "V1 ..." --gate-passed --gate-evidence .brownfield/gates/vN.json
```

生成的规范文件带 `[待确认]`，需人工批准；未批准时风险自动抬到 ≥R2。外部工具（OpenSpec 等）缺失不阻塞流程。

## 验证

```
python -m py_compile brownfield-workflow/scripts/*.py
```

`quick_validate.py` / `package_skill.py` 属 WorkBuddy 内置 skill-creator，不在本目录内。
