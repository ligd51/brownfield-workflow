# Rollback Plan — {{PROJECT}}

> Phase 05 产物 · {{DATE}} · L3/L4 必备。

## 代码回退

- Checkpoint 标签与 commit：TODO（`checkpoint.py list`）
- 回退命令：`checkpoint.py restore --label <V?> --yes`
- 触发条件：TODO（非退化门禁失败、发布后错误率超标等）

## 数据与外部状态（Git 无法恢复）

- 数据库迁移回退脚本：TODO（版本化、幂等、已演练）
- 生产数据备份位置、时间点与一致性位点（binlog/GTID/LSN）、备份→变更间写入补数口径：TODO（并验证过可恢复）
- 结构变更分步与观察期：TODO（expand → migrate → contract，观察期未满不清理旧结构）
- 数据对账与执行计划回归：TODO（行数/空值率/校验和/双写对账、EXPLAIN 前后对比）
- 外部系统状态/缓存/Session 处理：TODO
- 灰度与发布后监控指标、回退阈值：TODO

**Git 只恢复代码**，以上各项必须在实施前独立准备。
