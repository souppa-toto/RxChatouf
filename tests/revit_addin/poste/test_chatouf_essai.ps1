#requires -Version 5.1
param([switch]$CheminsSeulement, [switch]$SecuriteSeulement)
$ErrorActionPreference = 'Stop'
if (@(Microsoft.PowerShell.Management\Get-Process -Name Chatouf -ErrorAction SilentlyContinue).Count) { throw 'Fermer tous les processus Chatouf avant les tests.' }
$scriptTeste = Join-Path $PSScriptRoot 'chatouf_essai.ps1'
function Assert($condition,$message) { if (!$condition) { throw $message } }
foreach ($file in $scriptTeste,$PSCommandPath) {
 $bytes = [IO.File]::ReadAllBytes($file)
 Assert ($bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191) 'BOM absent'
 $tokens = $null; $errorsSyntax = $null
 $null = [Management.Automation.Language.Parser]::ParseFile($file,[ref]$tokens,[ref]$errorsSyntax)
 Assert (!$errorsSyntax) 'Syntaxe invalide'
}
Assert ($PSVersionTable.PSVersion.Major -eq 5 -and $PSVersionTable.PSVersion.Minor -eq 1) 'Exécuter sous Windows PowerShell 5.1'
$temp = Join-Path ([IO.Path]::GetTempPath()) ('chatouf-test-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $temp | Out-Null
$temoinGit = Join-Path $temp 'git-externe'
$objetsGit = Join-Path $temp 'objets-externes'
$racineGit = Join-Path $temp 'git-isole'
New-Item -ItemType Directory -Path $temoinGit,$objetsGit | Out-Null
$gitDirAvant = $env:GIT_DIR
$gitObjetsAvant = $env:GIT_OBJECT_DIRECTORY
try {
 $env:GIT_DIR = $temoinGit
 $env:GIT_OBJECT_DIRECTORY = $objetsGit
 $null = & $scriptTeste -Action Preparer -Racine $racineGit
 Assert (Test-Path -LiteralPath (Join-Path $racineGit 'espace\.git') -PathType Container) 'Git local absent'
 Assert (@(Get-ChildItem -LiteralPath $temoinGit,$objetsGit -Force).Count -eq 0) 'Écriture Git externe'
 Assert ($env:GIT_DIR -eq $temoinGit -and $env:GIT_OBJECT_DIRECTORY -eq $objetsGit) 'Environnement appelant modifié'
} finally {
 $env:GIT_DIR = $gitDirAvant
 $env:GIT_OBJECT_DIRECTORY = $gitObjetsAvant
}
Assert ($env:GIT_DIR -eq $gitDirAvant -and $env:GIT_OBJECT_DIRECTORY -eq $gitObjetsAvant) 'Variables Git non restaurées'
$exeSecurite = Join-Path $temp 'faux-securite.exe'
$marqueurSecurite = Join-Path $temp 'demarre.txt'
Add-Type -OutputAssembly $exeSecurite -OutputType ConsoleApplication -TypeDefinition 'public class FauxSecurite { public static void Main() { System.IO.File.WriteAllText(System.IO.Path.Combine(System.AppDomain.CurrentDomain.BaseDirectory,"demarre.txt"),"demarre"); } }'
foreach ($cas in 'donnees','racine') {
 $racineCas = Join-Path $temp ('jonction-' + $cas)
 $cibleCas = Join-Path $temp ('temoin-' + $cas)
 New-Item -ItemType Directory -Path $cibleCas | Out-Null
 $temoinCas = Join-Path $cibleCas 'temoin.txt'
 [IO.File]::WriteAllText($temoinCas,'inchangé')
 $hashCas = (Get-FileHash -LiteralPath $temoinCas).Hash
 $dateCas = (Get-Item -LiteralPath $temoinCas).LastWriteTimeUtc
 $null = & $scriptTeste -Action Preparer -Racine $racineCas
 $lienCas = if ($cas -eq 'racine') { $racineCas } else { Join-Path $racineCas 'donnees' }
 $sauvegardeCas = $lienCas + '-original'
 foreach ($chemin in $lienCas,$sauvegardeCas) {
  Assert ([IO.Path]::GetFullPath($chemin).StartsWith([IO.Path]::GetFullPath($temp) + '\', [StringComparison]::OrdinalIgnoreCase)) 'Déplacement hors temporaire refusé'
 }
 Move-Item -LiteralPath $lienCas -Destination $sauvegardeCas
 try {
  New-Item -ItemType Junction -Path $lienCas -Target $cibleCas | Out-Null
  foreach ($actionTest in 'Lancer','Preparer') {
   $refusJonction = $false
   try { $null = & $scriptTeste -Action $actionTest -Racine $racineCas -Chatouf $exeSecurite }
   catch { $refusJonction = $_.Exception.Message -match 'Lien ou jonction refusé' }
   Assert $refusJonction "Jonction $cas acceptée par $actionTest"
  }
  Assert (!(Test-Path -LiteralPath $marqueurSecurite)) 'Exécutable factice démarré'
  Assert (@(Get-ChildItem -LiteralPath $cibleCas -Force).Count -eq 1) 'Dossier témoin modifié'
  Assert ((Get-FileHash -LiteralPath $temoinCas).Hash -eq $hashCas -and (Get-Item -LiteralPath $temoinCas).LastWriteTimeUtc -eq $dateCas) 'Fichier témoin modifié'
 } finally {
  # Supprimer uniquement la jonction, sans récursion ni suivi de sa cible.
  if (Test-Path -LiteralPath $lienCas) {
   Assert ([IO.Path]::GetFullPath($lienCas).StartsWith([IO.Path]::GetFullPath($temp) + '\', [StringComparison]::OrdinalIgnoreCase)) 'Suppression hors temporaire refusée'
   Assert (((Get-Item -LiteralPath $lienCas -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) 'Suppression réservée à la jonction'
   [IO.Directory]::Delete($lienCas)
  }
  Move-Item -LiteralPath $sauvegardeCas -Destination $lienCas
 }
}
function EmpreinteDepot($dossier) {
 @(Get-ChildItem -LiteralPath $dossier -Recurse -Force | Sort-Object FullName | ForEach-Object {
  if ($_.PSIsContainer) { $_.FullName }
  else { $_.FullName + ':' + (Get-FileHash -LiteralPath $_.FullName).Hash + ':' + $_.LastWriteTimeUtc.Ticks }
 }) -join "`n"
}
foreach ($formeGit in 'jonction','fichier') {
 $racineCas = Join-Path $temp ('git-' + $formeGit)
 $racineTemoin = Join-Path $temp ('depot-temoin-' + $formeGit)
 $null = & $scriptTeste -Action Preparer -Racine $racineCas
 $null = & $scriptTeste -Action Preparer -Racine $racineTemoin
 $gitCas = Join-Path $racineCas 'espace\.git'
 $gitTemoin = Join-Path $racineTemoin 'espace\.git'
 $gitSauvegarde = $gitCas + '-original'
 foreach ($chemin in $gitCas,$gitSauvegarde) {
  Assert ([IO.Path]::GetFullPath($chemin).StartsWith([IO.Path]::GetFullPath($temp) + '\', [StringComparison]::OrdinalIgnoreCase)) 'Chemin Git hors temporaire refusé'
 }
 $avantTemoin = EmpreinteDepot $racineTemoin
 Move-Item -LiteralPath $gitCas -Destination $gitSauvegarde
 try {
  if ($formeGit -eq 'jonction') { New-Item -ItemType Junction -Path $gitCas -Target $gitTemoin | Out-Null }
  else { [IO.File]::WriteAllText($gitCas, "gitdir: $gitTemoin`n") }
  foreach ($actionTest in 'Preparer','Lancer') {
   $refusGit = $false
   try { $null = & $scriptTeste -Action $actionTest -Racine $racineCas -Chatouf $exeSecurite }
   catch {
    $motifGit = if ($formeGit -eq 'jonction') { 'Lien ou jonction refusé' } else { 'espace\\.git doit être un dossier' }
    $refusGit = $_.Exception.Message -match $motifGit
   }
   Assert $refusGit "Git $formeGit accepté par $actionTest"
   Assert (!(Test-Path -LiteralPath $marqueurSecurite)) 'Exécutable factice démarré'
   Assert ((EmpreinteDepot $racineTemoin) -eq $avantTemoin) 'Dépôt témoin modifié'
  }
 } finally {
  Assert ([IO.Path]::GetFullPath($gitCas).StartsWith([IO.Path]::GetFullPath($temp) + '\', [StringComparison]::OrdinalIgnoreCase)) 'Suppression hors temporaire refusée'
  if ($formeGit -eq 'jonction') {
   if (Test-Path -LiteralPath $gitCas) {
    Assert (((Get-Item -LiteralPath $gitCas -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) 'Jonction attendue'
    [IO.Directory]::Delete($gitCas)
   }
  } elseif (Test-Path -LiteralPath $gitCas -PathType Leaf) { Remove-Item -LiteralPath $gitCas }
  Move-Item -LiteralPath $gitSauvegarde -Destination $gitCas
 }
}
Write-Output 'Réussite : environnement Git isolé, jonctions refusées, .git en jonction ou fichier refusé sans modifier le dépôt témoin.'
if ($SecuriteSeulement) { Write-Output "Dossiers factices conservés sous : $temp"; return }
# Processus PowerShell distinct : valeurs par défaut avec -File, sans Racine/Coffre.
$depot = Join-Path $temp 'depot'
$poste = Join-Path $depot 'tests\revit_addin\poste'
$coffreDefaut = Join-Path $temp 'Coffre BIM'
New-Item -ItemType Directory -Path $poste,$coffreDefaut | Out-Null
$copie = Join-Path $poste 'chatouf_essai.ps1'
Copy-Item -LiteralPath $scriptTeste -Destination $copie
$avantChemins = @(Get-ChildItem -LiteralPath $temp -Recurse -Force | ForEach-Object FullName)
$racineDefaut = Join-Path $depot 'sorties\lot5b-chatouf'
Push-Location $temp
try {
 $sortie = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $copie -Action Preparer 2>&1
 Assert ($LASTEXITCODE -eq 0) "Preparer avec chemins par défaut a échoué : $sortie"
 $donneesAttendues = Join-Path $racineDefaut 'donnees'
 Assert ($sortie -contains "Réglages, clés d'API : saisir la clé du fournisseur Eiffage dans ce Chatouf d'essai (elle est stockée chiffrée dans $donneesAttendues\api-keys.json, à supprimer après l'essai).") 'Consigne clé Eiffage ou chemin des données absent'
 Assert ($sortie -contains 'Mesure du déclenchement : commencer le message par $skill-creator, sinon skill_trigger_eval n''est pas proposé.') 'Consigne skill-creator absente'
 Assert ($sortie -contains 'Ouvrir un nouveau fil pour chaque mesure (budget par fil).') 'Consigne budget par fil absente'
 foreach ($relatif in 'donnees','espace','.') {
  Assert (Test-Path -LiteralPath (Join-Path $racineDefaut $relatif) -PathType Container) "Dossier attendu absent : $relatif"
 }
 Assert (Test-Path -LiteralPath (Join-Path $racineDefaut 'espace\.forge\mcp.json') -PathType Leaf) 'MCP par défaut absent'
 $nouveaux = @(Get-ChildItem -LiteralPath $temp -Recurse -Force | Where-Object { $_.FullName -notin $avantChemins })
 foreach ($item in $nouveaux) {
  Assert ($item.FullName -eq (Join-Path $depot 'sorties') -or $item.FullName -eq $racineDefaut -or $item.FullName.StartsWith($racineDefaut + '\', [StringComparison]::OrdinalIgnoreCase)) "Création inattendue : $($item.FullName)"
 }
 $sortie = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $copie -Action Etat 2>&1
 Assert ($LASTEXITCODE -eq 0) 'Etat avec chemins par défaut a échoué'
 Assert (($sortie -join "`n") -match '(?m)^Coffre : présent\s*$') 'Coffre par défaut non reconnu'
 # Une copie hors de la structure attendue doit échouer avant toute création.
 $invalide = Join-Path $temp 'invalide\a\b\c'
 New-Item -ItemType Directory -Path $invalide -Force | Out-Null
 $copieInvalide = Join-Path $invalide 'chatouf_essai.ps1'
 Copy-Item -LiteralPath $scriptTeste -Destination $copieInvalide
 $avantInvalide = @(Get-ChildItem -LiteralPath $temp -Recurse -Force | ForEach-Object FullName) -join "`n"
 $preferenceAvant = $ErrorActionPreference
 try {
  $ErrorActionPreference = 'Continue'
  $sortie = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $copieInvalide -Action Preparer 2>&1
 } finally { $ErrorActionPreference = $preferenceAvant }
 Assert ($LASTEXITCODE -ne 0) 'Dépôt invalide accepté'
 Assert (($sortie -join "`n") -match 'Racine du dépôt invalide') 'Message de garde absent'
 Assert ((@(Get-ChildItem -LiteralPath $temp -Recurse -Force | ForEach-Object FullName) -join "`n") -eq $avantInvalide) 'Création malgré dépôt invalide'
} finally { Pop-Location }
Write-Output 'Réussite : chemins par défaut via -File, créations confinées au dépôt factice, coffre reconnu, garde sans création.'
if ($CheminsSeulement) { Write-Output "Dossiers factices conservés sous : $temp"; return }
# Mock lexical : aucun processus Chatouf réel n'est lancé ni arrêté.
function Get-Process { param($Name,$ErrorAction) if ($simulation.Active) { [pscustomobject]@{Id=123;ProcessName='Chatouf'} } }
$simulation = @{Active=$false}
$p = @{Racine=(Join-Path $temp 'essai'); Coffre=(Join-Path $temp 'coffre'); Chatouf=(Join-Path $temp 'faux.exe'); DossierJeton=(Join-Path $temp 'jetons')}
New-Item -ItemType Directory -Path $p.Coffre,$p.DossierJeton | Out-Null
$fake = @'
using System;
using System.IO;
public class FauxChatouf {
 public static void Main() {
  File.WriteAllLines(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"recu.txt"), new [] {
   Environment.GetEnvironmentVariable("FORGE_DATA_DIR"),
   Environment.GetEnvironmentVariable("CHATOUF_REVIT_JETON") });
  var noms = new [] { "GIT_DIR", "GIT_WORK_TREE", "GIT_OBJECT_DIRECTORY", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CEILING_DIRECTORIES" };
  var presentes = new System.Collections.Generic.List<string>();
  foreach (var nom in noms) {
   if (Environment.GetEnvironmentVariables().Contains(nom)) presentes.Add(nom);
  }
  File.WriteAllLines(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"git-recu.txt"), presentes);
 }
}
'@
Add-Type -TypeDefinition $fake -OutputAssembly $p.Chatouf -OutputType ConsoleApplication
$script:journal = ''
function Refus($argsTest,$motif) {
 $refuse = $false
 try { $script:journal += (& $scriptTeste -Action Lancer @argsTest *>&1 | Out-String) }
 catch { $refuse = $_.Exception.Message -match $motif; $script:journal += $_.Exception.Message }
 Assert $refuse "Refus attendu : $motif"
}
Refus $p 'Preparer'
$script:journal += (& $scriptTeste -Action Preparer @p *>&1 | Out-String)
$mcp = Join-Path $p.Racine 'espace\.forge\mcp.json'
$c = Get-Content -LiteralPath $mcp -Raw | ConvertFrom-Json
Assert ($c.mcpServers.'chatouf-revit'.default_tools_approval_mode -eq 'writes') 'Mode incorrect'
Assert (Test-Path (Join-Path $p.Racine 'donnees')) 'Données absentes'
$hash = (Get-FileHash $mcp).Hash
$temoin = Join-Path $p.Racine 'donnees\temoin.txt'
[IO.File]::WriteAllText($temoin,'conserver')
$script:journal += (& $scriptTeste -Action Preparer @p *>&1 | Out-String)
Assert ((Get-FileHash $mcp).Hash -eq $hash -and [IO.File]::ReadAllText($temoin) -eq 'conserver') 'Perte au second passage'
Refus $p 'Jeton absent'
$q = $p.Clone(); $q.Coffre = Join-Path $temp 'absent'
Refus $q 'Coffre absent'
$q = $p.Clone(); $q.Chatouf = Join-Path $temp 'absent.exe'
Refus $q 'Exécutable'
$simulation.Active = $true
Refus $p 'processus Chatouf'
$simulation = @{Active=$false}
$factice = 'FACTICE-' + [guid]::NewGuid()
[IO.File]::WriteAllText((Join-Path $p.DossierJeton 'jeton.txt'),$factice)
$avantEnv = $env:FORGE_DATA_DIR
$avantJeton = $env:CHATOUF_REVIT_JETON
$variablesGitTest = 'GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CEILING_DIRECTORIES'
$gitAvantLancement = @{}
$gitTemoins = @{}
foreach ($nom in $variablesGitTest) {
 $gitAvantLancement[$nom] = [Environment]::GetEnvironmentVariable($nom, 'Process')
 $gitTemoins[$nom] = Join-Path $temp ('temoin-' + $nom)
 New-Item -ItemType Directory -Path $gitTemoins[$nom] | Out-Null
}
try {
 foreach ($nom in $variablesGitTest) { [Environment]::SetEnvironmentVariable($nom, $gitTemoins[$nom], 'Process') }
 $script:journal += (& $scriptTeste -Action Lancer @p *>&1 | Out-String)
 $recu = Join-Path $temp 'recu.txt'
 $gitRecu = Join-Path $temp 'git-recu.txt'
 for ($i=0; $i -lt 50 -and !(Test-Path $gitRecu); $i++) { Start-Sleep -Milliseconds 100 }
 $lignes = [IO.File]::ReadAllLines($recu)
 Assert ($lignes[0] -eq (Join-Path $p.Racine 'donnees') -and $lignes[1] -eq $factice) 'Environnement enfant incorrect'
 Assert ([IO.File]::ReadAllLines($gitRecu).Count -eq 0) 'Variables Git transmises à l''enfant'
 Assert ($env:FORGE_DATA_DIR -eq $avantEnv -and $env:CHATOUF_REVIT_JETON -eq $avantJeton) 'Environnement parent modifié'
 foreach ($nom in $variablesGitTest) {
  Assert ([Environment]::GetEnvironmentVariable($nom, 'Process') -eq $gitTemoins[$nom]) "Variable appelante modifiée : $nom"
 }
} finally {
 foreach ($nom in $variablesGitTest) { [Environment]::SetEnvironmentVariable($nom, $gitAvantLancement[$nom], 'Process') }
}
foreach ($nom in $variablesGitTest) {
 Assert ([Environment]::GetEnvironmentVariable($nom, 'Process') -eq $gitAvantLancement[$nom]) "Variable non restaurée : $nom"
}
function Empreinte {
 @(Get-ChildItem -LiteralPath $temp -Recurse -Force | ForEach-Object {
  if (!$_.PSIsContainer) { $_.FullName + ':' + (Get-FileHash -LiteralPath $_.FullName).Hash + ':' + $_.LastWriteTimeUtc.Ticks }
  else { $_.FullName }
 }) -join "`n"
}
$avant = Empreinte
$script:journal += (& $scriptTeste -Action Etat @p *>&1 | Out-String)
Assert ((Empreinte) -eq $avant) 'Etat a modifié un fichier'
Assert (!$script:journal.Contains($factice)) 'Jeton dans les sorties'
Write-Output 'Réussite : syntaxe 5.1, BOM, préparation, répétition, refus, environnement enfant, confidentialité, Etat sans modification.'
Write-Output "Dossiers factices conservés sous : $temp"
