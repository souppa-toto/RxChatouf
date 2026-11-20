#requires -Version 5.1
# Tests locaux du script de poste du lot 7 : fonctions réelles, dossiers factices, faux Revit, aucun processus lancé.
$ErrorActionPreference='Stop'
Set-StrictMode -Version 2
$racine=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$fichier=Join-Path $PSScriptRoot 'poste_lot7.ps1'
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
$essai=Join-Path $env:TEMP ('chatouf-tests-poste7-'+[guid]::NewGuid().ToString('N'))
$ici=Join-Path $essai 'paquet'
$DossierLocal=Join-Path $essai 'local'
$Sortie=Join-Path $essai 'resultats'
$dossierAddins=Join-Path $essai 'addins'
$sauvegarde=Join-Path $DossierLocal 'avant-lot7'
$dossierFiches=Join-Path $DossierLocal 'fiches'
$SourceFiches=Join-Path $essai 'validees'
$AnneeRevit='2027'; $Variante='net10'; $Scenario='S1'; $Fiche=''
$NiveauBas='Bas'; $NiveauHaut='Haut'; $NiveauExclusion='Haut'; $SurfaceExclusion=10; $OrigineX=500; $OrigineY=500
$Python='python'
$script:session='20261115-120000-000'; $script:compteur=0; $script:port=47821
$script:jeton=''; $script:lignes=New-Object 'System.Collections.Generic.List[string]'
$script:processus=1
function Nombre-Revit { return $script:processus }
function Doit-Refuser([scriptblock]$action, [string]$motif = '') {
    $refuse=$false
    try { & $action } catch { $refuse=$true; if($motif -and -not $_.Exception.Message.Contains($motif)) { throw "Refus inattendu : $($_.Exception.Message)" } }
    if(-not $refuse) { throw 'Refus attendu.' }
}
function Empreinte-Dossier([string]$base) {
    if(-not (Test-Path -LiteralPath $base)) { return '' }
    return (@(Get-ChildItem -LiteralPath $base -Recurse -Force | Sort-Object FullName | ForEach-Object {
        $nom=$_.FullName.Substring($base.Length)
        if ($_.PSIsContainer) { 'D:'+ $nom } else { 'F:'+ $nom + ':' + [Convert]::ToBase64String([IO.File]::ReadAllBytes($_.FullName)) }
    }) -join "`n")
}
# --- Faux Revit : réponses plausibles des outils, sans serveur ---------------------------------
$script:traces=@{}; $script:appels=New-Object 'System.Collections.Generic.List[string]'
$script:creations=0
$script:tardif=$false; $script:jamaisFinal=$false; $script:lecturesTardives=0
$script:annulationTardive=$false; $script:archiveAncienne=$false
$script:horloge=[DateTime]::UtcNow
function Maintenant-Attente { return $script:horloge }
function Pause-Ecriture { $script:horloge=$script:horloge.AddSeconds(5) }
$script:fauxAbsents=$false; $script:fauxTitre='ESSAI_LOT7'; $script:fauxElements=@()
function Reponse($objet, [bool]$erreur = $false) {
    $texte=if($objet -is [string]) { $objet } else { $json.Serialize($objet) }
    return @{ isError=$erreur; content=@(@{ text=$texte }) }
}
function Envoyer([string]$corps, [string]$etiquette) {
    $script:appels.Add('tools/list')
    return @{ tools=@(
        @{ name='creer_lot'; annotations=@{ readOnlyHint=$false; destructiveHint=$false } },
        @{ name='promouvoir_types'; annotations=@{ readOnlyHint=$false; destructiveHint=$true } },
        @{ name='lire_elements'; annotations=@{ readOnlyHint=$true; destructiveHint=$false } }) }
}
function Appeler([string]$outil, [hashtable]$a) {
    $script:appels.Add($outil)
    switch ($outil) {
        'creer_lot' {
            $chemin=Join-Path $dossierFiches ($a.fiche+'.json')
            if(-not (Test-Path -LiteralPath $chemin) -or (Empreinte-Fichier $chemin) -ne $a.empreinte) { return Reponse 'fiche modifiée ou empreinte inexacte' $true }
            $id=$a.fiche+'-'+$a.lot
            if($script:fauxAbsents) { return Reponse @{ etat='elements_absents'; rejeu=$true; elements_absents=@(@{ id=1 }, @{ id=2 }) } $true }
            if($script:traces.ContainsKey($id)) { return Reponse @{ etat='cree'; rejeu=$true } }
            if($a.lot -like 'sols-*' -and -not $script:traces.ContainsKey($a.fiche+'-joints')) { return Reponse 'EF-11 : lot joints absent ou non contrôlé.' $true }
            $f=$json.DeserializeObject([IO.File]::ReadAllText($chemin))
            $n=if($a.lot -like 'sols-*') { 1 } else { @($f['lots'][$a.lot]).Count }
            $script:traces[$id]=$n
            $script:creations++
            if ($script:tardif -and $a.lot -eq 'voiles-reste') {
                return Reponse "Écriture peut-être en cours : interrogez rapport_lot avec le même identifiant, sans renvoyer l'écriture." $true
            }
            return Reponse @{ etat='cree'; id_lot=$id; nb_demandes=$n; nb_crees=$n; nb_refuses=0; refuses=@(); constats=@(); duree_secondes=0.5 }
        }
        'rapport_lot' {
            if ($script:annulationTardive) {
                $date=if($script:archiveAncienne) { $script:horloge.AddDays(-1) } else { $script:horloge }
                return Reponse @{trace=@{id_lot=$a.id_lot;etat='annule';elements=@()};archivee=$true;date_archivage=$date.ToString('O')}
            }
            $script:lecturesTardives++
            $etat=if ($script:jamaisFinal -or $script:lecturesTardives -eq 1) { 'en_attente' } else { 'cree' }
            $elements=@(for($i=0;$i -lt $script:traces[$a.id_lot];$i++) { @{id=$i} })
            return Reponse @{ trace=@{id_lot=$a.id_lot; etat=$etat; elements=$elements; refuses=@()} }
        }
        'controler_lot' { return Reponse @{ id_lot=$a.id_lot; bilan='a_reprendre'; constats=@(@{ regle='BIM-COM-001'; classement='a_reprendre' }) } }
        'lire_elements' { return Reponse @{ total=@($script:fauxElements).Count; suivant=$null; elements=@($script:fauxElements) } }
        'promouvoir_types' { return Reponse @{ etat='promu'; types_supprimes=@('AI_EC_VOILE_BA_20'); types_conserves=@() } }
        'annuler_lot' {
            $script:traces.Remove($a.id_lot)
            if ($script:annulationTardive) { return Reponse "Écriture peut-être en cours : interrogez rapport_lot avec le même identifiant, sans renvoyer l'écriture." $true }
            return Reponse @{ message='Lot annulé et trace archivée.' }
        }
        'lire_contexte' { return Reponse @{ document=@{ titre=$script:fauxTitre } } }
        default { throw "Outil inattendu : $outil" }
    }
}
function Mur([int]$id, [double]$x1, [double]$y1, [double]$x2, [double]$y2, [string]$type = 'EC_VOILE_BA_20') {
    return @{ id=$id; categorie='murs'; type=$type; niveau_bas='Bas'; decalage_bas_m=0; niveau_haut='Haut'; decalage_haut_m=0; hauteur_m=2.7; epaisseur_m=0.2;
        debut=@{ x_m=$x1; y_m=$y1 }; fin=@{ x_m=$x2; y_m=$y2 }; structurel=$true }
}
function SolLu([int]$id, [string]$type = 'EC_DALLE_BA_20') {
    $b=@(@{x_m=0;y_m=0},@{x_m=8;y_m=0},@{x_m=8;y_m=6},@{x_m=0;y_m=6},@{x_m=0;y_m=0})
    return @{ id=$id; categorie='sols'; type=$type; niveau='Bas'; decalage_m=0; epaisseur_m=0.2; surface_m2=48; boucles=@(,$b) }
}
try {
    [IO.Directory]::CreateDirectory($DossierLocal) | Out-Null
    [IO.File]::WriteAllText((Join-Path $DossierLocal 'jeton.txt'),'jeton-factice-non-secret')

    # Une cible absente ne dispense pas de contrôler ses parents, y compris au-dessus de la racine attendue.
    $destinationJonction=Join-Path $essai 'destination-jonction'
    $jonction=Join-Path $essai 'parent-jonction'
    [IO.Directory]::CreateDirectory($destinationJonction) | Out-Null
    [IO.File]::WriteAllText((Join-Path $destinationJonction 'temoin.txt'),'conserver')
    New-Item -ItemType Junction -Path $jonction -Target $destinationJonction | Out-Null
    try {
        Doit-Refuser { Verifier-Cible (Join-Path $jonction 'cible-absente') $jonction } 'parent de la cible'
        $racineSousJonction=Join-Path $jonction 'racine-absente'
        Doit-Refuser { Verifier-Cible (Join-Path $racineSousJonction 'cible-absente') $racineSousJonction } 'parent de la cible'
    } finally {
        # Supprime le lien seul, sans parcourir sa destination ; les deux chemins sont sous le dossier temporaire.
        $baseEssai=[IO.Path]::GetFullPath($essai).TrimEnd('\')+'\'
        Exiger ([IO.Path]::GetFullPath($jonction).StartsWith($baseEssai,[StringComparison]::OrdinalIgnoreCase)) 'Jonction hors du dossier de test.'
        [IO.Directory]::Delete($jonction)
    }
    Exiger ([IO.File]::ReadAllText((Join-Path $destinationJonction 'temoin.txt')) -eq 'conserver') 'Destination de la jonction altérée.'
    Write-Host 'OK : jonction parente refusée, racine attendue comprise, lien nettoyé sans toucher sa destination.'

    # Fiches : copie en lecture seule, jamais de remplacement.
    [IO.Directory]::CreateDirectory($SourceFiches) | Out-Null
    [IO.File]::WriteAllText((Join-Path $SourceFiches 'fiche-a.json'),'{"nom":"fiche-a"}',$utf8)
    [IO.File]::WriteAllText((Join-Path $SourceFiches 'fiche-b.json'),'{"nom":"fiche-b"}',$utf8)
    Fiches
    $copie=Join-Path $dossierFiches 'fiche-a.json'
    Exiger ((Get-Item -LiteralPath $copie).IsReadOnly -and [IO.File]::ReadAllText($copie) -eq '{"nom":"fiche-a"}') 'Copie absente ou modifiable.'
    $avant=Empreinte-Dossier $dossierFiches
    Fiches
    Exiger ((Empreinte-Dossier $dossierFiches) -ceq $avant) 'Second passage ayant modifié les fiches.'
    [IO.File]::WriteAllText((Join-Path $SourceFiches 'fiche-a.json'),'{"nom":"fiche-a","modifiee":true}',$utf8)
    Doit-Refuser { Fiches } 'Aucun remplacement'
    Exiger ((Empreinte-Dossier $dossierFiches) -ceq $avant) 'Fiche remplacée malgré le refus.'
    Remove-Item -LiteralPath (Join-Path $SourceFiches 'fiche-a.json')
    [IO.File]::WriteAllText((Join-Path $SourceFiches 'fiche c.json'),'{}',$utf8)
    Doit-Refuser { Fiches } 'Nom de fiche refusé'
    Remove-Item -LiteralPath (Join-Path $SourceFiches 'fiche c.json')
    Write-Host 'OK : fiches copiées en lecture seule, identiques ignorées, aucun remplacement, nom refusé.'

    # Fiche synthétique : format accepté par l'add-in (clés exactes des voiles, lots, sols).
    $synthese=$json.DeserializeObject($json.Serialize((Fiche-Synthetique 'S1-test')))
    Exiger ($synthese['version_fiche'] -eq 2 -and $synthese['statut'] -eq 'validee' -and $synthese['nom'] -eq 'S1-test') 'En-tête de fiche incorrect.'
    Exiger (@($synthese['voiles']).Count -eq 5 -and @($synthese['lots']['voiles-essai']).Count -eq 5 -and @($synthese['lots']['joints']).Count -eq 0) 'Voiles ou lots incorrects.'
    foreach($v in $synthese['voiles']) {
        $cles=@($v.Keys | Sort-Object) -join ','
        Exiger ($cles -eq 'classement,debut,decalage_bas_m,epaisseur,fin,id,lot,type') "Clés de voile incorrectes : $cles"
        Exiger (@($v['debut']).Count -eq 2 -and [double]$v['debut'][0] -ge 500) 'Point de voile incorrect.'
    }
    Exiger (@($synthese['voiles'] | Where-Object { $_['classement'] -eq 'interieur' }).Count -eq 1) 'Un voile intérieur attendu.'
    Exiger ($synthese['sols'][0]['lot'] -eq 'sols-s1' -and $synthese['niveaux']['bas'] -eq 'Bas') 'Lot de sols incorrect.'
    Write-Host 'OK : fiche synthétique au format de la fiche validée.'

    # DLL : reconnaissance de la compilation d'essai du lot 7.
    $dllEssai=Join-Path $racine 'src/revit_addin/Chatouf.Revit.Addin/bin/Revit2027/Ecriture/Release/net10.0-windows/Chatouf.Revit.Addin.dll'
    $dllNormale=Join-Path $racine 'src/revit_addin/Chatouf.Revit.Addin/bin/Revit2027/Release/net10.0-windows/Chatouf.Revit.Addin.dll'
    Exiger (Contient-Ecriture $dllEssai) 'Compilation d''essai du lot 7 non reconnue.'
    Exiger (-not (Contient-Ecriture $dllNormale)) 'Compilation normale considérée comme écriture.'
    $source=Join-Path $ici 'addin/net10/ChatoufRevit'
    [IO.Directory]::CreateDirectory($source) | Out-Null
    Copy-Item -LiteralPath $dllEssai -Destination (Join-Path $source 'Chatouf.Revit.Addin.dll')
    [IO.File]::WriteAllText((Join-Path $ici 'addin/net10/ChatoufRevit.addin'),'manifeste essai')
    # Paquet de poste : le comparateur est livré à côté du script.
    Copy-Item -LiteralPath (Join-Path $racine 'tests/comparer_reference.py') -Destination (Join-Path $ici 'comparer_reference.py')
    [IO.Directory]::CreateDirectory((Join-Path $dossierAddins 'ChatoufRevit')) | Out-Null
    [IO.File]::WriteAllText((Join-Path $dossierAddins 'ChatoufRevit/normal.txt'),'installation normale')
    [IO.File]::WriteAllText((Join-Path $dossierAddins 'ChatoufRevit.addin'),'manifeste normal')
    $normal=Empreinte-Dossier $dossierAddins
    $script:processus=1; Doit-Refuser { Installer } 'Fermez'
    $script:processus=0; Installer
    Exiger (Test-Path -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit/normal.txt')) 'Sauvegarde absente.'
    Exiger (Test-Path -LiteralPath (Join-Path $dossierAddins 'ChatoufRevit/Chatouf.Revit.Addin.dll')) 'Copie absente.'
    Doit-Refuser { Installer } 'existe déjà'
    Desinstaller
    Exiger ((Empreinte-Dossier $dossierAddins) -ceq $normal) 'Installation précédente non restaurée.'
    Exiger (-not (Test-Path -LiteralPath $sauvegarde)) 'Sauvegarde non retirée.'
    Doit-Refuser { Retirer $DossierLocal $dossierAddins } 'hors du dossier'
    Write-Host 'OK : installation, sauvegarde, refus Revit ouvert, désinstallation et confinement.'

    # Refus de scénario sans exactement un Revit : rapport écrit immédiatement.
    foreach($nombre in @(0,2)) {
        $script:processus=$nombre; $script:lignes.Clear()
        Doit-Refuser { Lancer-Scenario }
        Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('exactement un processus')) 'Rapport de refus absent.'
    }
    $script:processus=1
    Write-Host 'OK : zéro/deux processus refusés et rapport écrit.'

    # Scénarios avec le faux Revit ; aucune écriture hors du dossier local et des résultats.
    $horsPermis=@($ici,$dossierAddins,$SourceFiches)
    $avantHors=($horsPermis | ForEach-Object { Empreinte-Dossier $_ }) -join '|'
    $script:fauxElements=@((Mur 1 500 500 508 500 'AI_EC_VOILE_BA_20'),(Mur 2 508 500 508 506 'AI_EC_VOILE_BA_20'),(Mur 3 508 506 500 506 'AI_EC_VOILE_BA_20'),
        (Mur 4 500 506 500 500 'AI_EC_VOILE_BA_20'),(Mur 5 504 500 504 506 'AI_EC_VOILE_BA_20'),(SolLu 6 'AI_EC_DALLE_BA_20'))
    $Scenario='S1'; $script:lignes.Clear(); Lancer-Scenario
    $fichesS1=@(Get-ChildItem -LiteralPath $dossierFiches -Filter 'S1-*.json')
    Exiger ($fichesS1.Count -eq 1 -and $fichesS1[0].IsReadOnly) 'Fiche synthétique non publiée en lecture seule.'
    $ordre=@($script:appels) -join ','
    Exiger ($ordre.StartsWith('tools/list,creer_lot,creer_lot,controler_lot,creer_lot')) "Ordre S1 incorrect : $ordre"
    Exiger (@($script:appels | Where-Object { $_ -eq 'annuler_lot' }).Count -eq 4 -and $script:traces.Count -eq 0) 'Annulation des quatre lots attendue.'
    Exiger (Test-Path -LiteralPath (Join-Path $Sortie 's1-lecture.json')) 'Lecture S1 non écrite.'
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('TERMINÉ : scénario S1')) 'Rapport S1 absent.'
    Write-Host 'OK : scénario S1 (garde EF-11, rejeu, lecture, promotion, annulation).'
    $script:annulationTardive=$true; $script:appels.Clear()
    $script:session='20261115-120001-000'; $script:lignes.Clear(); Lancer-Scenario
    Exiger (@($script:appels | Where-Object { $_ -eq 'annuler_lot' }).Count -eq 4) 'Annulation tardive renvoyée.'
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('TERMINÉ : scénario S1')) 'S1 non poursuivi après archives récentes.'
    $script:archiveAncienne=$true; $script:appels.Clear()
    Doit-Refuser { Ecriture 'annuler_lot' @{id_lot='archive-test'} } '15 min'
    Exiger (@($script:appels | Where-Object { $_ -eq 'annuler_lot' }).Count -eq 1) 'Ancienne archive : annulation renvoyée.'
    $script:annulationTardive=$false; $script:archiveAncienne=$false
    Write-Host 'OK : annulation tardive archivée récente, archive ancienne refusée, aucun renvoi.'

    # Fiche réelle simulée pour S2, S3, S5, S6.
    $Fiche='reelle-test'
    $reelle=Fiche-Synthetique $Fiche
    $reelle['sols']=@(@{ lot='sols-bas'; niveau='Bas'; type='EC_DALLE_BA_20'; decalage_m=0 })
    [IO.File]::WriteAllText((Join-Path $dossierFiches 'reelle-test.json'),$json.Serialize($reelle),$utf8)
    $script:appels.Clear(); $Scenario='S2'; Lancer-Scenario
    Exiger ((@($script:appels) -join ',') -eq 'creer_lot' -and $script:traces.Count -eq 0) 'S2 : création inattendue.'
    $script:appels.Clear(); $Scenario='S3'; Lancer-Scenario
    Exiger ((@($script:appels | Where-Object { $_ -eq 'creer_lot' })).Count -eq 5 -and $script:traces.ContainsKey('reelle-test-sols-bas')) 'S3 : lots manquants.'
    Exiger (Test-Path -LiteralPath (Join-Path $Sortie 'essai_s3.json')) 'S3 : lecture de l''essai absente.'
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('Durée totale S3')) 'S3 : durée absente.'
    $creationsAvant=$script:creations
    $tracesAvant=$json.Serialize($script:traces)
    $script:appels.Clear(); $script:lignes.Clear(); Lancer-Scenario
    Exiger ($script:creations -eq $creationsAvant -and $json.Serialize($script:traces) -ceq $tracesAvant) 'S3 relancé : éléments recréés.'
    Exiger (@($script:appels | Where-Object { $_ -eq 'creer_lot' }).Count -eq 5) 'S3 relancé : lots non rejoués.'
    Exiger (@($script:lignes | Where-Object { $_ -like '*rejeu (aucune recréation)*' }).Count -eq 5) 'S3 relancé : rejeux absents du journal.'
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('TERMINÉ : scénario S3')) 'S3 relancé : seconde passe en échec.'
    Write-Host 'OK : S3 exécuté deux fois, cinq rejeux sans recréation.'
    $script:tardif=$true; $script:traces.Clear(); $script:appels.Clear(); $script:lignes.Clear()
    $reelle['lots']['voiles-reste']=@('v-tardif-1','v-tardif-2')
    [IO.File]::WriteAllText((Join-Path $dossierFiches 'reelle-test.json'),$json.Serialize($reelle),$utf8)
    Lancer-Scenario
    Exiger ($script:lecturesTardives -eq 2) 'Attente puis état final non relus.'
    Exiger (@($script:appels | Where-Object { $_ -eq 'creer_lot' }).Count -eq 5) 'Écriture tardive renvoyée.'
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('réponse tardive, état relu par rapport_lot')) 'Mention tardive absente.'
    Exiger (@($script:lignes | Where-Object { $_ -like '*voiles-reste*2/2 créés*' }).Count -eq 1) 'Comptage de trace absent.'
    $script:jamaisFinal=$true; $script:traces.Clear(); $script:appels.Clear(); $script:lignes.Clear()
    Doit-Refuser { Lancer-Scenario } 'Ne renvoyez pas'
    Exiger (@($script:appels | Where-Object { $_ -eq 'creer_lot' }).Count -eq 2) 'Écriture renvoyée pendant le délai.'
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('15 min')) 'Délai non signalé.'
    $script:tardif=$false; $script:jamaisFinal=$false
    Write-Host 'OK : S3 réponse tardive et délai maximal, sans renvoi des écritures.'
    $script:fauxTitre='ESSAI_LOT7'; $Scenario='S4'; $script:lignes.Clear(); Doit-Refuser { Lancer-Scenario }
    $script:fauxTitre='REFERENCE_RDC'
    $script:fauxElements=@((Mur 11 500 500 508 500),(Mur 12 508 500 508 506),(SolLu 13))
    $script:lignes.Clear(); Lancer-Scenario
    $s4=$json.DeserializeObject([IO.File]::ReadAllText((Join-Path $Sortie 'rapport-s4.json'),[Text.Encoding]::UTF8))
    Exiger ([double]$s4['exactitude']['taux'] -eq 1.0) 'S4 : la référence contre elle-même doit donner 100 %.'
    $Scenario='S5'; $script:lignes.Clear(); Lancer-Scenario
    $s5=$json.DeserializeObject([IO.File]::ReadAllText((Join-Path $Sortie 'rapport-s5.json'),[Text.Encoding]::UTF8))
    Exiger ($s5['parametres']['exclusions'][0]['niveau'] -eq 'Haut' -and $s5['parametres']['fiche'] -like '*reelle-test.json') 'S5 : exclusions ou fiche non transmises.'
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('Mesure indicative')) 'S5 : mesure absente du rapport.'
    $script:fauxAbsents=$true; $Scenario='S6'; $script:lignes.Clear(); Lancer-Scenario
    Exiger ([IO.File]::ReadAllText((Join-Path $Sortie 'rapport.txt')).Contains('2 élément(s) absent(s)')) 'S6 : éléments absents non relevés.'
    $script:fauxAbsents=$false; $script:lignes.Clear(); Doit-Refuser { Lancer-Scenario }
    Exiger ((($horsPermis | ForEach-Object { Empreinte-Dossier $_ }) -join '|') -ceq $avantHors) 'Écriture hors du dossier local et des résultats.'
    Write-Host 'OK : scénarios S2 à S6 (refus d''empreinte, enchaînement réel, comparaison, éléments absents) et confinement des écritures.'
    Write-Host 'Tous les contrôles locaux du lot 7 ont réussi (Revit non testé).'
}
finally {
    $base=[IO.Path]::GetFullPath($env:TEMP).TrimEnd('\')+'\'
    if([IO.Path]::GetFullPath($essai).StartsWith($base,[StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $essai)) {
        Get-ChildItem -LiteralPath $essai -Recurse -File | ForEach-Object { $_.IsReadOnly=$false }
        Remove-Item -LiteralPath $essai -Recurse -Force
    }
}
