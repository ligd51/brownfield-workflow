# 目录级规范：testing

> [待确认] 由 init_layout.py 从模板生成，approved: false。经项目维护者核对并删除本行后，才视为已批准规范。

> L2 模块级约束；测试是历史项目的安全网，不得削弱。

- 不得删除、跳过或修改既有测试以让 CI 变绿。
- 无测试的历史模块先补 Characterization Testing，确认在原始代码上通过后才允许重构。
- 已知失败统一登记 `docs/engineering/known-failures.md`，基线用 `capture_baseline.py` 采集。
- 门禁以具体失败用例、错误位置、测试环境比对，不比较错误数量。
- 新增行为必须有对应 Unit 测试；核心流程需 E2E 覆盖。
