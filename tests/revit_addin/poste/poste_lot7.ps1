#requires -Version 5.1
<#
Lot 7A : essai par script sur Revit 2027 (-Variante net10), sans Chatouf ni modèle.
Installer / Desinstaller : paquet voisin addin\net10, sauvegarde avant-lot7 de l'add-in précédent.
Reinitialiser : archive les traces par renommage, Revit fermé, sans suppression.
Fiches : copie les fiches validées (-SourceFiches) vers le dossier des fiches, en lecture seule, sans jamais remplacer.
Scenario -Scenario S1..S6 : réponses JSON et rapport.txt dans -Sortie. Aucun enregistrement Revit.
  S1 fiche synthétique (5 voiles, 1 sol) : lots, contrôles, garde EF-11, rejeu, lecture, promotion, annulation.
  S2 empreinte fausse : refus, rien créé.
  S3 fiche réelle (-Fiche) : voiles-essai, contrôle, voiles-reste, joints, cages, puis chaque lot de sols ; durées relevées.
  S4 référence ouverte (REFERENCE_RDC) : lecture complète, reference.json, comparaison à elle-même = 100 %.
  S5 comparaison reference.json / essai_s3.json : première mesure, indicative.
  S6 après fermeture sans enregistrer et réouverture : creer_lot voiles-essai répond elements_absents.
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet('Installer','Desinstaller','Scenario','Reinitialiser','Fiches')][string]$Action,
    [ValidateSet('2027')][string]$AnneeRevit = '2027',
    [ValidateSet('net10')][string]$Variante = 'net10',
    [ValidateSet('S1','S2','S3','S4','S5','S6')][string]$Scenario = 'S1',
    [string]$Fiche = '',
    [string]$DossierLocal = (Join-Path $env:LOCALAPPDATA 'ChatoufRevit'),
    [string]$SourceFiches = '',
    [string]$NiveauBas = 'RDC Archi - PH SS1',
    [string]$NiveauHaut = 'R+1 Archi - PH RDC',
    [string]$NiveauExclusion = 'R+1 Archi - PH RDC',
    [double]$SurfaceExclusion = 10,
    [double]$OrigineX = 500,
    [double]$OrigineY = 500,
    [string]$Python = 'python',
    [string]$Sortie = ''
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Sortie) { $Sortie = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Resultats_Lot7' }
# valider publie hors du dépôt : sur le poste, les fiches voyagent dans le dossier fiches du paquet.
if (-not $SourceFiches) { $SourceFiches = Join-Path $ici 'fiches' }
$utf8 = New-Object Text.UTF8Encoding($false)
$dossierAddins = Join-Path $env:APPDATA "Autodesk\Revit\Addins\$AnneeRevit"
$sauvegarde = Join-Path $DossierLocal 'avant-lot7'
$dossierFiches = Join-Path $DossierLocal 'fiches'
$script:lignes = New-Object 'System.Collections.Generic.List[string]'
$script:compteur = 0
$script:jeton = ''
$script:port = 47821
$script:session = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
Add-Type -AssemblyName System.Net.Http
Add-Type -AssemblyName System.Web.Extensions
$json = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$json.MaxJsonLength = [int]::MaxValue
$json.RecursionLimit = 128

function Noter([string]$message) { $script:lignes.Add($message); Write-Host $message }
function Exiger([bool]$condition, [string]$message) { if (-not $condition) { throw $message } }
function Nombre-Revit { return @(Get-Process -Name Revit -ErrorAction SilentlyContinue).Count }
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
    # Vérifier aussi les parents existants, même si la cible ou la racine attendue n'existe pas encore.
    $ancetre = [IO.Path]::GetDirectoryName($absolu)
    while ($ancetre) {
        if (Test-Path -LiteralPath $ancetre) {
            $objet = Get-Item -LiteralPath $ancetre -Force
            Exiger (($objet.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'Lien ou jonction refusé dans un parent de la cible.'
        }
        $ancetre = [IO.Path]::GetDirectoryName($ancetre)
    }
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
    foreach ($nom in @('creer_lot','controler_lot','annuler_lot','promouvoir_types','lire_elements')) {
        if (-not $hex.Contains([BitConverter]::ToString([Text.Encoding]::Unicode.GetBytes($nom)))) { return $false }
    }
    return $true
}
function Empreinte-Fichier([string]$chemin) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($chemin))) -replace '-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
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
    Exiger ((Nombre-Revit) -eq 0) 'Fermez toutes les instances Revit avant installation.'
    $source = Join-Path $ici "addin\$Variante"
    $dll = Join-Path $source 'ChatoufRevit\Chatouf.Revit.Addin.dll'
    Exiger (Test-Path -LiteralPath $dll) "Variante absente : $source"
    Exiger (Contient-Ecriture $dll) 'Cette DLL ne contient pas les outils du lot 7.'
    Exiger (Test-Path -LiteralPath (Join-Path $source 'ChatoufRevit.addin')) 'Manifeste absent du paquet.'
    Exiger (@(Get-ChildItem -LiteralPath $source -Recurse -Filter RevitAPI*.dll).Count -eq 0) 'DLL Autodesk interdite dans le paquet.'
    Exiger (-not (Test-Path -LiteralPath $sauvegarde)) 'Une installation lot 7 existe déjà. Désinstallez-la avant de la remplacer.'
    [IO.Directory]::CreateDirectory($dossierAddins) | Out-Null
    $cible = Verifier-Cible (Join-Path $dossierAddins 'ChatoufRevit') $dossierAddins
    $manifeste = Verifier-Cible (Join-Path $dossierAddins 'ChatoufRevit.addin') $dossierAddins
    [IO.Directory]::CreateDirectory($sauvegarde) | Out-Null
    # Copier avant de remplacer : l'add-in précédent reste récupérable si une copie échoue.
    if (Test-Path -LiteralPath $cible) { Copy-Item -LiteralPath $cible -Destination $sauvegarde -Recurse }
    if (Test-Path -LiteralPath $manifeste) { Copy-Item -LiteralPath $manifeste -Destination $sauvegarde }
    [IO.File]::WriteAllText((Join-Path $sauvegarde 'annee.txt'), $AnneeRevit, $utf8)
    [IO.File]::WriteAllText((Join-Path $sauvegarde 'pret.txt'), 'Sauvegarde avant lot 7', $utf8)
    Retirer $cible $dossierAddins
    Copy-Item -LiteralPath (Join-Path $source 'ChatoufRevit') -Destination $cible -Recurse
    Copy-Item -LiteralPath (Join-Path $source 'ChatoufRevit.addin') -Destination $manifeste -Force
    Get-ChildItem -LiteralPath $cible -Recurse -File | Unblock-File
    Unblock-File -LiteralPath $manifeste
    Write-Host "Compilation d'essai installée. Ouvrez une copie ESSAI_LOT7.rvt enregistrée par vos soins. Gardez Chatouf fermé."
}
function Desinstaller {
    Exiger ((Nombre-Revit) -eq 0) 'Fermez toutes les instances Revit avant désinstallation.'
    Exiger (Test-Path -LiteralPath (Join-Path $sauvegarde 'pret.txt')) 'Sauvegarde lot 7 absente ou incomplète : aucune suppression automatique.'
    Exiger ([IO.File]::ReadAllText((Join-Path $sauvegarde 'annee.txt')).Trim() -eq $AnneeRevit) 'Sauvegarde pour une autre année de Revit : aucune suppression automatique.'
    $cible = Join-Path $dossierAddins 'ChatoufRevit'
    $manifeste = Join-Path $dossierAddins 'ChatoufRevit.addin'
    Retirer $cible $dossierAddins
    Retirer $manifeste $dossierAddins
    if (Test-Path -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit')) { Copy-Item -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit') -Destination $cible -Recurse }
    if (Test-Path -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit.addin')) { Copy-Item -LiteralPath (Join-Path $sauvegarde 'ChatoufRevit.addin') -Destination $manifeste }
    Retirer $sauvegarde $DossierLocal
    Write-Host "Compilation d'essai retirée ; installation précédente restaurée. Traces et fiches conservées dans $DossierLocal."
}

