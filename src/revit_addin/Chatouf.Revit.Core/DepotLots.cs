using System.Text.Json;

namespace Chatouf.Revit.Core;

public sealed record PointReleve(double X, double Y, double Z);
public sealed record MurRaccorde(long Id, double EpaisseurM);
public sealed record ReleveElement(long Id, string UniqueId, string Categorie, string Type,
    Dictionary<string, string> Valeurs, Dictionary<string, double> Mesures, PointReleve[][] Boucles, string[] Avertissements,
    string? IdFiche = null, MurRaccorde[][]? Raccords = null);
public sealed record TraceLot(string IdLot, string Etat, string CheminDocument, ReleveElement[] Elements, JsonElement? Demande = null,
    string? Fiche = null, string? Empreinte = null, string? Lot = null, RefusLot[]? Refuses = null,
    string? VersionCoffre = null, DernierControleLot? DernierControle = null, ExtremiteLibreSol[]? ExtremitesLibres = null,
    SignalementSol[]? Signalements = null, string[]? TypesAi = null, PromotionLot? Promotion = null);
/// <summary>Passage des types de travail AI_ aux types de la fiche (EF-15) : date, motif accepté, éléments laissés tels quels.</summary>
public sealed record PromotionLot(string Date, string? Motif, long[] Signales);
public sealed record RefusLot(string IdFiche, string Motif);
public sealed record DernierControleLot(string Date, string Bilan, int NbErreur, int NbAVerifier, int NbAReprendre);
public sealed record ResultatRejeuLot(TraceLot Trace, string Etat, bool Rejeu, ReleveElement[] ElementsAbsents);
public sealed record ControleElementLot(long Id, string UniqueId, bool Existe, string[] Ecarts);
public sealed record DecisionAnnulationLot(bool Autorisee, long[] IdsASupprimer);
public sealed record DecisionRecreationLot(bool Autorisee, string Raison);
public sealed record LectureRapportLot(TraceLot Trace, bool Archivee, DateTimeOffset? DateArchivage);

