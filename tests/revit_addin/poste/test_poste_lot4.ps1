#requires -Version 5.1
# Tests locaux : fonctions réelles du script, dossiers factices, aucun processus Revit lancé.
$ErrorActionPreference='Stop'
Set-StrictMode -Version 2
$racine=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$fichier=Join-Path $PSScriptRoot 'poste_lot4.ps1'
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
$essai=Join-Path $racine ('sorties/tests-poste-'+[guid]::NewGuid().ToString('N'))
$ici=Join-Path $essai 'paquet'
$DossierLocal=Join-Path $essai 'local'
$Sortie=Join-Path $essai 'resultats'
$dossierAddins=Join-Path $essai 'addins'
$sauvegarde=Join-Path $DossierLocal 'avant-lot4'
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
    $sol=$json.DeserializeObject($json.Serialize((Sol 'lot4-sol')))
    Exiger ($sol['sols'].Count -eq 1 -and $sol['sols'][0]['contour'].Count -eq 5 -and $sol['sols'][0]['tremies'].Count -eq 1 -and $sol['sols'][0]['tremies'][0].Count -eq 5) 'Boucles JSON aplaties.'
    $voile=Voile 'lot4-voile-int' 3 -0.20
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
    # Faire réellement exécuter le scénario manuel avec des réponses de lecture synthétiques.
    # Cela teste le script, pas les appels API Revit.
    $script:processus=1; $Numero=5; $script:lignes.Clear()
    [IO.File]::WriteAllText((Join-Path $DossierLocal 'jeton.txt'),'jeton-factice-non-secret')
    function Appeler([string]$outil,[hashtable]$arguments) {
        Exiger ($outil -eq 'rapport_lot') 'Le scénario manuel tente une écriture.'
        $donnees=@{document_correspondant=$true; etat='cree'; elements=@(@{existe=$true; ecarts=@()})}
        return @{isError=$false; content=@(@{type='text';text=$json.Serialize($donnees)})}
    }
    Scenario
    $rapport=[IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt'))
    Exiger ($rapport.Contains('MANUEL') -and -not $rapport.Contains('jeton-factice-non-secret')) 'Relevés manuels ou confidentialité incorrects.'
    Write-Host 'OK : scénario 5 en lecture seule, consignes et rapport sans jeton.'
    $Numero=10; $script:etape=0; $script:lignes.Clear()
    function Attendre-Manuel([string]$message) {
        $script:etape++
        if($script:etape -eq 3) { Exiger ($message.Contains('Commentaires') -and $message.Contains('essai lot 4') -and $message.Contains('ID 42')) 'Consigne Commentaires incorrecte.' }
        if($script:etape -eq 4) { Exiger ($message.Contains('Ctrl+Z') -and $message.Contains('Commentaires')) 'Annulation de saisie absente.' }
    }
    function Appeler([string]$outil,[hashtable]$arguments) {
        if($outil -eq 'annuler_lot') {
            if($arguments.id_lot -eq 'lot4-voile-int') { Exiger ($script:etape -eq 3) 'Refus Commentaires hors séquence.' }
            return @{isError=$true;content=@(@{text='éléments absents ou modifiés'})}
        }
        if($outil -eq 'creer_voiles') { Exiger ($script:etape -eq 4) 'Création avant restauration des commentaires.' }
        $donnees=@{document_correspondant=$true;etat='cree';trace=@{elements=@(@{id=42})};elements=@(@{existe=$true;ecarts=@()})}
        return @{isError=$false;content=@(@{text=$json.Serialize($donnees)})}
    }
    Scenario
    Exiger ($script:etape -eq 5) 'Étape manuelle manquante dans le scénario 10.'
    Write-Host 'OK : scénario 10, commentaires et Ctrl+Z avant suppression.'
    Write-Host 'Tous les contrôles locaux du script ont réussi (Revit non testé).'
}
finally {
    # Le dossier a été créé exclusivement par ce test sous bin ; garde avant suppression récursive.
    $base=[IO.Path]::GetFullPath((Join-Path $racine 'sorties'))+'\'
    if([IO.Path]::GetFullPath($essai).StartsWith($base,[StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $essai)) {
        Remove-Item -LiteralPath $essai -Recurse -Force
    }
}
