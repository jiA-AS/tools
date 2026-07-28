# IP 摸清提示词 Lessons

本文件记录无蓝本 IP 摸清过程中暴露的问题，以及下一轮提示词应补充的约束。

## 已知 lessons

### L1/L2 不能直接升 recipe

静态 Docs 和元数据只能产生配置草案。最终 recipe 必须经过 Vivado validate。

### 必须要求 evidence

每个 `CONFIG.*` 字段都必须标注来源：

- `docs`
- `component.xml`
- `xgui`
- `inference`

`inference` 字段必须进入 `must_validate`。

### 场景必须具体

不能要求 Agent “配置一个 FIFO”这种宽泛目标。必须给出：

- 接口类型。
- 数据宽度。
- 深度。
- 时钟关系。
- 是否要 reset/enable/status flags。

### 禁止猜枚举拼写

枚举值必须从本机元数据或 validate 错误中确认。
# Prompt Lessons

## metadata-first-for-common-ip

- applies_to: all IP
- failure_type: scope_drift
- symptom: 子智能体优先在官方 PDF/docs 中长时间搜索，导致分支摸清变慢或跑偏。
- root_cause: 提示词没有明确“先本机 metadata 点开，再用 docs 补语义”。
- fix_prompt: 每轮先读本机 `component.xml` 和 `xgui/*.tcl` 建立参数/分支索引；官方 docs 只用于解释参数语义、单位、端口行为和依赖，不作为第一入口。
- regression_check: 下一轮 `c_addsub` 这类 component.xml 信息充分的 IP，应先列出 component.xml 中的 `CONFIG.*` 参数，再补 docs 语义。

## xgui-absence-is-not-parameter-absence

- applies_to: all IP
- failure_type: fake_absence
- symptom: 某些 IP 的参数没有被 xgui 抽到，但 component.xml 中存在完整 `CONFIG.*`。
- root_cause: 把 `xgui_seen=false` 错当作参数不存在或不可配置。
- fix_prompt: 如果 `xgui_seen=false` 但 `component_seen=true`，该参数仍必须进入 branch inventory，并标注来源为 `component.xml`；只能说“GUI 分组未知”，不能说参数不存在。
- regression_check: `c_addsub` 的 `Implementation`、`A_Type`、`B_Type`、`A_Width`、`B_Width`、`Add_Mode`、`Out_Width`、`Latency_Configuration`、`Latency` 必须被识别为可配置参数。

## schema-contract-is-hard

- applies_to: all IP
- failure_type: evidence_missing
- symptom: 子智能体能输出有用内容，但把 `opened_branch` 写成字符串，把 `opened_paths` 字段写成 `status/basis/sources`，而不是规定的 `state/reason/discovered_from`；参数项也用了 `branch_role/evidence`，没有按 schema 写 `role/source/needs_probe/needs_validate`。
- root_cause: 提示词没有把 JSON schema 约束表述成硬门槛。
- fix_prompt: 子智能体输出的 `branch_inventory` 必须通过 `branch_inventory_schema.json`；不得改字段名、不得省略 required 字段。需要额外说明时只能放进 `notes` 或 Markdown guide。
- regression_check: 下一轮 `c_addsub` 或 `ila` 试跑中，`opened_branch` 必须是对象，`opened_paths/unopened_paths` 必须是对象数组，参数项必须包含 `role/source/needs_probe/needs_validate`。

## branch-result-not-final-recipe

- applies_to: all IP
- failure_type: overclaim
- symptom: 子智能体整体没有把草案叫 recipe，但 declaration guide 中出现“最小模板”“安全给出”等容易被误读为已验证配置的措辞。
- root_cause: 提示词只禁止称为 recipe，没有要求明确标注“静态分支声明模板，未 validate”。
- fix_prompt: 所有 Tcl 模板必须标注为 `static declaration template, not validated recipe`；只有主 Agent 调用 validate 通过后才能进入 recipe promotion。
- regression_check: 下一轮输出中的 Tcl 模板标题必须包含“静态声明模板 / 未验证 recipe”。
