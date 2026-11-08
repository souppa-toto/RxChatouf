<#
  Lot 3 — essai de l'add-in Chatouf Revit sur le poste Revit 2026.5.
  Windows PowerShell 5.1. Le jeton n'est jamais affiché ni écrit dans les résultats.

  Actions :
    Installer -Variante net8|net10   copie l'add-in (Revit fermé)
    Desinstaller                     retire l'add-in (Revit fermé)
    ConfigurerChatouf                ajoute le jeton au .env de Chatouf et le serveur « revit » à mcp.json
    Controler                        contrôles automatiques, Revit ouvert sur ESSAI_LOT2.rvt
    Occupe                           essai « Revit occupé », avec une boîte de dialogue ouverte
    Port                             après fermeture de Revit : port libéré ?

  Lancement : powershell -ExecutionPolicy Bypass -File .\poste_lot3.ps1 -Action Controler
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Installer', 'Desinstaller', 'ConfigurerChatouf', 'Controler', 'Occupe', 'Port')]
    [string]$Action,
    [ValidateSet('net8', 'net10')]
    [string]$Variante = 'net8',
    [string]$DossierLocal = (Join-Path $env:LOCALAPPDATA 'ChatoufRevit'),
    [string]$Sortie = '',
    [int]$Lectures = 20
)
if (-not $Sortie) {
    $bureau = [Environment]::GetFolderPath('Desktop')
    if (-not $bureau) { $bureau = Join-Path $env:USERPROFILE 'Desktop' }
    $Sortie = Join-Path $bureau 'Resultats_Lot3'
}

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path
$dossierAddins = Join-Path $env:APPDATA 'Autodesk\Revit\Addins\2026'
$variable = 'CHATOUF_REVIT_JETON'
$utf8SansBom = New-Object System.Text.UTF8Encoding($false)
$script:lignes = New-Object System.Collections.Generic.List[string]
$script:echecs = 0

function Noter([string]$etat, [string]$texte) {
    $ligne = '{0,-8} {1}' -f $etat, $texte
    $script:lignes.Add($ligne)
    if ($etat -eq 'ÉCHEC') { $script:echecs++; Write-Host $ligne -ForegroundColor Red }
    elseif ($etat -eq 'ATTENTION') { Write-Host $ligne -ForegroundColor Yellow }
    elseif ($etat -eq 'OK') { Write-Host $ligne -ForegroundColor Green }
    else { Write-Host $ligne }
}

function Ecrire-Rapport([string]$titre) {
    if (-not (Test-Path $Sortie)) { New-Item -ItemType Directory -Path $Sortie | Out-Null }
    $fichier = Join-Path $Sortie 'rapport.txt'
    $entete = @('', "=== $titre — $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')")
    [IO.File]::AppendAllText($fichier, (($entete + $script:lignes) -join "`r`n") + "`r`n", $utf8SansBom)
    Write-Host ''
    Write-Host "Résultats ajoutés à : $fichier ($script:echecs échec(s))."
}

function Revit-Ouvert { return @(Get-Process -Name 'Revit' -ErrorAction SilentlyContinue).Count -gt 0 }

function Lire-Port {
    $port = 47821
    $chemin = Join-Path $DossierLocal 'reglages.json'
    if (Test-Path $chemin) {
        $r = Get-Content -Raw -Encoding UTF8 $chemin | ConvertFrom-Json
        if ($r.PSObject.Properties.Name -contains 'port') { $port = [int]$r.port }
    }
    return $port
}

function Lire-Jeton {
    $chemin = Join-Path $DossierLocal 'jeton.txt'
    if (-not (Test-Path $chemin)) { return $null }
    return (Get-Content -Raw -Encoding UTF8 $chemin).Trim()
}

function Dossier-Chatouf {
    $actuel = Join-Path $env:APPDATA 'Chatouf'
    $ancien = Join-Path $env:APPDATA 'forge'
    if (-not (Test-Path $actuel) -and (Test-Path $ancien)) { return $ancien }
    return $actuel
}

