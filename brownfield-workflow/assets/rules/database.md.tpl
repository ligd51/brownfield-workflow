# 目录级规范：database

> [待确认] 由 init_layout.py 从模板生成，approved: false。经项目维护者核对并删除本行后，才视为已批准规范。

> L2 模块级约束；此处变更通常 R3/R4，即使复杂度低也需严格流程。

- 不得删除或重命名仍被使用的字段；必须保留的历史字段记入 `docs/onboarding/unknowns.md`。
- 迁移必须可回退，且与旧版本代码/数据双向兼容（灰度期间）。
- 迁移前独立备份数据；Git 不能恢复数据库与生产数据。
- 变更前跑 L4 Regression 与 API Contract 检查；变更后验证历史数据兼容性。
- 禁止在功能开发中顺带做无关 schema 重构。
