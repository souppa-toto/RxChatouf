#requires -Version 5.1
[CmdletBinding()]
param(
 [ValidateSet('Preparer','Lancer','Etat')][string]$Action = 'Etat',
 [string]$Racine = '',
 [string]$Coffre = '',
 [string]$Chatouf = "$env:LOCALAPPDATA\Programs\Chatouf\Chatouf.exe",
 [string]$DossierJeton = "$env:LOCALAPPDATA\ChatoufRevit"
)
$ErrorActionPreference = 'Stop'
$variablesGit = @('GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CEILING_DIRECTORIES')
$dossierScript = $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($dossierScript) -and $MyInvocation.MyCommand.Path) {
 $dossierScript = Split-Path -Parent $MyInvocation.MyCommand.Path
}
if ([string]::IsNullOrWhiteSpace($dossierScript)) { throw 'Impossible de déterminer le dossier du script ; aucun dossier créé.' }
$depot = [IO.Path]::GetFullPath((Join-Path $dossierScript '..\..\..'))
if (!(Test-Path -LiteralPath $depot -PathType Container) -or
    !(Test-Path -LiteralPath (Join-Path $depot 'tests\revit_addin') -PathType Container)) {
 throw 'Racine du dépôt invalide : dossier tests\revit_addin absent ; aucun dossier créé.'
}
if ([string]::IsNullOrWhiteSpace($Racine)) { $Racine = Join-Path $depot 'sorties\lot5b-chatouf' }
if ([string]::IsNullOrWhiteSpace($Coffre)) { $Coffre = Join-Path (Split-Path -Parent $depot) 'Coffre BIM' }
$Racine = [IO.Path]::GetFullPath($Racine)
$Coffre = [IO.Path]::GetFullPath($Coffre)
$donnees = Join-Path $Racine 'donnees'
$espace = Join-Path $Racine 'espace'
$mcp = Join-Path $espace '.forge\mcp.json'
$jeton = Join-Path $DossierJeton 'jeton.txt'
function Consignes {
 Write-Output "Réglages, clés d'API : saisir la clé du fournisseur Eiffage dans ce Chatouf d'essai (elle est stockée chiffrée dans $donnees\api-keys.json, à supprimer après l'essai)."
 Write-Output 'Mesure du déclenchement : commencer le message par $skill-creator, sinon skill_trigger_eval n''est pas proposé.'
 Write-Output 'Ouvrir un nouveau fil pour chaque mesure (budget par fil).'
 Write-Output "Ouvrir $espace en mode local (pas worktree)."
 Write-Output "Écran Skills, champ « Ajouter un dossier de skills » : $Coffre\skills puis Ajouter."
 Write-Output 'Ne jamais cliquer sur « Toujours autoriser ». Vérifier que vos fils habituels sont absents.'
 Write-Output 'Le .env habituel et ~/.forge/mcp.json restent lus ; les valeurs du .env priment sur les variables transmises.'
}
function VerifierChemins {
 foreach ($target in @($Racine,$donnees,$espace,(Split-Path $mcp),$mcp,(Join-Path $espace '.git'))) {
  $cursor = $target
  while ($cursor) {
   if (Test-Path -LiteralPath $cursor) {
    if ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Lien ou jonction refusé.' }
   }
   $cursor = Split-Path $cursor -Parent
  }
 }
}
function VerifierDepotGit {
 $dossierGit = Join-Path $espace '.git'
 if (!(Test-Path -LiteralPath $dossierGit -PathType Container)) { throw 'Dépôt Git invalide : espace\.git doit être un dossier, pas un fichier gitdir.' }
 if ((Get-Item -LiteralPath $dossierGit -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Lien ou jonction refusé pour espace\.git.' }
}
function VerifierConfig {
 $c = Get-Content -LiteralPath $mcp -Raw -Encoding UTF8 | ConvertFrom-Json
 $s = $c.mcpServers.'chatouf-revit'
 if ($s.url -ne 'http://127.0.0.1:47821/mcp' -or $s.bearer_token_env_var -ne 'CHATOUF_REVIT_JETON' -or $s.default_tools_approval_mode -ne 'writes' -or $s.PSObject.Properties['tools']) { throw 'Configuration MCP incompatible ; fichier conservé.' }
}
if ($Action -eq 'Etat') {
 Write-Output "Processus Chatouf : $(@(Get-Process -Name Chatouf -ErrorAction SilentlyContinue).Count)"
 foreach ($item in @(@('Données',$donnees),@('MCP',$mcp),@('Coffre',$Coffre),@('Jeton',$jeton))) {
  Write-Output ("{0} : {1}" -f $item[0], $(if (Test-Path -LiteralPath $item[1]) {'présent'} else {'absent'}))
 }
 foreach ($nom in 'bim-commun','bim-voiles','bim-sols') {
  Write-Output ("Skill {0} : {1}" -f $nom, $(if (Test-Path -LiteralPath (Join-Path $Coffre "skills\$nom\SKILL.md") -PathType Leaf) {'présent'} else {'absent'}))
 }
 return
}
if (@(Get-Process -Name Chatouf -ErrorAction SilentlyContinue).Count) { throw 'Fermer tous les processus Chatouf.' }
VerifierChemins
if ($Action -eq 'Preparer') {
 if (Test-Path -LiteralPath (Join-Path $espace '.git')) { VerifierDepotGit }
 if (Test-Path -LiteralPath $mcp) { Write-Output "Fichier existant conservé : $mcp"; VerifierConfig }
 New-Item -ItemType Directory -Path $donnees,(Split-Path $mcp) -Force | Out-Null
 if (!(Test-Path -LiteralPath $mcp)) {
  [IO.File]::WriteAllText($mcp,'{"mcpServers":{"chatouf-revit":{"url":"http://127.0.0.1:47821/mcp","bearer_token_env_var":"CHATOUF_REVIT_JETON","default_tools_approval_mode":"writes"}}}',(New-Object Text.UTF8Encoding($false)))
 }
 if (!(Test-Path -LiteralPath (Join-Path $espace '.git'))) {
  $gitInfo = New-Object Diagnostics.ProcessStartInfo
  $gitInfo.FileName = (Get-Command git -CommandType Application -ErrorAction Stop).Source
  $gitInfo.WorkingDirectory = $espace
  $gitInfo.Arguments = 'init --quiet'
  $gitInfo.UseShellExecute = $false
  foreach ($nom in $variablesGit) {
   $gitInfo.EnvironmentVariables.Remove($nom)
  }
  $gitProcess = [Diagnostics.Process]::Start($gitInfo)
  try {
   $gitProcess.WaitForExit()
   if ($gitProcess.ExitCode -ne 0) { throw 'Initialisation Git impossible.' }
  } finally { $gitProcess.Dispose() }
 }
 VerifierDepotGit
 # Aucun commit nécessaire en mode local.
 Consignes
 return
}
if (Test-Path -LiteralPath (Join-Path $espace '.git')) { VerifierDepotGit }
if (!(Test-Path -LiteralPath $Chatouf -PathType Leaf)) { throw 'Exécutable Chatouf absent.' }
if (!(Test-Path -LiteralPath $Coffre -PathType Container)) { throw 'Coffre absent.' }
if (!(Test-Path -LiteralPath $donnees -PathType Container) -or !(Test-Path -LiteralPath $mcp -PathType Leaf) -or !(Test-Path -LiteralPath (Join-Path $espace '.git'))) { throw 'Exécuter Preparer avant Lancer.' }
VerifierDepotGit
VerifierConfig
if (!(Test-Path -LiteralPath $jeton -PathType Leaf)) { throw 'Jeton absent.' }
$info = New-Object Diagnostics.ProcessStartInfo
try {
 $secret = [IO.File]::ReadAllText($jeton).Trim()
 if (!$secret -or $secret -match '[\r\n]') { throw 'Jeton invalide.' }
 $info.FileName = [IO.Path]::GetFullPath($Chatouf)
 $info.WorkingDirectory = $espace
 $info.UseShellExecute = $false
 foreach ($nom in $variablesGit) { $info.EnvironmentVariables.Remove($nom) }
 $info.EnvironmentVariables['FORGE_DATA_DIR'] = $donnees
 $info.EnvironmentVariables['CHATOUF_REVIT_JETON'] = $secret
 $process = [Diagnostics.Process]::Start($info)
 $process.Dispose()
} catch { throw 'Lancement impossible (jeton illisible/invalide ou création du processus).' }
finally { $secret = $null; $info.EnvironmentVariables.Remove('CHATOUF_REVIT_JETON') }
Consignes
