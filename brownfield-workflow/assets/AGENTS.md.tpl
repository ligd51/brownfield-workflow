# AGENTS.md — {{PROJECT}} 项目级工程约束（L3）

> [待确认] 由 init_layout.py 从模板生成，approved: false。经项目维护者核对并删除本行后，才视为已批准规范。

> 生效范围：全仓库。模块级约束见 `.claude/rules/`。可自动执行的规则见 `.github/workflows/` 与 Git Hooks。

## 全局原则（不得违反）

1. 不得擅自修改公共 API。
2. 不得未经确认改变核心架构。
3. 不得在功能开发中引入无关重构。
4. 不得通过删除/跳过测试掩盖问题。
5. 不得降低现有安全约束。
6. 每个独立开发阶段必须进行验证。
7. 出现未经批准的功能退化时，必须停止推进。

## 工作流路由

- 首次接管：加载 `references/stage-onboarding.md`（P01–P03）。
- 新任务先分级：`Level = max(Complexity, Risk)`，再按 L0–L4 选择流程。
- L2+ 依次加载 `references/stage-change.md` → `references/stage-implement.md` → `references/stage-deliver.md`。
- 同一任务只允许一个主执行编排器；OpenSpec 只管理需求规格与变更记录。

## 上下文位置

- 接管产物：`docs/onboarding/`
- 架构与契约：`docs/architecture/`
- 基线与门禁：`docs/engineering/`、`.brownfield/`
- 变更记录：`openspec/changes/`
- 工程经验：`docs/solutions/`

## 验证

`capture_baseline.py` 采集基线 → 修改 → 再次采集 → `check_regression.py` 判定；非零退出即停止推进。
