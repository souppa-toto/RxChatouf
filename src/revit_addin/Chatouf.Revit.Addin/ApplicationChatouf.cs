using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Events;
using Chatouf.Revit.Core;

namespace Chatouf.Revit.Addin;

public sealed class ApplicationChatouf : IExternalApplication
{
    private readonly object verrouEvenement = new();
    private Journal? journal;
    private FileRevit? file;
    private ExternalEvent? evenement;
    private ServeurHttp? serveur;
    private bool abonne;

    public Result OnStartup(UIControlledApplication application)
    {
        var dossier = Reglages.DossierParDefaut;
        journal = new Journal(dossier);
        try
        {
            var jeton = Jeton.ChargerOuCreer(dossier);
            journal.Masquer(jeton);
            var reglages = Reglages.Charger(dossier);
            file = new FileRevit(Signaler, journal, TimeSpan.FromSeconds(reglages.AttenteRevitSecondes));
            evenement = ExternalEvent.Create(new Gestionnaire(file, journal));
            application.Idling += AuRepos;
            abonne = true;
            serveur = new ServeurHttp(reglages.Port, jeton, file, journal
#if ECRITURE
                , CatalogueLot4.Outils.Concat(CatalogueLot5.Outils).Concat(CatalogueLot7.Outils).ToArray()
#endif
            );
            if (!serveur.Demarrer()) Nettoyer(application);
        }
        catch (Exception e)
        {
            journal.Ecrire("Chatouf non démarré : vérifiez les droits, le jeton et les réglages. Revit continue normalement.", e);
            Nettoyer(application);
        }
        return Result.Succeeded;
    }

    private void Signaler()
    {
        lock (verrouEvenement)
        {
            // Accepted/Pending suffisent ; en cas de refus temporaire, Idling réessaie.
            evenement?.Raise();
        }
    }

    private void AuRepos(object? sender, IdlingEventArgs e)
    {
        try { if (file?.ADesDemandes == true) Signaler(); }
        catch (Exception erreur) { journal?.Ecrire("Signal de lecture Revit différé.", erreur); }
    }

    public Result OnShutdown(UIControlledApplication application)
    {
        Nettoyer(application);
        return Result.Succeeded;
    }

    private void Nettoyer(UIControlledApplication application)
    {
        try { if (abonne) application.Idling -= AuRepos; }
        catch (Exception e) { journal?.Ecrire("Arrêt de la notification de repos.", e); }
        abonne = false;
        try { file?.Dispose(); } catch (Exception e) { journal?.Ecrire("Arrêt de la file.", e); }
        try { serveur?.Dispose(); } catch (Exception e) { journal?.Ecrire("Arrêt de l'écoute.", e); }
        try
        {
            lock (verrouEvenement) { evenement?.Dispose(); evenement = null; }
        }
        catch (Exception e) { journal?.Ecrire("Libération de l'événement externe.", e); }
        serveur = null;
        file = null;
    }

    private sealed class Gestionnaire(FileRevit file, Journal journal) : IExternalEventHandler
    {
        public void Execute(UIApplication application)
        {
            try
            {
                file.ExecuterEnAttente(new LecteurContexte(application, journal)
#if ECRITURE
                    , new TraiteurEssai(new TraiteurLot4(application, journal), new TraiteurLot5(application, journal), new TraiteurLot7(application, journal))
#endif
                );
            }
            catch (Exception e) { journal.Ecrire("Lecture Revit interrompue.", e); }
        }
        public string GetName() => "Chatouf — lecture du contexte";
    }
}
