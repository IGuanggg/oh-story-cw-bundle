# Install oh-story-cw-bundle skills into %USERPROFILE%\.agents\skills
# and create junctions under %USERPROFILE%\.claude\skills
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Src = Join-Path $Root 'skills'
$Agents = Join-Path $env:USERPROFILE '.agents\skills'
$Claude = Join-Path $env:USERPROFILE '.claude\skills'

if (-not (Test-Path $Src)) { throw "skills dir not found: $Src" }
New-Item -ItemType Directory -Force -Path $Agents | Out-Null
New-Item -ItemType Directory -Force -Path $Claude | Out-Null

$names = Get-ChildItem $Src -Directory | Select-Object -ExpandProperty Name
foreach ($n in $names) {
  $from = Join-Path $Src $n
  $to = Join-Path $Agents $n
  if (Test-Path $to) { Remove-Item $to -Recurse -Force }
  Copy-Item $from $to -Recurse -Force
  Write-Host "Installed $n -> $to"
}

foreach ($n in $names) {
  $link = Join-Path $Claude $n
  $target = Join-Path $Agents $n
  if (Test-Path $link) {
    cmd /c "rmdir `"$link`"" | Out-Null
    if (Test-Path $link) { Remove-Item $link -Recurse -Force -ErrorAction SilentlyContinue }
  }
  cmd /c "mklink /J `"$link`" `"$target`"" | Out-Null
  Write-Host "Linked $link <=> $target"
}

Write-Host ""
Write-Host "Done. Optional: set CASTING_WORKFLOW_HOME to your Casting-Workflow project root."
Write-Host "Example: `$env:CASTING_WORKFLOW_HOME = 'D:\AI小说\Casting-Workflow'"
