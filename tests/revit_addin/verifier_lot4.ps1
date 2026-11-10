#requires -Version 5.1
param([string]$Dotnet = "$env:LOCALAPPDATA\Microsoft\dotnet\dotnet.exe")
$ErrorActionPreference='Stop'
$racine=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$avantAppdata=$env:APPDATA
$avantPackages=$env:NUGET_PACKAGES
$avantTelemetrie=$env:DOTNET_CLI_TELEMETRY_OPTOUT
Push-Location $racine
try {
    $env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
    # Configuration temporaire du processus pour les environnements isolés ; aucun réglage utilisateur modifié.
    $env:APPDATA=Join-Path $PSScriptRoot 'Chatouf.Revit.Tests/bin/verification-appdata'
    if (-not $env:NUGET_PACKAGES) { $env:NUGET_PACKAGES=Join-Path $env:USERPROFILE '.nuget/packages' }
    $compilations=0
    $annees=@('2026')
    if(Test-Path -LiteralPath 'C:\Program Files\Autodesk\Revit 2027\RevitAPI.dll') { $annees += '2027' } else { Write-Host 'Compilation 2027 sautée : RevitAPI.dll absente.' }
    foreach($annee in $annees) {
    foreach($cible in @('net8.0-windows','net10.0-windows')) {
        if($annee -eq '2027' -and $cible -ne 'net10.0-windows') { continue }
        foreach($ecriture in @('true','false')) {
            & $Dotnet build src/revit_addin/Chatouf.Revit.Addin -c Release "-p:AnneeRevit=$annee" "-p:CibleAddin=$cible" "-p:Ecriture=$ecriture" --configfile tests/revit_addin/NuGet.hors-ligne.config -p:NuGetAudit=false
            if($LASTEXITCODE -ne 0) { throw "Compilation échouée : $cible Ecriture=$ecriture" }
            $base='src/revit_addin/Chatouf.Revit.Addin/bin'
            if($annee -eq '2027') { $base=Join-Path $base 'Revit2027' }
            $compilations++
            $dossier=if($ecriture -eq 'true') { Join-Path $base "Ecriture/Release/$cible" } else { Join-Path $base "Release/$cible" }
            if(@(Get-ChildItem -LiteralPath $dossier -Filter RevitAPI*.dll).Count) { throw 'DLL Autodesk dans la sortie.' }
            $hex=[BitConverter]::ToString([IO.File]::ReadAllBytes((Join-Path $racine "$dossier/Chatouf.Revit.Addin.dll")))
            foreach($nom in @('creer_voiles','creer_sols','rapport_lot','annuler_lot')) {
                $present=$hex.Contains([BitConverter]::ToString([Text.Encoding]::Unicode.GetBytes($nom))) -or $hex.Contains([BitConverter]::ToString([Text.Encoding]::UTF8.GetBytes($nom)))
                if($present -ne ($ecriture -eq 'true')) { throw "Nom $nom : présence incorrecte dans $dossier" }
            }
        }
    }
    }
    Get-ChildItem src/revit_addin/Chatouf.Revit.Addin -Filter *.cs | ForEach-Object {
        $texte=[IO.File]::ReadAllText($_.FullName)
        if($texte -match '\.(Save|SaveAs)\s*\(') { throw "Enregistrement interdit : $($_.Name)" }
        if($texte -match '\bnew\s+Transaction\s*\(' -and -not ($texte.Trim().StartsWith('#if ECRITURE') -and $texte.Trim().EndsWith('#endif'))) { throw 'Transaction hors du garde ECRITURE.' }
    }
    Get-ChildItem src/revit_addin/Chatouf.Revit.Core -Filter *.cs | ForEach-Object {
        if([IO.File]::ReadAllText($_.FullName) -match '#if|Autodesk\.Revit') { throw "Dépendance conditionnelle ou API dans le cœur : $($_.Name)" }
    }
    & $Dotnet restore tests/revit_addin/Chatouf.Revit.Tests --configfile tests/revit_addin/NuGet.hors-ligne.config -p:NuGetAudit=false
    if($LASTEXITCODE -ne 0) { throw 'Restauration des tests échouée.' }
    & $Dotnet run --project tests/revit_addin/Chatouf.Revit.Tests --no-restore -p:OutputPath=bin/lot4
    if($LASTEXITCODE -ne 0) { throw 'Contrôles C# échoués.' }
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/revit_addin/poste/test_poste_lot4.ps1
    if($LASTEXITCODE -ne 0) { throw 'Contrôles du script de poste échoués.' }
    Write-Host "Lot 4 : $compilations compilations, isolation des DLL, contrôles C# et script réussis. Revit reste non testé."
}
finally {
    Pop-Location
    $env:APPDATA=$avantAppdata; $env:NUGET_PACKAGES=$avantPackages; $env:DOTNET_CLI_TELEMETRY_OPTOUT=$avantTelemetrie
}
