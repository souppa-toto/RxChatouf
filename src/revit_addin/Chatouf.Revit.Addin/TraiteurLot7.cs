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
            var voiles=fiche.Lot(lot); var ids=fiche.Identifiants(lot); var id=fiche.Nom+"-"+lot;
            if (depot.Lire(id) is not null) throw new ArgumentException("Trace déjà présente : "+id);
            ResultatLecture Reponse(string etat, int crees, RefusLot[] refuses) => new(JsonSerializer.Serialize(new {
                etat, id_lot=id, nb_demandes=voiles.Length, nb_crees=crees, nb_refuses=refuses.Length,
                refuses=refuses.Take(50).ToArray(), duree_secondes=temps.Elapsed.TotalSeconds },DepotLots.Options),false);
            if (voiles.Length==0) return Reponse("vide",0,[]);
            var essai=lot=="voiles-essai" ? null : depot.Lire(fiche.Nom+"-voiles-essai");
            FicheValidee.AutoriserSuite(lot,essai);
            if (essai is not null && (!string.Equals(essai.CheminDocument,doc.PathName,StringComparison.OrdinalIgnoreCase) || essai.Empreinte!=fiche.Empreinte)) throw new ArgumentException("Essai provenant d'un autre document ou d'une autre fiche.");
            if (doc.IsModifiable) throw new ArgumentException(FileRevit.Occupe);
            if (string.IsNullOrEmpty(doc.PathName)) throw new ArgumentException("Enregistrez la copie du document avant création.");
            var preparations=voiles.Select(v=>TraiteurLot4.PreparerVoile(doc,v)).ToArray();
            var refus=new List<RefusLot>(); var elements=new List<ReleveElement>();
            var demande=JsonSerializer.SerializeToElement(new { voiles=ids.Select((ident,i)=>new { id_fiche=ident, voile=voiles[i] }).ToArray() },DepotLots.Options);
            var coffre=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"..","Coffre BIM","README.md"));
            var version=File.Exists(coffre) ? File.ReadLines(coffre).FirstOrDefault(l=>l.Contains("version",StringComparison.OrdinalIgnoreCase)) ?? "inconnue" : "inconnue";
            var trace=new TraceLot(id,"en_attente",doc.PathName,[],demande,fiche.Nom,fiche.Empreinte,lot,[],version);
            using var groupe=new TransactionGroup(doc,"Chatouf "+id);
            if (groupe.Start()!=TransactionStatus.Started) throw new ArgumentException("Groupe refusé.");
            depot.Ecrire(trace,true);
            try {
                for(var i=0;i<voiles.Length;i++) {
                    using var transaction=new Transaction(doc,"Chatouf "+ids[i]);
                    try {
                        if(transaction.Start()!=TransactionStatus.Started) throw new InvalidOperationException("Transaction refusée.");
                        var echecs=new EchecsLot4();
                        using var options=transaction.GetFailureHandlingOptions();
                        options.SetFailuresPreprocessor(echecs); options.SetClearAfterRollback(true); options.SetForcedModalHandling(false); transaction.SetFailureHandlingOptions(options);
                        using var sousTransaction=new SubTransaction(doc);
                        sousTransaction.Start(); var element=preparations[i](); doc.Regenerate();
                        if(sousTransaction.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Sous-transaction refusée.");
                        if(transaction.Commit()!=TransactionStatus.Committed) throw new InvalidOperationException("Voile refusé par Revit : "+string.Join("; ",echecs.Erreurs));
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
}
#endif
