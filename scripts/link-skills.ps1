# Links every skill in this repo into the Claude Code skills folder.
# Existing skills with the same name are left alone.
param(
    [string]$Destination = (Join-Path $HOME '.claude\skills')
)

$ErrorActionPreference = 'Stop'
$source = Join-Path (Split-Path $PSScriptRoot -Parent) 'skills'

if (-not (Test-Path -LiteralPath $Destination)) {
    New-Item -ItemType Directory -Path $Destination | Out-Null
}

foreach ($skill in Get-ChildItem -LiteralPath $source -Directory) {
    if (-not (Test-Path -LiteralPath (Join-Path $skill.FullName 'SKILL.md'))) {
        Write-Warning "$($skill.Name): no SKILL.md, skipped"
        continue
    }

    $link = Join-Path $Destination $skill.Name
    $existing = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue

    if (-not $existing) {
        New-Item -ItemType Junction -Path $link -Target $skill.FullName | Out-Null
        Write-Output "$($skill.Name): linked"
    }
    elseif ($existing.LinkType -and @($existing.Target)[0] -eq $skill.FullName) {
        Write-Output "$($skill.Name): already linked"
    }
    else {
        Write-Warning "$($skill.Name): $link already exists, skipped"
    }
}
