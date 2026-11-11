#requires -Version 5.1
# Tests locaux : fonctions réelles du script, dossiers factices, aucun processus Revit lancé.
$ErrorActionPreference='Stop'
Set-StrictMode -Version 2
$racine=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$fichier=Join-Path $PSScriptRoot 'poste_lot5.ps1'
$tokens=$null; $erreurs=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($fichier,[ref]$tokens,[ref]$erreurs)
if($erreurs.Count) { throw 'Syntaxe PowerShell incorrecte.' }
$octets=[IO.File]::ReadAllBytes($fichier)
if([BitConverter]::ToString($octets[0..2]) -ne 'EF-BB-BF') { throw 'BOM absent.' }
foreach($fonction in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)) {
    . ([scriptblock]::Create($fonction.Extent.Text))
}
Add-Type -AssemblyName System.Web.Extensions
$json=New-Object System.Web.Script.Serialization.JavaScriptSerializer
$json.MaxJsonLength=[int]::MaxValue
$utf8=New-Object Text.UTF8Encoding($false)
$essai=Join-Path $env:TEMP ('chatouf-tests-poste-'+[guid]::NewGuid().ToString('N'))
$ici=Join-Path $essai 'paquet'
$DossierLocal=Join-Path $essai 'local'
$Sortie=Join-Path $essai 'resultats'
$dossierAddins=Join-Path $essai 'addins'
$sauvegarde=Join-Path $DossierLocal 'avant-lot5'
$AnneeRevit='2026'
$Variante='net8'
$Numero=1
$script:bas='RDC Archi - PH SS1'; $script:haut='R+1 Archi - PH RDC'
$script:jeton=''; $script:lignes=New-Object 'System.Collections.Generic.List[string]'
$script:processus=0
function Nombre-Revit { return $script:processus }
function Doit-Refuser([scriptblock]$action) {
    $refuse=$false
    try { & $action } catch { $refuse=$true }
    if(-not $refuse) { throw 'Refus attendu.' }
}
try {
    [IO.Directory]::CreateDirectory($DossierLocal) | Out-Null
    $avantAppdata=$env:APPDATA
    try {
        $env:APPDATA=Join-Path $essai 'appdata'
        $AnneeRevit='2027'
        $affectation=$ast.FindAll({param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -eq '$dossierAddins'},$false)[0]
        . ([scriptblock]::Create($affectation.Extent.Text))
        Exiger ($dossierAddins -eq (Join-Path $env:APPDATA 'Autodesk\Revit\Addins\2027')) 'Mauvaise cible 2027.'
        try { Installer; throw 'Refus net8 absent.' } catch { Exiger ($_.Exception.Message.Contains('Revit 2027 exige -Variante net10')) 'Mauvais refus net8.' }
    } finally { $env:APPDATA=$avantAppdata }
    $AnneeRevit='2026'; $dossierAddins=Join-Path $essai 'addins'
    $script:processus=0; Reinitialiser
    Exiger (@(Get-ChildItem -LiteralPath $DossierLocal -Filter 'lots-ancien-*').Count -eq 0) 'Archive créée sans traces.'
    $lots=Join-Path $DossierLocal 'lots'
    [IO.Directory]::CreateDirectory($lots) | Out-Null
    [IO.File]::WriteAllText((Join-Path $lots 'lot.json'),'{"etat":"cree"}')
    $script:processus=1; Doit-Refuser { Reinitialiser }
    Exiger (Test-Path -LiteralPath (Join-Path $lots 'lot.json')) 'Traces déplacées malgré Revit ouvert.'
    $script:processus=0; Reinitialiser
    $archives=@(Get-ChildItem -LiteralPath $DossierLocal -Directory -Filter 'lots-ancien-*')
    Exiger ($archives.Count -eq 1 -and -not (Test-Path -LiteralPath $lots)) 'Renommage incorrect.'
    Exiger ([IO.File]::ReadAllText((Join-Path $archives[0].FullName 'lot.json')) -eq '{"etat":"cree"}') 'Trace altérée.'
    Reinitialiser
    Exiger (@(Get-ChildItem -LiteralPath $DossierLocal -Directory -Filter 'lots-ancien-*').Count -eq 1) 'Archive modifiée au second appel.'
    Write-Host 'OK : réinitialisation sans suppression, refus Revit ouvert et absence de traces.'
    $sol=$json.DeserializeObject($json.Serialize((Sol 'lot5-sol')))
    Exiger ($sol['sols'].Count -eq 1 -and $sol['sols'][0]['contour'].Count -eq 5 -and $sol['sols'][0]['tremies'].Count -eq 1 -and $sol['sols'][0]['tremies'][0].Count -eq 5) 'Boucles JSON aplaties.'
    $voile=Voile 'lot5-voile-int' 3 -0.20
    Exiger ($voile['voiles'][0]['decalage_haut_m'] -eq -0.2 -and $voile['voiles'][0]['debut']['y_m'] -eq 3) 'Voile intérieur incorrect.'
    Write-Host 'OK : formes des arguments et valeurs géométriques.'
    $dllEssai=Join-Path $racine 'src/revit_addin/Chatouf.Revit.Addin/bin/Ecriture/Release/net8.0-windows/Chatouf.Revit.Addin.dll'
    $dllNormale=Join-Path $racine 'src/revit_addin/Chatouf.Revit.Addin/bin/Release/net8.0-windows/Chatouf.Revit.Addin.dll'
    Exiger (Contient-Ecriture $dllEssai) 'Détection de la compilation écriture incorrecte.'
    Exiger (-not (Contient-Ecriture $dllNormale)) 'Compilation normale considérée comme écriture.'
    Write-Host 'OK : reconnaissance des DLL normale et essai.'
    $source=Join-Path $ici 'addin/net8/ChatoufRevit'
    [IO.Directory]::CreateDirectory($source) | Out-Null
    Copy-Item -LiteralPath $dllEssai -Destination (Join-Path $source 'Chatouf.Revit.Addin.dll')
    [IO.File]::WriteAllText((Join-Path $ici 'addin/net8/ChatoufRevit.addin'),'manifeste essai')
    [IO.Directory]::CreateDirectory((Join-Path $dossierAddins 'ChatoufRevit')) | Out-Null
    [IO.File]::WriteAllText((Join-Path $dossierAddins 'ChatoufRevit/normal.txt'),'installation normale')
    [IO.File]::WriteAllText((Join-Path $dossierAddins 'ChatoufRevit.addin'),'manifeste normal')
    $script:processus=1; Doit-Refuser { Installer }
    $script:processus=0; Installer
    Exiger (Test-Path -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit/normal.txt')) 'Sauvegarde absente.'
    Exiger (Test-Path -LiteralPath (Join-Path $dossierAddins 'ChatoufRevit/Chatouf.Revit.Addin.dll')) 'Copie absente.'
    Doit-Refuser { Installer }
    $script:processus=1; Doit-Refuser { Desinstaller }
    $script:processus=0; Desinstaller
    Exiger ([IO.File]::ReadAllText((Join-Path $dossierAddins 'ChatoufRevit/normal.txt')) -eq 'installation normale') 'Normal non restauré.'
    Exiger ([IO.File]::ReadAllText((Join-Path $dossierAddins 'ChatoufRevit.addin')) -eq 'manifeste normal') 'Manifeste non restauré.'
    Doit-Refuser { Retirer $DossierLocal $dossierAddins }
    Write-Host 'OK : installation, sauvegarde, refus en présence de Revit, désinstallation et confinement.'
    function Empreinte([string]$baseTest) {
        return (@(Get-ChildItem -LiteralPath $baseTest -Recurse -Force | Sort-Object FullName | ForEach-Object {
            $nom=$_.FullName.Substring($baseTest.Length)
            if ($_.PSIsContainer) { 'D:'+ $nom }
            else { 'F:'+ $nom + ':' + [Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName)) }
        }) -join "`n")
    }
    # Paquet factice : les DLL sont copiées, jamais exécutées.
    Copy-Item -LiteralPath (Join-Path $ici 'addin/net8') -Destination (Join-Path $ici 'addin/net10') -Recurse
    $addins2026=Join-Path $essai 'Addins/2026'
    $addins2027=Join-Path $essai 'Addins/2027'
    foreach ($dossier in @($addins2026,$addins2027)) {
        [IO.Directory]::CreateDirectory((Join-Path $dossier 'ChatoufRevit')) | Out-Null
        [IO.File]::WriteAllText((Join-Path $dossier 'ChatoufRevit/normal.txt'),$dossier)
        [IO.File]::WriteAllText((Join-Path $dossier 'ChatoufRevit.addin'),'normal '+$dossier)
    }
    foreach ($annee in @('2027','2026')) {
        $AnneeRevit=$annee; $Variante='net10'
        $dossierAddins=Join-Path $essai "Addins/$annee"
        $normal=Empreinte $dossierAddins
        Installer
        Exiger ([IO.File]::ReadAllText((Join-Path $sauvegarde 'annee.txt')) -eq $annee) 'Année sauvegardée incorrecte.'
        if ($annee -eq '2026') { Remove-Item -LiteralPath (Join-Path $sauvegarde 'annee.txt') }
        $avantRefus=Empreinte $essai
        $AnneeRevit=if($annee -eq '2027') {'2026'} else {'2027'}
        $dossierAddins=Join-Path $essai "Addins/$AnneeRevit"
        try { Desinstaller; throw 'Refus année absent.' } catch {
            Exiger ($_.Exception.Message.Contains("-Action Desinstaller -AnneeRevit $annee")) 'Commande de reprise incorrecte.'
        }
        Doit-Refuser { Installer }
        Exiger ((Empreinte $essai) -ceq $avantRefus) 'Refus ayant modifié les installations ou la sauvegarde.'
        $AnneeRevit=$annee; $dossierAddins=Join-Path $essai "Addins/$annee"
        Desinstaller
        Exiger ((Empreinte $dossierAddins) -ceq $normal) 'État précédent non restauré.'
        Exiger (-not (Test-Path -LiteralPath $sauvegarde)) 'Sauvegarde non retirée.'
    }
    Write-Host 'OK : sauvegarde 2027, refus sans modification et sauvegarde historique 2026.'
    foreach($nombre in @(0,2)) {
        $script:processus=$nombre; $script:lignes.Clear()
        Doit-Refuser { Scenario }
        Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('exactement un processus')) 'Rapport de refus absent.'
    }
    Write-Host 'OK : zéro/deux processus refusés et rapport immédiatement écrit.'
    $SansAttente=$true; $Geste=''; $Numero=4; $script:processus=1
    [IO.File]::WriteAllText((Join-Path $DossierLocal 'jeton.txt'),'jeton-factice-non-secret')
    Doit-Refuser { Scenario }
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('SansAttente')) 'Refus SansAttente absent.'
    $resultats=@{}
    foreach($id in @('l5-v1','l5-v2','l5-v3','l5-v4','l5-v5','l5-sol')) { $resultats[$id]=@{constats=@();hors_lot=@{total=1}} }
    $cas=@(@('l5-v1','DEM-TYPE','erreur'),@('l5-v2','DEM-POSITION','erreur'),@('l5-v3','DEM-PRESENCE','erreur'),@('l5-v4','DEM-NIVEAU','erreur'),@('l5-v4','BIM-VOI-003','erreur'),@('l5-sol','BIM-SOL-002','erreur'),@('l5-v5','DEM-POSITION','conforme'))
    foreach($c in $cas) { $resultats[$c[0]]['constats']+=@{regle=$c[1];classement=$c[2]} }
    $tableau=@(Comparer-Attendus $resultats)
    Exiger ($tableau.Count -eq 13 -and @($tableau | Where-Object {$_.Verdict -ne 'OK'}).Count -eq 0) 'Tableau des attendus incorrect.'
    foreach($c in $cas) {
        $constat=@($resultats[$c[0]]['constats'] | Where-Object {$_.regle -eq $c[1]})[0]
        $avant=$constat.classement; $constat.classement='incorrect'
        Exiger (@(Comparer-Attendus $resultats | Where-Object {$_.Verdict -eq 'ECHEC'}).Count -eq 1) 'Erreur non détectée dans le tableau.'
        $constat.classement=$avant
    }
    Ecrire-Json 'contexte-depart.json' @{types_murs=@{elements=@(@{nom='AUTRE';nb_couches=1})}}
    Exiger (@(Comparer-Attendus $resultats $true | Where-Object {$_.Verdict -eq 'SAUTE'}).Count -eq 1) 'E1 non signalé sauté.'
    $script:reponsesFactices=$resultats; $Numero=5; $script:appels=0
    function Appeler([string]$outil,[hashtable]$arguments) {
        Exiger ($outil -eq 'controler_lot') 'Écriture inattendue.'
        $script:appels++
        return @{isError=$false;content=@(@{text=$json.Serialize($script:reponsesFactices[$arguments.id_lot])})}
    }
    Scenario
    Exiger ($script:appels -eq 6) 'Tous les lots doivent être contrôlés.'
    $resultats['l5-v1']['constats'][0]['classement']='conforme'; $script:appels=0
    Doit-Refuser { Scenario }
    Exiger ($script:appels -eq 6) 'Arrêt prématuré avant contrôle des six lots.'
    Write-Host 'Tous les contrôles locaux du lot 5 ont réussi (Revit non testé).'
}
finally {
    $base=[IO.Path]::GetFullPath($env:TEMP).TrimEnd('\')+'\'
    if([IO.Path]::GetFullPath($essai).StartsWith($base,[StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $essai)) {
        Remove-Item -LiteralPath $essai -Recurse -Force
    }
}


