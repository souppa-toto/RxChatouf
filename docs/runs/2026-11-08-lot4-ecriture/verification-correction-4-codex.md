# Correction 4 — vérification Codex, 2026-11-10

Six compilations réussies sans avertissement (quatre 2026 dans les dossiers existants, deux 2027 isolées). Restauration hors ligne ; assets 2027 : seulement Chatouf.Revit.Core, aucun paquet. Sorties 2027 : seulement les deux DLL Chatouf. Présence/absence des quatre noms d'outils vérifiée par le script.

87/87 tests console et test_poste_lot4.ps1 réussis. Refus MSBuild vérifiés : année invalide, net8 pour 2027, dossier API absent. Empreintes des sources C# inchangées. Aucune installation réelle, aucun lancement Revit, aucun commit.

Problèmes résolus : exploration des dépendances internes Autodesk générant MSB3277, évitée par ExternallyResolved sur les deux références locales ; commande directe bloquée par NuGet.Config utilisateur, script complet réussi avec son isolation APPDATA existante. Aucun avertissement supprimé. Aucun blocage du dossier essais.

Journal complet : sorties/verification-correction4.txt. Vérification effectuée par Codex ; pas de revue indépendante Claude revendiquée.