public sealed class DepotLots
{
    public static JsonSerializerOptions Options { get; } = new(JsonContexte.Options) { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, WriteIndented = true };
    private readonly string dossier;
    public DepotLots(string? dossier = null) => this.dossier = dossier ?? Path.Combine(Reglages.DossierParDefaut, "lots");
    private string Chemin(string id) { ValidationLot.Identifiant(id); return Path.Combine(dossier, id + ".json"); }
    public TraceLot? Lire(string id)
    {
        var chemin = Chemin(id);
        // File.Exists masque certains refus d'accès : seule l'absence réelle permet une création.
        try
        {
            var trace = JsonSerializer.Deserialize<TraceLot>(File.ReadAllText(chemin), Options) ?? throw new IOException("Trace vide.");
            Verifier(trace);
            if (trace.IdLot != id) throw new IOException("Identifiant incohérent dans la trace.");
            return trace;
        }
        catch (FileNotFoundException) { return null; }
        catch (DirectoryNotFoundException) { return null; }
    }
    public IReadOnlyList<TraceLot> Lister()
    {
        var traces = new List<TraceLot>();
        if (!Directory.Exists(dossier)) return traces;
        foreach (var fichier in Directory.EnumerateFiles(dossier, "*.json"))
        {
            try
            {
                var trace = Lire(Path.GetFileNameWithoutExtension(fichier));
                if (trace is not null) traces.Add(trace);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException or ArgumentException) { }
        }
        return traces;
    }
    public LectureRapportLot? LireRapport(string idLot)
    {
        var active=Lire(idLot);
        if (active is not null) return new(active,false,null);
        string[] fichiers;
        try { fichiers=Directory.GetFiles(Path.Combine(dossier,"archives"),idLot+"-*.json"); }
        catch (DirectoryNotFoundException) { return null; }
        foreach (var fichier in fichiers.OrderByDescending(File.GetLastWriteTimeUtc).ThenBy(f=>f,StringComparer.Ordinal))
        {
            var trace=JsonSerializer.Deserialize<TraceLot>(File.ReadAllText(fichier),Options) ?? throw new IOException("Archive vide.");
            Verifier(trace);
            if (trace.IdLot!=idLot) continue;
            if (trace.Etat!="annule") throw new IOException("Archive non annulée.");
            // Archiver écrit la trace finale avant son déplacement : date du fichier existant, en UTC.
            return new(trace,true,new DateTimeOffset(File.GetLastWriteTimeUtc(fichier)));
        }
        return null;
    }
    public void Ecrire(TraceLot trace, bool nouveau = false)
    {
        Verifier(trace); var chemin = Chemin(trace.IdLot); Directory.CreateDirectory(dossier);
        var temporaire = Path.Combine(dossier, "." + Guid.NewGuid().ToString("N") + ".tmp");
        try
        {
            using (var flux = new FileStream(temporaire, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                JsonSerializer.Serialize(flux, trace, Options); flux.Flush(flushToDisk: true);
            }
            if (nouveau) File.Move(temporaire, chemin); // Jamais d'écrasement d'un autre lot.
            else File.Replace(temporaire, chemin, null); // Même volume : ancienne ou nouvelle version complète.
        }
        finally { if (File.Exists(temporaire)) File.Delete(temporaire); }
    }
    public void Supprimer(string id) => File.Delete(Chemin(id));
    /// <summary>Toutes les annulations de ce lot, y compris avant plusieurs recréations.</summary>
    public IReadOnlyList<TraceLot> Archives(string idLot)
    {
        ValidationLot.Identifiant(idLot);
        string[] fichiers;
        try { fichiers = Directory.GetFiles(Path.Combine(dossier, "archives"), idLot + "-*.json"); }
        catch (DirectoryNotFoundException) { return []; }
        var traces = new List<TraceLot>();
        foreach (var fichier in fichiers.OrderBy(f => f, StringComparer.Ordinal))
        {
            var trace = JsonSerializer.Deserialize<TraceLot>(File.ReadAllText(fichier), Options) ?? throw new IOException("Archive vide.");
            Verifier(trace);
            // Le motif de fichier peut aussi trouver un lot dont l'identifiant commence par idLot + '-'.
            if (trace.IdLot != idLot) continue;
            if (trace.Etat != "annule") throw new IOException("Archive non annulée.");
            traces.Add(trace);
        }
        return traces;
    }
    /// <summary>Conserve la trace annulée hors des traces actives, sans écraser une archive précédente.</summary>
    public string Archiver(TraceLot trace)
    {
        if (trace.Etat != "annule") throw new ArgumentException("Seule une trace annulée peut être archivée.");
        Ecrire(trace);
        var archives = Path.Combine(dossier, "archives");
        Directory.CreateDirectory(archives);
        var destination = Path.Combine(archives, trace.IdLot + "-" + Guid.NewGuid().ToString("N") + ".json");
        File.Move(Chemin(trace.IdLot), destination);
        return destination;
    }
    private static void Verifier(TraceLot trace)
    {
        ValidationLot.Identifiant(trace.IdLot);
        if (trace.Etat is not ("en_attente" or "cree" or "cree_partiel" or "elements_absents" or "annule")) throw new ArgumentException("État de trace inconnu.");
        if (trace.Elements is null || trace.CheminDocument is null) throw new ArgumentException("Trace incomplète.");
        if (trace.Elements.Any(e => e is null || e.UniqueId is null || e.Categorie is null || e.Type is null ||
            e.Valeurs is null || e.Mesures is null || e.Boucles is null || e.Avertissements is null))
            throw new ArgumentException("Élément de trace incomplet.");
    }
}

public static class ComparaisonLot
{
    /// <summary>Une annulation non enregistrée peut laisser revenir les éléments d'une archive.</summary>
    public static DecisionRecreationLot Recreation(IEnumerable<TraceLot> archives, string cheminDocument, Func<string, bool> existe)
    {
        var presents = archives.Where(t => string.Equals(t.CheminDocument, cheminDocument, StringComparison.OrdinalIgnoreCase))
            .SelectMany(t => t.Elements).Select(e => e.UniqueId).Distinct(StringComparer.Ordinal).Where(existe).ToArray();
        return presents.Length == 0 ? new(true, "Aucun élément archivé présent.")
            : new(false, "éléments d'un lot annulé encore présents : " + string.Join(", ", presents)
                + " ; enregistrer ou fermer sans enregistrer, puis annuler de nouveau");
    }

    /// <summary>Présence relevée par UniqueId côté Revit. Cette décision ne crée jamais d'élément.</summary>
    public static ResultatRejeuLot Rejeu(TraceLot trace, IEnumerable<string> uniqueIdsPresents)
    {
        var presents = uniqueIdsPresents.ToHashSet(StringComparer.Ordinal);
        var absents = trace.Elements.Where(e => !presents.Contains(e.UniqueId)).ToArray();
        // Ne jamais rendre annulable une opération dont le Commit n'est pas confirmé.
        if (trace.Etat == "en_attente") return new(trace, "etat_indetermine", true, absents);
        if (trace.Etat is "cree" or "cree_partiel" or "elements_absents")
        {
            if (absents.Length > 0) trace = trace with { Etat = "elements_absents", DernierControle = null };
            else if (trace.Etat == "elements_absents")
                trace = trace with { Etat = trace.Refuses is { Length: > 0 } ? "cree_partiel" : "cree", DernierControle = null };
        }
        return new(trace, trace.Etat, true, absents);
    }

