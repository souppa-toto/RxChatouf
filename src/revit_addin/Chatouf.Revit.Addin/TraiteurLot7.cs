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
            if (appel.Nom!="creer_lot") throw new ArgumentException("Outil inconnu.");
            var doc=application.ActiveUIDocument?.Document ?? throw new ArgumentException("Aucun document ouvert.");
            if (doc.IsFamilyDocument || doc.IsReadOnly) throw new ArgumentException("Document non modifiable.");
            var reglages=Reglages.Charger(Reglages.DossierParDefaut);
            ValidationLot.Document(doc.Title,reglages.DocumentsEcriture);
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
            VoileLot[] voiles=[]; SolLot[] sols=[]; string[] ids;
            ExtremiteLibreSol[] extremites=[]; SignalementSol[] signalements=[];
            JsonElement demande;
            if (estSol) {
                var definition=fiche.Sol(lot);
                var prerequis=fiche.AutoriserSols(lot,doc.PathName,n=>depot.Lire(fiche.Nom+"-"+n));
                var segments=RelireVoiles(doc,fiche,prerequis);
                var calcul=ContoursSols.Calculer(segments,fiche.ZonesPourSol(lot),ReglagesSols(definition.DecalageM),fiche.CagesPourSol());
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
            var trace=new TraceLot(id,"en_attente",doc.PathName,[],demande,fiche.Nom,fiche.Empreinte,lot,[],version,ExtremitesLibres:extremites,Signalements:signalements);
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
        catch(Exception e) { journal.Ecrire("Création du lot interrompue.",e); return ResultatLecture.Erreur("Création interrompue : consultez la trace et le journal avant tout nouvel essai."); }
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
