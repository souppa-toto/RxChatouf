#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Coffre)
$ErrorActionPreference='Stop'
$code=[IO.File]::ReadAllText((Join-Path $PSScriptRoot '../../src/revit_addin/Chatouf.Revit.Core/ControleLot.cs'))
$regles=@([regex]::Matches($code,'\["(BIM-[A-Z]+-\d+)"\]\s*=') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
if (-not $regles.Count) { throw 'Aucune clé BIM dans Regles.' }
$outil=@{}; $ecarts=New-Object 'System.Collections.Generic.List[string]'
foreach($fiche in Get-ChildItem -LiteralPath (Join-Path $Coffre 'regles') -Filter '*.md') {
    $texte=[IO.File]::ReadAllText($fiche.FullName)
    $entete=[regex]::Match($texte,'\A\s*---\s*\r?\n(.*?)\r?\n---(?:\r?\n|$)',[Text.RegularExpressions.RegexOptions]::Singleline)
    if(-not $entete.Success) { $ecarts.Add("En-tête absent : $($fiche.Name)"); continue }
    $id=[regex]::Match($entete.Groups[1].Value,'(?m)^identifiant:\s*(BIM-[A-Z]+-\d+)\s*$').Groups[1].Value
    if($entete.Groups[1].Value -match '(?m)^place:\s*outil\s*$') {
        if(-not $id -or $fiche.BaseName -ne $id -or $outil.ContainsKey($id)) { $ecarts.Add("Identifiant incohérent : $($fiche.Name)") }
        else { $outil[$id]=$true }
    }
}
foreach($id in $regles) { if(-not $outil.ContainsKey($id)) { $ecarts.Add("Fiche outil manquante : $id") } }
foreach($id in $outil.Keys) { if($id -notin $regles) { $ecarts.Add("Règle absente du code : $id") } }
if($ecarts.Count) { $ecarts | Write-Output; exit 1 }
Write-Host "Aucun écart : $($regles.Count) règles outil."
