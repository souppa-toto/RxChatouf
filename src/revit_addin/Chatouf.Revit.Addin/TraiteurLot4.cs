#if ECRITURE
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Chatouf.Revit.Core;
using System.Text.Json;

namespace Chatouf.Revit.Addin;

/// <summary>Exclusivement sur le fil Revit via FileRevit. Aucune transaction dans la compilation normale.</summary>
internal sealed class TraiteurLot4(UIApplication application, Journal journal) : ITraiteurOutils
{
    private readonly DepotLots depot = new();
    private static ResultatLecture Reponse(object donnees, bool erreur = false) => new(JsonSerializer.Serialize(donnees, DepotLots.Options), erreur);
    private static bool MemeDocument(Document doc, TraceLot trace) =>
        string.Equals(doc.PathName, trace.CheminDocument, StringComparison.OrdinalIgnoreCase);

    public ResultatLecture Executer(AppelOutil appel)
    {
        try
        {
            var doc = application.ActiveUIDocument?.Document;
            if (appel.Nom == "rapport_lot")
            {
                ValidationLot.Objet(appel.Arguments, "id_lot");
                var idRapport = ValidationLot.Chaine(appel.Arguments, "id_lot"); ValidationLot.Identifiant(idRapport);
                var lecture = depot.LireRapport(idRapport) ?? throw new ArgumentException("Aucune trace pour ce lot.");
                var trace = lecture.Trace;
                if (lecture.Archivee)
                    return Reponse(new { trace, etat=Etat(trace), archivee=true, date_archivage=lecture.DateArchivage,
                        document_correspondant=doc is not null && MemeDocument(doc,trace) });
                if (doc is null || !MemeDocument(doc, trace))
                    return Reponse(new { trace, etat = Etat(trace), message = "Ouvrez le document de la trace pour vérifier les éléments.", document_correspondant = false }, true);
                return Reponse(new { trace, etat = Etat(trace), document_correspondant = true, elements = Controler(doc, trace) });
            }
            // Ordre contractuel : document, projet, lecture seule, titre, arguments, identifiant.
            if (doc is null) return ResultatLecture.Erreur("Aucun document ouvert.");
            if (doc.IsFamilyDocument) return ResultatLecture.Erreur("Écriture refusée dans un document de famille.");
            if (doc.IsReadOnly) return ResultatLecture.Erreur("Document en lecture seule.");
            ValidationLot.Document(doc.Title, Reglages.Charger(Reglages.DossierParDefaut).DocumentsEcriture);
            VoileLot? voile = null; SolLot? sol = null;
            switch (appel.Nom)
            {
                case "creer_voiles": voile = ValidationLot.Voile(appel.Arguments); break;
                case "creer_sols": sol = ValidationLot.Sol(appel.Arguments); break;
                case "annuler_lot": ValidationLot.Objet(appel.Arguments, "id_lot"); break;
                default: return ResultatLecture.Erreur("Outil inconnu.");
            }
            var id = ValidationLot.Chaine(appel.Arguments, "id_lot"); ValidationLot.Identifiant(id);
            var existante = depot.Lire(id);
            if (appel.Nom == "annuler_lot") return Annuler(doc, existante ?? throw new ArgumentException("Aucune trace pour ce lot."));
            if (existante is not null) return Rejouer(doc, existante, depot);
            if (doc.IsModifiable) return ResultatLecture.Erreur(FileRevit.Occupe);
            // Refus des fichiers encore sans chemin : le contrôle de provenance serait ambigu.
            if (string.IsNullOrEmpty(doc.PathName)) return ResultatLecture.Erreur("Enregistrez vous-même le document autorisé par documents_ecriture avant cet essai.");
            var recreation = ComparaisonLot.Recreation(depot.Archives(id), doc.PathName, uid => doc.GetElement(uid) is not null);
            if (!recreation.Autorisee) return ResultatLecture.Erreur(recreation.Raison);
            Func<Element> creer = voile is not null ? PreparerVoile(doc, voile) : PreparerSol(doc, sol!);
            return Creer(doc, id, appel.Nom, creer, appel.Arguments);
        }
        catch (ArgumentException e) { return ResultatLecture.Erreur(e.Message); }
        catch (Exception e)
        {
            journal.Ecrire("Échec d'un outil du lot 4.", e);
            return ResultatLecture.Erreur("Opération du lot impossible. Consultez le journal local et rapport_lot avec le même identifiant avant tout nouvel essai.");
        }
    }

