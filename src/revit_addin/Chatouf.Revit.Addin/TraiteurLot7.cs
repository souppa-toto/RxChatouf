#if ECRITURE
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Chatouf.Revit.Core;
using System.Diagnostics;
using System.Text.Json;
namespace Chatouf.Revit.Addin;
internal sealed class TraiteurLot7(UIApplication application, Journal journal) : ITraiteurOutils
{
    private readonly DepotLots depot = new();
    public ResultatLecture Executer(AppelOutil appel)
    {
        var temps=Stopwatch.StartNew();
        try {
            if (appel.Nom is not ("creer_lot" or "promouvoir_types" or "lire_elements")) throw new ArgumentException("Outil inconnu.");
            var doc=application.ActiveUIDocument?.Document ?? throw new ArgumentException("Aucun document ouvert.");
            // Lecture seule, sans garde de nom : lit aussi la référence ouverte en lecture seule (scénario S4).
            if (appel.Nom=="lire_elements") return LireElements(doc,appel.Arguments);
            if (doc.IsFamilyDocument || doc.IsReadOnly) throw new ArgumentException("Document non modifiable.");
            var reglages=Reglages.Charger(Reglages.DossierParDefaut);
            ValidationLot.Document(doc.Title,reglages.DocumentsEcriture);
            if (appel.Nom=="promouvoir_types") return Promouvoir(doc,reglages,appel.Arguments,temps);
            ValidationLot.Objet(appel.Arguments,"fiche","empreinte","lot");
            var lot=ValidationLot.Chaine(appel.Arguments,"lot"); FicheValidee.VerifierLot(lot);
            var fiche=FicheValidee.Lire(reglages.DossierFiches,ValidationLot.Chaine(appel.Arguments,"fiche"),ValidationLot.Chaine(appel.Arguments,"empreinte"));
            var estSol=lot.StartsWith("sols-",StringComparison.Ordinal);
            var id=fiche.Nom+"-"+lot;
            var existante=depot.Lire(id);
            if (existante is not null) {
                if (existante.Empreinte!=fiche.Empreinte) throw new ArgumentException("Trace issue d'une autre empreinte de fiche : annulez le lot avant de le recréer.");
                return TraiteurLot4.Rejouer(doc,existante,depot);
            }
            if (doc.IsModifiable) throw new ArgumentException(FileRevit.Occupe);
            if (string.IsNullOrEmpty(doc.PathName)) throw new ArgumentException("Enregistrez la copie du document avant création.");
            var recreation=ComparaisonLot.Recreation(depot.Archives(id),doc.PathName,uid=>doc.GetElement(uid) is not null);
            if (!recreation.Autorisee) throw new ArgumentException(recreation.Raison);
            VoileLot[] voiles=[]; SolLot[] sols=[]; string[] ids;
            ExtremiteLibreSol[] extremites=[]; SignalementSol[] signalements=[];
            JsonElement demande;
            if (estSol) {
                var definition=fiche.Sol(lot);
                var prerequis=fiche.AutoriserSols(lot,doc.PathName,n=>depot.Lire(fiche.Nom+"-"+n));
                var segments=RelireVoiles(doc,fiche,prerequis);
                var calcul=ContoursSols.Calculer(segments,fiche.ZonesPourSol(lot),ReglagesSols(definition.DecalageM),fiche.CagesPourSol(),fiche.JointsPourSol());
                extremites=calcul.ExtremitesLibres; signalements=calcul.Signalements ?? [];
                sols=calcul.Sols.Select(s=>new SolLot(definition.Type,definition.Niveau,true,s.Contour,s.Tremies,s.Decalage)).ToArray();
                ids=Enumerable.Range(1,sols.Length).Select(i=>"sol-"+i.ToString("D4",System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                demande=JsonSerializer.SerializeToElement(new {
                    sols=ids.Select((ident,i)=>new { id_fiche=ident,sol=sols[i],calcul.Sols[i].Surface,calcul.Sols[i].VoilesBord,calcul.Sols[i].Zone }).ToArray()
                },DepotLots.Options);
            } else {
                voiles=fiche.Lot(lot); ids=fiche.Identifiants(lot);
                var essai=lot=="voiles-essai" ? null : depot.Lire(fiche.Nom+"-voiles-essai");
                FicheValidee.AutoriserSuite(lot,essai);
                if (essai is not null && (!string.Equals(essai.CheminDocument,doc.PathName,StringComparison.OrdinalIgnoreCase) || essai.Empreinte!=fiche.Empreinte)) throw new ArgumentException("Essai provenant d'un autre document ou d'une autre fiche.");
                demande=JsonSerializer.SerializeToElement(new { voiles=ids.Select((ident,i)=>new { id_fiche=ident, classement=fiche.ClasseVoile(ident), voile=voiles[i] }).ToArray() },DepotLots.Options);
            }
            ResultatLecture Reponse(string etat, int crees, RefusLot[] refuses) => new(JsonSerializer.Serialize(new {
                etat, id_lot=id, nb_demandes=ids.Length, nb_crees=crees, nb_refuses=refuses.Length,
                refuses=refuses.Take(50).ToArray(), extremites_libres=extremites, signalements,
                constats=ControleLot.Ouvertures(extremites).Concat(ControleLot.Signalements(signalements)).ToArray(),
                duree_secondes=temps.Elapsed.TotalSeconds },DepotLots.Options),false);
            // Préparation avant toute transaction : un type ou un niveau absent refuse le lot entier,
            // sans laisser de trace qui bloquerait une nouvelle tentative.
            var preparations=estSol ? sols.Select(s=>TraiteurLot4.PreparerSol(doc,s)).ToArray()
                : voiles.Select(v=>TraiteurLot4.PreparerVoile(doc,v)).ToArray();
            var refus=new List<RefusLot>(); var elements=new List<ReleveElement>();
            var coffre=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"..","Coffre BIM","README.md"));
            var version=File.Exists(coffre) ? File.ReadLines(coffre).FirstOrDefault(l=>l.Contains("version",StringComparison.OrdinalIgnoreCase)) ?? "inconnue" : "inconnue";
            // Types de travail (tâche 6) : AI_<type de la fiche>, vérifié ou à créer par duplication du type de la fiche.
            var typesFiche=(estSol ? sols.Select(s=>s.Type) : voiles.Select(v=>v.Type)).Distinct(StringComparer.Ordinal).ToArray();
            var typesAi=typesFiche.ToDictionary(t=>t,TypesAi.Nom,StringComparer.Ordinal);
            var aCreer=typesFiche.Where(t=>!TypeAiPresent(doc,t,typesAi[t],estSol)).ToArray();
            var trace=new TraceLot(id,"en_attente",doc.PathName,[],demande,fiche.Nom,fiche.Empreinte,lot,[],version,ExtremitesLibres:extremites,Signalements:signalements,
                TypesAi:typesAi.Values.OrderBy(t=>t,StringComparer.Ordinal).ToArray());
            // Les prérequis vides doivent aussi pouvoir être contrôlés avant un lot de sols.
            // Un calcul sans face conserve sa trace et ses extrémités libres sans transaction Revit.
            if (ids.Length==0) {
                trace=trace with { Etat="cree" }; depot.Ecrire(trace,true);
                return Reponse(trace.Etat,0,[]);
            }
            using var groupe=new TransactionGroup(doc,"Chatouf "+id);
            if (groupe.Start()!=TransactionStatus.Started) throw new ArgumentException("Groupe refusé.");
            depot.Ecrire(trace,true);
            try {
                if (aCreer.Length>0) {
                    using var types=new Transaction(doc,"Chatouf types de travail "+id);
                    var echecsTypes=TraiteurLot4.Demarrer(types);
                    foreach(var t in aCreer) {
                        ElementType source=estSol ? TraiteurLot4.Trouver<FloorType>(doc,t,"type de sol") : TraiteurLot4.Trouver<WallType>(doc,t,"type de voile");
                        source.Duplicate(typesAi[t]);
                    }
                    if (types.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Types de travail refusés par Revit : "+string.Join("; ",echecsTypes.Erreurs));
                }
                // Les éléments sont créés dans le type de travail ; la demande garde le type de la fiche.
                preparations=estSol ? sols.Select(s=>TraiteurLot4.PreparerSol(doc,s with { Type=typesAi[s.Type] })).ToArray()
                    : voiles.Select(v=>TraiteurLot4.PreparerVoile(doc,v with { Type=typesAi[v.Type] })).ToArray();
                for(var i=0;i<ids.Length;i++) {
                    using var transaction=new Transaction(doc,"Chatouf "+ids[i]);
                    try {
                        if(transaction.Start()!=TransactionStatus.Started) throw new InvalidOperationException("Transaction refusée.");
                        var echecs=new EchecsLot4();
                        using var options=transaction.GetFailureHandlingOptions();
                        options.SetFailuresPreprocessor(echecs); options.SetClearAfterRollback(true); options.SetForcedModalHandling(false); transaction.SetFailureHandlingOptions(options);
                        using var sousTransaction=new SubTransaction(doc);
                        sousTransaction.Start(); var element=preparations[i](); doc.Regenerate();
                        if(sousTransaction.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Sous-transaction refusée.");
                        if(transaction.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Élément refusé par Revit : "+string.Join("; ",echecs.Erreurs));
                        var releve=RelevesLot4.Lire(doc,element,echecs.Avertissements.ToArray());
                        elements.Add(releve with { IdFiche = ids[i] });
                    } catch(Exception e) {
                        if(transaction.GetStatus()==TransactionStatus.Started) transaction.RollBack();
                        if(transaction.GetStatus()!=TransactionStatus.RolledBack) throw;
                        refus.Add(new(ids[i],e.Message.Length>500 ? e.Message[..500] : e.Message));
                    }
                }
                trace=trace with { Elements=elements.ToArray(), Refuses=refus.ToArray() };
                depot.Ecrire(trace);
                if(groupe.Assimilate()!=TransactionStatus.Committed) throw new InvalidOperationException("Groupe non validé.");
            } catch {
                if(groupe.GetStatus()==TransactionStatus.Started) groupe.RollBack();
                if(groupe.GetStatus()==TransactionStatus.RolledBack) depot.Supprimer(id);
                throw;
            }
            trace=trace with { Etat=refus.Count==0 ? "cree" : "cree_partiel" }; depot.Ecrire(trace);
            return Reponse(trace.Etat,elements.Count,refus.ToArray());
        } catch(ArgumentException e) { return ResultatLecture.Erreur(e.Message); }
        catch(Exception e) { journal.Ecrire(appel.Nom+" interrompu.",e); return ResultatLecture.Erreur(appel.Nom+" interrompu : consultez les traces et le journal avant tout nouvel essai."); }
    }

    /// <summary>
    /// Un type de travail déjà présent doit être de la même nature et de la même structure que le type de la fiche
    /// (même nombre de couches, même épaisseur) ; sinon refus avant toute transaction.
    /// </summary>
    private static bool TypeAiPresent(Document doc, string source, string nomAi, bool sol)
    {
        HostObjAttributes origine=sol ? TraiteurLot4.Trouver<FloorType>(doc,source,"type de sol") : TraiteurLot4.Trouver<WallType>(doc,source,"type de voile");
        using var collecteur=new FilteredElementCollector(doc);
        var memes=collecteur.OfClass(sol ? typeof(FloorType) : typeof(WallType)).Cast<HostObjAttributes>().Where(t=>t.Name==nomAi).Take(2).ToArray();
        if (memes.Length==0) return false;
        if (memes.Length>1) throw new ArgumentException("Type de travail en double : "+nomAi+". Aucun repli.");
        using var a=origine.GetCompoundStructure(); using var b=memes[0].GetCompoundStructure();
        var memeNature=sol || ((WallType)memes[0]).Kind==((WallType)origine).Kind;
        if (a is null || b is null || !memeNature || a.LayerCount!=b.LayerCount || Math.Abs(a.GetWidth()-b.GetWidth())>1e-9)
            throw new ArgumentException("Type de travail "+nomAi+" différent de "+source+" (nature, couches ou épaisseur) : renommez-le ou supprimez-le avant création.");
        return true;
    }

    /// <summary>
    /// promouvoir_types : contrôle relancé sur chaque lot de la fiche (D-017 A2), refus si une erreur reste ouverte
    /// sans motif (D-013), puis AI_X vers X dans une transaction. Un élément d'un autre type est laissé tel quel (EF-14).
    /// </summary>
    private ResultatLecture Promouvoir(Document doc, Reglages reglages, JsonElement arguments, Stopwatch temps)
    {
        var motifFourni=arguments.ValueKind==JsonValueKind.Object && arguments.TryGetProperty("motif_ecarts_acceptes",out _);
        if (motifFourni) ValidationLot.Objet(arguments,"fiche","empreinte","motif_ecarts_acceptes");
        else ValidationLot.Objet(arguments,"fiche","empreinte");
        var fiche=FicheValidee.Lire(reglages.DossierFiches,ValidationLot.Chaine(arguments,"fiche"),ValidationLot.Chaine(arguments,"empreinte"));
        string? motif=null;
        if (motifFourni) {
            var valeur=arguments.GetProperty("motif_ecarts_acceptes");
            if (valeur.ValueKind!=JsonValueKind.String) throw new ArgumentException("motif_ecarts_acceptes : chaîne attendue.");
            motif=valeur.GetString();
        }
        TypesAi.Decider(0,motif); // Motif contrôlé avant tout calcul.
        if (doc.IsModifiable) throw new ArgumentException(FileRevit.Occupe);
        if (string.IsNullOrEmpty(doc.PathName)) throw new ArgumentException("Enregistrez la copie du document avant la promotion.");
        var traces=depot.Lister().Where(t=>t.Fiche==fiche.Nom && t.Empreinte==fiche.Empreinte && t.Etat!="annule" &&
            string.Equals(t.CheminDocument,doc.PathName,StringComparison.OrdinalIgnoreCase)).OrderBy(t=>t.IdLot,StringComparer.Ordinal).ToArray();
        if (traces.Length==0) throw new ArgumentException("Aucun lot de cette fiche dans ce document.");
        var bloques=traces.Where(t=>t.Etat is not ("cree" or "cree_partiel")).Select(t=>t.IdLot+" ("+t.Etat+")").ToArray();
        if (bloques.Length>0) throw new ArgumentException("Promotion refusée : lots à rejouer, contrôler ou annuler d'abord : "+string.Join(", ",bloques)+".");

        // Contrôle relancé et enregistré, comme controler_lot.
        var controleur=new TraiteurLot5(application,journal);
        var bilans=new List<object>(); var nbErreurs=0;
        for (var i=0;i<traces.Length;i++) {
            if (traces[i].Demande is null) throw new ArgumentException("Lot sans demande conservée : "+traces[i].IdLot+".");
            var resultat=controleur.Controler(doc,traces[i]);
            var erreurs=resultat.Constats.Where(c=>c.Classement==ControleLot.Erreur).ToArray();
            traces[i]=traces[i] with { DernierControle=new(DateTimeOffset.UtcNow.ToString("O"),resultat.Bilan,erreurs.Length,
                resultat.Constats.Count(c=>c.Classement==ControleLot.AVerifier),resultat.Constats.Count(c=>c.Classement==ControleLot.AReprendre)) };
            depot.Ecrire(traces[i]);
            nbErreurs+=erreurs.Length;
            bilans.Add(new { id_lot=traces[i].IdLot, bilan=resultat.Bilan, nb_erreur=erreurs.Length, erreurs=erreurs.Take(20).ToArray() });
        }
        var decision=TypesAi.Decider(nbErreurs,motif);
        if (!decision.Autorisee)
            return new(JsonSerializer.Serialize(new { etat="refuse", raison=decision.Raison, lots=bilans },DepotLots.Options),true);

        // Plan complet avant la transaction : type demandé de chaque élément, cible présente dans le document.
        var changements=new List<(TraceLot Trace, Element Element, ElementId Cible)>();
        var parLot=traces.ToDictionary(t=>t.IdLot,_=>(Promus:new List<long>(),DejaPromus:new List<long>(),Signales:new List<long>(),Absents:new List<long>()));
        var motifsSignales=traces.ToDictionary(t=>t.IdLot,_=>new Dictionary<long,string>());
        foreach (var trace in traces) {
            var typesDemandes=TypesDemandes(trace);
            foreach (var origine in trace.Elements) {
                var suivi=parLot[trace.IdLot];
                var element=doc.GetElement(origine.UniqueId);
                if (element is null) { suivi.Absents.Add(origine.Id); continue; }
                var demande=typesDemandes[origine.IdFiche ?? throw new ArgumentException("Élément sans identifiant de fiche : "+origine.UniqueId)];
                var actuel=doc.GetElement(element.GetTypeId())?.Name ?? "";
                switch (TypesAi.Classer(demande,actuel)) {
                    case TypesAi.APromouvoir:
                        var candidat=TypesAi.DeciderElement(origine,RelevesLot4.Lire(doc,element,[]));
                        if (!candidat.Autorisee) {
                            suivi.Signales.Add(origine.Id); motifsSignales[trace.IdLot][origine.Id]=candidat.Raison;
                            break;
                        }
                        ElementType cible=element is Floor ? TraiteurLot4.Trouver<FloorType>(doc,demande,"type de sol") : TraiteurLot4.Trouver<WallType>(doc,demande,"type de voile");
                        changements.Add((trace,element,cible.Id)); suivi.Promus.Add(origine.Id); break;
                    case TypesAi.DejaPromu: suivi.DejaPromus.Add(origine.Id); break;
                    default: suivi.Signales.Add(origine.Id); break;
                }
            }
        }
        var candidats=new HashSet<ElementId>();
        var supprimes=new List<string>(); var conserves=new List<string>();
        var dependantsTypes=new List<object>();
        using (var transaction=new Transaction(doc,"Chatouf promouvoir_types "+fiche.Nom)) {
            var echecs=TraiteurLot4.Demarrer(transaction);
            try {
                foreach (var (_,element,cible) in changements) {
                    var typeId=element.GetTypeId();
                    if (doc.GetElement(typeId)?.Name.StartsWith(TypesAi.Prefixe,StringComparison.Ordinal)==true) candidats.Add(typeId);
                    element.ChangeTypeId(cible);
                }
                doc.Regenerate();
                var sansOccurrences=TypesAi.TypesSansOccurrences(candidats.Select(id=>id.Value),id=>{
                    using var instances=new FilteredElementCollector(doc);
                    return instances.WhereElementIsNotElementType().Any(e=>e.GetTypeId().Value==id);
                }).ToHashSet();
                // Les éléments effacés ne sont plus lisibles après Delete : capturer leurs métadonnées avant.
                using var inventaire=new FilteredElementCollector(doc);
                using var inventaireInstances=new FilteredElementCollector(doc);
                var descriptions=inventaire.WhereElementIsElementType().ToElements()
                    .Concat(inventaireInstances.WhereElementIsNotElementType().ToElements())
                    .ToDictionary(e=>e.Id.Value,e=>new { id=e.Id.Value, classe=e.GetType().FullName ?? "", categorie=e.Category?.Name ?? "" });
                foreach (var typeId in candidats) {
                    var type=doc.GetElement(typeId);
                    if (type is null) continue;
                    var nom=type.Name;
                    // Identifiants réellement quittés : un homonyme d'une autre catégorie n'est pas candidat.
                    void Conserver(long[] ids, string motif) {
                        conserves.Add(nom);
                        var detail=new { type=nom, dependants=ids.Select(id=>descriptions.TryGetValue(id,out var d)
                            ? d : new { id, classe="", categorie="" }).ToArray(), motif };
                        dependantsTypes.Add(detail);
                        journal.Ecrire("promouvoir_types : type conservé "+JsonSerializer.Serialize(detail,DepotLots.Options));
                    }
                    if (!sansOccurrences.Contains(typeId.Value)) { Conserver([],"Occurrences restantes."); continue; }
                    using var suppression=new SubTransaction(doc);
                    suppression.Start();
                    ICollection<ElementId> effaces;
                    try { effaces=doc.Delete(typeId); }
                    catch (Exception e) {
                        suppression.RollBack();
                        Conserver([],"Delete a échoué : "+e.GetType().FullName+" : "+e.Message);
                        continue;
                    }
                    var nettoyage=TypesAi.DeciderSuppression(typeId.Value,effaces.Select(id=>id.Value).ToArray());
                    if (nettoyage.Supprimer) {
                        if (suppression.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Suppression non validée.");
                        supprimes.Add(nom);
                    } else {
                        // Les descriptions sont déjà des valeurs indépendantes des objets Revit.
                        suppression.RollBack();
                        Conserver(nettoyage.Dependants,"Delete ne renvoie pas uniquement le type demandé.");
                    }
                }
                if (transaction.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Promotion refusée par Revit : "+string.Join("; ",echecs.Erreurs));
            } catch {
                if (transaction.GetStatus()==TransactionStatus.Started) transaction.RollBack();
                throw;
            }
        }
        // Après validation : relevés des éléments promus repris comme référence, promotion notée (EF-15).
        var date=DateTimeOffset.UtcNow.ToString("O"); var tracesEcrites=true;
        foreach (var trace in traces) {
            try {
                var relus=changements.Where(c=>c.Trace.IdLot==trace.IdLot)
                    .ToDictionary(c=>c.Element.UniqueId,c=>RelevesLot4.Lire(doc,doc.GetElement(c.Element.UniqueId),[]),StringComparer.Ordinal);
                depot.Ecrire(TypesAi.TracePromue(trace,relus,date,decision.Motif,parLot[trace.IdLot].Signales.ToArray()));
            } catch (Exception e) { tracesEcrites=false; journal.Ecrire("Promotion validée, trace non mise à jour : "+trace.IdLot,e); }
        }
        var reponse=JsonSerializer.Serialize(new {
            etat=tracesEcrites ? "promu" : "promu_trace_incomplete", fiche=fiche.Nom, motif=decision.Motif, raison=decision.Raison,
            lots=traces.Select(t=>new { id_lot=t.IdLot, promus=parLot[t.IdLot].Promus, deja_promus=parLot[t.IdLot].DejaPromus,
                signales=parLot[t.IdLot].Signales, motifs_signales=motifsSignales[t.IdLot], absents=parLot[t.IdLot].Absents }).ToArray(),
            controles=bilans, types_supprimes=supprimes.Distinct().ToArray(), types_conserves=conserves.Distinct().ToArray(),
            types_dependants=dependantsTypes,
            duree_secondes=temps.Elapsed.TotalSeconds },DepotLots.Options);
        return new(reponse,!tracesEcrites);
    }

    /// <summary>
    /// lire_elements : murs et sols du document pour comparer_reference.py. Seuls les éléments de la page sont relus.
    /// Mur courbe, sol incliné ou lecture impossible : illisible avec son motif, jamais deviné.
    /// </summary>
    private static ResultatLecture LireElements(Document doc, JsonElement arguments)
    {
        var args=Comparaison.Arguments(arguments);
        var ids=new List<long>();
        if (args.Categorie is "murs" or "tous") {
            using var murs=new FilteredElementCollector(doc);
            ids.AddRange(murs.OfClass(typeof(Wall)).WhereElementIsNotElementType().Select(e=>e.Id.Value));
        }
        if (args.Categorie is "sols" or "tous") {
            using var sols=new FilteredElementCollector(doc);
            ids.AddRange(sols.OfClass(typeof(Floor)).WhereElementIsNotElementType().Select(e=>e.Id.Value));
        }
        var plan=Comparaison.Pagination(ids,args.Limite,args.Apres);
        var elements=plan.Ids.Select(id=>LireElement(doc,doc.GetElement(new ElementId(id)))).ToArray();
        return new(JsonSerializer.Serialize(new PageElements(plan.Total,plan.Suivant,elements),DepotLots.Options),false);
    }

    private static object LireElement(Document doc, Element element)
    {
        var categorie=element is Floor ? "sols" : "murs";
        try {
            double M(double interne)=>Comparaison.Arrondir(RelevesLot4.Metres(interne));
            PointM P(XYZ p)=>new(M(p.X),M(p.Y));
            string Niveau(ElementId id)=>doc.GetElement(id) is Level n ? n.Name : throw new InvalidOperationException("Niveau introuvable.");
            var type=doc.GetElement(element.GetTypeId())?.Name ?? throw new InvalidOperationException("Type introuvable.");
            if (element is Wall mur) {
                if (mur.Location is not LocationCurve position || position.Curve is not Line ligne)
                    return new ElementIllisible(mur.Id.Value,categorie,"Mur courbe ou sans axe droit.");
                var haut=RelevesLot4.Parametre(mur,BuiltInParameter.WALL_HEIGHT_TYPE).AsElementId();
                return new MurLu(mur.Id.Value,type,Niveau(RelevesLot4.Parametre(mur,BuiltInParameter.WALL_BASE_CONSTRAINT).AsElementId()),
                    M(RelevesLot4.Parametre(mur,BuiltInParameter.WALL_BASE_OFFSET).AsDouble()),
                    haut==ElementId.InvalidElementId ? null : Niveau(haut),
                    M(RelevesLot4.Parametre(mur,BuiltInParameter.WALL_TOP_OFFSET).AsDouble()),
                    M(RelevesLot4.Parametre(mur,BuiltInParameter.WALL_USER_HEIGHT_PARAM).AsDouble()),
                    M(mur.Width),P(ligne.GetEndPoint(0)),P(ligne.GetEndPoint(1)),
                    RelevesLot4.Parametre(mur,BuiltInParameter.WALL_STRUCTURAL_SIGNIFICANT).AsInteger()==1);
            }
            var sol=(Floor)element;
            var epaisseur=RelevesLot4.Parametre(sol,BuiltInParameter.FLOOR_ATTR_THICKNESS_PARAM).AsDouble();
            // Un sol horizontal a une boîte englobante de la hauteur de son épaisseur : au-delà, incliné ou déformé.
            var boite=sol.get_BoundingBox(null) ?? throw new InvalidOperationException("Boîte englobante indisponible.");
            if (boite.Max.Z-boite.Min.Z>epaisseur+RelevesLot4.Interne(.001))
                return new ElementIllisible(sol.Id.Value,categorie,"Sol incliné ou déformé.");
            if (doc.GetElement(sol.SketchId) is not Sketch sketch) throw new InvalidOperationException("Esquisse du sol indisponible.");
            var boucles=new List<PointM[]>();
            foreach (CurveArray profil in sketch.Profile) {
                var segments=new List<(PointM,PointM)>();
                foreach (Curve courbe in profil) {
                    if (courbe is not Line) return new ElementIllisible(sol.Id.Value,categorie,"Contour de sol courbe.");
                    segments.Add((P(courbe.GetEndPoint(0)),P(courbe.GetEndPoint(1))));
                }
                boucles.Add(Comparaison.Boucle(segments));
            }
            if (boucles.Count==0) throw new InvalidOperationException("Esquisse du sol vide.");
            return new SolLu(sol.Id.Value,type,Niveau(sol.LevelId),M(RelevesLot4.Parametre(sol,BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM).AsDouble()),
                M(epaisseur),Comparaison.Arrondir(UnitUtils.ConvertFromInternalUnits(RelevesLot4.Parametre(sol,BuiltInParameter.HOST_AREA_COMPUTED).AsDouble(),UnitTypeId.SquareMeters)),
                boucles.ToArray());
        } catch (Exception e) when (e is InvalidOperationException or ArgumentException or Autodesk.Revit.Exceptions.ApplicationException) {
            return new ElementIllisible(element.Id.Value,categorie,e.Message.Length>300 ? e.Message[..300] : e.Message);
        }
    }

    /// <summary>Type de la fiche pour chaque élément, lu dans la demande conservée.</summary>
    private static Dictionary<string,string> TypesDemandes(TraceLot trace)
    {
        var demande=trace.Demande ?? throw new ArgumentException("Demande absente : "+trace.IdLot+".");
        var (cle,objet)=demande.TryGetProperty("sols",out _) ? ("sols","sol") : ("voiles","voile");
        return demande.GetProperty(cle).EnumerateArray().ToDictionary(e=>ValidationLot.Chaine(e,"id_fiche"),
            e=>ValidationLot.Chaine(e.GetProperty(objet),"type"),StringComparer.Ordinal);
    }

    private static ReglagesContoursSols ReglagesSols(double decalage)
    {
        var chemin=Path.Combine(Reglages.DossierParDefaut,"reglages.json");
        if (!File.Exists(chemin)) return new(Decalage:decalage);
        // Lecture locale du réglage géométrique ; les réglages de connexion restent inchangés.
        using var json=JsonDocument.Parse(File.ReadAllText(chemin));
        return new(json.RootElement.TryGetProperty("aire_min_sol",out _) ? ValidationLot.Nombre(json.RootElement,"aire_min_sol") : 1,decalage);
    }
    private static SegmentSol[] RelireVoiles(Document doc, FicheValidee fiche, IEnumerable<TraceLot> traces)
    {
        var segments=new List<SegmentSol>();
        foreach(var trace in traces) foreach(var origine in trace.Elements) {
            var id=origine.IdFiche ?? throw new ArgumentException("Voile sans identifiant dans la trace : "+origine.UniqueId);
            try {
                if (doc.GetElement(origine.UniqueId) is not Wall mur) throw new ArgumentException("absent de la maquette");
                var actuel=RelevesLot4.Lire(doc,mur,[]);
                // Seule la géométrie compte : renseigner un paramètre libre (BIM-COM-001) ne bloque pas les sols.
                var ecarts=ComparaisonLot.EcartsGeometrie(origine,actuel);
                if (ecarts.Length>0) throw new ArgumentException("modifié : "+string.Join("; ",ecarts));
                if (mur.Location is not LocationCurve position || position.Curve is not Line ligne)
                    throw new ArgumentException("axe non rectiligne");
                var epaisseur=RelevesLot4.Metres(mur.WallType.Width);
                // Les anciennes traces ne contiennent pas l'épaisseur du type. La fiche
                // permet de refuser un type dont la largeur ne correspond plus au voile validé.
                if (Math.Abs(epaisseur-fiche.EpaisseurVoile(id))>.001)
                    throw new ArgumentException("épaisseur du type modifiée ou différente de la fiche");
                PointLot Point(XYZ p)=>new(RelevesLot4.Metres(p.X),RelevesLot4.Metres(p.Y));
                segments.Add(new(id,Point(ligne.GetEndPoint(0)),Point(ligne.GetEndPoint(1)),epaisseur,fiche.ClasseVoile(id)));
            } catch(Exception e) {
                throw new ArgumentException("EF-11 : voile "+id+" ("+origine.UniqueId+") refusé : "+e.Message,e);
            }
        }
        return segments.ToArray();
    }
}
#endif