function Fiches {
    $source = [IO.Path]::GetFullPath($SourceFiches)
    Exiger (Test-Path -LiteralPath $source) "Dossier des fiches validées absent : $source"
    [IO.Directory]::CreateDirectory($dossierFiches) | Out-Null
    $copiees = 0; $identiques = 0
    foreach ($f in @(Get-ChildItem -LiteralPath $source -Filter '*.json' -File)) {
        Exiger ($f.BaseName -match '^[A-Za-z0-9_-]{1,64}$') "Nom de fiche refusé : $($f.Name)"
        $cible = Verifier-Cible (Join-Path $dossierFiches $f.Name) $dossierFiches
        if (Test-Path -LiteralPath $cible) {
            # Une fiche publiée ne change jamais : identique, rien à faire ; différente, refus.
            Exiger ((Empreinte-Fichier $cible) -eq (Empreinte-Fichier $f.FullName)) "Fiche déjà présente et différente : $($f.Name). Aucun remplacement."
            $identiques++; continue
        }
        Copy-Item -LiteralPath $f.FullName -Destination $cible
        Set-ItemProperty -LiteralPath $cible -Name IsReadOnly -Value $true
        $copiees++
    }
    Write-Host "Fiches copiées : $copiees ; déjà présentes et identiques : $identiques ; dossier $dossierFiches."
}