    /// <summary>Décision globale : aucun élément supprimable si un présent a un écart, peinture comprise.</summary>
    public static DecisionAnnulationLot Annulation(TraceLot trace, IReadOnlyList<ControleElementLot> controles)
    {
        if (trace.Etat is not ("cree" or "cree_partiel" or "elements_absents") || controles.Count != trace.Elements.Length ||
            trace.Elements.Select(e => e.UniqueId).Distinct(StringComparer.Ordinal).Count() != trace.Elements.Length)
            return new(false, []);
        foreach (var origine in trace.Elements)
        {
            var correspondants = controles.Where(c => c.Id == origine.Id && c.UniqueId == origine.UniqueId).ToArray();
            if (correspondants.Length != 1 || (correspondants[0].Existe && correspondants[0].Ecarts.Length > 0))
                return new(false, []);
        }
        return new(true, controles.Where(c => c.Existe).Select(c => c.Id).ToArray());
    }

    public static string[] Ecarts(ReleveElement origine, ReleveElement actuel)
    {
        var ecarts = new List<string>();
        if (actuel.Valeurs.TryGetValue("peint", out var peint) && bool.TryParse(peint, out var estPeint) && estPeint)
            ecarts.Add("peinture");
        if (origine.Id != actuel.Id || origine.UniqueId != actuel.UniqueId) ecarts.Add("Identité de l'élément différente.");
        if (origine.Categorie != actuel.Categorie) ecarts.Add("Catégorie différente.");
        if (origine.Type != actuel.Type) ecarts.Add("Type différent.");
        foreach (var cle in origine.Valeurs.Keys.Union(actuel.Valeurs.Keys))
            // Les anciennes traces n'ont pas ce champ. Une face non peinte n'est pas une modification.
            if (cle != "peint")
            if (!origine.Valeurs.TryGetValue(cle, out var a) || !actuel.Valeurs.TryGetValue(cle, out var b) || a != b) ecarts.Add(cle + " différent.");
        foreach (var cle in origine.Mesures.Keys.Union(actuel.Mesures.Keys))
            if (!origine.Mesures.TryGetValue(cle, out var a) || !actuel.Mesures.TryGetValue(cle, out var b) ||
                !double.IsFinite(a) || !double.IsFinite(b) || Math.Abs(a - b) > 0.001 + 1e-12) ecarts.Add(cle + " différent (tolérance 0,001 en m ou m²).");
        if (origine.Boucles.Length != actuel.Boucles.Length) ecarts.Add("Nombre de boucles différent.");
        else for (var i = 0; i < origine.Boucles.Length; i++)
        {
            var a = origine.Boucles[i]; var b = actuel.Boucles[i];
            if (a.Length != b.Length || a.Where((p, j) => !double.IsFinite(Distance(p, b[j])) || Distance(p, b[j]) > 0.001 + 1e-12).Any())
                ecarts.Add($"Géométrie de la boucle {i + 1} différente (tolérance 1 mm).");
        }
        return ecarts.ToArray();
    }
    /// <summary>
    /// Écarts qui changent la géométrie d'un élément posé : identité, catégorie, type, niveaux, décalages,
    /// axe ou contour. Les paramètres libres (marque, commentaires, mode constructif…) et l'épinglage
    /// sont ignorés : l'utilisateur doit pouvoir les renseigner sans bloquer les lots suivants.
    /// </summary>
    public static string[] EcartsGeometrie(ReleveElement origine, ReleveElement actuel)
    {
        if (origine.Boucles is [{ Length: 2 }] && actuel.Boucles is [{ Length: 2 }] && actuel.Raccords is { Length: 2 })
        {
            var a=origine.Boucles[0]; var b=actuel.Boucles[0].ToArray();
            for (var i=0;i<2;i++)
                if (Math.Abs(a[i].Z-b[i].Z)<=.001+1e-12 &&
                    ControleLot.RaccordVoile(new(a[0].X,a[0].Y),new(a[1].X,a[1].Y),new(a[i].X,a[i].Y),b[i],actuel.Raccords[i]).Conforme)
                    b[i]=a[i];
            actuel=actuel with { Boucles=[b] };
        }
        static Dictionary<string, string> Geometriques(Dictionary<string, string> valeurs) =>
            valeurs.Where(v => !v.Key.StartsWith("param_", StringComparison.Ordinal) && v.Key is not ("epingle" or "groupe_id" or "peint"))
                .ToDictionary(v => v.Key, v => v.Value, StringComparer.Ordinal);
        return Ecarts(origine with { Valeurs = Geometriques(origine.Valeurs) }, actuel with { Valeurs = Geometriques(actuel.Valeurs) });
    }
    private static double Distance(PointReleve a, PointReleve b) => Math.Sqrt(Math.Pow(a.X-b.X, 2) + Math.Pow(a.Y-b.Y, 2) + Math.Pow(a.Z-b.Z, 2));
}
