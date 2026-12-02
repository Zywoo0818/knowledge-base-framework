# 开源整理修改：默认库路径改为相对于脚本位置推导。
<#
用法：在 PowerShell 中运行
  powershell -NoProfile -ExecutionPolicy Bypass -File .\raw-register.ps1
作用：分别登记 raw\资料、raw\复盘，并把文件设为只读；两份清单保持各自相对路径。
已登记但哈希变化的文件不会被改写清单，只报警告。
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
$manifestDir = Split-Path -Parent $manifestPath
if (-not (Test-Path -LiteralPath $manifestDir -PathType Container)) {
    throw "找不到清单所在目录：$manifestDir"
}

$utf8 = New-Object System.Text.UTF8Encoding($true)
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    [IO.File]::WriteAllText($manifestPath, "相对路径,SHA-256,登记日期`r`n", $utf8)
}

$rows = @(Import-Csv -LiteralPath $manifestPath -Encoding UTF8)
$known = @{}
foreach ($r in $rows) { $known[[string]$r.'相对路径'] = $r }

$today = (Get-Date).ToUniversalTime().AddHours(8).ToString('yyyy-MM-dd')   # 按中国时间（UTC+8），不用机器本地时钟
$new = 0
$same = 0
$changed = @()

$files = Get-ChildItem -LiteralPath $rawDir -File -Recurse |
    Where-Object { $_.Name -ne '.gitkeep' } |
    Sort-Object FullName

foreach ($f in $files) {
    $rel = $f.FullName.Substring($rawDir.Length).TrimStart('\')
    $hash = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLower()

    if ($known.ContainsKey($rel)) {
        if ([string]$known[$rel].'SHA-256' -ne $hash) {
            $changed += $rel
        }
        else {
            $same++
        }
    }
    else {
        $line = '"{0}",{1},{2}' -f $rel.Replace('"', '""'), $hash, $today
        [IO.File]::AppendAllText($manifestPath, $line + "`r`n", $utf8)
        $known[$rel] = [pscustomobject]@{ '相对路径' = $rel; 'SHA-256' = $hash; '登记日期' = $today }
        $new++
    }

    if (-not $f.IsReadOnly) { $f.IsReadOnly = $true }
}

"raw/$EvidenceFolder 新增登记：$new 个；已登记且一致：$same 个。"
if ($changed.Count -gt 0) {
    Write-Warning "以下已登记文件的哈希已变化，清单未改动，请先人工核对再决定："
    $changed | ForEach-Object { Write-Warning "  $_" }
    exit 1
}
exit 0
