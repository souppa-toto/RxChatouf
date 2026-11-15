using System.Text.Json;
using System.Text.Json.Serialization;

namespace Chatouf.Revit.Core;

/// <summary>Point du plan en mètres, repère interne du projet.</summary>
public sealed record PointM([property: JsonPropertyName("x_m")] double XM, [property: JsonPropertyName("y_m")] double YM);

/// <summary>Mur droit relu pour la comparaison à la référence (tâche 7). Niveau haut nul : mur sans contrainte haute.</summary>
public sealed record MurLu(long Id, string Type, string NiveauBas, double DecalageBasM, string? NiveauHaut, double DecalageHautM,
    double HauteurM, double EpaisseurM, PointM Debut, PointM Fin, bool Structurel)
{
    public string Categorie => "murs";
}

/// <summary>Sol horizontal relu : boucles fermées (premier point répété), contour puis ouvertures.</summary>
public sealed record SolLu(long Id, string Type, string Niveau, double DecalageM, double EpaisseurM, double SurfaceM2, PointM[][] Boucles)
{
    public string Categorie => "sols";
}

/// <summary>Élément qui ne se compare pas (mur courbe, sol incliné, lecture impossible) : jamais deviné.</summary>
public sealed record ElementIllisible(long Id, string Categorie, string Motif)
{
    public bool Illisible => true;
}

public sealed record PageElements(int Total, long? Suivant, object[] Elements);
public sealed record ArgumentsLecture(string Categorie, int Limite, long? Apres);
public sealed record PlanPage(long[] Ids, long? Suivant, int Total);

public static class Comparaison
{
    public const int LimiteMax = 2000, LimiteParDefaut = 500;
    private const double Contact = 1e-6;

    /// <summary>Dixième de millimètre, arrondi au plus proche ; zéro négatif ramené à zéro.</summary>
    public static double Arrondir(double metres)
    {
        if (!double.IsFinite(metres)) throw new ArgumentException("Valeur non finie.");
        var r = Math.Round(metres, 4, MidpointRounding.AwayFromZero);
        return r == 0 ? 0 : r;
    }

    public static ArgumentsLecture Arguments(JsonElement arguments)
    {
        if (arguments.ValueKind != JsonValueKind.Object) throw new ArgumentException("Objet JSON attendu.");
        var noms = arguments.EnumerateObject().Select(p => p.Name).ToArray();
        if (noms.Distinct(StringComparer.Ordinal).Count() != noms.Length || noms.Any(n => n is not ("categorie" or "limite" or "apres")))
            throw new ArgumentException("Arguments admis, sans doublon : categorie, limite, apres.");
        var categorie = "tous";
        if (arguments.TryGetProperty("categorie", out var c))
        {
            categorie = c.ValueKind == JsonValueKind.String ? c.GetString()! : "";
            if (categorie is not ("murs" or "sols" or "tous")) throw new ArgumentException("categorie : murs, sols ou tous.");
        }
        var limite = LimiteParDefaut;
        if (arguments.TryGetProperty("limite", out var l) && (l.ValueKind != JsonValueKind.Number || !l.TryGetInt32(out limite) || limite < 1 || limite > LimiteMax))
            throw new ArgumentException("limite : entier de 1 à " + LimiteMax + ".");
        long? apres = null;
        if (arguments.TryGetProperty("apres", out var a))
        {
            if (a.ValueKind != JsonValueKind.Number || !a.TryGetInt64(out var valeur) || valeur < 0) throw new ArgumentException("apres : identifiant entier positif.");
            apres = valeur;
        }
        return new(categorie, limite, apres);
    }

    /// <summary>Tri par identifiant ; le suivant n'est donné que s'il reste des éléments après la page.</summary>
    public static PlanPage Pagination(IEnumerable<long> ids, int limite, long? apres)
    {
        if (limite < 1 || limite > LimiteMax) throw new ArgumentException("Limite invalide.");
        var tries = ids.Distinct().OrderBy(i => i).ToArray();
        var restants = tries.Where(i => apres is null || i > apres.Value).ToArray();
        var page = restants.Take(limite).ToArray();
        return new(page, restants.Length > page.Length ? page[^1] : null, tries.Length);
    }

    /// <summary>
    /// Reconstitue une boucle fermée depuis des segments dans n'importe quel ordre et sens.
    /// Boucle ouverte, discontinue ou ramifiée : refus, jamais de fermeture inventée.
    /// </summary>
    public static PointM[] Boucle(IReadOnlyList<(PointM A, PointM B)> segments)
    {
        if (segments.Count < 3) throw new ArgumentException("Boucle de moins de trois segments.");
        static bool Egaux(PointM p, PointM q) => Math.Abs(p.XM - q.XM) <= Contact && Math.Abs(p.YM - q.YM) <= Contact;
        var restants = segments.Skip(1).ToList();
        var points = new List<PointM> { segments[0].A, segments[0].B };
        while (restants.Count > 0)
        {
            var dernier = points[^1];
            var candidats = restants.Where(s => Egaux(s.A, dernier) || Egaux(s.B, dernier)).ToArray();
            if (candidats.Length != 1) throw new ArgumentException(candidats.Length == 0 ? "Boucle discontinue." : "Boucle ramifiée.");
            var suivant = candidats[0]; restants.Remove(suivant);
            points.Add(Egaux(suivant.A, dernier) ? suivant.B : suivant.A);
        }
        if (!Egaux(points[0], points[^1])) throw new ArgumentException("Boucle ouverte.");
        points[^1] = points[0];
        return points.ToArray();
    }
}
