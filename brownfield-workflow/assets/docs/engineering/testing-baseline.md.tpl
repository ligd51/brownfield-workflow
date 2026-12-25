# Testing Baseline — {{PROJECT}}

> Phase 03 产物 · {{DATE}} · 修改前的系统运行状态，用于区分历史遗留问题与新增问题。

| 基线类型 | 验证内容 | 命令 | 修改前结果 |
|---|---|---|---|
| Build | 能否正常构建 | TODO | TODO |
| Type Check | 已有类型错误 | TODO | TODO |
| Lint | 已有规范问题 | TODO | TODO |
| Unit Test | 局部业务逻辑 | TODO | TODO |
| Integration Test | 模块协作 | TODO | TODO |
| E2E Test | 核心用户流程 | TODO | TODO |
| API Contract | 输入输出与兼容性 | TODO | TODO |
| Performance | 延迟/吞吐/资源 | TODO | TODO |
| Security | 权限与安全约束 | TODO | TODO |
| Git | 可追溯版本 | `git rev-parse HEAD` | TODO |

结构化基线：`.brownfield/baseline-v0.json`（`capture_baseline.py` 采集）。
判定门禁：`check_regression.py` 比对具体失败用例、错误位置与测试环境，**不比较错误数量**。
