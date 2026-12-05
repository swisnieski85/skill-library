# Links every skill in this repo into the Claude Code skills folder. Windows only:
# it uses directory junctions. It never replaces or deletes anything already in the
# skills folder; it says what it found there instead.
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
    elseif (-not $existing.LinkType) {
        $kind = if ($existing.PSIsContainer) { 'a folder' } else { 'a file' }
        Write-Warning "$($skill.Name): $link is $kind, not a link; left alone"
    }
    elseif (@($existing.Target)[0] -eq $skill.FullName) {
        Write-Output "$($skill.Name): already linked"
    }
    elseif (-not (Test-Path -LiteralPath @($existing.Target)[0])) {
        Write-Warning "$($skill.Name): $link is a broken link to $(@($existing.Target)[0]); delete the link and run again"
    }
    else {
        Write-Warning "$($skill.Name): $link links to $(@($existing.Target)[0]), not this repo; delete the link and run again to relink it"
    }
}
