#if ECRITURE
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Chatouf.Revit.Core;
using System.Text.Json;
namespace Chatouf.Revit.Addin;
internal sealed record ResultatControle(string IdLot, string Bilan, Constat[] Constats, long[] HorsLot, int TotalHorsLot);
internal sealed class TraiteurLot5(UIApplication application, Journal journal) : ITraiteurOutils
{
    private readonly DepotLots depot = new();
    private static ResultatLecture Reponse(object valeur) => new(JsonSerializer.Serialize(valeur, DepotLots.Options), false);
    private static bool MemeDocument(Document doc, TraceLot trace) => string.Equals(doc.PathName, trace.CheminDocument, StringComparison.OrdinalIgnoreCase);
    public ResultatLecture Executer(AppelOutil appel)
    {
        try
        {
            var doc = application.ActiveUIDocument?.Document;
            if (doc is null) return ResultatLecture.Erreur("Aucun document ouvert.");
            var vue = appel.Nom == "creer_vue_controle";
            if (!vue && appel.Nom != "controler_lot") return ResultatLecture.Erreur("Outil inconnu.");
            if (vue)
            {
                if (doc.IsFamilyDocument) return ResultatLecture.Erreur("Écriture refusée dans un document de famille.");
                if (doc.IsReadOnly) return ResultatLecture.Erreur("Document en lecture seule.");
                ValidationLot.Document(doc.Title, Reglages.Charger(Reglages.DossierParDefaut).DocumentsEcriture);
            }
            ValidationLot.Objet(appel.Arguments, "id_lot");
            var id = ValidationLot.Chaine(appel.Arguments, "id_lot"); ValidationLot.Identifiant(id);
            var trace = depot.Lire(id) ?? throw new ArgumentException("Aucune trace pour ce lot.");
            if (!MemeDocument(doc, trace)) throw new ArgumentException("Chemin du document différent de celui de la trace.");
            if (trace.Etat is not ("cree" or "cree_partiel" or "elements_absents")) throw new ArgumentException(trace.Etat == "annule" ? "Lot annulé." : "État indéterminé.");
            if (trace.Demande is null) throw new ArgumentException("Lot créé avant le lot 5 : recréez-le.");
            var resultat = Controler(doc, trace);
            if (vue)
            {
                if (doc.IsModifiable) return ResultatLecture.Erreur(FileRevit.Occupe);
                return CreerVue(doc, resultat);
            }
            depot.Ecrire(trace with { DernierControle = new(DateTimeOffset.UtcNow.ToString("O"), resultat.Bilan,
                resultat.Constats.Count(c => c.Classement == "erreur"),
                resultat.Constats.Count(c => c.Classement == "a_verifier"),
                resultat.Constats.Count(c => c.Classement == "a_reprendre")) });
            return Reponse(new { id_lot = id, resultat.Bilan, resultat.Constats,
                hors_lot = new { total = resultat.TotalHorsLot, identifiants = resultat.HorsLot, classement = ControleLot.AVerifier }, tolerance_m = ControleLot.ToleranceM });
        }
        catch (ArgumentException e) { return ResultatLecture.Erreur(e.Message); }
        catch (Exception e) { journal.Ecrire("Échec du contrôle du lot.", e); return ResultatLecture.Erreur("Contrôle impossible : trace ou document illisible. Consultez le journal local."); }
    }
    internal ResultatControle Controler(Document doc, TraceLot trace)
    {
        VoileLot? voile = null; SolLot? sol = null;
        Dictionary<string, VoileLot>? voilesFiche = null;
        Dictionary<string, SolLot>? solsFiche = null;
        try
        {
            var demande = trace.Demande!.Value;
            if (trace.Fiche is not null && demande.TryGetProperty("sols",out var solsDemandes)) {
                solsFiche = solsDemandes.EnumerateArray().ToDictionary(
                    s => ValidationLot.Chaine(s,"id_fiche"),
                    s => s.GetProperty("sol").Deserialize<SolLot>(DepotLots.Options) ?? throw new ArgumentException("Sol absent."));
            }
            else if (trace.Fiche is not null) {
                voilesFiche = demande.GetProperty("voiles").EnumerateArray().ToDictionary(
                    v => ValidationLot.Chaine(v,"id_fiche"),
                    v => v.GetProperty("voile").Deserialize<VoileLot>(DepotLots.Options) ?? throw new ArgumentException("Voile absent."));
            }
            else if (demande.TryGetProperty("voiles", out _)) voile = ValidationLot.Voile(demande);
            else if (demande.TryGetProperty("sols", out _)) sol = ValidationLot.Sol(demande);
            else throw new ArgumentException();
            if (trace.Fiche is null && trace.Elements.Length != 1) throw new ArgumentException();
        }
        catch (Exception e) when (e is ArgumentException or InvalidOperationException or JsonException)
        { throw new ArgumentException("Demande conservée illisible : recréez le lot."); }
        using var niveaux = new FilteredElementCollector(doc);
        var altitudes = niveaux.OfClass(typeof(Level)).Cast<Level>().Select(n => RelevesLot4.Metres(n.ProjectElevation)).ToArray();
        var avertissements = doc.GetWarnings();
        var constats = new List<Constat>();
        var releves = new List<ReleveElement>();
        if (voilesFiche is not null)
            constats.AddRange(ControleLot.Manquants(voilesFiche.Keys, trace.Elements.Select(e => e.IdFiche), trace.Refuses));
        if (solsFiche is not null) {
            constats.AddRange(ControleLot.Manquants(solsFiche.Keys, trace.Elements.Select(e => e.IdFiche), trace.Refuses,"Sol"));
            constats.AddRange(ControleLot.Ouvertures(trace.ExtremitesLibres ?? []));
            constats.AddRange(ControleLot.Signalements(trace.Signalements ?? []));
        }
        foreach (var origine in trace.Elements)
        {
            try
            {
                if (voilesFiche is not null)
                    voile = voilesFiche[origine.IdFiche ?? throw new ArgumentException("Identifiant de fiche absent du relevé.")];
                if (solsFiche is not null)
                    sol = solsFiche[origine.IdFiche ?? throw new ArgumentException("Identifiant de sol absent du relevé.")];
                var element = doc.GetElement(origine.UniqueId);
                using var structure = (element is Wall mur ? (HostObjAttributes)mur.WallType : element is Floor dalle ? dalle.FloorType : null)?.GetCompoundStructure();
                var contexte = new ContexteControle(altitudes, structure?.LayerCount ?? 0,
                    element?.LookupParameter("086EC_Clef ModeConstructif")?.AsString(),
                    element is null ? [] : avertissements.Where(a => a.GetFailingElements().Contains(element.Id)).Select(a => a.GetDescriptionText()).ToArray());
                var actuel = element is null ? null : RelevesLot4.Lire(doc, element, []);
                if (actuel is not null) releves.Add(actuel);
                constats.AddRange(voile is not null ? ControleLot.Voile(voile, actuel, contexte) : ControleLot.Sol(sol!, actuel, contexte));
                if (element is not null) constats.AddRange(ControleLot.Peinture(element.Id.Value, TraiteurLot4.EstPeint(doc, element)));
            }
            catch { constats.Add(ControleLot.Illisible(origine.Id, "Géométrie ou paramètres indisponibles.")); }
        }
        constats.AddRange(ControleLot.DepuisFiche(trace, releves));
        var connus = ControleLot.ElementsConnus(depot.Lister(), doc.PathName);
        using var murs = new FilteredElementCollector(doc);
        using var sols = new FilteredElementCollector(doc);
        var horsLot = murs.OfClass(typeof(Wall)).WhereElementIsNotElementType().Concat(sols.OfClass(typeof(Floor)).WhereElementIsNotElementType())
            .Where(e => !ControleLot.EstConnu(e.Id.Value, e.UniqueId, connus)).Select(e => e.Id.Value).OrderBy(id => id).ToArray();
        return new(trace.IdLot, ControleLot.Bilan(constats), constats.ToArray(), horsLot.Take(50).ToArray(), horsLot.Length);
    }
    private static ResultatLecture CreerVue(Document doc, ResultatControle resultat)
    {
        using var familles = new FilteredElementCollector(doc);
        var type = familles.OfClass(typeof(ViewFamilyType)).Cast<ViewFamilyType>().FirstOrDefault(t => t.ViewFamily == ViewFamily.ThreeDimensional)
            ?? throw new ArgumentException("Type de vue 3D introuvable.");
        using var motifs = new FilteredElementCollector(doc);
        var plein = motifs.OfClass(typeof(FillPatternElement)).Cast<FillPatternElement>().FirstOrDefault(p => p.GetFillPattern().IsSolidFill)
            ?? throw new ArgumentException("Motif plein introuvable.");
        var nom = "CHATOUF_CONTROLE_" + resultat.IdLot;
        using var transaction = new Transaction(doc, "Chatouf vue de contrôle " + resultat.IdLot);
        if (transaction.Start() != TransactionStatus.Started) throw new ArgumentException("Transaction refusée.");
        try
        {
            var echecs = new EchecsLot4();
            using var options = transaction.GetFailureHandlingOptions();
            options.SetFailuresPreprocessor(echecs); options.SetClearAfterRollback(true); options.SetForcedModalHandling(false);
            transaction.SetFailureHandlingOptions(options);
            using var vues = new FilteredElementCollector(doc);
            foreach (var id in vues.OfClass(typeof(View)).Cast<View>().Where(v => v.Name == nom).Select(v => v.Id).ToArray()) doc.Delete(id);
            var vue = View3D.CreateIsometric(doc, type.Id); vue.Name = nom;
            var couleurs = new List<object>();
            var classes = resultat.Constats.GroupBy(c => c.IdElement).Select(g => (Id: g.Key, Classement: ControleLot.Bilan(g)))
                .Concat(resultat.HorsLot.Select(id => (Id: (long?)id, Classement: ControleLot.AVerifier)));
            foreach (var c in classes)
            {
                var element = c.Id is long id ? doc.GetElement(new ElementId(id)) : null;
                var couleur = ControleLot.Couleur(c.Classement);
                if (element is not null && couleur is { } rgb)
                {
                    using var reglage = new OverrideGraphicSettings();
                    var color = new Color(rgb.R, rgb.V, rgb.B);
                    reglage.SetProjectionLineColor(color); reglage.SetSurfaceForegroundPatternId(plein.Id); reglage.SetSurfaceForegroundPatternColor(color);
                    vue.SetElementOverrides(element.Id, reglage);
                }
                if (couleur is not null) couleurs.Add(new { id = element?.Id.Value, classement = c.Classement });
            }
            var vueId = vue.Id.Value;
            if (transaction.Commit() != TransactionStatus.Committed) throw new ArgumentException("Vue non validée par Revit.");
            return Reponse(new { id_lot = resultat.IdLot, vue = new { id = vueId, nom }, elements_colores = couleurs, resultat.Bilan });
        }
        catch { if (transaction.GetStatus() == TransactionStatus.Started) transaction.RollBack(); throw; }
    }
}
#endif
