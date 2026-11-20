using System.Text.Json;
using System.Text.RegularExpressions;

namespace Chatouf.Revit.Core;

public sealed record PointLot(double X, double Y);
public sealed record VoileLot(string Type, string NiveauBas, string NiveauHaut, double DecalageHaut,
    PointLot Debut, PointLot Fin, bool Structurel, double DecalageBas = 0);
public sealed record SolLot(string Type, string Niveau, bool Structurel, PointLot[] Contour, PointLot[][] Tremies, double Decalage = 0);

/// <summary>Validation en mètres, sans dépendance à Revit. Les boucles sont explicitement fermées.</summary>
public static class ValidationLot
{
    public static bool CoteEsquisseAutorisee(bool lotEstSol, bool estCote, bool categorieCoteAutoEsquisse,
        bool appartientEsquisse, IReadOnlyCollection<long> references, IReadOnlySet<long> autorises) =>
        lotEstSol && estCote && categorieCoteAutoEsquisse &&
        (appartientEsquisse || (references.Count > 0 && references.All(autorises.Contains)));

    public static bool DependantInterneSol(bool lotEstSol, string classeExacte, bool aCategorie, bool estType) =>
        lotEstSol && string.Equals(classeExacte, "Element", StringComparison.Ordinal) && !aCategorie && !estType;

    public const int MaxSommets = 200;
    public const int MaxTremies = 20;
    private static void Bornes(long sommets, int tremies)
    {
        if (tremies > MaxTremies) throw new ArgumentException("Trop de trémies : maximum 20.");
        if (sommets > MaxSommets) throw new ArgumentException("Trop de sommets : maximum 200, fermetures comprises, toutes boucles réunies.");
    }
    private static int TaillePoints(JsonElement points)
    {
        if (points.ValueKind != JsonValueKind.Array) throw new ArgumentException("Liste de points attendue.");
        return points.GetArrayLength();
    }
    public static void Identifiant(string id)
    {
        if (Regex.IsMatch(id, @"\A[A-Za-z0-9_-]{1,64}-(voiles-essai|voiles-reste|joints|cages|sols-[A-Za-z0-9_-]{1,64})\z", RegexOptions.CultureInvariant)) return;
        if (!Regex.IsMatch(id, @"\A[A-Za-z0-9_-]{1,64}\z", RegexOptions.CultureInvariant))
            throw new ArgumentException("Identifiant de lot invalide : 1 à 64 lettres ASCII, chiffres, tirets ou soulignements.");
        // Les noms réservés Windows ne sont pas des fichiers ordinaires, même suivis de .json.
        if (Regex.IsMatch(id, @"\A(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])\z", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant))
            throw new ArgumentException("Identifiant de lot réservé par Windows.");
    }

    public static void NomFiche(string nom)
    {
        if (!Regex.IsMatch(nom, @"\A[A-Za-z0-9_-]{1,64}\z", RegexOptions.CultureInvariant)) throw new ArgumentException("Nom de fiche invalide.");
        Identifiant(nom);
    }
    public static void Document(string titre, IReadOnlyList<string>? motifs = null)
    {
        motifs ??= new[] { "ESSAI_*" };
        titre = Path.GetFileNameWithoutExtension(titre);
        if (!motifs.Any(m => Regex.IsMatch(titre, "\\A" + Regex.Escape(m).Replace("\\*", ".*") + "\\z", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)))
            throw new ArgumentException("Écriture refusée : document non autorisé par documents_ecriture.");
    }
    public static void Objet(JsonElement objet, params string[] noms)
    {
        if (objet.ValueKind != JsonValueKind.Object) throw new ArgumentException("Objet JSON attendu.");
        var presents = objet.EnumerateObject().Select(p => p.Name).ToArray();
        if (presents.Length != noms.Length || presents.Distinct(StringComparer.Ordinal).Count() != noms.Length ||
            presents.Any(p => !noms.Contains(p, StringComparer.Ordinal)))
            throw new ArgumentException("Arguments attendus, sans doublon ni ajout : " + string.Join(", ", noms) + ".");
    }

