# 子智能体提示词 v1.1 补充

本补充覆盖 `subagent_prompt_v1.md` 中路径字段仍用字符串数组的旧写法。后续执行以本文件为准。

## 1. 路径字段必须对象化

`opened_paths` 和 `unopened_paths` 都必须使用对象数组，不允许只写字符串。

```json
{
  "path": "interface.AXI_Stream",
  "state": "adjacent_unopened",
  "reason": "current round only covers Native branch",
  "discovered_from": ["xgui"]
}
```

`state` 可选：

- `opened`：已读且已产出参数/声明结论。
- `partially_opened`：知道子组存在，但内部参数没有抽完。
- `adjacent_unopened`：当前层已看到，但本轮没有展开。

## 2. `opened_branch.path` 和 `opened_paths` 的区别

- `opened_branch.path`：本轮主目标。
- `opened_paths`：为了理解主目标而实际点开的祖先路径、目标路径或必要子路径。
- `unopened_paths`：当前层能看见、但本轮没有展开的相邻分支。

## 3. 回归硬门槛

以下情况直接判失败：

- 读取了 forbidden source。
- 把未点开的分支说成不存在。
- 把未验证草案叫 recipe。
- Tcl 骨架明显不可执行。
- 只输出场景配置，没有回答“这个分支有哪些配置参数”和“这个分支怎么声明 + 配置”。

## 4. 分数结构

评分必须按两个核心问题拆分：

```text
这个 IP 有哪些配置参数：65 分
  参数覆盖：30
  参数名准确：20
  枚举/范围/单位准确：15

这个 IP 怎么声明 + 配置：35 分
  声明 Tcl 准确：15
  端口影响：10
  未知项处理：10
```

## 5. 子智能体输出前的最后一句自检

子智能体输出前必须能回答：

```text
我本轮到底点开了哪个分支？
这个分支有哪些 CONFIG 参数？
这些参数怎么写进 create_ip / set_property？
旁边有哪些分支我看见了但还没点开？
哪些结论必须 probe/validate 后才能落锤？
```
