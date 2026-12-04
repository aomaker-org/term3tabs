<#
.SYNOPSIS
Optionally sync a source directory to a target directory and open the 3rd
Windows Terminal tab running PowerShell 7 + a configurable command (default: agy).
#>
[CmdletBinding()]
param(
    [string]$SourceDir = "",
    [string]$TargetDir = "C:\Users\feker\src",
    [string]$ProfileGuid = "{c0f3a46d-3b7c-4a2a-bc9e-0158dfb6920f}",
    [string]$Title = "ps7-agy",
    [string]$Command = "agy",
    [string]$Distro = "Ubuntu-26.04",
    [string]$Window = "0",
    [switch]$SkipSync,
    [switch]$SkipLaunch,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not $SkipSync -and -not [string]::IsNullOrWhiteSpace($SourceDir)) {
    $parentDir = Split-Path -Path $TargetDir -Parent
    if ($DryRun) {
        Write-Host "[DryRun] Ensure directory: $parentDir"
        Write-Host "[DryRun] robocopy `"$SourceDir`" `"$TargetDir`" /E /XD __pycache__ /XF *.pyc"
    }
    else {
        if (-not (Test-Path -Path $SourceDir)) {
            throw "Source directory not found: $SourceDir"
        }
        if (-not (Test-Path -Path $parentDir)) {
            New-Item -ItemType Directory -Path $parentDir -Force | Out-Null
        }
        & robocopy $SourceDir $TargetDir /E /XD __pycache__ /XF *.pyc | Out-Host
        $rc = $LASTEXITCODE
        # Robocopy exit codes 0..7 indicate success (0 = no change, 1 = copied, etc.)
        if ($rc -gt 7) {
            throw "robocopy failed with exit code $rc"
        }
    }
}

if (-not $SkipLaunch) {
    $psCmd = $Command
    if ($Command -eq "agy") {
        $fallbackScript = Join-Path $PSScriptRoot "agy_ps7.ps1"
        $psCmd = "if (Test-Path 'C:\Gaomakers\PS7\agy.ps1') { agy } elseif (Test-Path '$fallbackScript') { & '$fallbackScript' -Distro '$Distro' } else { agy }"
    }

    $wtArgs = @(
        "-w", $Window,
        "new-tab",
        "-p", $ProfileGuid,
        "--title", $Title,
        "-d", $TargetDir,
        "pwsh.exe", "-NoExit", "-Command", $psCmd
    )
    if ($DryRun) {
        Write-Host ("[DryRun] wt.exe " + ($wtArgs -join " "))
    }
    else {
        & wt.exe @wtArgs
        if ($LASTEXITCODE -ne 0) {
            throw "wt.exe failed with exit code $LASTEXITCODE"
        }
    }
}
