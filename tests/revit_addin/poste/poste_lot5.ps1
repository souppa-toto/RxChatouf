#requires -Version 5.1
<#
Lot 5 : essai manuel sur Revit 2026.5 ou 2027 (-AnneeRevit 2027 exige -Variante net10), sans Chatouf ni modèle.
Installer -Variante net8|net10 : paquet voisin addin\net8 ou addin\net10.
Desinstaller : retire l'essai et restaure l'add-in précédemment sauvegardé.
Reinitialiser : archive les traces par renommage, Revit fermé, sans suppression.
Scenario -Numero 1..7 : JSON et rapport ajoutés immédiatement en fin de scénario.
Les boucles JSON répètent leur premier point à la fin. Aucun enregistrement Revit.
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet('Installer','Desinstaller','Scenario','Reinitialiser')][string]$Action,
    [ValidateSet('2026','2027')][string]$AnneeRevit = '2027',
    [ValidateSet('net8','net10')][string]$Variante = 'net10',
    [ValidateRange(1,7)][int]$Numero = 1,
    [string]$DossierLocal = (Join-Path $env:LOCALAPPDATA 'ChatoufRevit'),
    [switch]$SansAttente,
    [ValidateSet('E1','E2','E3','E4','E5','E6','T1')][string]$Geste = '',
    [string]$Sortie = ''
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Sortie) { $Sortie = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Resultats_Lot5' }
$utf8 = New-Object Text.UTF8Encoding($false)
$dossierAddins = Join-Path $env:APPDATA "Autodesk\Revit\Addins\$AnneeRevit"
$sauvegarde = Join-Path $DossierLocal 'avant-lot5'
$script:lignes = New-Object 'System.Collections.Generic.List[string]'
$script:compteur = 0
$script:jeton = ''
$script:session = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$script:bas = 'RDC Archi - PH SS1'
$script:haut = 'R+1 Archi - PH RDC'
Add-Type -AssemblyName System.Net.Http
Add-Type -AssemblyName System.Web.Extensions
$json = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$json.MaxJsonLength = [int]::MaxValue
$json.RecursionLimit = 128

function Noter([string]$message) { $script:lignes.Add($message); Write-Host $message }
function Exiger([bool]$condition, [string]$message) { if (-not $condition) { throw $message } }
function Nombre-Revit { return @(Get-Process -Name Revit -ErrorAction SilentlyContinue).Count }
function Attendre-Manuel([string]$message) { Noter $message; if ($SansAttente) { throw 'Attente manuelle requise : SansAttente refuse ce geste.' }; Read-Host 'Faites cette action dans Revit, puis appuyez sur Entrée ici' | Out-Null }
function Ecrire-Json([string]$nom, $objet) {
    [IO.Directory]::CreateDirectory($Sortie) | Out-Null
    $texte = $json.Serialize($objet)
    if ($script:jeton) { $texte = $texte.Replace($script:jeton, '[masqué]') }
    [IO.File]::WriteAllText((Join-Path $Sortie $nom), $texte, $utf8)
}
function Verifier-Cible([string]$chemin, [string]$racine) {
    $absolu = [IO.Path]::GetFullPath($chemin)
    $parent = [IO.Path]::GetFullPath($racine).TrimEnd('\') + '\'
    Exiger ($absolu.StartsWith($parent, [StringComparison]::OrdinalIgnoreCase)) 'Cible hors du dossier attendu.'
    if (Test-Path -LiteralPath $absolu) {
        $objets = @((Get-Item -LiteralPath $absolu)) + @(Get-ChildItem -LiteralPath $absolu -Recurse -Force)
        foreach ($objet in $objets) {
            Exiger (($objet.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'Lien ou jonction refusé dans le dossier à remplacer.'
        }
    }
    return $absolu
}
function Retirer([string]$chemin, [string]$racine) {
    $cible = Verifier-Cible $chemin $racine
    if (Test-Path -LiteralPath $cible) { Remove-Item -LiteralPath $cible -Recurse -Force }
}
function Contient-Ecriture([string]$dll) {
    # Les chaînes du tas CLR peuvent commencer à un décalage impair : chercher les octets.
    $hex = [BitConverter]::ToString([IO.File]::ReadAllBytes($dll))
    foreach ($nom in @('creer_voiles','creer_sols','rapport_lot','annuler_lot','controler_lot','creer_vue_controle')) {
        if (-not $hex.Contains([BitConverter]::ToString([Text.Encoding]::Unicode.GetBytes($nom)))) { return $false }
    }
    return $true
}

function Reinitialiser {
    Exiger ((Nombre-Revit) -eq 0) 'Fermez toutes les instances Revit avant réinitialisation.'
    $lots = Verifier-Cible (Join-Path $DossierLocal 'lots') $DossierLocal
    if (-not (Test-Path -LiteralPath $lots)) { Write-Host 'Aucun dossier lots : aucune action.'; return }
    $nom = 'lots-ancien-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fffffff')
    $archive = Verifier-Cible (Join-Path $DossierLocal $nom) $DossierLocal
    Exiger (-not (Test-Path -LiteralPath $archive)) 'Archive déjà présente : réessayez plus tard.'
    Rename-Item -LiteralPath $lots -NewName $nom
    Write-Host "Traces conservées dans $archive."
}

function Installer {
    Exiger ($AnneeRevit -ne '2027' -or $Variante -eq 'net10') 'Revit 2027 exige -Variante net10 pour Installer.'
    Exiger ((Nombre-Revit) -eq 0) 'Fermez toutes les instances Revit avant installation.'
    $source = Join-Path $ici "addin\$Variante"
    $dll = Join-Path $source 'ChatoufRevit\Chatouf.Revit.Addin.dll'
    Exiger (Test-Path -LiteralPath $dll) "Variante absente : $source"
    Exiger (Contient-Ecriture $dll) 'Cette DLL ne contient pas les six outils du lot 5.'
    Exiger (Test-Path -LiteralPath (Join-Path $source 'ChatoufRevit.addin')) 'Manifeste absent du paquet.'
    Exiger (@(Get-ChildItem -LiteralPath $source -Recurse -Filter RevitAPI*.dll).Count -eq 0) 'DLL Autodesk interdite dans le paquet.'
    Exiger (-not (Test-Path -LiteralPath $sauvegarde)) 'Une installation lot 5 existe déjà. Désinstallez-la avant de changer de variante.'
    [IO.Directory]::CreateDirectory($dossierAddins) | Out-Null
    $cible = Verifier-Cible (Join-Path $dossierAddins 'ChatoufRevit') $dossierAddins
    $manifeste = Verifier-Cible (Join-Path $dossierAddins 'ChatoufRevit.addin') $dossierAddins
    [IO.Directory]::CreateDirectory($sauvegarde) | Out-Null
    # Copier avant de remplacer : l'add-in normal reste récupérable si une copie échoue.
    if (Test-Path -LiteralPath $cible) { Copy-Item -LiteralPath $cible -Destination $sauvegarde -Recurse }
    if (Test-Path -LiteralPath $manifeste) { Copy-Item -LiteralPath $manifeste -Destination $sauvegarde }
    [IO.File]::WriteAllText((Join-Path $sauvegarde 'annee.txt'), $AnneeRevit, $utf8)
    [IO.File]::WriteAllText((Join-Path $sauvegarde 'pret.txt'), 'Sauvegarde avant lot 5', $utf8)
    Retirer $cible $dossierAddins
    Copy-Item -LiteralPath (Join-Path $source 'ChatoufRevit') -Destination $cible -Recurse
    Copy-Item -LiteralPath (Join-Path $source 'ChatoufRevit.addin') -Destination $manifeste -Force
    Get-ChildItem -LiteralPath $cible -Recurse -File | Unblock-File
    Unblock-File -LiteralPath $manifeste
    Write-Host "Compilation d'essai $Variante installée. Ouvrez ESSAI_LOT5.rvt, copie enregistrée par vos soins. Gardez Chatouf fermé."
}
function Desinstaller {
    Exiger ((Nombre-Revit) -eq 0) 'Fermez toutes les instances Revit avant désinstallation.'
    Exiger (Test-Path -LiteralPath (Join-Path $sauvegarde 'pret.txt')) 'Sauvegarde lot 5 absente ou incomplète : aucune suppression automatique.'
    $fichierAnnee = Join-Path $sauvegarde 'annee.txt'
    $anneeSauvegarde = '2026' # Compatibilité avec les sauvegardes historiques.
    if (Test-Path -LiteralPath $fichierAnnee) { $anneeSauvegarde = [IO.File]::ReadAllText($fichierAnnee).Trim() }
    Exiger ($anneeSauvegarde -in @('2026','2027')) 'Année de sauvegarde invalide : aucune suppression automatique.'
    Exiger ($anneeSauvegarde -eq $AnneeRevit) "Sauvegarde pour Revit $anneeSauvegarde : relancez .\poste_lot5.ps1 -Action Desinstaller -AnneeRevit $anneeSauvegarde (avec le même -DossierLocal si personnalisé)."
    $cible = Join-Path $dossierAddins 'ChatoufRevit'
    $manifeste = Join-Path $dossierAddins 'ChatoufRevit.addin'
    Retirer $cible $dossierAddins
    Retirer $manifeste $dossierAddins
    if (Test-Path -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit')) { Copy-Item -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit') -Destination $cible -Recurse }
    if (Test-Path -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit.addin')) { Copy-Item -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit.addin') -Destination $manifeste }
    Retirer $sauvegarde $DossierLocal
    Write-Host "Compilation d'essai retirée ; installation précédente restaurée. Traces des lots conservées dans $DossierLocal\lots."
}

function Appeler([string]$outil, [hashtable]$arguments) {
    $script:compteur++
    $corps = $json.Serialize(@{ jsonrpc='2.0'; id=$script:compteur; method='tools/call'; params=@{name=$outil; arguments=$arguments} })
    return Envoyer $corps $outil
}
function Envoyer([string]$corps, [string]$etiquette) {
    $client = New-Object Net.Http.HttpClient
    $client.Timeout = [TimeSpan]::FromSeconds(65)
    $client.DefaultRequestHeaders.ExpectContinue = $false
    $requete = New-Object Net.Http.HttpRequestMessage([Net.Http.HttpMethod]::Post, "http://127.0.0.1:$script:port/mcp")
    $requete.Headers.TryAddWithoutValidation('Authorization', "Bearer $script:jeton") | Out-Null
    $requete.Content = New-Object Net.Http.StringContent($corps, [Text.Encoding]::UTF8, 'application/json')
    $reponse = $null
    $nom = '{0}-scenario-{1:00}-{2:00}-{3}.json' -f $script:session,$Numero,$script:compteur,$etiquette
    try {
        $reponse = $client.SendAsync($requete).GetAwaiter().GetResult()
        $texte = $reponse.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        $objet = $json.DeserializeObject($texte)
        Ecrire-Json $nom $objet
        Exiger ([int]$reponse.StatusCode -eq 200) ('HTTP ' + [int]$reponse.StatusCode)
        Exiger (-not $objet.ContainsKey('error')) 'Erreur JSON-RPC (voir réponse JSON).'
        return $objet['result']
    }
    catch {
        # Ne jamais copier les en-têtes ou le détail d'une exception HTTP dans le rapport.
        if (-not (Test-Path -LiteralPath (Join-Path $Sortie $nom))) { Ecrire-Json $nom @{erreur='Réponse absente ou illisible'; type=$_.Exception.GetType().Name} }
        throw "Appel $etiquette non confirmé ; voir $nom. Pour une écriture, consultez rapport_lot avec le même identifiant avant toute reprise."
    }
    finally { if ($reponse) { $reponse.Dispose() }; $requete.Dispose(); $client.Dispose() }
}
function Succes($r) {
    Exiger (-not [bool]$r['isError']) ('Outil en erreur : ' + [string]$r['content'][0]['text'])
    return $json.DeserializeObject([string]$r['content'][0]['text'])
}
function Refus($r, [string]$motif) {
    Exiger ([bool]$r['isError']) 'Refus attendu, mais appel accepté.'
    $texte = [string]$r['content'][0]['text']
    Exiger ($texte -match $motif) ('Refus inattendu : ' + $texte)
    Noter ('Refus confirmé : ' + $texte)
}
function Point([double]$x, [double]$y) { return @{ x_m=$x; y_m=$y } }
function Rectangle([double]$x1,[double]$y1,[double]$x2,[double]$y2) {
    return ,@((Point $x1 $y1),(Point $x2 $y1),(Point $x2 $y2),(Point $x1 $y2),(Point $x1 $y1))
}
function Voile([string]$id, [double]$y = 0, [double]$decalage = 0) {
    return @{id_lot=$id; voiles=@(@{type='EC_VOILE_BA_20'; niveau_bas=$script:bas; niveau_haut=$script:haut; decalage_haut_m=$decalage; debut=(Point 0 $y); fin=(Point 5 $y); structurel=$true})}
}
function Sol([string]$id) {
    $trou = Rectangle 12 1 13 2
    return @{id_lot=$id; sols=@(@{type='EC_DALLE_BA_20'; niveau=$script:bas; structurel=$true; contour=(Rectangle 10 0 16 4); tremies=@(,$trou)})}
}
function Rapport([string]$id) {
    $r = Succes (Appeler 'rapport_lot' @{id_lot=$id})
    Exiger ($r['document_correspondant'] -eq $true) 'Document différent de la trace.'
    return $r
}
function Inchange([string]$id) {
    $r = Rapport $id
    Exiger ($r['etat'] -eq 'cree') "État inattendu pour $id."
    foreach ($e in $r['elements']) { Exiger ($e['existe'] -and $e['ecarts'].Count -eq 0) "Écarts pour $id : consultez le JSON." }
    return $r
}
function Verifier-Voile([string]$id, [double]$decalage, [double]$y) {
    $r = Inchange $id; $e = $r['elements'][0]['actuel']; $m=$e['mesures']; $v=$e['valeurs']
    Exiger ($e['type'] -eq 'EC_VOILE_BA_20' -and $v['niveau_bas'] -eq $script:bas -and $v['niveau_haut'] -eq $script:haut) 'Type ou contraintes du voile incorrects.'
    Exiger ($v['structurel'] -eq '1' -and $v['attache_haut'] -eq '0' -and $v['attache_bas'] -eq '0') 'Voile non structurel ou attaché.'
    Exiger ([Math]::Abs($m['decalage_haut_m']-$decalage) -le 0.001 -and [Math]::Abs($m['decalage_bas_m']) -le 0.001) 'Décalage incorrect.'
    $hauteur=$m['niveau_haut_altitude_m']-$m['niveau_bas_altitude_m']+$decalage
    Exiger ([Math]::Abs($m['hauteur_m']-$hauteur) -le 0.001) 'Hauteur incorrecte.'
    $a=$e['boucles'][0][0]; $b=$e['boucles'][0][1]
    Exiger ([Math]::Abs($a['x']) -le 0.001 -and [Math]::Abs($b['x']-5) -le 0.001 -and [Math]::Abs($a['y']-$y) -le 0.001 -and [Math]::Abs($b['y']-$y) -le 0.001) 'Extrémités incorrectes.'
    Noter "Voile $id conforme au relevé ; ID $($e['id'])."
}

function Comparer-Attendus($resultats, [bool]$IgnorerE1 = $false) {
    $cas=@(
        @('E1','l5-v1','DEM-TYPE','erreur'), @('E2','l5-v2','DEM-POSITION','erreur'),
        @('E3','l5-v3','DEM-PRESENCE','erreur'), @('E4','l5-v4','DEM-NIVEAU','erreur'),
        @('E4','l5-v4','BIM-VOI-003','erreur'), @('E5','l5-sol','BIM-SOL-002','erreur'),
        @('T1','l5-v5','DEM-POSITION','conforme'))
    foreach($c in $cas) {
        if($c[0] -eq 'E1' -and $IgnorerE1) {
            [pscustomobject]@{Geste='E1';Regle='DEM-TYPE';Attendu='erreur';Obtenu='Non testé : aucun autre type monocouche';Verdict='SAUTE'}
            continue
        }
        $r=$resultats[$c[1]]; $obtenu='absent'
        if($r) { $trouves=@($r['constats'] | Where-Object { $_['regle'] -eq $c[2] }); if($trouves.Count -eq 1) { $obtenu=$trouves[0]['classement'] } }
        [pscustomobject]@{Geste=$c[0];Regle=$c[2];Attendu=$c[3];Obtenu=$obtenu;Verdict=$(if($obtenu -eq $c[3]){'OK'}else{'ECHEC'})}
    }
    foreach($id in $resultats.Keys | Sort-Object) {
        $r=$resultats[$id]; $total=if($r){[string]$r['hors_lot']['total']}else{'absent'}
        [pscustomobject]@{Geste='E6';Regle="hors_lot.total ($id)";Attendu='1';Obtenu=$total;Verdict=$(if($total -eq '1'){'OK'}else{'ECHEC'})}
    }
}
function Scenario {
    try {
        Exiger ((Nombre-Revit) -eq 1) 'Le scénario exige exactement un processus Revit.'
        Exiger (Test-Path -LiteralPath (Join-Path $DossierLocal 'jeton.txt')) 'Jeton absent : démarrez Revit avec la compilation dʼessai.'
        $script:jeton = [IO.File]::ReadAllText((Join-Path $DossierLocal 'jeton.txt')).Trim()
        Exiger (-not [string]::IsNullOrWhiteSpace($script:jeton)) 'Jeton vide.'
        $script:port = 47821
        $reglages = Join-Path $DossierLocal 'reglages.json'
        if (Test-Path -LiteralPath $reglages) { $r=$json.DeserializeObject([IO.File]::ReadAllText($reglages)); if ($r.ContainsKey('port')) { $script:port=[int]$r['port'] } }
        if ($Numero -eq 4 -and $SansAttente -and -not $Geste) { throw 'Scénario 4 manuel refusé avec SansAttente.' }
        $ids=@('l5-v1','l5-v2','l5-v3','l5-v4','l5-v5','l5-sol')
        switch ($Numero) {
            1 {
                $liste=Envoyer '{"jsonrpc":"2.0","id":0,"method":"tools/list"}' 'catalogue'
                foreach($nom in @('controler_lot','creer_vue_controle')) {
                    $outils=@($liste['tools'] | Where-Object { $_['name'] -eq $nom })
                    Exiger ($outils.Count -eq 1) "Outil absent : $nom"
                    Exiger ($outils[0]['annotations']['readOnlyHint'] -eq ($nom -eq 'controler_lot') -and $outils[0]['annotations']['destructiveHint'] -eq $false) "Annotations incorrectes : $nom"
                }
                $c=Succes (Appeler 'lire_contexte' @{})
                Exiger ($c['document']['titre'] -match '^ESSAI_LOT[45](\.rvt)?$') 'Ouvrez ESSAI_LOT5.'
                Ecrire-Json 'contexte-depart.json' $c
                Noter ('Types monocouches : '+ (($c['types_murs']['elements'] | Where-Object { $_['nb_couches'] -eq 1 } | ForEach-Object { $_['nom'] }) -join ', '))
            }
            2 {
                for($i=1;$i -le 5;$i++) { Succes (Appeler 'creer_voiles' (Voile "l5-v$i" (($i-1)*3))) | Out-Null; Inchange "l5-v$i" | Out-Null }
                Succes (Appeler 'creer_sols' (Sol 'l5-sol')) | Out-Null; Inchange 'l5-sol' | Out-Null
            }
            3 {
                foreach($id in $ids) {
                    $r=Succes (Appeler 'controler_lot' @{id_lot=$id})
                    Exiger (@($r['constats'] | Where-Object { $_['classement'] -eq 'erreur' }).Count -eq 0) "Erreur sur $id"
                    Exiger (@($r['constats'] | Where-Object { $_['regle'] -eq 'BIM-COM-001' -and $_['classement'] -eq 'a_reprendre' }).Count -eq 1) "Mode constructif : $id"
                    Exiger ($r['hors_lot']['total'] -eq 0) 'Éléments hors lot présents.'
                }
            }
            4 {
                $depart=$json.DeserializeObject([IO.File]::ReadAllText((Join-Path $Sortie 'contexte-depart.json')))
                $types=@($depart['types_murs']['elements'] | Where-Object { $_['nb_couches'] -eq 1 -and $_['nom'] -ne 'EC_VOILE_BA_20' })
                $gestes=if($Geste) {@($Geste)} else {@('E1','E2','E3','E4','E5','E6','T1')}
                foreach($g in $gestes) {
                    if($g -eq 'E1' -and $types.Count -eq 0) { Noter 'E1 sauté : aucun autre type monocouche dans la lecture de départ.'; continue }
                    $lot=@{E1='l5-v1';E2='l5-v2';E3='l5-v3';E4='l5-v4';E5='l5-sol';T1='l5-v5'}
                    $idElement=if($g -eq 'E6') {'nouvel élément'} else {(Rapport $lot[$g])['trace']['elements'][0]['id']}
                    $consigne=switch($g) {
                        E1 { "Remplacez le type par $($types[0]['nom'])." }
                        E2 { 'Déplacez de +0,05 m suivant Y (de Y=3 à Y=3,05 m).' }
                        E3 { 'Supprimez cet élément.' }
                        E4 { 'Réglez Contrainte supérieure sur R+2 Archi - PH R+1, décalage haut 0 m.' }
                        E5 { 'Décochez Structurel (valeur Non).' }
                        E6 { 'Dessinez un voile EC_VOILE_BA_20 de (0;18) à (5;18) m, du RDC Archi - PH SS1 au R+1 Archi - PH RDC. Relevez son nouvel identifiant Revit.' }
                        T1 { 'Déplacez de +0,005 m suivant Y (de Y=12 à Y=12,005 m).' }
                    }
                    $message="$g — ID Revit $idElement : $consigne"
                    if($Geste) { Noter $message } else { Attendre-Manuel $message }
                }
            }
            5 {
                $resultats=@{}; $erreurs=0
                foreach($id in $ids) { try { $resultats[$id]=Succes (Appeler 'controler_lot' @{id_lot=$id}) } catch { $resultats[$id]=$null; $erreurs++ } }
                                $depart=$json.DeserializeObject([IO.File]::ReadAllText((Join-Path $Sortie 'contexte-depart.json')))
                $ignorer=@($depart['types_murs']['elements'] | Where-Object { $_['nb_couches'] -eq 1 -and $_['nom'] -ne 'EC_VOILE_BA_20' }).Count -eq 0
                $tableau=Comparer-Attendus $resultats $ignorer
                Noter '| geste | règle attendue | classement attendu | classement obtenu | verdict |'
                Noter '|---|---|---|---|---|'
                foreach($ligne in $tableau) { Noter "| $($ligne.Geste) | $($ligne.Regle) | $($ligne.Attendu) | $($ligne.Obtenu) | $($ligne.Verdict) |" }
                Exiger ($erreurs -eq 0 -and @($tableau | Where-Object { $_.Verdict -eq 'ECHEC' }).Count -eq 0) 'Un ou plusieurs verdicts incorrects.'
            }
            6 {
                foreach($id in $ids) {
                    $r=Rapport $id
                    if(@($r['elements'] | Where-Object { $_['existe'] }).Count) { Succes (Appeler 'creer_vue_controle' @{id_lot=$id}) | Out-Null }
                }
                Noter 'Regardez les vues CHATOUF_CONTROLE_ : rouge erreur, orange à vérifier, bleu à reprendre. Rendu visuel non vérifié automatiquement.'
            }
            7 {
                $v=Voile 'l5-v6' 21; $v['voiles'][0]['structurel']=$false
                Succes (Appeler 'creer_voiles' $v) | Out-Null
                $r=Succes (Appeler 'controler_lot' @{id_lot='l5-v6'})
                Exiger (@($r['constats'] | Where-Object { $_['regle'] -eq 'BIM-VOI-002' -and $_['classement'] -eq 'erreur' }).Count -eq 1) 'Voile non structurel non détecté.'
            }
        }
        Noter "TERMINÉ : scénario $Numero ; contrôles automatiques réussis, observations manuelles indiquées ci-dessus."
    }
    catch {
        $message=$_.Exception.Message
        if ($script:jeton) { $message=$message.Replace($script:jeton,'[masqué]') }
        Noter ("ÉCHEC : scénario $Numero : " + $message)
        throw 'Scénario interrompu ; voir rapport.txt et les réponses JSON. Ne renvoyez pas une écriture dont la réponse est incertaine.'
    }
    finally {
        [IO.Directory]::CreateDirectory($Sortie) | Out-Null
        $entete="`r`n=== Scénario $Numero — $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===`r`n"
        [IO.File]::AppendAllText((Join-Path $Sortie 'rapport.txt'), $entete + ($script:lignes -join "`r`n") + "`r`n", $utf8)
        $script:jeton=''
    }
}
switch ($Action) { 'Installer' { Installer }; 'Desinstaller' { Desinstaller }; 'Scenario' { Scenario }; 'Reinitialiser' { Reinitialiser } }



