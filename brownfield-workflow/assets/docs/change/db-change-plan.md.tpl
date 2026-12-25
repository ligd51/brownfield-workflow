# DB Change Plan — {{PROJECT}}

> Phase 05 产物 · {{DATE}} · 涉及新建表 / 历史表增删字段 / 索引 / 数据回填 / 迁移脚本 / SQL 改写时必备。规范见 `references/database-changes.md`。本文件不作为规范加载（`load_rules.py` 只读 rules 与项目级文件）。

## 1. 变更类型与风险

- [ ] 新建表　- [ ] 加字段　- [ ] 删/重命名/改类型字段　- [ ] 加/删索引　- [ ] 数据回填/双写　- [ ] SQL 改写/查询优化　- [ ] 迁移脚本/版本变更
- 风险等级：TODO（schema/数据/索引 P04 判 R3 起；大表在线 DDL、删字段、跨服务迁移 R4）→ `Level = max(C, R)`：TODO
- `grade_task.py` 证据：TODO（须显式 `-r R3`/`-r R4`；脚本不自动识别 schema 变更，且只输出 stdout 无 `--out`，用 `--json > .brownfield/grade-task.json` 重定向留证并把路径填这里）
- 是否在本次任务范围内：TODO（禁止顺带做无关 schema/索引重构）

## 2. 现状核查（用事实填写，不臆造）

| 项 | 现状 |
|---|---|
| 库/表/引擎/数据库版本 | TODO |
| 加列是否为 instant / 元数据级（版本 + 默认值常量性） | TODO（无法确认时按三步走） |
| 表数据量、增长、有无分区 | TODO |
| 既有命名、主键、字符集/排序规则、审计字段约定 | TODO |
| 现有索引、外键、约束 | TODO |
| 该字段/表的读写方（代码、报表、ETL、视图、脚本、外部系统） | TODO（`grep` + `git log` / `blame`） |
| 迁移工具与版本登记方式、在线变更工具行为 | TODO |
| 执行窗口：MDL / `lock_timeout` / 长事务 / 连接与复制延迟 | TODO |
| 备份一致性与 PITR 位点（binlog/GTID/LSN 或等价） | TODO |
| 当前慢查询 / `EXPLAIN` / 性能基线 | TODO（见 `docs/engineering/performance-baseline.md`） |

## 3. 分步方案（expand → migrate → contract）

| 步骤 | 动作 | 依赖/前置 | 可独立验证的验收标准 | 回退方式 |
|---|---|---|---|---|
| Expand | TODO（只加不删、只放宽不收紧） | TODO | TODO | TODO |
| Migrate | TODO（分批回填、双写、切读、对账） | TODO | TODO | TODO |
| Contract（**后续独立任务**） | TODO（停旧写、删旧列/旧表，观察期后） | TODO | TODO | TODO |

- 发布顺序：迁移脚本 → 依赖它的代码 → 观察期 → 清理旧结构的脚本：TODO
- 跨服务/前后端消费者发布顺序：TODO（先下游兼容、后上游切换）
- 灰度期间的新旧双向兼容措施：TODO（`SELECT *` / 不带列名 INSERT / ORM / 视图已核对）
- 本次 P08 只核对观察窗口、监控与回退阈值就位，**观察期未满不执行 Contract**：TODO

## 4. 迁移脚本与回退

- 迁移脚本路径 / 版本号 / 顺序登记：TODO
- 幂等与失败续跑：TODO（注意 DDL 隐式提交不可事务回滚；版本表只保证执行一次，需状态判定 + 补偿）
- 独立回退脚本路径：TODO
- 隔离环境演练：数据量副本 TODO、耗时 TODO、锁时长 TODO、主从延迟 TODO、结果 TODO
- 备份位置与时间点、一致性位点、备份→变更间写入补数口径：TODO；**恢复是否已验证**：TODO（未验证不得进入实施）
- 在线变更工具与参数（如适用）：TODO（含重复值处理行为）；PG `CREATE INDEX CONCURRENTLY` 失败后的 INVALID 索引检查：TODO（如适用）

## 5. 索引 / 执行计划（涉及索引或 SQL 改写时填）

> 下列术语以 MySQL 为例；目标库为 PostgreSQL 等时按 `references/database-changes.md` §4.4 替换（`EXPLAIN (ANALYZE, BUFFERS)`、`CREATE INDEX CONCURRENTLY`、`NOT VALID`/`VALIDATE CONSTRAINT`、`lock_timeout`、PG 锁视图）。

| 项 | 变更前 | 变更后 | 判定 |
|---|---|---|---|
| 执行计划（MySQL `EXPLAIN`：type / key / rows / Extra） | TODO | TODO | TODO |
| 耗时 / 扫描行数 / 慢查询 | TODO | TODO | TODO |
| 写放大 / 空间 / 优化器选错风险 | TODO | TODO | TODO |

- 最左前缀、覆盖索引、区分度、隐式转换/函数/前置通配/OR/不等于检查：TODO
- 统计信息是否需 `ANALYZE`：TODO
- **加唯一约束**：重复值预检结果 TODO、在线工具参数与行为 TODO、变更期并发写入控制 TODO
- 删除冗余索引的观察期与回滚方案：TODO

## 6. 数据对账与门禁证据

| 门禁项 | 命令 / 检查方式 | 证据路径 | 结果 |
|---|---|---|---|
| 行数 / 空值率 / 关键业务口径 / 校验和 | TODO | TODO | TODO |
| 双写期间对账 | TODO | TODO | TODO |
| 并发、重试、幂等、事务边界、锁范围用例 | TODO（写入 `docs/change/regression-plan.md`） | TODO | TODO |
| 代码非退化门禁 `check_regression.py` | 按既有流程执行 | TODO | TODO |
| 执行计划 / 慢查询前后对比 | TODO | TODO | TODO |
| 回退脚本演练、备份恢复验证 | TODO | TODO | TODO |

**`check_regression.py` 通过不能代替 DB 门禁**，本表各行须单独有证据。发布后监控指标、观察窗口与回退阈值：TODO（同步填 `rollback-plan.md`）。

- 停止推进条件：演练失败/超时、未经批准的数据丢失或退化、执行计划比基线更差、双写对账不一致、回退脚本未演练、备份未验证可恢复、**唯一键重复值预检 / 在线工具参数 / 变更期并发控制未确认**

## 7. 审批

- P05 影响分析（十维中的 数据影响 / 性能影响 / 回退影响）：TODO
- 方案审批（L3/L4 必备）：TODO
