# 目录级规范：agent-runtime

> [待确认] 由 init_layout.py 从模板生成，approved: false。经项目维护者核对并删除本行后，才视为已批准规范。

> L2 模块级约束；状态与 Checkpoint 相关变更按 R3 处理。

- 不得改变已有 Checkpoint / Session 数据结构的序列化格式，除非提供兼容读取与迁移。
- 特殊调用顺序、不可删的重复逻辑必须先在 `docs/onboarding/unknowns.md` 核对。
- 状态影响（缓存、Session、Checkpoint）纳入十维影响分析。
- 补充现有行为（Characterization）测试后再改动执行链路。