function Appeler([string]$outil, [hashtable]$arguments, [double]$delaiSecondes = 600) {
    $script:compteur++
    $corps = $json.Serialize(@{ jsonrpc='2.0'; id=$script:compteur; method='tools/call'; params=@{name=$outil; arguments=$arguments} })
    return Envoyer $corps $outil $delaiSecondes
}
function Envoyer([string]$corps, [string]$etiquette, [double]$delaiSecondes = 600) {
    $client = New-Object Net.Http.HttpClient
    $client.Timeout = [TimeSpan]::FromSeconds($delaiSecondes)
    $client.DefaultRequestHeaders.ExpectContinue = $false
    $requete = New-Object Net.Http.HttpRequestMessage([Net.Http.HttpMethod]::Post, "http://127.0.0.1:$script:port/mcp")
    $requete.Headers.TryAddWithoutValidation('Authorization', "Bearer $script:jeton") | Out-Null
    $requete.Content = New-Object Net.Http.StringContent($corps, [Text.Encoding]::UTF8, 'application/json')
    $reponse = $null
    $nom = '{0}-{1}-{2:00}-{3}.json' -f $script:session,$Scenario,$script:compteur,$etiquette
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
        throw "Appel $etiquette non confirmé ; voir $nom. Pour une écriture, relisez la trace (creer_lot rejoue sans recréer) avant toute reprise."
    }
    finally { if ($reponse) { $reponse.Dispose() }; $requete.Dispose(); $client.Dispose() }
}
function Texte($r) { return [string]$r['content'][0]['text'] }
function Maintenant-Attente { return [DateTime]::UtcNow }
function Pause-Ecriture { Start-Sleep -Seconds 5 }
function Ecriture([string]$outil, [hashtable]$arguments, [string[]]$lotsPromotion = @()) {
    $debut = Maintenant-Attente
    $limite = $debut.AddMinutes(15)
    $r = Appeler $outil $arguments
    if ((Texte $r) -cne "Écriture peut-être en cours : interrogez rapport_lot avec le même identifiant, sans renvoyer l'écriture.") { return $r }
    $ids = @()
    if ($outil -eq 'creer_lot') { $ids = @($arguments.fiche + '-' + $arguments.lot) }
    elseif ($outil -eq 'annuler_lot') { $ids = @($arguments.id_lot) }
    elseif ($outil -eq 'promouvoir_types') {
        $ids = @($lotsPromotion | Select-Object -Unique | ForEach-Object { $arguments.fiche + '-' + $_ })
    }
    Exiger ($ids.Count -gt 0) 'Écriture non confirmée : ne rien renvoyer, relire la trace.'
    $finis = @{}
    while ((Maintenant-Attente) -lt $limite) {
        Pause-Ecriture
        foreach ($id in $ids) {
            if ($finis.ContainsKey($id) -or (Maintenant-Attente) -ge $limite) { continue }
            try { $lu = Appeler 'rapport_lot' @{ id_lot=$id } ([Math]::Max(.001, ($limite-(Maintenant-Attente)).TotalSeconds)) }
            catch { throw 'Lecture de suivi non confirmée : ne rien renvoyer ; relire la trace avec rapport_lot avant toute reprise.' }
            if ([bool]$lu['isError']) { continue }
            $rapport = Succes $lu
            if (-not $rapport.ContainsKey('trace')) { continue }
            $trace = $rapport['trace']; $etat = $trace['etat']
            if ($outil -eq 'creer_lot' -and $etat -in @('cree','cree_partiel','annule','elements_absents')) {
                Exiger ($etat -in @('cree','cree_partiel')) "Écriture terminée en état $etat : ne rien renvoyer, relire la trace $id."
                $finis[$id]=$trace
            } elseif ($outil -eq 'annuler_lot' -and $etat -eq 'annule') {
                if ($rapport.ContainsKey('archivee') -and $rapport['archivee']) {
                    $dateArchive=[DateTimeOffset]::MinValue
                    if (-not $rapport.ContainsKey('date_archivage') -or -not [DateTimeOffset]::TryParse([string]$rapport['date_archivage'],[ref]$dateArchive) -or $dateArchive.UtcDateTime -lt $debut) { continue }
                }
                $finis[$id]=$trace
            }
            elseif ($outil -eq 'promouvoir_types' -and $etat -in @('cree','cree_partiel') -and $trace.ContainsKey('promotion') -and $trace['promotion'] -and [DateTimeOffset]::Parse($trace['promotion']['date']).UtcDateTime -ge $debut) { $finis[$id]=$trace }
        }
        if ($finis.Count -ne $ids.Count) { continue }
        Noter 'réponse tardive, état relu par rapport_lot'
        if ($outil -eq 'creer_lot') {
            $trace=$finis[$ids[0]]
            $crees=@($trace['elements']).Count
            $refuses=if ($trace.ContainsKey('refuses') -and $trace['refuses']) { @($trace['refuses']) } else { @() }
            $resultat=@{ etat=$trace['etat']; trace=$trace; nb_crees=$crees; nb_demandes=($crees+@($refuses).Count); nb_refuses=@($refuses).Count; refuses=@($refuses); duree_secondes=((Maintenant-Attente)-$debut).TotalSeconds }
            foreach ($cle in @('nb_crees','nb_demandes','nb_refuses')) { if ($trace.ContainsKey($cle)) { $resultat[$cle]=$trace[$cle] } }
        } elseif ($outil -eq 'annuler_lot') { $resultat=@{ etat='annule'; trace=$finis[$ids[0]]; message='Annulation confirmée par rapport_lot.' } }
        else { $resultat=@{ etat='promu'; types_supprimes=@(); types_conserves=@(); traces=@($finis.Values) }; Noter 'Promotion confirmée par les traces ; détail du nettoyage des types indisponible.' }
        return @{ isError=$false; content=@(@{ text=$json.Serialize($resultat) }) }
    }
    throw 'Attente de 15 min dépassée : ne rien renvoyer ; relire la trace avec rapport_lot avant toute reprise.'
}
function Succes($r) {
    Exiger (-not [bool]$r['isError']) ('Outil en erreur : ' + (Texte $r))
    return $json.DeserializeObject((Texte $r))
}
function Refus($r, [string]$motif) {
    Exiger ([bool]$r['isError']) 'Refus attendu, mais appel accepté.'
    Exiger ((Texte $r) -match $motif) ('Refus inattendu : ' + (Texte $r))
    Noter ('Refus confirmé : ' + (Texte $r))
}