    private static string Etat(TraceLot trace) => trace.Etat == "en_attente" ? "etat_indetermine" : trace.Etat;
    internal static ResultatLecture Rejouer(Document doc, TraceLot trace, DepotLots depot)
    {
        if (!MemeDocument(doc, trace)) return ResultatLecture.Erreur("Rejeu refusé : chemin du document différent de celui de la trace.");
        var presents = trace.Elements.Where(e => doc.GetElement(e.UniqueId) is not null).Select(e => e.UniqueId);
        var resultat = ComparaisonLot.Rejeu(trace, presents);
        if (resultat.Trace != trace) depot.Ecrire(resultat.Trace);
        return Reponse(resultat, resultat.Etat is "elements_absents" or "etat_indetermine");
    }

    /// <summary>Inspection Revit uniquement ; une géométrie illisible laisse l'annulation refusée.</summary>
    internal static bool EstPeint(Document doc, Element element)
    {
        using var options = new Options { ComputeReferences = true, IncludeNonVisibleObjects = true, DetailLevel = ViewDetailLevel.Fine };
        using var geometrie = element.get_Geometry(options) ?? throw new InvalidOperationException("Géométrie indisponible pour la peinture.");
        var nombreFaces = 0; var peint = false;
        void Parcourir(GeometryElement objets)
        {
            foreach (GeometryObject objet in objets)
            {
                if (objet is Solid solide)
                    foreach (Face face in solide.Faces)
                    {
                        nombreFaces++;
                        if (doc.IsPainted(element.Id, face)) peint = true;
                    }
                else if (objet is GeometryInstance instance)
                {
                    // GetSymbolGeometry sans transformation conserve les références des faces.
                    using var symbole = instance.GetSymbolGeometry();
                    Parcourir(symbole);
                }
            }
        }
        Parcourir(geometrie);
        if (nombreFaces == 0) throw new InvalidOperationException("Aucune face inspectable pour la peinture.");
        return peint;
    }
    internal static T Trouver<T>(Document doc, string nom, string nature) where T : Element
    {
        using var collecteur = new FilteredElementCollector(doc);
        var elements = collecteur.OfClass(typeof(T)).Cast<T>().Where(e => e.Name == nom).Take(2).ToArray();
        if (elements.Length == 0) throw new ArgumentException($"{nature} introuvable : {nom}. Aucun repli.");
        if (elements.Length != 1) throw new ArgumentException($"Nom de {nature} en double : {nom}. Aucun repli.");
        return elements[0];
    }
    private static void Monocouche(HostObjAttributes type)
    {
        using var structure = type.GetCompoundStructure();
        if (structure is null || structure.LayerCount != 1)
            throw new ArgumentException("Type refusé : une structure composée à exactement une couche est requise (EF-9, D-028).");
    }
    internal static Func<Element> PreparerVoile(Document doc, VoileLot v)
    {
        var type = Trouver<WallType>(doc, v.Type, "type de voile");
        if (type.Kind != WallKind.Basic) throw new ArgumentException("Type de voile refusé : WallType Basic requis.");
        Monocouche(type);
        var bas = Trouver<Level>(doc, v.NiveauBas, "niveau bas"); var haut = Trouver<Level>(doc, v.NiveauHaut, "niveau haut");
        if (haut.ProjectElevation <= bas.ProjectElevation) throw new ArgumentException("Le niveau haut doit être supérieur au niveau bas.");
        var decalage = RelevesLot4.Interne(v.DecalageHaut); var decalageBas = RelevesLot4.Interne(v.DecalageBas); var hauteur = haut.ProjectElevation - bas.ProjectElevation + decalage - decalageBas;
        if (!double.IsFinite(hauteur) || hauteur <= 0) throw new ArgumentException("Hauteur résultante non positive ou non finie.");
        var debut = new XYZ(RelevesLot4.Interne(v.Debut.X), RelevesLot4.Interne(v.Debut.Y), bas.ProjectElevation);
        var fin = new XYZ(RelevesLot4.Interne(v.Fin.X), RelevesLot4.Interne(v.Fin.Y), bas.ProjectElevation);
        if (debut.DistanceTo(fin) <= doc.Application.ShortCurveTolerance) throw new ArgumentException("Voile trop court pour la tolérance de Revit.");
        return () =>
        {
            using var ligne = Line.CreateBound(debut, fin);
            var mur = Wall.Create(doc, ligne, type.Id, bas.Id, hauteur, decalageBas, false, v.Structurel);
            var contrainte = RelevesLot4.Parametre(mur, BuiltInParameter.WALL_HEIGHT_TYPE);
            var offset = RelevesLot4.Parametre(mur, BuiltInParameter.WALL_TOP_OFFSET);
            contrainte.Set(haut.Id); offset.Set(decalage);
            var baseOffset = RelevesLot4.Parametre(mur, BuiltInParameter.WALL_BASE_OFFSET); baseOffset.Set(decalageBas);
            if (Math.Abs(baseOffset.AsDouble() - decalageBas) > 1e-9) throw new InvalidOperationException("Décalage bas non appliqué.");
            if (contrainte.AsElementId() != haut.Id || Math.Abs(offset.AsDouble() - decalage) > 1e-9)
                throw new InvalidOperationException("Contraintes hautes du voile non appliquées.");
            return mur;
        };
    }
    internal static Func<Element> PreparerSol(Document doc, SolLot s)
    {
        ValidationLot.Contours(s.Contour,s.Tremies);
        if (!double.IsFinite(s.Decalage)) throw new ArgumentException("Décalage de sol non fini.");
        var type = Trouver<FloorType>(doc, s.Type, "type de sol"); Monocouche(type);
        var niveau = Trouver<Level>(doc, s.Niveau, "niveau");
        return () =>
        {
            var boucles = new List<CurveLoop>();
            try
            {
                foreach (var points in new[] { s.Contour }.Concat(s.Tremies))
                {
                    var boucle = new CurveLoop(); boucles.Add(boucle);
                    for (var i = 0; i < points.Length - 1; i++)
                    {
                        XYZ Point(PointLot p) => new(RelevesLot4.Interne(p.X), RelevesLot4.Interne(p.Y), niveau.ProjectElevation);
                        var a = Point(points[i]); var b = Point(points[i + 1]);
                        if (a.DistanceTo(b) <= doc.Application.ShortCurveTolerance) throw new ArgumentException("Segment de contour trop court pour Revit.");
                        var ligne = Line.CreateBound(a, b); boucle.Append(ligne);
                    }
                    if (boucle.IsCounterclockwise(XYZ.BasisZ) != (boucles.Count == 1)) boucle.Flip();
                }
                if (!BoundaryValidation.IsValidHorizontalBoundary(boucles)) throw new ArgumentException("Contours refusés par BoundaryValidation.");
                // À essayer sur le poste : interprétation des boucles intérieures et paramètre structurel.
                var sol = Floor.Create(doc, boucles, type.Id, niveau.Id, s.Structurel, null, 0);
                var decalage = RelevesLot4.Parametre(sol, BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM);
                var valeur = RelevesLot4.Interne(s.Decalage);
                decalage.Set(valeur);
                if (Math.Abs(decalage.AsDouble()-valeur)>1e-9) throw new InvalidOperationException("Décalage du sol non appliqué.");
                return sol;
            }
            finally { foreach (var boucle in boucles) boucle.Dispose(); }
        };
    }