# ---------- HTTP ----------
Add-Type -AssemblyName System.Net.Http
Add-Type -AssemblyName System.Web.Extensions
$json = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$json.MaxJsonLength = [int]::MaxValue

function Envoyer([int]$port, [string]$jeton, [string]$corps, [string]$methode = 'POST', [string]$origine = $null, [int]$delai = 70) {
    $client = New-Object System.Net.Http.HttpClient
    $client.Timeout = [TimeSpan]::FromSeconds($delai)
    $client.DefaultRequestHeaders.ExpectContinue = $false
    try {
        $requete = New-Object System.Net.Http.HttpRequestMessage((New-Object System.Net.Http.HttpMethod($methode)), "http://127.0.0.1:$port/mcp")
        if ($jeton) { $requete.Headers.TryAddWithoutValidation('Authorization', "Bearer $jeton") | Out-Null }
        if ($origine) { $requete.Headers.TryAddWithoutValidation('Origin', $origine) | Out-Null }
        $requete.Headers.TryAddWithoutValidation('Accept', 'application/json, text/event-stream') | Out-Null
        if ($methode -eq 'POST') { $requete.Content = New-Object System.Net.Http.StringContent($corps, [Text.Encoding]::UTF8, 'application/json') }
        $chrono = [Diagnostics.Stopwatch]::StartNew()
        $reponse = $client.SendAsync($requete).GetAwaiter().GetResult()
        $texte = $reponse.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        $chrono.Stop()
        return [pscustomobject]@{ Statut = [int]$reponse.StatusCode; Texte = $texte; Ms = $chrono.ElapsedMilliseconds; Erreur = $null }
    }
    catch {
        $e = $_.Exception
        while ($e.InnerException) { $e = $e.InnerException }
        return [pscustomobject]@{ Statut = 0; Texte = ''; Ms = 0; Erreur = $e.GetType().Name }
    }
    finally { $client.Dispose() }
}

function Appel-Mcp([int]$port, [string]$jeton, [int]$id, [string]$methode, $parametres) {
    $corps = $json.Serialize(@{ jsonrpc = '2.0'; id = $id; method = $methode; params = $parametres })
    return Envoyer $port $jeton $corps
}

function Lire-Contexte([int]$port, [string]$jeton, [int]$id) {
    $r = Appel-Mcp $port $jeton $id 'tools/call' @{ name = 'lire_contexte'; arguments = @{} }
    $resultat = [pscustomobject]@{ Statut = $r.Statut; Ms = $r.Ms; Erreur = $r.Erreur; Texte = $null; IsError = $null }
    if ($r.Statut -eq 200) {
        try {
            $objet = $json.DeserializeObject($r.Texte)
            $resultat.Texte = [string]$objet['result']['content'][0]['text']
            $resultat.IsError = [bool]$objet['result']['isError']
        }
        catch { $resultat.Erreur = 'réponse illisible' }
    }
    return $resultat
}

function Empreinte([string]$texte) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($sha.ComputeHash($utf8SansBom.GetBytes($texte))) -replace '-', '').Substring(0, 16) }
    finally { $sha.Dispose() }
}

