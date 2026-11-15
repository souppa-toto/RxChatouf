#requires -Version 5.1
# Vérification complète du lot 7A sur ce PC : tests Python, six compilations et contrôles C# (verifier_lot5.ps1),
# script de poste du lot 7 (faux Revit), coffre BIM. Code de sortie non nul au premier échec.
param([Parameter(Mandatory=$true)][string]$SortieTests, [string]$Python = 'python', [string]$Coffre = '')
$ErrorActionPreference='Stop'
$racine=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
if (-not $Coffre) { $Coffre=Join-Path $racine '..\Coffre BIM' }
$SortieTests=[IO.Path]::GetFullPath($SortieTests)
if ($SortieTests.TrimEnd('\') -eq $racine -or $SortieTests.StartsWith($racine.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'SortieTests doit être hors dépôt.' }
function Etape([string]$nom, [scriptblock]$action) {
    Write-Host "=== $nom ==="
    & $action
    if ($LASTEXITCODE -ne 0) { Write-Host "ÉCHEC : $nom (code $LASTEXITCODE)"; exit 1 }
}
Push-Location $racine
$avantChemin=$env:PYTHONPATH
try {
    $env:PYTHONPATH=Join-Path $racine 'src'
    Etape 'Tests Python' { & $Python -m unittest discover -s tests }
    Etape 'Compilations et contrôles C# (lot 5 étendu)' { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_lot5.ps1 -SortieTests $SortieTests }
    Etape 'Script de poste du lot 7' { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/poste/test_poste_lot7.ps1 }
    Etape 'Coffre BIM' { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/verifier_coffre.ps1 -Coffre $Coffre }
    Write-Host 'Lot 7A : tests Python, six compilations, contrôles C#, scripts de poste et coffre réussis. Revit reste non testé.'
}
finally {
    $env:PYTHONPATH=$avantChemin
    Pop-Location
}