    private ResultatLecture Creer(Document doc, string id, string nom, Func<Element> creer, System.Text.Json.JsonElement demande)
    {
        using var transaction = new Transaction(doc, "Chatouf " + nom + " " + id);
        var echecs = Demarrer(transaction); var tracePreparee = false;
        try
        {
            var element = creer(); doc.Regenerate();
            var releve = RelevesLot4.Lire(doc, element, []);
            var trace = new TraceLot(id, "en_attente", doc.PathName, [releve], demande.Clone());
            depot.Ecrire(trace, nouveau: true); tracePreparee = true;
            var etat = transaction.Commit();
            if (etat != TransactionStatus.Committed)
            {
                RetourArriere(transaction);
                if (transaction.GetStatus() == TransactionStatus.RolledBack) { depot.Supprimer(id); tracePreparee = false; }
                return Reponse(new { message = "Transaction non validée : " + etat + ".", erreurs = echecs.Erreurs, avertissements = echecs.Avertissements }, true);
            }
            // Revit peut attribuer des paramètres (marque, etc.) pendant la validation.
            try { releve = RelevesLot4.Lire(doc, element, echecs.Avertissements.ToArray()); }
            catch (Exception e) { journal.Ecrire("Relecture après Commit impossible ; relevé avant Commit conservé.", e); }
            trace = trace with { Etat = "cree", Elements = [releve with { Avertissements = echecs.Avertissements.ToArray() }] };
            try { depot.Ecrire(trace); }
            catch (Exception e)
            {
                journal.Ecrire("Lot créé, trace finale non écrite ; trace en_attente conservée.", e);
                return ResultatLecture.Erreur("Création validée, mais trace encore en_attente. Interrogez rapport_lot avec le même identifiant ; ne renvoyez pas l'écriture.");
            }
            return Reponse(new { trace, etat = trace.Etat, rejeu = false });
        }
        catch
        {
            RetourArriere(transaction);
            // En cas d'état non terminal, conserver la trace plutôt qu'autoriser un doublon.
            if (tracePreparee && transaction.GetStatus() == TransactionStatus.RolledBack) depot.Supprimer(id);
            throw;
        }
    }

