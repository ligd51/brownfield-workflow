# 目录级规范：security

> [待确认] 由 init_layout.py 从模板生成，approved: false。经项目维护者核对并删除本行后，才视为已批准规范。

> L2 模块级约束；违反即触发全局自动驳回。

- 不得降低现有认证、鉴权、加密与审计约束。
- 无硬编码密钥/密码；凭据使用环境变量。
- 新增外部输入必须校验与转义。
- 安全相关变更需 `security-and-hardening` 专项分析，并跑 L6 Non-functional 验证。