# ---------- Actions ----------
switch ($Action) {

'Installer' {
    if (Revit-Ouvert) { throw 'Fermez Revit avant l''installation.' }
    $source = Join-Path $ici "addin\$Variante"
    if (-not (Test-Path (Join-Path $source 'ChatoufRevit\Chatouf.Revit.Addin.dll'))) { throw "Variante introuvable : $source" }
    if (-not (Test-Path $dossierAddins)) { New-Item -ItemType Directory -Path $dossierAddins | Out-Null }
    $cible = Join-Path $dossierAddins 'ChatoufRevit'
    if (Test-Path $cible) { Remove-Item -Recurse -Force $cible }
    Copy-Item -Recurse (Join-Path $source 'ChatoufRevit') $cible
    Copy-Item (Join-Path $source 'ChatoufRevit.addin') $dossierAddins -Force
    Get-ChildItem -Recurse $cible | Unblock-File
    Unblock-File (Join-Path $dossierAddins 'ChatoufRevit.addin')
    Write-Host "Add-in $Variante installé dans $dossierAddins. Vous pouvez lancer Revit." -ForegroundColor Green
}

'Desinstaller' {
    if (Revit-Ouvert) { throw 'Fermez Revit avant la désinstallation.' }
    $cible = Join-Path $dossierAddins 'ChatoufRevit'
    if (Test-Path $cible) { Remove-Item -Recurse -Force $cible }
    $manifeste = Join-Path $dossierAddins 'ChatoufRevit.addin'
    if (Test-Path $manifeste) { Remove-Item -Force $manifeste }
    Write-Host 'Add-in retiré. Le dossier local (jeton, journal) est conservé.' -ForegroundColor Green
}

'ConfigurerChatouf' {
    $jeton = Lire-Jeton
    if (-not $jeton) { throw "Jeton absent : lancez Revit une fois avec l'add-in installé, puis recommencez." }
    $port = Lire-Port
    $donnees = Dossier-Chatouf
    if (-not (Test-Path $donnees)) { throw "Dossier de Chatouf introuvable ($donnees) : lancez Chatouf une fois, puis recommencez." }

    # .env : ajout ou remplacement de la seule ligne du jeton ; les autres lignes restent telles quelles.
    $env_ = Join-Path $donnees '.env'
    $nouvelle = "$variable=$jeton"
    if (Test-Path $env_) {
        $octets = [IO.File]::ReadAllBytes($env_)
        $bom = $octets.Length -ge 3 -and $octets[0] -eq 0xEF -and $octets[1] -eq 0xBB -and $octets[2] -eq 0xBF
        $texte = [IO.File]::ReadAllText($env_, $utf8SansBom).TrimStart([char]0xFEFF)
        $lignesEnv = @($texte -split "`r?`n")
        $trouve = $false
        for ($i = 0; $i -lt $lignesEnv.Count; $i++) {
            if ($lignesEnv[$i] -match "^\s*$variable\s*=") { $lignesEnv[$i] = $nouvelle; $trouve = $true }
        }
        if (-not $trouve) {
            if ($lignesEnv.Count -gt 0 -and $lignesEnv[-1] -eq '') { $lignesEnv[-1] = $nouvelle; $lignesEnv += '' }
            else { $lignesEnv += $nouvelle; $lignesEnv += '' }
        }
        $encodage = if ($bom) { New-Object System.Text.UTF8Encoding($true) } else { $utf8SansBom }
        [IO.File]::WriteAllText($env_, ($lignesEnv -join "`r`n"), $encodage)
        Write-Host "Jeton $(if ($trouve) { 'remplacé' } else { 'ajouté' }) dans $env_ (valeur non affichée)." -ForegroundColor Green
    }
    else {
        [IO.File]::WriteAllText($env_, "$nouvelle`r`n", $utf8SansBom)
        Write-Host "Fichier $env_ créé avec le jeton (valeur non affichée)." -ForegroundColor Green
    }

    # mcp.json : création, ou ajout du seul serveur « revit » avec copie de sauvegarde.
    $dossierMcp = Join-Path $env:USERPROFILE '.forge'
    $mcp = Join-Path $dossierMcp 'mcp.json'
    $serveur = @{ url = "http://127.0.0.1:$port/mcp"; bearer_token_env_var = $variable }
    if (-not (Test-Path $mcp)) {
        if (-not (Test-Path $dossierMcp)) { New-Item -ItemType Directory -Path $dossierMcp | Out-Null }
        [IO.File]::WriteAllText($mcp, $json.Serialize(@{ mcpServers = @{ revit = $serveur } }), $utf8SansBom)
        Write-Host "Fichier $mcp créé avec le serveur « revit »." -ForegroundColor Green
    }
    else {
        $texte = [IO.File]::ReadAllText($mcp, $utf8SansBom).TrimStart([char]0xFEFF)
        $config = if ($texte.Trim()) { $json.DeserializeObject($texte) } else { @{} }
        if (-not $config.ContainsKey('mcpServers')) { $config['mcpServers'] = @{} }
        $sauvegarde = "$mcp.avant-lot3-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item $mcp $sauvegarde
        $config['mcpServers']['revit'] = $serveur
        [IO.File]::WriteAllText($mcp, $json.Serialize($config), $utf8SansBom)
        Write-Host "Serveur « revit » écrit dans $mcp ; copie de l'ancien fichier : $sauvegarde" -ForegroundColor Green
    }
    if (@(Get-Process -Name 'Chatouf' -ErrorAction SilentlyContinue).Count -gt 0) {
        Write-Host 'Chatouf est ouvert : quittez-le complètement puis relancez-le pour charger le jeton.' -ForegroundColor Yellow
    }
}

'Controler' {
    $port = Lire-Port
    Noter 'INFO' "Port attendu : $port ; sortie : $Sortie"
    if (-not (Test-Path $Sortie)) { New-Item -ItemType Directory -Path $Sortie | Out-Null }

    # 1. Revit et installation
    $revit = @(Get-Process -Name 'Revit' -ErrorAction SilentlyContinue)
    if ($revit.Count -gt 0) {
        $version = try { $revit[0].MainModule.FileVersionInfo.ProductVersion } catch { 'illisible' }
        Noter 'OK' "Revit ouvert ($($revit.Count) instance(s)), version de fichier : $version"
    }
    else { Noter 'ÉCHEC' 'Revit n''est pas ouvert.' }
    $deps = Join-Path $dossierAddins 'ChatoufRevit\Chatouf.Revit.Addin.deps.json'
    if ((Test-Path (Join-Path $dossierAddins 'ChatoufRevit.addin')) -and (Test-Path $deps)) {
        $cible = if ((Get-Content -Raw $deps) -match 'Version=v(\d+\.\d+)') { $Matches[1] } else { 'inconnue' }
        Noter 'OK' "Add-in installé, cible .NET $cible"
    }
    else { Noter 'ATTENTION' "Add-in absent de $dossierAddins" }

    # 2. Dossier local
    $jeton = Lire-Jeton
    if ($jeton) { Noter 'OK' "Jeton présent ($($jeton.Length) caractères, valeur non affichée)" }
    else { Noter 'ÉCHEC' "Jeton absent de $DossierLocal : l'add-in n'a pas démarré." }
    $journal = Join-Path $DossierLocal 'journal.log'
    if (Test-Path $journal) {
        $contenu = Get-Content -Raw -Encoding UTF8 $journal
        if ($jeton -and $contenu -and $contenu.Contains($jeton)) { Noter 'ÉCHEC' 'Le journal contient le jeton : non copié.' }
        else {
            Copy-Item $journal (Join-Path $Sortie 'journal.log') -Force
            Noter 'OK' 'Journal sans jeton, copié dans la sortie.'
        }
    }
    else { Noter 'INFO' 'Aucun journal local (normal si rien ne s''est mal passé).' }

    # 3. Écoute réseau
    $ecoutes = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
    if ($ecoutes.Count -eq 0) { Noter 'ÉCHEC' "Aucune écoute sur le port $port." }
    else {
        $adresses = ($ecoutes | ForEach-Object { $_.LocalAddress } | Sort-Object -Unique) -join ', '
        $processus = ($ecoutes | ForEach-Object { (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName } | Sort-Object -Unique) -join ', '
        if ($adresses -eq '127.0.0.1') { Noter 'OK' "Écoute sur 127.0.0.1 seulement, processus : $processus" }
        else { Noter 'ÉCHEC' "Écoute sur : $adresses (processus : $processus)" }
    }

    if ($jeton -and $ecoutes.Count -gt 0) {
        # 4. Refus
        $init = $json.Serialize(@{ jsonrpc = '2.0'; id = 1; method = 'initialize'; params = @{ protocolVersion = '2025-06-18'; capabilities = @{}; clientInfo = @{ name = 'controle-lot3'; version = '1' } } })
        $r = Envoyer $port $null $init
        if ($r.Statut -eq 401) { Noter 'OK' 'Sans jeton : refus 401' } else { Noter 'ÉCHEC' "Sans jeton : statut $($r.Statut) $($r.Erreur)" }
        $faux = [Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 } | ForEach-Object { [byte]$_ }))
        $r = Envoyer $port $faux $init
        if ($r.Statut -eq 401) { Noter 'OK' 'Mauvais jeton : refus 401' } else { Noter 'ÉCHEC' "Mauvais jeton : statut $($r.Statut) $($r.Erreur)" }
        $r = Envoyer $port $jeton $init 'POST' 'http://exemple.invalid'
        if ($r.Statut -eq 403) { Noter 'OK' 'Origine extérieure : refus 403' } else { Noter 'ÉCHEC' "Origine extérieure : statut $($r.Statut) $($r.Erreur)" }

        # 5. MCP
        $r = Envoyer $port $jeton $init
        if ($r.Statut -eq 200) {
            $info = $json.DeserializeObject($r.Texte)['result']
            Noter 'OK' "initialize : protocole $($info['protocolVersion']), serveur $($info['serverInfo']['name']) $($info['serverInfo']['version'])"
        }
        else { Noter 'ÉCHEC' "initialize : statut $($r.Statut) $($r.Erreur)" }
        $r = Appel-Mcp $port $jeton 2 'tools/list' @{}
        if ($r.Statut -eq 200) {
            $outils = @($json.DeserializeObject($r.Texte)['result']['tools'] | ForEach-Object { $_['name'] })
            if ($outils.Count -eq 1 -and $outils[0] -eq 'lire_contexte') { Noter 'OK' 'tools/list : lire_contexte seulement' }
            else { Noter 'ÉCHEC' "tools/list : $($outils -join ', ')" }
        }
        else { Noter 'ÉCHEC' "tools/list : statut $($r.Statut) $($r.Erreur)" }

        # 6. Première lecture, conservée
        $premiere = Lire-Contexte $port $jeton 3
        if ($premiere.Texte) {
            [IO.File]::WriteAllText((Join-Path $Sortie 'lire_contexte.json'), $premiere.Texte, $utf8SansBom)
            $etat = if ($premiere.IsError) { 'ATTENTION' } else { 'OK' }
            Noter $etat "lire_contexte : isError=$($premiere.IsError), $($premiere.Texte.Length) caractères, $($premiere.Ms) ms ; enregistré dans lire_contexte.json"
        }
        else { Noter 'ÉCHEC' "lire_contexte : statut $($premiere.Statut) $($premiere.Erreur)" }

        # 7. Lectures successives : durée, erreurs, contenu identique
        if ($premiere.Texte) {
            $reference = Empreinte $premiere.Texte
            $durees = @(); $erreurs = 0; $differents = 0
            for ($i = 1; $i -le $Lectures; $i++) {
                $l = Lire-Contexte $port $jeton (10 + $i)
                if (-not $l.Texte) { $erreurs++; continue }
                $durees += $l.Ms
                if ((Empreinte $l.Texte) -ne $reference) { $differents++ }
            }
            $mesure = if ($durees.Count) { $durees | Measure-Object -Minimum -Maximum -Average } else { $null }
            $texteDurees = if ($mesure) { 'durées {0}–{1} ms, moyenne {2:N0} ms' -f $mesure.Minimum, $mesure.Maximum, $mesure.Average } else { 'aucune durée' }
            if ($erreurs -eq 0 -and $differents -eq 0) { Noter 'OK' "$Lectures lectures sans erreur, contenu identique ; $texteDurees" }
            else { Noter 'ÉCHEC' "$Lectures lectures : $erreurs en erreur, $differents différentes ; $texteDurees" }
        }
    }

    # 8. Réglage de Chatouf (aucune valeur affichée)
    $env_ = Join-Path (Dossier-Chatouf) '.env'
    if (Test-Path $env_) {
        $ligne = @(Get-Content -Encoding UTF8 $env_ | Where-Object { $_ -match "^\s*$variable\s*=" }) | Select-Object -Last 1
        if (-not $ligne) { Noter 'ÉCHEC' "Chatouf : $variable absent de son .env" }
        elseif ($jeton -and ($ligne -replace "^\s*$variable\s*=\s*", '').Trim().Trim('"') -eq $jeton) { Noter 'OK' "Chatouf : $variable présent et identique au jeton local" }
        else { Noter 'ÉCHEC' "Chatouf : $variable présent mais différent du jeton local" }
    }
    else { Noter 'ÉCHEC' "Chatouf : fichier .env introuvable ($env_)" }
    $mcp = Join-Path $env:USERPROFILE '.forge\mcp.json'
    if (Test-Path $mcp) {
        try {
            $config = $json.DeserializeObject([IO.File]::ReadAllText($mcp, $utf8SansBom).TrimStart([char]0xFEFF))
            $revitMcp = $config['mcpServers']['revit']
            if ($revitMcp -and $revitMcp['url'] -eq "http://127.0.0.1:$port/mcp" -and $revitMcp['bearer_token_env_var'] -eq $variable) { Noter 'OK' 'Chatouf : serveur « revit » correct dans mcp.json' }
            else { Noter 'ÉCHEC' 'Chatouf : serveur « revit » absent ou différent dans mcp.json' }
        }
        catch { Noter 'ÉCHEC' 'Chatouf : mcp.json illisible' }
    }
    else { Noter 'ÉCHEC' "Chatouf : $mcp introuvable" }

    Ecrire-Rapport 'Controler'
}

