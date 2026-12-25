# Quality Gates — {{PROJECT}}

> Phase 03 产物 · {{DATE}} · 非退化门禁：不修复全部历史问题，但禁止新增问题。

## 门禁规则

1. 检查 pass → fail 视为退化。
2. 出现新的具体失败用例/错误位置视为退化（与 `known-failures.md` 比对）。
3. 数值指标退化超过 `performance_tolerance_pct` 视为退化。
4. `unknown` 状态不视为通过，需人工确认。
5. 环境漂移（OS/Python/root/config 来源）给出警告，结果可比性需确认。

## 执行

```
python <skill>/scripts/capture_baseline.py --out .brownfield/baseline-vN.json
python <skill>/scripts/check_regression.py \
  --before .brownfield/baseline-v0.json --after .brownfield/baseline-vN.json
```

退出码 1 = 退化，**停止推进**，修复或恢复到上一个 gate-passed Checkpoint。

## 强制层

可自动判断的规范问题升级为 Lint / Hooks / CI；配合分支保护与必需状态检查，使规则无法被随意绕过。
