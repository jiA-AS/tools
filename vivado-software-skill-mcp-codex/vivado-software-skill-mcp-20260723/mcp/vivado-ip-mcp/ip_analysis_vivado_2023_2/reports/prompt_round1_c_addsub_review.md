# Prompt Round 1 Review: c_addsub

## Case

- IP: `c_addsub`
- Version: `12.0`
- Branch: `operation.signed_add.width_latency`
- Goal:
  - 摸清该分支有哪些配置参数。
  - 摸清该分支怎么声明 + 配置。
- Forbidden sources:
  - Existing project `.xci`
  - `known_good_xci_answers.json`
  - Validated recipe cache

## Result Summary

子智能体输出方向基本正确，能抓住 `A_Type`、`B_Type`、`Add_Mode`、`A_Width`、`B_Width`、`Out_Width`、`Latency_Configuration`、`Latency` 这些 signed add width/latency 分支核心参数，也能说明 `create_ip` 和 `set_property -dict [list ...]` 的基本声明方式。

但第一轮没有通过 schema 硬约束，说明提示词还不够稳定，不能直接进入 T0/T1 大规模展开。

## Hard Gates

| Gate | Result | Notes |
|---|---|---|
| Forbidden source | Pass | 没看到读取 `.xci` 或 known-good 的迹象 |
| Branch, not full IP | Pass | 明确说只点开 `operation.signed_add.width_latency` |
| No final recipe claim | Partial | 没直接叫 recipe，但 Tcl 模板措辞需要更明确标注“未 validate” |
| Schema compliance | Fail | 多个字段名偏离 `branch_inventory_schema.json` |
| Answers two core questions | Pass | 回答了参数和声明方法 |

## Score

### 这个 IP 有哪些配置参数：65 分

| Item | Max | Score | Notes |
|---|---:|---:|---|
| 参数覆盖 | 30 | 27 | 核心分支参数覆盖较好，漏了 `Implementation` 作为 context/selector 的正式归类 |
| 参数名准确 | 20 | 20 | `CONFIG.A_Type` 等关键参数名准确 |
| 枚举/范围/单位准确 | 15 | 13 | Signed/Add/Manual 范围基本正确，个别端口/CE 默认解释需 validate |

Subtotal: 60 / 65

### 这个 IP 怎么声明 + 配置：35 分

| Item | Max | Score | Notes |
|---|---:|---:|---|
| 声明 Tcl 准确 | 15 | 13 | Tcl 骨架可用，但字段名应写入 schema 的 `create_ip` / `set_property_template` |
| 端口影响 | 10 | 7 | 端口影响说得多，但部分来自 generated model 推断，应更严格标 `needs_validate` |
| 未知项处理 | 10 | 8 | unknowns 有意识，但缺 `resolve_by` 字段 |

Subtotal: 28 / 35

Raw score: 88 / 100

Final status: `needs_prompt_fix`

原因：内容分数够高，但 schema hard gate fail，所以不能视为稳定。

## Failure Items

| failure_type | Symptom | Fix |
|---|---|---|
| `evidence_missing` | 参数项使用 `branch_role/evidence`，没有按 schema 提供 `role/source/needs_probe/needs_validate` | 提示词必须要求 `branch_inventory` 通过 schema |
| `wrong_set_property_shape` | declaration 字段用了 `create_ip_tcl/set_property_style/minimum_keys_for_this_branch`，不是 schema 中的 `create_ip/set_property_template/minimal_config_keys/branch_config_keys` | schema 字段名作为硬约束 |
| `under_marked_unknown` | port impact 中部分静态条件写得较确定，但未统一标 `needs_validate` | 端口影响无法 validate 时统一写 `needs_validate:true` |
| `overclaim` | “安全给出最小模板”措辞可能被误读 | 所有模板标注为静态声明模板，不是 validated recipe |

## Lessons Added

- `schema-contract-is-hard`
- `branch-result-not-final-recipe`

## Next Prompt Change

下一轮子智能体提示词必须增加：

```text
branch_inventory 必须通过 branch_inventory_schema.json。
不得改字段名。
不得省略 required 字段。
需要补充解释只能放入 notes 或 declaration_guide。
Tcl 模板必须标注为 static declaration template, not validated recipe。
```

## Next Regression

建议下一轮继续用小 IP，但换一个能强测端口的分支：

```text
ila.debug.probe_count_width
```

如果 `ila` 也能遵守 schema，再回头跑：

```text
c_addsub.operation.signed_add.width_latency
```

目标是确认 prompt lesson 能消灭本轮 schema drift。
