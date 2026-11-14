using System.Text.Json;
using System.Text.Json.Serialization;

namespace Chatouf.Revit.Core;

public sealed class Reglages
{
    [JsonPropertyName("port")]
    public int Port { get; init; } = 47821;
    [JsonPropertyName("attente_revit_secondes")]
    public int AttenteRevitSecondes { get; init; } = 30;

    [JsonPropertyName("documents_ecriture")]
    public string[] DocumentsEcriture { get; init; } = ["ESSAI_*"];
    [JsonPropertyName("dossier_fiches")]
    public string DossierFiches { get; init; } = Path.Combine(DossierParDefaut, "fiches");

    public static string DossierParDefaut => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ChatoufRevit");

    public static Reglages Charger(string dossier)
    {
        var chemin = Path.Combine(dossier, "reglages.json");
        var valeur = File.Exists(chemin)
            ? JsonSerializer.Deserialize<Reglages>(File.ReadAllText(chemin))
                ?? throw new IOException("Réglages invalides.")
            : new Reglages();
        if (valeur.Port is < 1 or > 65535 || valeur.AttenteRevitSecondes is < 1 or > 45)
            throw new IOException("Port ou délai Revit invalide (délai autorisé : 1 à 45 secondes).");
        if (valeur.DocumentsEcriture is null || valeur.DocumentsEcriture.Any(m => m is null) || string.IsNullOrWhiteSpace(valeur.DossierFiches)) throw new IOException("Réglages des écritures invalides.");
        return valeur;
    }
}
