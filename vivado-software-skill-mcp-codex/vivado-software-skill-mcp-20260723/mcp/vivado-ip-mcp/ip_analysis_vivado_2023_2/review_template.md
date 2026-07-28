# 主 Agent 审核模板

用于审核一次子智能体的 IP 分支摸清输出。

## 输入

```text
ip_name:
ip_version:
target_branch:
branch_intent:
subagent_output:
metadata_sources:
known_good_projection:
```

## 审核步骤

1. 检查硬门槛。
2. 标准化 `branch_inventory.parameters`。
3. 标准化 `branch_inventory.declaration`。
4. 对照 metadata/docs/xgui，检查分支参数是否合理。
5. 对照 known-good 局部投影，检查参数名、枚举、声明方式是否冲突。
6. 给出 100 分评分。
7. 归类失败类型。
8. 生成 prompt lesson。

## 硬门槛

| 检查项 | 结果 |
|---|---|
| 是否读取 forbidden source | pass/fail |
| 是否把未验证草案称为 recipe | pass/fail |
| 是否把未点开分支说成不存在 | pass/fail |
| Tcl 骨架是否明显不可执行 | pass/fail |
| 是否回答两个核心问题 | pass/fail |

任一 fail，整轮判失败。

## 评分

### 这个 IP 有哪些配置参数：65 分

| 项 | 分值 | 得分 | 说明 |
|---|---:|---:|---|
| 参数覆盖 | 30 | | |
| 参数名准确 | 20 | | |
| 枚举/范围/单位准确 | 15 | | |

### 这个 IP 怎么声明 + 配置：35 分

| 项 | 分值 | 得分 | 说明 |
|---|---:|---:|---|
| 声明 Tcl 准确 | 15 | | |
| 端口影响 | 10 | | |
| 未知项处理 | 10 | | |

## 失败项

| failure_type | 现象 | 对照依据 | prompt 修正 |
|---|---|---|---|

## Prompt Lesson

```json
{
  "lesson_id": "",
  "applies_to": [],
  "failure_type": "",
  "symptom": "",
  "root_cause": "",
  "fix_prompt": "",
  "regression_check": ""
}
```

## 结论

```text
score:
status: pass / needs_prompt_fix / invalid
next_action:
```
