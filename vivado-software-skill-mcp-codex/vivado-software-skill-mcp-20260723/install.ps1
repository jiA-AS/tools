param(
    [string]$CodexHome = "$env:USERPROFILE\.codex",
    [string]$McpRoot = "$env:USERPROFILE\Documents\Codex\mcp-src\vivado-ip-mcp",
    [string]$VenvRoot = "$env:USERPROFILE\Documents\Codex\mcp-envs\vivado-ip-mcp",
    [string]$Python = "python",
    [string]$VivadoRoot = "E:\NoSpaceProgram\Xilinx\Vivado\2023.2"
)

$ErrorActionPreference = "Stop"
$skillRoot = Join-Path $CodexHome "skills"
New-Item -ItemType Directory -Force -Path $skillRoot, $McpRoot | Out-Null

foreach ($skillName in @("hx7a75a-artix7-toolchain", "vivado-hardware-fastflow")) {
    $source = Join-Path $PSScriptRoot "skills\$skillName"
    $target = Join-Path $skillRoot $skillName
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Get-ChildItem -LiteralPath $source -Force | Copy-Item -Destination $target -Recurse -Force
}

$mcpSource = Join-Path $PSScriptRoot "mcp\vivado-ip-mcp"
Get-ChildItem -LiteralPath $mcpSource -Force | Copy-Item -Destination $McpRoot -Recurse -Force

$venvPython = Join-Path $VenvRoot "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    & $Python -m venv $VenvRoot
}
& $venvPython -m pip install -e $McpRoot

$vivado = Join-Path $VivadoRoot "bin\vivado.bat"
if (Test-Path -LiteralPath $vivado) {
    Write-Host "Vivado 2023.2 candidate found: $vivado"
} else {
    Write-Warning "Vivado was not found at $vivado; update the local path before use."
}

$commandToml = $venvPython.Replace("\", "\\")
$scriptToml = (Join-Path $McpRoot "vivado_ip_mcp.py").Replace("\", "\\")
Write-Host ""
Write-Host "Merge this block into $CodexHome\config.toml, then restart Codex:"
Write-Host '[mcp_servers."vivado-ip"]'
Write-Host "command = `"$commandToml`""
Write-Host "args = [`"$scriptToml`", `"mcp-stdio`"]"
Write-Host ""
Write-Host "Deployment complete. Existing config.toml was not modified."