    private sealed record Controle(long Id, string UniqueId, bool Existe, ReleveElement? Actuel, string[] Ecarts);
    private static Controle[] Controler(Document doc, TraceLot trace) => trace.Elements.Select(releve =>
    {
        var element = doc.GetElement(releve.UniqueId);
        if (element is null) return new Controle(releve.Id, releve.UniqueId, false, null, ["Élément absent."]);
        try
        {
            var actuel = RelevesLot4.Lire(doc, element, []);
            actuel.Valeurs["peint"] = EstPeint(doc, element) ? "true" : "false";
            return new Controle(releve.Id, releve.UniqueId, true, actuel, ComparaisonLot.Ecarts(releve, actuel));
        }
        catch { return new Controle(releve.Id, releve.UniqueId, true, null, ["Relevé actuel impossible : géométrie, peinture ou paramètres différents ou indisponibles."]); }
    }).ToArray();

    private ResultatLecture Annuler(Document doc, TraceLot trace)
    {
        if (!MemeDocument(doc, trace)) return ResultatLecture.Erreur("Annulation refusée : chemin du document différent de celui de la trace.");
        if (trace.Etat == "annule")
        {
            if (trace.Elements.Any(e => doc.GetElement(e.UniqueId) is not null))
                return ResultatLecture.Erreur("Trace annulée mais éléments encore présents : vérification manuelle requise.");
            depot.Archiver(trace);
            return Reponse(new { trace, message = "Trace du lot déjà annulé archivée.", dependants_internes = Array.Empty<string>() });
        }
        if (trace.Etat is not ("cree" or "cree_partiel" or "elements_absents")) return Reponse(new { trace, etat = Etat(trace), message = "Annulation refusée : état indéterminé, vérification manuelle requise." }, true);
        if (doc.IsModifiable) return ResultatLecture.Erreur(FileRevit.Occupe);
        var controles = Controler(doc, trace);
        var decision = ComparaisonLot.Annulation(trace, controles.Select(c => new ControleElementLot(c.Id,c.UniqueId,c.Existe,c.Ecarts)).ToArray());
        if (!decision.Autorisee)
            return Reponse(new { message = "Annulation refusée : élément présent modifié, peint ou illisible. Rien de supprimé.", elements = controles }, true);
        if (decision.IdsASupprimer.Length == 0)
        {
            var vide = trace with { Etat = "annule" };
            depot.Archiver(vide);
            return Reponse(new { trace = vide, message = "Aucun élément présent ; trace archivée sans transaction.", dependants_internes = Array.Empty<string>() });
        }
        using var transaction = new Transaction(doc, "Chatouf annuler_lot " + trace.IdLot);
        var echecs = Demarrer(transaction);
        try
        {
            var ids = decision.IdsASupprimer.Select(id => new ElementId(id)).ToArray();
            var lotEstSol = ids.All(id => doc.GetElement(id) is Floor);
            // Delete cascade vers les dépendants : liste du sketch inchangée, plus uniquement
            // les Element exacts sans catégorie et non types pour un sol (D-035).
            var autorises = ids.Select(i => i.Value).ToHashSet();
            var dependantsEsquisses = new HashSet<long>();
            var sourcesCotes = new Dictionary<long, List<string>>();
            foreach (var id in ids)
                if (doc.GetElement(id) is Floor floor && doc.GetElement(floor.SketchId) is Sketch sketch)
                {
                    var autorisesSol = new HashSet<long> { floor.Id.Value, sketch.Id.Value };
                    var dependantsSketch = sketch.GetDependentElements(null);
                    var idsDependants = dependantsSketch.Select(d => d.Value).ToHashSet();
                    dependantsEsquisses.UnionWith(idsDependants);
                    foreach (var dependant in dependantsSketch)
                        if (doc.GetElement(dependant) is CurveElement || doc.GetElement(dependant) is SketchPlane) autorisesSol.Add(dependant.Value);
                    autorises.UnionWith(autorisesSol);
                    // OST_WeakDims : Automatic Sketch Dimensions (RevitAPI 2027).
                    // Compléter les dépendants par les cotes de cette catégorie dans le document.
                    using var cotes = new FilteredElementCollector(doc);
                    var cotesDocument = cotes.OfClass(typeof(Dimension))
                        .OfCategory(BuiltInCategory.OST_WeakDims).ToElementIds().Select(d => d.Value).ToHashSet();
                    var candidatsCotes = idsDependants.Union(cotesDocument);
                    foreach (var candidat in candidatsCotes)
                    {
                        if (doc.GetElement(new ElementId(candidat)) is not Dimension cote) continue;
                        if (!sourcesCotes.TryGetValue(candidat, out var sources)) sourcesCotes[candidat] = sources = new();
                        if (idsDependants.Contains(candidat)) sources.Add("dépendants esquisse " + sketch.Id.Value);
                        if (cotesDocument.Contains(candidat)) sources.Add("document OST_WeakDims pour esquisse " + sketch.Id.Value);
                        if (cote.Category?.BuiltInCategory != BuiltInCategory.OST_WeakDims) continue;
                        // OwnerViewId expose la vue propriétaire, pas un propriétaire générique :
                        // seule une égalité exacte avec cette esquisse est admise.
                        var appartient = idsDependants.Contains(candidat) || cote.OwnerViewId == sketch.Id;
                        var references = appartient ? Array.Empty<long>() : cote.References.Cast<Reference>().Select(r => r.ElementId.Value).ToArray();
                        // Ne jamais étendre cet ensemble avec les cotes ou les objets d'un autre sol.
                        if (ValidationLot.CoteEsquisseAutorisee(lotEstSol, true, true, appartient, references, autorisesSol))
                            autorises.Add(candidat);
                    }
                }
            // Delete invalide les objets supprimés : conserver les métadonnées avant l'appel,
            // y compris celles des dépendants que GetDependentElements ne prévoirait pas.
            using var occurrences = new FilteredElementCollector(doc);
            using var types = new FilteredElementCollector(doc);
            string Decrire(Element e)
            {
                var description = $"{e.Id.Value} : classe {e.GetType().Name}, catégorie {e.Category?.Name ?? "sans catégorie"}";
                if (e is not Dimension cote) return description;
                description += $", BuiltInCategory={e.Category?.BuiltInCategory.ToString() ?? "sans catégorie"}, dépendant esquisse={(dependantsEsquisses.Contains(e.Id.Value) ? "oui" : "non")}";
                description += ", sources=" + (sourcesCotes.TryGetValue(e.Id.Value, out var sources) ? string.Join(" / ", sources) : "aucune");
                description += ", OwnerViewId=" + cote.OwnerViewId.Value;
                try
                {
                    var references = cote.References.Cast<Reference>().ToArray();
                    description += ", références=[" + string.Join(" ; ", references.Take(8).Select(r => {
                        var cible = doc.GetElement(r.ElementId);
                        return $"{r.ElementId.Value} : classe {cible?.GetType().FullName ?? "indisponible"}, catégorie {cible?.Category?.Name ?? "sans catégorie"}";
                    })) + (references.Length > 8 ? " ; limitées à 8 sur " + references.Length : "") + "]";
                }
                catch (Exception ex) { description += ", références illisibles : " + ex.GetType().Name; }
                return description;
            }
            var descriptions = occurrences.WhereElementIsNotElementType().Concat(types.WhereElementIsElementType())
                .ToDictionary(e => e.Id.Value, e => new
                {
                    Description = Decrire(e),
                    ClasseExacte = e.GetType().Name, ACategorie = e.Category is not null, EstType = e is ElementType
                });
            var supprimes = doc.Delete(ids);
            bool Interne(ElementId id) => descriptions.TryGetValue(id.Value, out var meta) &&
                ValidationLot.DependantInterneSol(lotEstSol, meta.ClasseExacte, meta.ACategorie, meta.EstType);
            var dependantsInternes = supprimes.Where(i => !autorises.Contains(i.Value) && Interne(i))
                .OrderBy(i => i.Value).Select(i => descriptions[i.Value].Description).ToArray();
            var horsLot = supprimes.Where(i => !autorises.Contains(i.Value) && !Interne(i)).OrderBy(i => i.Value).ToArray();
            if (horsLot.Length > 0)
                throw new ArgumentException("Annulation refusée : Revit supprimerait aussi des éléments dépendants hors du lot. " +
                    string.Join(" ; ", horsLot.Take(20).Select(i => descriptions.TryGetValue(i.Value, out var meta) ? meta.Description :
                        $"{i.Value} : classe et catégorie indisponibles avant suppression")) +
                    (horsLot.Length > 20 ? $" ; liste limitée à 20 sur {horsLot.Length}." : "."));
            doc.Regenerate();
            if (ids.Any(i => doc.GetElement(i) is not null)) throw new InvalidOperationException("Disparition des éléments non confirmée.");
            depot.Ecrire(trace with { Etat = "en_attente" });
            var etat = transaction.Commit();
            if (etat != TransactionStatus.Committed)
            {
                RetourArriere(transaction);
                if (transaction.GetStatus() == TransactionStatus.RolledBack) depot.Ecrire(trace);
                return Reponse(new { message = "Annulation non validée : " + etat + ".", erreurs = echecs.Erreurs }, true);
            }
            var annulee = trace with { Etat = "annule" };
            try { depot.Archiver(annulee); }
            catch (Exception e)
            {
                journal.Ecrire("Annulation validée, archivage de la trace non terminé.", e);
                return ResultatLecture.Erreur("Éléments supprimés, mais archivage non terminé. Consultez rapport_lot ; une trace annule peut être archivée par annuler_lot, une trace en_attente nécessite une vérification manuelle.");
            }
            return Reponse(new { trace = annulee, message = "Lot annulé, disparition des éléments vérifiée et trace archivée.", avertissements = echecs.Avertissements, dependants_internes = dependantsInternes });
        }
        catch
        {
            RetourArriere(transaction);
            if (transaction.GetStatus() == TransactionStatus.RolledBack && depot.Lire(trace.IdLot)?.Etat == "en_attente") depot.Ecrire(trace);
            throw;
        }
    }

