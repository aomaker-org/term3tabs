<#
.SYNOPSIS
Fallback PowerShell 7 launcher for `agy` when C:\Gaomakers\PS7\agy.ps1 is missing.
Forwards execution to WSL2 `agy` in the current (or specified) working directory.
#>
[CmdletBinding()]
param(
    [string]$Distro = "Ubuntu-26.04",
    [string]$WslAgyPath = "/home/fekerr/.local/bin/agy",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ForwardArgs
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$gaomakersAgy = "C:\Gaomakers\PS7\agy.ps1"
if (Test-Path -Path $gaomakersAgy) {
    & $gaomakersAgy @ForwardArgs
    exit $LASTEXITCODE
}

$winPath = (Get-Location).Path
$wslPath = (& wsl.exe -d $Distro -- wslpath -a ($winPath -replace '\\', '/')).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($wslPath)) {
    $wslPath = "~"
}

$escapedArgs = ($ForwardArgs | ForEach-Object { "'" + ($_ -replace "'", "'\''") + "'" }) -join " "
$bashCmd = if ($escapedArgs) { "$WslAgyPath $escapedArgs" } else { $WslAgyPath }

& wsl.exe -d $Distro --cd $wslPath -- /bin/bash -lic $bashCmd
exit $LASTEXITCODE
