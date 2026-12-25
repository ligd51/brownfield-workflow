# 目录级规范：backend

> [待确认] 由 init_layout.py 从模板生成，approved: false。经项目维护者核对并删除本行后，才视为已批准规范。

> L2 模块级约束，仅对后端目录生效。项目级约束见根目录 `AGENTS.md`。

- 不得修改公共 API 的返回结构；确需变更走 `api-and-interface-design` 与迁移方案。
- 遵循现有分层与错误码约定，不引入绕过既有中间件的旁路。
- 查询参数必须绑定；改 SQL 前核对底层 mapper/DAO 的实际 WHERE，过滤下推到 SQL。
- 涉及权限、认证、数据访问的变更按 R3 处理，需方案审批。
- 每个可独立验证的阶段必须跑 L2 Unit + L3 Integration。