    public static string Chaine(JsonElement o, string cle)
    {
        if (!o.TryGetProperty(cle, out var valeur) || valeur.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(valeur.GetString()))
            throw new ArgumentException("Chaîne non vide attendue : " + cle + ".");
        return valeur.GetString()!;
    }

    public static double Nombre(JsonElement o, string cle)
    {
        if (!o.TryGetProperty(cle, out var valeur) || valeur.ValueKind != JsonValueKind.Number || !valeur.TryGetDouble(out var nombre) || !double.IsFinite(nombre))
            throw new ArgumentException("Nombre fini en mètres attendu : " + cle + ".");
        return nombre;
    }

    private static bool Booleen(JsonElement o, string cle)
    {
        var v = o.GetProperty(cle);
        if (v.ValueKind is not (JsonValueKind.True or JsonValueKind.False)) throw new ArgumentException("Booléen attendu : " + cle + ".");
        return v.GetBoolean();
    }
    private static PointLot Point(JsonElement p)
    {
        Objet(p, "x_m", "y_m"); return new(Nombre(p, "x_m"), Nombre(p, "y_m"));
    }
    private static JsonElement Unique(JsonElement o, string cle)
    {
        var v = o.GetProperty(cle);
        if (v.ValueKind != JsonValueKind.Array || v.GetArrayLength() != 1) throw new ArgumentException("Exactement un élément attendu dans " + cle + ".");
        return v[0];
    }
    public static VoileLot Voile(JsonElement arguments)
    {
        Objet(arguments, "id_lot", "voiles"); var v = Unique(arguments, "voiles");
        Objet(v, "type", "niveau_bas", "niveau_haut", "decalage_haut_m", "debut", "fin", "structurel");
        var resultat = new VoileLot(Chaine(v, "type"), Chaine(v, "niveau_bas"), Chaine(v, "niveau_haut"),
            Nombre(v, "decalage_haut_m"), Point(v.GetProperty("debut")), Point(v.GetProperty("fin")), Booleen(v, "structurel"));
        if (resultat.Debut == resultat.Fin) throw new ArgumentException("Longueur du voile nulle.");
        return resultat;
    }
    public static SolLot Sol(JsonElement arguments)
    {
        Objet(arguments, "id_lot", "sols"); var s = Unique(arguments, "sols");
        Objet(s, "type", "niveau", "structurel", "contour", "tremies");
        var tremies = s.GetProperty("tremies");
        if (tremies.ValueKind != JsonValueKind.Array) throw new ArgumentException("Liste de trémies attendue (vide autorisée).");
        Bornes(0, tremies.GetArrayLength());
        long total = TaillePoints(s.GetProperty("contour"));
        Bornes(total, tremies.GetArrayLength());
        foreach (var trou in tremies.EnumerateArray())
        {
            total += TaillePoints(trou);
            Bornes(total, tremies.GetArrayLength());
        }
        var resultat = new SolLot(Chaine(s, "type"), Chaine(s, "niveau"), Booleen(s, "structurel"),
            Points(s.GetProperty("contour")), tremies.EnumerateArray().Select(Points).ToArray());
        Contours(resultat.Contour, resultat.Tremies); return resultat;
    }
    private static PointLot[] Points(JsonElement points)
    {
        if (points.ValueKind != JsonValueKind.Array) throw new ArgumentException("Liste de points attendue.");
        return points.EnumerateArray().Select(Point).ToArray();
    }

    public static void Contours(IReadOnlyList<PointLot> contour, IReadOnlyList<PointLot[]> tremies)
    {
        Bornes(contour.Count, tremies.Count);
        long total = contour.Count;
        foreach (var trou in tremies) { total += trou.Length; Bornes(total, tremies.Count); }
        Polygone(contour);
        foreach (var trou in tremies)
        {
            Polygone(trou);
            if (Croisent(contour, trou) || !Dedans(trou[0], contour))
                throw new ArgumentException("Chaque trémie doit être strictement à l'intérieur du contour, sans contact.");
        }
        for (var i = 0; i < tremies.Count; i++)
            for (var j = i + 1; j < tremies.Count; j++)
                if (Croisent(tremies[i], tremies[j]) || Dedans(tremies[i][0], tremies[j]) || Dedans(tremies[j][0], tremies[i]))
                    throw new ArgumentException("Les trémies se chevauchent ou se touchent.");
    }

