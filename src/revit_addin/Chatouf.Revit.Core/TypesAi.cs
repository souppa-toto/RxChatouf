namespace Chatouf.Revit.Core;

public sealed record DecisionPromotion(bool Autorisee, string? Motif, string Raison);

/// <summary>
/// Types de travail (D-013, D-048) : Chatouf crée dans AI_&lt;type de la fiche&gt;, puis promouvoir_types
/// remet le type de la fiche. Le préfixe s'ajoute au nom de la fiche quel qu'il soit : aucun gabarit supposé.
/// </summary>
public static class TypesAi
{
    public static (bool Supprimer, long[] Dependants) DeciderSuppression(long typeId, IReadOnlyCollection<long> effaces) =>
        (effaces.Count == 1 && effaces.Contains(typeId), effaces.Where(id => id != typeId).Distinct().ToArray());

    public const string Prefixe = "AI_";
    public const string APromouvoir = "a_promouvoir", DejaPromu = "deja_promu", Inattendu = "inattendu";
    public const int MotifMax = 500;

    public static string Nom(string typeFiche)
    {
        if (string.IsNullOrWhiteSpace(typeFiche)) throw new ArgumentException("Type de fiche vide.");
        if (typeFiche.StartsWith(Prefixe, StringComparison.Ordinal))
            throw new ArgumentException("Type de fiche déjà préfixé " + Prefixe + " : " + typeFiche + ". La fiche doit nommer le type définitif.");
        return Prefixe + typeFiche;
    }

    /// <summary>Le type demandé et son type de travail sont équivalents au contrôle ; rien d'autre.</summary>
    public static bool Equivalents(string demande, string actuel) =>
        string.Equals(actuel, demande, StringComparison.Ordinal) || string.Equals(actuel, Prefixe + demande, StringComparison.Ordinal);

    /// <summary>Un élément d'un autre type a été changé à la main : il est signalé et laissé tel quel (EF-14).</summary>
    public static string Classer(string demande, string actuel) =>
        string.Equals(actuel, Prefixe + demande, StringComparison.Ordinal) ? APromouvoir
        : string.Equals(actuel, demande, StringComparison.Ordinal) ? DejaPromu : Inattendu;

    /// <summary>EF-14 : une retouche ne devient jamais la nouvelle référence par une promotion.</summary>
    public static DecisionPromotion DeciderElement(ReleveElement origine, ReleveElement actuel) =>
        ComparaisonLot.Ecarts(origine, actuel).Length == 0
            ? new(true, null, "Élément inchangé.")
            : new(false, null, "retouché depuis la création");

    /// <summary>Ne nettoie que les identifiants réellement quittés, une fois et sans occurrence.</summary>
    public static long[] TypesSansOccurrences(IEnumerable<long> typesQuittes, Func<long, bool> aOccurrence) =>
        typesQuittes.Distinct().Where(id => !aOccurrence(id)).ToArray();

    /// <summary>Refus tant qu'une erreur reste ouverte sans motif accepté par l'utilisateur (D-013, EF-15).</summary>
    public static DecisionPromotion Decider(int nbErreurs, string? motif)
    {
        if (nbErreurs < 0) throw new ArgumentException("Nombre d'erreurs invalide.");
        var texte = string.IsNullOrWhiteSpace(motif) ? null : motif.Trim();
        if (texte is not null && (texte.Length > MotifMax || texte.Any(char.IsControl)))
            throw new ArgumentException("Motif refusé : 1 à " + MotifMax + " caractères, sans caractère de contrôle.");
        if (nbErreurs > 0 && texte is null)
            return new(false, null, nbErreurs + " erreur(s) ouverte(s) : corriger, ou accepter les écarts avec motif_ecarts_acceptes.");
        return new(true, texte, nbErreurs > 0 ? nbErreurs + " erreur(s) acceptée(s) avec motif." : "Aucune erreur ouverte.");
    }

    /// <summary>
    /// Reprend les relevés des éléments promus comme nouvelle référence, sinon le changement de type
    /// serait vu comme une modification (garde des sols, annulation). L'identifiant de fiche est conservé.
    /// </summary>
    public static TraceLot TracePromue(TraceLot trace, IReadOnlyDictionary<string, ReleveElement> relusParUid,
        string date, string? motif, long[] signales)
    {
        foreach (var (uid, releve) in relusParUid)
        {
            var origine = trace.Elements.SingleOrDefault(e => e.UniqueId == uid)
                ?? throw new ArgumentException("Élément promu absent de la trace : " + uid);
            if (releve.UniqueId != uid || releve.Id != origine.Id) throw new ArgumentException("Relevé promu d'un autre élément : " + uid);
        }
        var elements = trace.Elements.Select(e => relusParUid.TryGetValue(e.UniqueId, out var r) ? r with { IdFiche = e.IdFiche } : e).ToArray();
        return trace with { Elements = elements, Promotion = new(date, motif, signales.ToArray()) };
    }
}
