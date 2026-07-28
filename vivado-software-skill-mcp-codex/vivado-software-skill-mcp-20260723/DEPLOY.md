# Vivado 软件 Skill 与 MCP 部署说明

## 包含内容

- `skills/hx7a75a-artix7-toolchain`：Vivado 2023.2 工程创建、约束、构建和板级路线管理。
- `skills/vivado-hardware-fastflow`：现有工程的综合、实现、bitstream、SRAM 烧录、ILA/VIO 和报告解析。
- `mcp/vivado-ip-mcp`：Vivado IP 声明、IP 配置核验、工程状态、构建、SRAM 烧录、ILA/VIO 的 MCP 服务。
- `install.ps1`：仅复制/覆盖对应文件并安装 Python 环境，不删除旧目录，不修改 `config.toml`。
- `config/config.example.toml`：MCP 注册模板。

本包不包含 HX7A75A 板级引脚事实；板级资料在独立的
`hx7a75-board-skill-20260723.zip` 中。

## 环境要求

- Windows 10/11。
- Xilinx Vivado 2023.2。当前工作站路径为
  `E:\NoSpaceProgram\Xilinx\Vivado\2023.2`，其他电脑可以换路径。
- Python 3.11 或更高版本。
- Codex 用户 Skill 目录，默认 `%USERPROFILE%\.codex\skills`。

## 推荐部署

在解压后的包根目录运行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install.ps1
```

路径不同可显式指定：

```powershell
.\install.ps1 `
  -CodexHome 'D:\CodexHome' `
  -McpRoot 'D:\CodexMcp\vivado-ip-mcp' `
  -VenvRoot 'D:\CodexMcpEnv\vivado-ip-mcp' `
  -Python 'C:\Python311\python.exe' `
  -VivadoRoot 'D:\Xilinx\Vivado\2023.2'
```

脚本完成后会打印本机专用的 TOML 片段。将该片段合并到
`%USERPROFILE%\.codex\config.toml`，不要覆盖文件中其他 MCP 配置，然后重启 Codex。

## 手工部署

1. 将两个 `skills/*` 目录分别复制到 `%USERPROFILE%\.codex\skills\`。
2. 将 `mcp/vivado-ip-mcp` 复制到一个长期不移动的目录。
3. 建立独立 Python 环境并安装 MCP：

```powershell
python -m venv "$env:USERPROFILE\Documents\Codex\mcp-envs\vivado-ip-mcp"
& "$env:USERPROFILE\Documents\Codex\mcp-envs\vivado-ip-mcp\Scripts\python.exe" `
  -m pip install -e "$env:USERPROFILE\Documents\Codex\mcp-src\vivado-ip-mcp"
```

4. 按 `config/config.example.toml` 注册 `vivado-ip`，把占位路径改成本机绝对路径。
5. 若 Vivado 不在当前工作站路径，修改已安装 Skill 中的
   `hx7a75a-artix7-toolchain/references/00-local/vivado-2023-2.md`，并在调用 MCP 时传入本机 Vivado 路径。
6. 重启 Codex，使 Skill 和 MCP 路由重新加载。

## 验证

```powershell
& 'E:\NoSpaceProgram\Xilinx\Vivado\2023.2\bin\vivado.bat' -version
& "$env:USERPROFILE\Documents\Codex\mcp-envs\vivado-ip-mcp\Scripts\python.exe" `
  "$env:USERPROFILE\Documents\Codex\mcp-src\vivado-ip-mcp\vivado_ip_mcp.py" --help
```

重启 Codex 后，先执行只读的工程状态或报告解析调用，再进行 Vivado 构建或硬件操作。
MCP 默认只支持易失性 `.bit` SRAM 烧录，不负责持久化 Flash 编程。

## 迁移注意

- `hx7a75a-artix7-toolchain` 中的测试工程绝对路径是本工作站历史记录，不是软件依赖；迁移后按新电脑工作区调整。
- 不要把 `.runs`、`.cache`、`.sim`、`.hw`、`.Xil`、`ip_user_files` 当作可移植源码。
- Vivado IP 配置必须重新由本机 2023.2 IP Catalog 校验，不能只凭旧 `.xci` 或记忆声明。