function Fiche-Synthetique([string]$nom) {
    # Rectangle de 8 x 6 m loin du bâtiment : quatre voiles extérieurs et un intérieur, un sol.
    function P([double]$x, [double]$y) { return ,@(($OrigineX + $x), ($OrigineY + $y)) }
    $coins = @((P 0 0), (P 8 0), (P 8 6), (P 0 6))
    $voiles = @()
    for ($i = 0; $i -lt 4; $i++) {
        $voiles += @{ id = "s1-v$($i+1)"; classement = 'exterieur'; debut = $coins[$i]; fin = $coins[($i+1) % 4]; epaisseur = 0.2; type = 'EC_VOILE_BA_20'; decalage_bas_m = 0; lot = 'voiles-essai' }
    }
    $voiles += @{ id = 's1-v5'; classement = 'interieur'; debut = (P 4 0); fin = (P 4 6); epaisseur = 0.2; type = 'EC_VOILE_BA_20'; decalage_bas_m = 0; lot = 'voiles-essai' }
    return [ordered]@{
        version_fiche = 2; statut = 'validee'; nom = $nom
        niveaux = @{ bas = $NiveauBas; haut = $NiveauHaut }; dalle_superieure_m = 0.2
        voiles = $voiles
        lots = [ordered]@{ 'voiles-essai' = @('s1-v1','s1-v2','s1-v3','s1-v4','s1-v5'); 'voiles-reste' = @(); joints = @(); cages = @() }
        sols = @(@{ lot = 'sols-s1'; niveau = $NiveauBas; type = 'EC_DALLE_BA_20'; decalage_m = 0 })
    }
}
function Publier-Fiche($fiche) {
    [IO.Directory]::CreateDirectory($dossierFiches) | Out-Null
    $chemin = Verifier-Cible (Join-Path $dossierFiches ($fiche.nom + '.json')) $dossierFiches
    Exiger (-not (Test-Path -LiteralPath $chemin)) "Fiche déjà présente : $($fiche.nom)"
    [IO.File]::WriteAllText($chemin, $json.Serialize($fiche), $utf8)
    Set-ItemProperty -LiteralPath $chemin -Name IsReadOnly -Value $true
    return (Empreinte-Fichier $chemin)
}
function Lot([string]$nom, [string]$empreinte, [string]$lot) {
    $r = Succes (Ecriture 'creer_lot' @{ fiche = $nom; empreinte = $empreinte; lot = $lot })
    if ($r.ContainsKey('rejeu') -and $r['rejeu']) {
        Noter "Lot $lot : état $($r['etat']), rejeu (aucune recréation)."
    } else {
        Noter ("Lot $lot : état $($r['etat']), $($r['nb_crees'])/$($r['nb_demandes']) créés, $($r['nb_refuses']) refusés, {0:N1} s." -f [double]$r['duree_secondes'])
    }
    if ($r.ContainsKey('refuses')) {
        foreach ($refus in $r['refuses']) { Noter "  Refus $($refus['id_fiche']) : $($refus['motif'])" }
    }
    if ($r.ContainsKey('constats')) {
        foreach ($c in $r['constats']) { Noter "  Constat $($c['regle']) ($($c['classement'])) : $($c['obtenu'])" }
    }
    return $r
}
function Controler([string]$idLot) {
    $r = Succes (Appeler 'controler_lot' @{ id_lot = $idLot })
    $erreurs = @($r['constats'] | Where-Object { $_['classement'] -eq 'erreur' })
    Noter "Contrôle $idLot : bilan $($r['bilan']), $($erreurs.Count) erreur(s)."
    foreach ($e in $erreurs | Select-Object -First 20) { Noter "  $($e['regle']) élément $($e['id_element']) : attendu $($e['attendu']), relevé $($e['releve'])" }
    return $erreurs.Count
}
function Lire-Tout([string]$fichier) {
    $pages = @(); $apres = $null
    do {
        $parametres = @{ categorie = 'tous'; limite = 2000 }
        if ($null -ne $apres) { $parametres['apres'] = $apres }
        $page = Succes (Appeler 'lire_elements' $parametres)
        $pages += ,$page; $apres = $page['suivant']
    } while ($null -ne $apres)
    Ecrire-Json $fichier $pages
    $total = [int]$pages[0]['total']
    $illisibles = @($pages | ForEach-Object { $_['elements'] } | Where-Object { $_.ContainsKey('illisible') }).Count
    Noter "Lecture : $total éléments ($illisibles illisibles) dans $fichier."
    return $pages
}
function Comparateur {
    foreach ($c in @((Join-Path $ici 'comparer_reference.py'), (Join-Path $ici '..\..\comparer_reference.py'))) { if (Test-Path -LiteralPath $c) { return [IO.Path]::GetFullPath($c) } }
    throw 'comparer_reference.py introuvable à côté du script ni dans tests\.'
}
function Comparer([string]$reference, [string]$essai, [string]$rapport, [string[]]$options) {
    $arguments = @((Comparateur), (Join-Path $Sortie $reference), (Join-Path $Sortie $essai)) + $options + @('--sortie', (Join-Path $Sortie $rapport))
    # Windows PowerShell 5.1 change toute ligne d'erreur d'un exécutable en exception : seul le code de sortie juge.
    $precedent = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try { $sortieTexte = @(& $Python @arguments 2>&1 | ForEach-Object { [string]$_ }); $code = $LASTEXITCODE }
    finally { $ErrorActionPreference = $precedent }
    Exiger ($code -eq 0) ('Comparaison en échec : ' + ($sortieTexte -join ' '))
    $lu = $json.DeserializeObject([IO.File]::ReadAllText((Join-Path $Sortie $rapport), [Text.Encoding]::UTF8))
    # Résumé tiré du rapport JSON, pas de la console : aucune question d'encodage.
    Noter ("Comparaison $rapport : {0}/{1} retrouvés ({2:P1}), {3} inventés, {4} exclus." -f $lu['exactitude']['retrouves'], $lu['exactitude']['total'], [double]$lu['exactitude']['taux'], @($lu['inventes']).Count, @($lu['exclus']).Count)
    return $lu
}
function Fiche-Reelle {
    Exiger ($Fiche -match '^[A-Za-z0-9_-]{1,64}$') 'Indiquez -Fiche <nom> (fiche copiée par -Action Fiches).'
    $chemin = Join-Path $dossierFiches ($Fiche + '.json')
    Exiger (Test-Path -LiteralPath $chemin) "Fiche absente : $chemin. Lancez d'abord -Action Fiches."
    return @{ chemin = $chemin; empreinte = (Empreinte-Fichier $chemin); contenu = $json.DeserializeObject([IO.File]::ReadAllText($chemin, [Text.Encoding]::UTF8)) }
}

