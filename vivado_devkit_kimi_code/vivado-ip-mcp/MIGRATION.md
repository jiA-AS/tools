# MIGRATION — vivado-ip-mcp 迁移说明

迁移日期：2026-07-22
源（只读，未修改）：`C:\Users\27746\Documents\Codex\2026-04-24\https-github-com-qingquanyao-xilinx-skill\vivado-ip-mcp`
目标：`C:\Users\27746\AppData\Roaming\kimi-desktop\daimon-share\daimon\mcp-servers\vivado-ip-mcp`

## 迁移内容

完整复制 92 个内容文件：`vivado_ip_mcp.py`、`pyproject.toml`、`README.md`、
`src/`、`recipes/`、`tests/`、`docs/`、`scripts/`、`ip_analysis_vivado_2023_2/`。
排除：`.git`、`__pycache__`、`.pytest_cache`、`scratch/`、`Rubbish bin/`、`.Xil`。
逐文件 MD5 全部一致；`ip_analysis_vivado_2023_2/cache/known_good_xci_answers.json`
SHA-256 一致（`6422b6a6...d9776d`）。

## MCP 注册

`C:\Users\27746\AppData\Roaming\kimi-desktop\daimon-share\daimon\runtime\kimi-code\home\mcp.json`
新增服务器 `vivado-ip`（原文件已备份为 `mcp.json.bak-2026-07-22`）：

- command: `C:\Users\27746\Documents\Codex\mcp-envs\vivado_mcp\Scripts\python.exe`
- args: 本目录 `vivado_ip_mcp.py` + `mcp-stdio`
- env: `VIVADO_BIN=E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin`

注册后 Kimi 中工具名为 `mcp__vivado-ip__<工具名>`。**改 mcp.json 需重启会话才生效。**

配套技能：`C:\Users\27746\AppData\Roaming\kimi-desktop\daimon-share\daimon\skills\vivado-ip\SKILL.md`。

## 风险与注意事项

1. **解释器复用 Codex 虚拟环境（最大风险）**：mcp.json 的 command 指向
   `C:\Users\27746\Documents\Codex\mcp-envs\vivado_mcp\Scripts\python.exe`。
   若 Codex 目录被删除或该 venv 损坏，MCP 服务器将完全无法启动。
   后续移植必须新建独立 venv（Python >= 3.11，`pip install mcp`），
   并修改 mcp.json 的 command 指向新解释器。
2. **scripts 默认路径指向旧工作区**：`scripts/` 与 README 示例中的工程路径默认指向
   `E:\CODE_storage\FPGA_Xilinx`（如 `CPU_Design_xc7a75tfgg484-2`），
   与当前 Kimi 工作区 `E:\CODE_storage\FPGA` 不同，调用构建/烧录类工具前须显式传入正确工程路径。
3. **vio_flow 会在 cwd 产生 scratch/ 目录**：`src/vivado_ip_mcp/vio_flow.py` 在
   `Path.cwd()/scratch/<tool>_<时间戳>` 下写工作文件，运行 VIO 工具的会话工作目录会被写入。
4. **改 mcp.json 需重启会话才生效**；重启后建议先用零风险工具
   `vivado_report_parse_tool` 自检路由连通。
5. **安全策略不可弱化**：拒绝持久化镜像（`.mcs/.bin/.prm/.pdi/.rbt/.svf`）烧录、
   dry_run、只移不删（`Rubbish bin/` + manifest）等策略详见
   `skills/vivado-ip/SKILL.md` 与 `docs/safety.md`，必须原样保留。

## 验证

- pytest：`tests/` 下 5 个无硬件测试（test_ip_recipe、test_report_parser、
  test_runner_and_recipe、test_vio_flow、test_hardware_ila 中无需硬件部分）
  已用迁移后的解释器运行通过（见迁移报告）。
