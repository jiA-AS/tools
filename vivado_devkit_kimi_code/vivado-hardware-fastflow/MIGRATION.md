# MIGRATION.md — vivado-hardware-fastflow (Codex → Kimi Work)

迁移日期：2025（Codex `C:\Users\27746\.codex\skills\vivado-hardware-fastflow` → Kimi Work 全局技能目录）。
源目录全程只读，未做任何修改。

## 改动点（仅限 Codex 特有机制与任务明确列出的改写）

1. **未复制 `agents/openai.yaml`**（Kimi 无 agents/openai.yaml 机制）。其 `display_name: Vivado Hardware Fastflow` 已并入 SKILL.md 的 `description` 开头；`short_description` / `default_prompt` 与 SKILL.md 正文语义重复，未单独保留。
2. **SKILL.md frontmatter `description` 增加中文触发词**：综合、实现、比特流、烧录、上板、ILA抓取。
3. **SKILL.md `## Hardware Safety` 增加安全条款**：烧录（program）与 ILA 捕获（capture_ila）属硬件写操作，执行前必须向用户确认硬件连接及所选 cable/target/device，未经确认不得执行 `program_hw_devices` / `run_hw_ila`。
4. **补上 `program.device_filter` 消费缺口**（源技能存在 schema 与消费逻辑脱节）：
   - `references/handoff_schema.md` 定义了 `flows.program.device_filter`，但源版 `scripts/render_templates.py` 未将其注入模板上下文，且 `50_program.tcl` / `60_capture_ila.tcl` 一律 `[lindex [get_hw_devices] 0]`，多 cable 环境会烧错板。
   - 改动 3 个文件：
     - `scripts/render_templates.py`：`load_context` 读取 `flows.program` 并新增 `device_filter` 上下文键。
     - `templates/50_program.tcl`、`templates/60_capture_ila.tcl`：新增 `device_filter` 选择逻辑——filter 非空时按 glob 匹配且要求唯一命中；filter 为空且可见设备多于 1 个时直接报错拒绝猜测目标，并提示设置 `device_filter`。
   - 兼容性说明：渲染使用 `Template.safe_substitute`，旧 handoff 无 `device_filter` 字段时渲染为空串，行为退化为"单设备直选、多设备报错"。但若不经 `render_templates.py` 而直接照搬模板文本使用，模板中的 `${device_filter}` 需手工替换。
5. **其余全部内容原样复制**：references/ 7 个 md、ip_recipes/ 5 个 json、schemas/ 2 个 json、scripts/ 其余 3 个 py、templates/ 其余 5 个 tcl，逐文件 diff 对照一致（见下方验证结果）。

## 风险与注意事项

- **Vivado 版本绑定**：ip_recipes/ 中的 `CONFIG.*` 属性与端口是在特定 Vivado 版本验证的；换版本后需按 SKILL.md 的 IP Core Handling 流程重新 probe/validate，不要凭记忆改 recipe。
- **多 cable 烧错板风险**：即使新增了 device_filter 逻辑，glob 模式过宽仍可能命中多块板；烧录/ILA 前务必人工确认所选 target（安全条款已强制）。`device_filter` 为空 + 多设备时现在是硬报错而非静默选第一块——这是有意的行为变更。
- **`10_simulate.tcl` 依赖 testbench `$finish`**：若 testbench 没有 `$finish`，仿真 route 会挂起不退出，需要超时或手工干预。
- **Tcl 模板变量**：新增 `${device_filter}` 占位符依赖 safe_substitute；手写渲染脚本若用严格 `substitute` 且未提供该键会抛 KeyError。
- Kimi 的 Bash 为 Git Bash 环境，技能文档中示例命令为 PowerShell 写法，实际执行时注意路径与引号差异。

## 逐文件验证结果

| 文件 | 验证方式 | 结果 |
|---|---|---|
| SKILL.md | diff（预期仅 frontmatter + Safety 段改动） | 一致，改动符合预期 |
| scripts/render_templates.py | diff（预期仅 device_filter 两处改动） | 一致，改动符合预期 |
| templates/50_program.tcl | diff（预期仅设备选择逻辑改动） | 一致，改动符合预期 |
| templates/60_capture_ila.tcl | diff（预期仅设备选择逻辑改动） | 一致，改动符合预期 |
| references/ 7 个 md | diff | 完全一致（0 差异） |
| ip_recipes/ 5 个 json | diff | 完全一致（0 差异） |
| schemas/ 2 个 json | diff | 完全一致（0 差异） |
| scripts/ 其余 3 个 py | diff | 完全一致（0 差异） |
| templates/ 其余 5 个 tcl | diff | 完全一致（0 差异） |
| agents/openai.yaml | 按迁移规则不复制，display_name 已并入 description | N/A |

MIGRATION.md 为本次迁移新增文件，源目录无对应物。