    internal static EchecsLot4 Demarrer(Transaction transaction)
    {
        if (transaction.Start() != TransactionStatus.Started) throw new InvalidOperationException("Démarrage de transaction refusé.");
        var echecs = new EchecsLot4();
        using var options = transaction.GetFailureHandlingOptions();
        options.SetFailuresPreprocessor(echecs); options.SetClearAfterRollback(true); options.SetForcedModalHandling(false);
        transaction.SetFailureHandlingOptions(options); return echecs;
    }
    private static void RetourArriere(Transaction transaction)
    {
        if (transaction.GetStatus() == TransactionStatus.Started) transaction.RollBack();
    }
}

internal sealed class EchecsLot4 : IFailuresPreprocessor
{
    public List<string> Avertissements { get; } = [];
    public List<string> Erreurs { get; } = [];
    public FailureProcessingResult PreprocessFailures(FailuresAccessor failuresAccessor)
    {
        foreach (var message in failuresAccessor.GetFailureMessages())
        {
            if (message.GetSeverity() == FailureSeverity.Warning)
            {
                Avertissements.Add(message.GetDescriptionText()); failuresAccessor.DeleteWarning(message);
            }
            else Erreurs.Add(message.GetDescriptionText());
        }
        return Erreurs.Count > 0 ? FailureProcessingResult.ProceedWithRollBack : FailureProcessingResult.Continue;
    }
}
#endif