    private static void Polygone(IReadOnlyList<PointLot> p)
    {
        if (p.Any(v => !double.IsFinite(v.X) || !double.IsFinite(v.Y))) throw new ArgumentException("Coordonnées non finies.");
        if (p.Count < 4) throw new ArgumentException("Contour trop court : au moins trois sommets et le point de fermeture.");
        if (p[0] != p[^1]) throw new ArgumentException("Contour ouvert : répétez le premier point à la fin.");
        var n = p.Count - 1;
        for (var i = 0; i < n; i++)
        {
            if (p[i] == p[i + 1]) throw new ArgumentException("Point double consécutif dans le contour.");
            var avant = p[(i + n - 1) % n]; var apres = p[i + 1];
            if (Orientation(avant, p[i], apres) == 0 &&
                ((avant.X - p[i].X) * (apres.X - p[i].X) + (avant.Y - p[i].Y) * (apres.Y - p[i].Y)) > 0)
                throw new ArgumentException("Contour avec retour sur un segment.");
            for (var j = i + 1; j < n; j++)
                if (j != i + 1 && !(i == 0 && j == n - 1) && Intersectent(p[i], p[i + 1], p[j], p[j + 1]))
                    throw new ArgumentException("Contour non simple : auto-intersection.");
        }
        double aireDouble = 0;
        for (var i = 1; i < n - 1; i++) aireDouble += Orientation(p[0], p[i], p[i + 1]);
        if (!double.IsFinite(aireDouble) || Math.Abs(aireDouble) < 1e-12) throw new ArgumentException("Surface du contour nulle ou non finie.");
    }
    private static double Orientation(PointLot a, PointLot b, PointLot c)
    {
        var valeur = (b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X);
        if (!double.IsFinite(valeur)) throw new ArgumentException("Coordonnées trop grandes pour le calcul géométrique.");
        return Math.Abs(valeur) < 1e-12 ? 0 : valeur;
    }
    private static bool SurSegment(PointLot a, PointLot b, PointLot p) =>
        p.X >= Math.Min(a.X, b.X) && p.X <= Math.Max(a.X, b.X) && p.Y >= Math.Min(a.Y, b.Y) && p.Y <= Math.Max(a.Y, b.Y);
    private static bool Intersectent(PointLot a, PointLot b, PointLot c, PointLot d)
    {
        var ac = Orientation(a, b, c); var ad = Orientation(a, b, d);
        var ca = Orientation(c, d, a); var cb = Orientation(c, d, b);
        return (ac == 0 && SurSegment(a,b,c)) || (ad == 0 && SurSegment(a,b,d)) ||
            (ca == 0 && SurSegment(c,d,a)) || (cb == 0 && SurSegment(c,d,b)) ||
            (Math.Sign(ac) * Math.Sign(ad) < 0 && Math.Sign(ca) * Math.Sign(cb) < 0);
    }
    private static bool Croisent(IReadOnlyList<PointLot> a, IReadOnlyList<PointLot> b)
    {
        for (var i = 0; i < a.Count - 1; i++) for (var j = 0; j < b.Count - 1; j++)
            if (Intersectent(a[i], a[i + 1], b[j], b[j + 1])) return true;
        return false;
    }
    private static bool Dedans(PointLot p, IReadOnlyList<PointLot> polygone)
    {
        var dedans = false;
        for (var i = 0; i < polygone.Count - 1; i++)
        {
            var a = polygone[i]; var b = polygone[i + 1];
            if ((a.Y > p.Y) != (b.Y > p.Y) && p.X < (b.X - a.X) * (p.Y - a.Y) / (b.Y - a.Y) + a.X) dedans = !dedans;
        }
        return dedans;
    }
}
