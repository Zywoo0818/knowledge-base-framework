# 开源整理修改：默认库路径改为相对于脚本位置推导。
<#
用法：在 PowerShell 中运行
  powershell -NoProfile -ExecutionPolicy Bypass -File .\raw-verify.ps1
作用：分别按清单复验 raw\资料、raw\复盘 的 SHA-256。
缺失、哈希变化、未登记、未设只读 任一出现即以退出码 1 结束。
#>
[CmdletBinding()]
param(
    [string]$Vault,
    [string]$Manifest,
    [ValidateSet('全部', '资料', '复盘')]
    [string]$EvidenceFolder = '全部'
)

$ErrorActionPreference = 'Stop'
if (-not $Vault) {
    $Vault = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
}

# 兼容旧用法：只传自定义清单时仍按资料目录处理。
if ($EvidenceFolder -eq '全部' -and $Manifest) { $EvidenceFolder = '资料' }
if ($EvidenceFolder -eq '全部') {
    $failed = $false
    foreach ($folder in @('资料', '复盘')) {
        & $PSCommandPath -Vault $Vault -EvidenceFolder $folder
        if ($LASTEXITCODE -ne 0) { $failed = $true }
    }
    if ($failed) { exit 1 }
    exit 0
}

if (-not $Manifest) {
    $Manifest = Join-Path $PSScriptRoot ('raw{0}-SHA256.csv' -f $EvidenceFolder)
}

$rawDir = Join-Path $Vault ('raw\{0}' -f $EvidenceFolder)
if (-not (Test-Path -LiteralPath $rawDir -PathType Container)) {
    throw "找不到原始资料目录：$rawDir"
}
$manifestPath = [IO.Path]::GetFullPath($Manifest)
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw "找不到清单：$manifestPath"
}

$rows = @(Import-Csv -LiteralPath $manifestPath -Encoding UTF8)

$missing = @()
$changed = @()
$notReadOnly = @()
$ok = 0

foreach ($r in $rows) {
    $rel = [string]$r.'相对路径'
    $full = Join-Path $rawDir $rel
    if (-not (Test-Path -LiteralPath $full -PathType Leaf)) {
        $missing += $rel
        continue
    }
    $hash = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLower()
    if ($hash -ne [string]$r.'SHA-256') {
        $changed += $rel
        continue
    }
    $ok++
    if (-not (Get-Item -LiteralPath $full).IsReadOnly) { $notReadOnly += $rel }
}

$known = @{}
foreach ($r in $rows) { $known[[string]$r.'相对路径'] = $true }
$unregistered = @(Get-ChildItem -LiteralPath $rawDir -File -Recurse |
    Where-Object { $_.Name -ne '.gitkeep' } |
    ForEach-Object { $_.FullName.Substring($rawDir.Length).TrimStart('\') } |
    Where-Object { -not $known.ContainsKey($_) } |
    Sort-Object)

"raw/$EvidenceFolder 已登记 $($rows.Count) 个：一致 $ok，缺失 $($missing.Count)，哈希变化 $($changed.Count)，未登记 $($unregistered.Count)。"
if ($missing.Count) {
    '缺失：'
    $missing | ForEach-Object { "  $_" }
}
if ($changed.Count) {
    '哈希变化：'
    $changed | ForEach-Object { "  $_" }
}
if ($unregistered.Count) {
    '未登记（入库时没有写清单）：'
    $unregistered | ForEach-Object { "  $_" }
}
if ($notReadOnly.Count) {
    '已登记但未设只读：'
    $notReadOnly | ForEach-Object { "  $_" }
}

if ($missing.Count -or $changed.Count -or $unregistered.Count -or $notReadOnly.Count) {
    exit 1
}
exit 0
