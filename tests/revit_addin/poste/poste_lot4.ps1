#requires -Version 5.1
<#
Lot 4 : essai manuel sur Revit 2026.5 ou 2027 (-AnneeRevit 2027 exige -Variante net10), sans Chatouf ni modèle.
Installer -Variante net8|net10 : paquet voisin addin\net8 ou addin\net10.
Desinstaller : retire l'essai et restaure l'add-in précédemment sauvegardé.
Reinitialiser : archive les traces par renommage, Revit fermé, sans suppression.
Scenario -Numero 1..11 : JSON et rapport ajoutés immédiatement en fin de scénario.
Les boucles JSON répètent leur premier point à la fin. Aucun enregistrement Revit.
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet('Installer','Desinstaller','Scenario','Reinitialiser')][string]$Action,
    [ValidateSet('2026','2027')][string]$AnneeRevit = '2026',
    [ValidateSet('net8','net10')][string]$Variante = 'net8',
    [ValidateRange(1,11)][int]$Numero = 1,
    [string]$DossierLocal = (Join-Path $env:LOCALAPPDATA 'ChatoufRevit'),
    [string]$Sortie = ''
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Sortie) { $Sortie = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Resultats_Lot4' }
$utf8 = New-Object Text.UTF8Encoding($false)
$dossierAddins = Join-Path $env:APPDATA "Autodesk\Revit\Addins\$AnneeRevit"
$sauvegarde = Join-Path $DossierLocal 'avant-lot4'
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
function Attendre-Manuel([string]$message) { Noter $message; Read-Host 'Faites cette action dans Revit, puis appuyez sur Entrée ici' | Out-Null }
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
    foreach ($nom in @('creer_voiles','creer_sols','rapport_lot','annuler_lot')) {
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
    Exiger (Contient-Ecriture $dll) 'Cette DLL ne contient pas les quatre outils du lot 4.'
    Exiger (Test-Path -LiteralPath (Join-Path $source 'ChatoufRevit.addin')) 'Manifeste absent du paquet.'
    Exiger (@(Get-ChildItem -LiteralPath $source -Recurse -Filter RevitAPI*.dll).Count -eq 0) 'DLL Autodesk interdite dans le paquet.'
    Exiger (-not (Test-Path -LiteralPath $sauvegarde)) 'Une installation lot 4 existe déjà. Désinstallez-la avant de changer de variante.'
    [IO.Directory]::CreateDirectory($dossierAddins) | Out-Null
    $cible = Verifier-Cible (Join-Path $dossierAddins 'ChatoufRevit') $dossierAddins
    $manifeste = Verifier-Cible (Join-Path $dossierAddins 'ChatoufRevit.addin') $dossierAddins
    [IO.Directory]::CreateDirectory($sauvegarde) | Out-Null
    # Copier avant de remplacer : l'add-in normal reste récupérable si une copie échoue.
    if (Test-Path -LiteralPath $cible) { Copy-Item -LiteralPath $cible -Destination $sauvegarde -Recurse }
    if (Test-Path -LiteralPath $manifeste) { Copy-Item -LiteralPath $manifeste -Destination $sauvegarde }
    [IO.File]::WriteAllText((Join-Path $sauvegarde 'annee.txt'), $AnneeRevit, $utf8)
    [IO.File]::WriteAllText((Join-Path $sauvegarde 'pret.txt'), 'Sauvegarde avant lot 4', $utf8)
    Retirer $cible $dossierAddins
    Copy-Item -LiteralPath (Join-Path $source 'ChatoufRevit') -Destination $cible -Recurse
    Copy-Item -LiteralPath (Join-Path $source 'ChatoufRevit.addin') -Destination $manifeste -Force
    Get-ChildItem -LiteralPath $cible -Recurse -File | Unblock-File
    Unblock-File -LiteralPath $manifeste
    Write-Host "Compilation d'essai $Variante installée. Ouvrez ESSAI_LOT4.rvt, copie enregistrée par vos soins. Gardez Chatouf fermé."
}
function Desinstaller {
    Exiger ((Nombre-Revit) -eq 0) 'Fermez toutes les instances Revit avant désinstallation.'
    Exiger (Test-Path -LiteralPath (Join-Path $sauvegarde 'pret.txt')) 'Sauvegarde lot 4 absente ou incomplète : aucune suppression automatique.'
    $fichierAnnee = Join-Path $sauvegarde 'annee.txt'
    $anneeSauvegarde = '2026' # Compatibilité avec les sauvegardes historiques.
    if (Test-Path -LiteralPath $fichierAnnee) { $anneeSauvegarde = [IO.File]::ReadAllText($fichierAnnee).Trim() }
    Exiger ($anneeSauvegarde -in @('2026','2027')) 'Année de sauvegarde invalide : aucune suppression automatique.'
    Exiger ($anneeSauvegarde -eq $AnneeRevit) "Sauvegarde pour Revit $anneeSauvegarde : relancez .\poste_lot4.ps1 -Action Desinstaller -AnneeRevit $anneeSauvegarde (avec le même -DossierLocal si personnalisé)."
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

function Scenario {
    try {
        Exiger ((Nombre-Revit) -eq 1) 'Le scénario exige exactement un processus Revit.'
        Exiger (Test-Path -LiteralPath (Join-Path $DossierLocal 'jeton.txt')) 'Jeton absent : démarrez Revit avec la compilation dʼessai.'
        $script:jeton = [IO.File]::ReadAllText((Join-Path $DossierLocal 'jeton.txt')).Trim()
        Exiger (-not [string]::IsNullOrWhiteSpace($script:jeton)) 'Jeton vide.'
        $script:port = 47821
        $reglages = Join-Path $DossierLocal 'reglages.json'
        if (Test-Path -LiteralPath $reglages) { $r=$json.DeserializeObject([IO.File]::ReadAllText($reglages)); if ($r.ContainsKey('port')) { $script:port=[int]$r['port'] } }
        switch ($Numero) {
            1 {
                $liste = Envoyer '{"jsonrpc":"2.0","id":0,"method":"tools/list"}' 'catalogue'
                $noms = @($liste['tools'] | ForEach-Object { $_['name'] })
                Exiger ($noms.Count -eq 5 -and @('lire_contexte','creer_voiles','creer_sols','rapport_lot','annuler_lot' | Where-Object { $_ -notin $noms }).Count -eq 0) 'Catalogue du lot 4 incorrect.'
                $c = Succes (Appeler 'lire_contexte' @{})
                Exiger ($c['document']['titre'] -match '^ESSAI_LOT4(\.rvt)?$') 'Ouvrez ESSAI_LOT4 pour le scénario 1.'
                Ecrire-Json 'contexte-depart.json' $c
                $present = @($c['types_sols']['elements'] | Where-Object { $_['nom'] -eq 'EC_DALLE_BA_23' }).Count -gt 0
                Noter "Lecture de départ conservée. EC_DALLE_BA_23 présent : $present. Comparez les niveaux à ceux du lot 3."
            }
            2 { Succes (Appeler 'creer_voiles' (Voile 'lot4-voile-ext')) | Out-Null; Verifier-Voile 'lot4-voile-ext' 0 0 }
            3 { Succes (Appeler 'creer_voiles' (Voile 'lot4-voile-int' 3 -0.20)) | Out-Null; Verifier-Voile 'lot4-voile-int' -0.20 3 }
            4 {
                Succes (Appeler 'creer_sols' (Sol 'lot4-sol')) | Out-Null
                $r=Inchange 'lot4-sol'; $e=$r['elements'][0]['actuel']
                Exiger ($e['type'] -eq 'EC_DALLE_BA_20' -and $e['valeurs']['niveau'] -eq $script:bas -and $e['valeurs']['structurel'] -eq '1') 'Type, niveau ou caractère structurel incorrect.'
                Exiger ([Math]::Abs($e['mesures']['surface_m2']-23) -le 0.001 -and $e['boucles'].Count -eq 2 -and [Math]::Abs($e['mesures']['decalage_m']) -le 0.001) 'Surface, décalage ou boucles incorrects.'
                Noter "Sol structurel, surface 23 m² et deux boucles confirmés ; ID $($e['id']). La trémie réelle reste à voir en 3D."
            }
            5 {
                foreach ($id in @('lot4-voile-ext','lot4-voile-int','lot4-sol')) { Inchange $id | Out-Null }
                Noter 'MANUEL À RELEVER : dans les propriétés et en 3D, type, niveau bas, niveau haut, décalage bas 0, décalage haut 0 / -0,20 m, hauteur, longueur 5 m, structurel et absence dʼattache des voiles.'
                Noter 'MANUEL À RELEVER : sol EC_DALLE_BA_20, niveau RDC, décalage 0, structurel, 6 x 4 m, trémie réellement vide 1 x 1 m, surface 23 m². Comparer aux JSON rapport_lot et remplir le classeur.'
                Noter 'Vérification visuelle non automatisée : captures et observations nécessaires.'
            }
            6 {
                $v=Voile 'lot4-refus-type'; $v['voiles'][0]['type']='TYPE_ABSENT_LOT4'; Refus (Appeler 'creer_voiles' $v) 'introuvable'
                $v=Voile 'lot4-refus-niveau'; $v['voiles'][0]['niveau_haut']='NIVEAU_ABSENT_LOT4'; Refus (Appeler 'creer_voiles' $v) 'introuvable'
                $s=Sol 'lot4-refus-ouvert'; $s['sols'][0]['contour']=$s['sols'][0]['contour'][0..3]; Refus (Appeler 'creer_sols' $s) 'ouvert'
                $s=Sol 'lot4-refus-couches'; $s['sols'][0]['type']='EC_DALLE_DAP_16+5+2'; Refus (Appeler 'creer_sols' $s) 'couche'
                $s=Sol 'lot4-refus-tremie'; $trou=Rectangle 20 1 21 2; $s['sols'][0]['tremies']=@(,$trou); Refus (Appeler 'creer_sols' $s) 'intérieur'
                foreach ($id in @('lot4-refus-type','lot4-refus-niveau','lot4-refus-ouvert','lot4-refus-couches','lot4-refus-tremie')) { Refus (Appeler 'rapport_lot' @{id_lot=$id}) 'Aucune trace' }
                Noter 'Cinq refus attendus et absence de trace confirmés. Vérifier visuellement lʼabsence dʼélément parasite.'
            }
            7 {
                $avant=Inchange 'lot4-voile-ext'; $r=Succes (Appeler 'creer_voiles' (Voile 'lot4-voile-ext'))
                Exiger ($r['rejeu'] -eq $true -and $r['trace']['elements'][0]['id'] -eq $avant['trace']['elements'][0]['id']) 'Rejeu ou identifiant incorrect.'
                Inchange 'lot4-voile-ext' | Out-Null; Noter 'Rejeu confirmé : même identifiant, aucune création annoncée.'
            }
            8 {
                Attendre-Manuel 'Activez ESSAI_LOT2.rvt (autre document) dans la même instance Revit.'
                $c=Succes (Appeler 'lire_contexte' @{}); Exiger ($c['document']['titre'] -match '^ESSAI_LOT2(\.rvt)?$') 'ESSAI_LOT2 doit être actif.'
                Refus (Appeler 'creer_voiles' (Voile 'lot4-refus-fichier')) 'ESSAI_LOT4'
                Noter 'Garde confirmée. Réactivez ESSAI_LOT4.rvt avant le scénario suivant.'
            }
            9 {
                foreach ($mode in @('dialogue','edition')) {
                    $id='lot4-occupe-'+$mode
                    Attendre-Manuel "Mode à tester : $mode. Dans ESSAI_LOT4, ouvrez DʼABORD la boîte de dialogue modale (dialogue), ou entrez en modification de contour (edition). Vérifiez que la boîte ou le mode contour est visible dans Revit. Appuyez sur Entrée dans la console SEULEMENT ENSUITE, en le gardant ouvert pendant lʼappel."
                    Refus (Appeler 'creer_voiles' (Voile $id 9)) 'Revit occupé'
                    Attendre-Manuel 'Fermez la boîte ou quittez le mode édition par Annuler AVANT dʼappuyer sur Entrée dans la console. Attendez quelques secondes sans modifier la maquette.'
                    Refus (Appeler 'rapport_lot' @{id_lot=$id}) 'Aucune trace'
                    Noter "Occupation $mode : refus reçu et aucune trace après retour au repos. Vérifier quʼaucun voile nʼest apparu en (0;9)-(5;9)."
                }
            }
            10 {
                $r=Inchange 'lot4-voile-ext'; $idElement=$r['trace']['elements'][0]['id']
                Attendre-Manuel "Déplacez le voile extérieur ID $idElement de 1 m dans Revit (sélection par identifiant)."
                Refus (Appeler 'annuler_lot' @{id_lot='lot4-voile-ext'}) 'modifiés'
                Attendre-Manuel 'Faites Ctrl+Z dans Revit pour annuler uniquement le déplacement du voile extérieur.'
                Inchange 'lot4-voile-ext' | Out-Null
                $r=Inchange 'lot4-voile-int'; $idElement=$r['trace']['elements'][0]['id']
                Attendre-Manuel "Saisissez essai lot 4 dans Commentaires du voile intérieur lot4-voile-int ID $idElement, puis validez."
                Refus (Appeler 'annuler_lot' @{id_lot='lot4-voile-int'}) 'modifiés'
                Attendre-Manuel 'Faites Ctrl+Z pour annuler uniquement la saisie dans Commentaires du voile intérieur.'
                Inchange 'lot4-voile-int' | Out-Null
                $r=Succes (Appeler 'creer_voiles' (Voile 'lot4-supprime' 6)); $idElement=$r['trace']['elements'][0]['id']
                Attendre-Manuel "Supprimez manuellement le voile lot4-supprime ID $idElement, situé en (0;6)-(5;6)."
                Refus (Appeler 'annuler_lot' @{id_lot='lot4-supprime'}) 'absents'
                Noter 'Trois refus confirmés. lot4-supprime reste tracé cree avec élément absent : conserver cette preuve.'
            }
            11 {
                foreach ($id in @('lot4-voile-ext','lot4-voile-int','lot4-sol')) {
                    $r=Succes (Appeler 'annuler_lot' @{id_lot=$id}); Exiger ($r['trace']['etat'] -eq 'annule') 'État annulé attendu.'
                    if ($r.ContainsKey('dependants_internes') -and $r['dependants_internes'].Count -gt 0) {
                        Noter ('Dépendants internes admis : ' + ($r['dependants_internes'] -join ' ; '))
                    }
                    $r=Rapport $id; Exiger (@($r['elements'] | Where-Object { $_['existe'] }).Count -eq 0) 'Un élément du lot existe encore.'
                    Succes (Appeler 'annuler_lot' @{id_lot=$id}) | Out-Null
                    Noter "$id annulé, disparition confirmée, second appel sans action."
                }
                $c=Succes (Appeler 'lire_contexte' @{}); $depart=Join-Path $Sortie 'contexte-depart.json'
                Exiger (Test-Path -LiteralPath $depart) 'Lecture de départ absente : comparaison des types et niveaux impossible.'
                $avant=$json.DeserializeObject([IO.File]::ReadAllText($depart))
                foreach ($cle in @('niveaux','types_murs','types_sols')) { Exiger ($json.Serialize($avant[$cle]) -ceq $json.Serialize($c[$cle])) "Section $cle différente de la lecture initiale." }
                Noter 'Types et niveaux identiques à la lecture de départ. Fermez maintenant Revit SANS enregistrer, puis lancez Desinstaller pour restaurer lʼadd-in normal.'
                Noter 'Fermeture sans enregistrement et contrôle final du modèle : à confirmer manuellement.'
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
