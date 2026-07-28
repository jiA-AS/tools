# Vivado 开发套件包（kimi_code 版）移植流程

包名：`vivado_devkit_kimi_code.zip`
内容：通用 Vivado 执行层技能 + IP 配方技能 + MCP 服务器（均已在 Kimi Work 实测）。

```
vivado-hardware-fastflow/   post-code 执行层技能：路线纪律、Tcl 模板、handoff 协议、recipe 飞轮、Kimi 经验
vivado-ip/                  IP 配方技能入口（SKILL.md，配合 MCP 使用）
vivado-ip-mcp/              MCP 服务器源码：30 工具（IP审计/报告解析/构建/SRAM烧录/ILA/VIO）+ 25 个 validated recipe + 测试
```

## 安装（本机 / 新机器）

### 1. 技能
将 `vivado-hardware-fastflow/`、`vivado-ip/` 复制到：
`C:\Users\<用户名>\AppData\Roaming\kimi-desktop\daimon-share\daimon\skills\`

### 2. MCP 服务器
1. 将 `vivado-ip-mcp/` 复制到固定位置（建议 `daimon-share\daimon\mcp-servers\vivado-ip-mcp\`）；
2. **准备 Python 环境（最大风险点）**：需要 Python ≥3.11 且安装 `mcp` 包：
   ```
   python -m venv <venv目录>
   <venv目录>\Scripts\pip install mcp pytest
   ```
   ⚠️ 本机当前复用 Codex 的 `C:\Users\27746\Documents\Codex\mcp-envs\vivado_mcp` 环境——
   该环境随 Codex 目录被删即失效，新机器务必自建 venv；
3. 编辑 `daimon-share\daimon\runtime\kimi-code\home\mcp.json`：
   ```json
   {
     "mcpServers": {
       "vivado-ip": {
         "command": "<venv目录>\\Scripts\\python.exe",
         "args": ["<mcp-servers目录>\\vivado-ip-mcp\\vivado_ip_mcp.py", "mcp-stdio"],
         "env": { "VIVADO_BIN": "<Vivado安装>\\2023.2\\bin" }
       }
     }
   }
   ```
4. 重启 Kimi 会话，工具以 `mcp__vivado-ip__<tool>` 出现；
5. 自检：`mcp__vivado-ip__vivado_report_parse`（零风险、不启动 Vivado）验证连通。

### 3. 环境前提
- Windows + Vivado 2023.2（recipe 全部绑定该版本；换版本需按 ip_flow 飞轮重新 validate）；
- 硬件操作需 JTAG + hw_server（localhost:3121）；
- 安全策略（必须保留）：只烧 SRAM、拒绝 .mcs/.bin 持久镜像、只移不删、输出目录强约束。

## 已固化的 Kimi 适配（相对 Codex 原版）

- fastflow：description 加中文触发词；烧录前确认条款；`device_filter` 缺口修复
  （多器件时不再默认取第一个，防烧错板）；新增 `references/kimi-work-lessons.md`
  （探针可见性、VIO/ILA 运行时序列、ILA 布防空匹配教训、vivado.bat 静默失败解法）；
- MCP：scripts 默认路径硬编码风险已记录（`E:\CODE_storage\FPGA_Xilinx` 需按机器调整）；
  `vio_flow.py` 会在 cwd 生成 `scratch/`（已知副作用）；
- 新增 validated recipe：vio 2in/4out（hx7a75a-kimi-test-2in-4out）、ila 5probe/1024
  （hx7a75a-kimi-test-5probe-1024），均经 2026-07-22 硬件实测。

## 验收基线

- pytest：tests/ 14 项无硬件用例全部通过；
- 硬件实测：Kimi_test VIO 4/4 PASS + ILA 1024 样本一致；Kimi_key_seg7 板级交互通过。