function Scenario-S1 {
    $liste = Envoyer '{"jsonrpc":"2.0","id":0,"method":"tools/list"}' 'catalogue'
    foreach ($attendu in @(@('creer_lot',$false,$false), @('promouvoir_types',$false,$true), @('lire_elements',$true,$false))) {
        $outils = @($liste['tools'] | Where-Object { $_['name'] -eq $attendu[0] })
        Exiger ($outils.Count -eq 1) "Outil absent : $($attendu[0])"
        Exiger ($outils[0]['annotations']['readOnlyHint'] -eq $attendu[1] -and $outils[0]['annotations']['destructiveHint'] -eq $attendu[2]) "Annotations incorrectes : $($attendu[0])"
    }
    $nom = 'S1-' + $script:session.Replace('-', '')
    $empreinte = Publier-Fiche (Fiche-Synthetique $nom)
    Noter "Fiche synthétique $nom publiée, empreinte $empreinte."
    $essai = Lot $nom $empreinte 'voiles-essai'
    Exiger ($essai['etat'] -eq 'cree' -and [int]$essai['nb_crees'] -eq 5) 'Cinq voiles attendus.'
    Refus (Ecriture 'creer_lot' @{ fiche = $nom; empreinte = $empreinte; lot = 'sols-s1' }) 'EF-11'
    Exiger ((Controler "$nom-voiles-essai") -eq 0) 'Erreur au contrôle du lot d''essai.'
    $rejeu = Succes (Ecriture 'creer_lot' @{ fiche = $nom; empreinte = $empreinte; lot = 'voiles-essai' })
    Exiger ($rejeu['rejeu'] -eq $true -and $rejeu['etat'] -eq 'cree') 'Rejeu vérifié attendu.'
    foreach ($lot in @('voiles-reste', 'joints')) { Lot $nom $empreinte $lot | Out-Null; Exiger ((Controler "$nom-$lot") -eq 0) "Erreur au contrôle de $lot." }
    $sols = Lot $nom $empreinte 'sols-s1'
    Exiger ($sols['etat'] -eq 'cree' -and [int]$sols['nb_crees'] -eq 1) 'Un sol attendu.'
    Exiger ((Controler "$nom-sols-s1") -eq 0) 'Erreur au contrôle du sol.'
    $pages = Lire-Tout 's1-lecture.json'
    $travail = @($pages | ForEach-Object { $_['elements'] } | Where-Object { $_.ContainsKey('type') -and $_['type'] -like 'AI_*' })
    Exiger ($travail.Count -ge 6) 'Éléments au type de travail AI_ attendus (5 voiles, 1 sol).'
    $promotion = Succes (Ecriture 'promouvoir_types' @{ fiche = $nom; empreinte = $empreinte } @('voiles-essai','voiles-reste','joints','sols-s1'))
    Exiger ($promotion['etat'] -eq 'promu') 'Promotion attendue.'
    Noter ("Promotion : types supprimés " + (@($promotion['types_supprimes']) -join ', ') + ' ; conservés ' + (@($promotion['types_conserves']) -join ', '))
    foreach ($lot in @('sols-s1', 'joints', 'voiles-reste', 'voiles-essai')) {
        $r = Succes (Ecriture 'annuler_lot' @{ id_lot = "$nom-$lot" })
        Noter "Annulation $lot : $($r['message'])"
    }
}
function Scenario-S2 {
    $f = Fiche-Reelle
    Refus (Ecriture 'creer_lot' @{ fiche = $Fiche; empreinte = ('0' * 64); lot = 'voiles-essai' }) 'empreinte'
    Exiger ($f.empreinte -ne ('0' * 64)) 'Empreinte réelle nulle.'
}
function Scenario-S3 {
    $f = Fiche-Reelle
    $debut = Get-Date
    foreach ($lot in @('voiles-essai', 'voiles-reste', 'joints', 'cages')) {
        Lot $Fiche $f.empreinte $lot | Out-Null
        $erreurs = Controler "$Fiche-$lot"
        if ($erreurs -gt 0 -and $lot -ne 'cages') { throw "Arrêt : $erreurs erreur(s) au contrôle de $lot ; les lots suivants seraient refusés (EF-11)." }
    }
    foreach ($s in @($f.contenu['sols'])) {
        Lot $Fiche $f.empreinte $s['lot'] | Out-Null
        Controler "$Fiche-$($s['lot'])" | Out-Null
    }
    Noter ("Durée totale S3 : {0:N1} s." -f ((Get-Date) - $debut).TotalSeconds)
    Lire-Tout 'essai_s3.json' | Out-Null
}
function Scenario-S4 {
    $c = Succes (Appeler 'lire_contexte' @{})
    Exiger ($c['document']['titre'] -match '^REFERENCE_RDC(\.rvt)?$') 'Ouvrez REFERENCE_RDC.rvt (lecture seule suffit).'
    Lire-Tout 'reference.json' | Out-Null
    $r = Comparer 'reference.json' 'reference.json' 'rapport-s4.json' @()
    Exiger ([double]$r['exactitude']['taux'] -eq 1.0 -and @($r['inventes']).Count -eq 0) 'La référence comparée à elle-même doit donner 100 % et zéro inventé.'
}
function Scenario-S5 {
    $f = Fiche-Reelle
    foreach ($n in @('reference.json', 'essai_s3.json')) { Exiger (Test-Path -LiteralPath (Join-Path $Sortie $n)) "Fichier absent : $n (scénarios S3 et S4 d'abord)." }
    $r = Comparer 'reference.json' 'essai_s3.json' 'rapport-s5.json' @('--fiche', $f.chemin, '--exclure-petits-sols', $NiveauExclusion, [string]$SurfaceExclusion)
    Noter ("Mesure indicative (fiche de travail, non validée par l'utilisateur) : {0} retrouvés sur {1}, {2} manquants, {3} inventés, {4} exclus." -f $r['exactitude']['retrouves'], $r['exactitude']['total'], @($r['manquants']).Count, @($r['inventes']).Count, @($r['exclus']).Count)
}
function Scenario-S6 {
    $f = Fiche-Reelle
    $r = Ecriture 'creer_lot' @{ fiche = $Fiche; empreinte = $f.empreinte; lot = 'voiles-essai' }
    Exiger ([bool]$r['isError'] -and (Texte $r) -match 'elements_absents') 'Après fermeture sans enregistrer, elements_absents attendu.'
    $lu = $json.DeserializeObject((Texte $r))
    Noter "Rejeu : état $($lu['etat']), $(@($lu['elements_absents']).Count) élément(s) absent(s). Annulez le lot avant de le recréer."
}

