# Builds backend\downloads\pc-scan.exe with the C# compiler included in Windows.
param([string]$Site = "http://127.0.0.1:8000")
$ErrorActionPreference = "Stop"
if ($Site -notmatch '^https?://[^\s"\\]+$') { throw "Site must be an http(s) address." }

$csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$out = Join-Path $PSScriptRoot "..\backend\downloads"
New-Item -ItemType Directory -Force $out | Out-Null
$out = (Resolve-Path $out).Path

$config = Join-Path $out "Site.g.cs"
Set-Content $config "static partial class PcScan { const string Site = `"$($Site.TrimEnd('/'))`"; }"
& $csc /nologo /optimize /target:exe "/out:$out\pc-scan.exe" /r:System.Management.dll "$PSScriptRoot\PcScan.cs" $config
$code = $LASTEXITCODE
Remove-Item $config
if ($code -ne 0) { throw "Build failed." }
Write-Host "Built $out\pc-scan.exe for $Site"
