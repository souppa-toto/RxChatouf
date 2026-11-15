#if ECRITURE
using Chatouf.Revit.Core;
using System.Text.Json;

namespace Chatouf.Revit.Addin;

internal static class CatalogueLot4
{
    private static object Objet(Dictionary<string, object> proprietes) => new
    { type = "object", properties = proprietes, required = proprietes.Keys.ToArray(), additionalProperties = false };
    private static readonly object Texte = new { type = "string", minLength = 1 };
    private static readonly object Nombre = new { type = "number", description = "Nombre fini en mètres." };
    private static readonly object Point = Objet(new() { ["x_m"] = Nombre, ["y_m"] = Nombre });
    private static readonly object Contour = new { type = "array", minItems = 4, maxItems = ValidationLot.MaxSommets, items = Point,
        description = "Segments droits. Au moins 3 sommets, premier point répété à la fin. Maximum 200 points, fermetures comprises, contour et trémies réunis." };
    private static readonly object Id = new { type = "string", pattern = "^[A-Za-z0-9_-]{1,64}$" };
    private static JsonElement Schema(string? tableau = null, object? item = null)
    {
        var proprietes = new Dictionary<string, object> { ["id_lot"] = Id };
        if (tableau is not null) proprietes[tableau] = new { type = "array", minItems = 1, maxItems = 1, items = item };
        return JsonSerializer.SerializeToElement(Objet(proprietes));
    }
    public static IReadOnlyList<DefinitionOutil> Outils { get; } = new DefinitionOutil[]
    {
        new("creer_voiles", "Crée exactement un voile monocouche dans un document autorisé par documents_ecriture. Noms exacts. Un lot déjà connu est vérifié par UniqueId, jamais recréé.",
            Schema("voiles", Objet(new()
            {
                ["type"] = Texte, ["niveau_bas"] = Texte, ["niveau_haut"] = Texte, ["decalage_haut_m"] = Nombre,
                ["debut"] = Point, ["fin"] = Point, ["structurel"] = new { type = "boolean" }
            })), false, false),
        new("creer_sols", "Crée exactement un sol monocouche horizontal, avec trémies, dans un document autorisé par documents_ecriture. Boucles fermées explicitement. Un lot déjà connu est vérifié par UniqueId, jamais recréé.",
            Schema("sols", Objet(new()
            {
                ["type"] = Texte, ["niveau"] = Texte, ["structurel"] = new { type = "boolean" },
                ["contour"] = Contour, ["tremies"] = new { type = "array", maxItems = ValidationLot.MaxTremies, items = Contour }
            })), false, false),
        new("rapport_lot", "Relit la trace et compare les éléments actuels. À utiliser après une réponse perdue, sans renvoyer l'écriture.", Schema(), true, false),
        new("annuler_lot", "Supprime les éléments présents du lot si aucun n'est modifié ou peint, dans le même document autorisé par documents_ecriture. Archive la trace pour permettre une nouvelle création du lot.", Schema(), false, true)
    };
}
#endif