'Occupe' {
    $port = Lire-Port
    $jeton = Lire-Jeton
    if (-not $jeton) { throw 'Jeton absent.' }
    Write-Host ''
    Write-Host 'Dans Revit, ouvrez une boîte de dialogue et laissez-la ouverte' -ForegroundColor Cyan
    Write-Host '(par exemple Gérer > Unités du projet). Puis appuyez sur Entrée ici.' -ForegroundColor Cyan
    [void](Read-Host)
    Write-Host 'Lecture en cours : réponse attendue en 30 secondes environ...'
    $l = Lire-Contexte $port $jeton 100
    if ($l.Texte -and $l.IsError -and $l.Texte.Contains('Revit occupé')) { Noter 'OK' "Boîte ouverte : « Revit occupé » en $($l.Ms) ms" }
    elseif ($l.Texte -and -not $l.IsError) { Noter 'ATTENTION' "Boîte ouverte : lecture réussie en $($l.Ms) ms (la boîte n'a pas bloqué Revit)" }
    else { Noter 'ÉCHEC' "Boîte ouverte : statut $($l.Statut) $($l.Erreur) en $($l.Ms) ms" }
    Write-Host ''
    Write-Host 'Fermez la boîte de dialogue (Annuler), puis appuyez sur Entrée.' -ForegroundColor Cyan
    [void](Read-Host)
    $l = Lire-Contexte $port $jeton 101
    if ($l.Texte -and -not $l.IsError) { Noter 'OK' "Après fermeture : lecture réussie en $($l.Ms) ms" }
    else { Noter 'ÉCHEC' "Après fermeture : statut $($l.Statut) $($l.Erreur) isError=$($l.IsError)" }
    Ecrire-Rapport 'Occupe'
}

'Port' {
    $port = Lire-Port
    if (Revit-Ouvert) { Noter 'ATTENTION' 'Revit est encore ouvert : fermez-le, puis relancez cette action.' }
    $ecoutes = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
    if ($ecoutes.Count -eq 0) { Noter 'OK' "Port $port libéré" } else { Noter 'ÉCHEC' "Port $port encore à l'écoute" }
    $restants = @(Get-Process -Name 'Revit' -ErrorAction SilentlyContinue).Count
    if ($restants -eq 0) { Noter 'OK' 'Aucun processus Revit restant' } else { Noter 'ATTENTION' "$restants processus Revit encore présent(s)" }
    Ecrire-Rapport 'Port'
}
}