function Lancer-Scenario {
    try {
        Exiger ((Nombre-Revit) -eq 1) 'Le scénario exige exactement un processus Revit.'
        Exiger (Test-Path -LiteralPath (Join-Path $DossierLocal 'jeton.txt')) 'Jeton absent : démarrez Revit avec la compilation dʼessai.'
        $script:jeton = [IO.File]::ReadAllText((Join-Path $DossierLocal 'jeton.txt')).Trim()
        Exiger (-not [string]::IsNullOrWhiteSpace($script:jeton)) 'Jeton vide.'
        $reglages = Join-Path $DossierLocal 'reglages.json'
        if (Test-Path -LiteralPath $reglages) { $r = $json.DeserializeObject([IO.File]::ReadAllText($reglages)); if ($r.ContainsKey('port')) { $script:port = [int]$r['port'] } }
        switch ($Scenario) { 'S1' { Scenario-S1 } 'S2' { Scenario-S2 } 'S3' { Scenario-S3 } 'S4' { Scenario-S4 } 'S5' { Scenario-S5 } 'S6' { Scenario-S6 } }
        Noter "TERMINÉ : scénario $Scenario ; contrôles automatiques réussis."
    }
    catch {
        $message = $_.Exception.Message
        if ($script:jeton) { $message = $message.Replace($script:jeton, '[masqué]') }
        Noter ("ÉCHEC : scénario $Scenario : " + $message)
        throw 'Scénario interrompu ; voir rapport.txt et les réponses JSON. Ne renvoyez pas une écriture dont la réponse est incertaine.'
    }
    finally {
        [IO.Directory]::CreateDirectory($Sortie) | Out-Null
        $entete = "`r`n=== Scénario $Scenario — $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===`r`n"
        [IO.File]::AppendAllText((Join-Path $Sortie 'rapport.txt'), $entete + ($script:lignes -join "`r`n") + "`r`n", $utf8)
        $script:jeton = ''
    }
}
switch ($Action) { 'Installer' { Installer }; 'Desinstaller' { Desinstaller }; 'Scenario' { Lancer-Scenario }; 'Reinitialiser' { Reinitialiser }; 'Fiches' { Fiches } }
