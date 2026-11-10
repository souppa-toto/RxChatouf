using System.Diagnostics;
using System.Text.Json;

namespace Chatouf.Revit.Core;

public sealed record ResultatLecture(string Texte, bool IsError)
{
    public static ResultatLecture Succes(object donnees) => new(JsonSerializer.Serialize(donnees, JsonContexte.Options), false);
    public static ResultatLecture Erreur(string message) => new(message, true);
}

public interface ILecteurContexte
{
    ResultatLecture Lire();
}

public interface IExecuteurRevit
{
    Task<ResultatLecture> LireAsync(CancellationToken annulation);
    Task<ResultatLecture> AppelerAsync(AppelOutil appel, CancellationToken annulation);
}

/// <summary>Seul ExecuterEnAttente est appelé sur le fil de l'API Revit.</summary>
public sealed class FileRevit : IExecuteurRevit, IDisposable
{
    public const string Occupe = "Revit occupé : fermez les boîtes de dialogue ou quittez le mode d'édition, puis réessayez.";
    public const string EcritureEnCours = "Écriture peut-être en cours : interrogez rapport_lot avec le même identifiant, sans renvoyer l'écriture.";
    private readonly object verrou = new();
    private readonly LinkedList<Demande> demandes = new();
    private readonly Action signaler;
    private readonly IJournal journal;
    private readonly TimeSpan attente;
    private readonly CancellationTokenSource arret = new();
    private bool ferme;
    private int enCours;

    private sealed class Demande(CancellationToken annulation, AppelOutil? appel)
    {
        public readonly TaskCompletionSource<ResultatLecture> Fin = new(TaskCreationOptions.RunContinuationsAsynchronously);
        public readonly long Debut = Stopwatch.GetTimestamp();
        public readonly CancellationToken Annulation = annulation;
        public bool Abandonnee;
        public bool Commencee;
        public bool Terminee;
        public bool PlaceRendue;
        public readonly AppelOutil? Appel = appel;
    }

    public FileRevit(Action signaler, IJournal journal, TimeSpan? attente = null)
    {
        this.signaler = signaler;
        this.journal = journal;
        this.attente = attente ?? TimeSpan.FromSeconds(30);
        if (this.attente <= TimeSpan.Zero || this.attente > TimeSpan.FromSeconds(45))
            throw new ArgumentOutOfRangeException(nameof(attente));
    }

    public bool ADesDemandes { get { lock (verrou) return demandes.Count > 0; } }

    public Task<ResultatLecture> LireAsync(CancellationToken annulation) => AjouterAsync(null, annulation);

    public Task<ResultatLecture> AppelerAsync(AppelOutil appel, CancellationToken annulation) =>
        AjouterAsync(appel with { Arguments = appel.Arguments.Clone() }, annulation);

    private async Task<ResultatLecture> AjouterAsync(AppelOutil? appel, CancellationToken annulation)
    {
        Demande demande;
        LinkedListNode<Demande> noeud;
        CancellationTokenSource liee;
        lock (verrou)
        {
            if (ferme || annulation.IsCancellationRequested) return ResultatLecture.Erreur("Lecture annulée.");
            if (enCours >= 4) return ResultatLecture.Erreur("Revit occupé : trop de demandes en attente.");
            liee = CancellationTokenSource.CreateLinkedTokenSource(annulation, arret.Token);
            demande = new Demande(liee.Token, appel);
            noeud = demandes.AddLast(demande);
            enCours++;
        }
        using (liee)
        {
            try
            {
                signaler();
                return await demande.Fin.Task.WaitAsync(attente, liee.Token).ConfigureAwait(false);
            }
            catch (TimeoutException) { return Abandonner(demande, Occupe); }
            catch (OperationCanceledException) { return Abandonner(demande, "Lecture annulée."); }
            catch (Exception e)
            {
                journal.Noter("Impossible de demander une lecture à Revit.", e);
                return ResultatLecture.Erreur("Lecture Revit indisponible. Consultez le journal local.");
            }
            finally
            {
                lock (verrou)
                {
                    demande.Abandonnee = true;
                    if (noeud.List is not null) demandes.Remove(noeud);
                    // Une écriture commencée garde sa place jusqu'à la fin de l'appel API.
                    if (!demande.Commencee || demande.Terminee) RendrePlace(demande);
                }
            }
        }
    }

    private ResultatLecture Abandonner(Demande demande, string message)
    {
        lock (verrou)
        {
            // Même verrou que le début d'exécution : aucun démarrage après un refus Occupe.
            demande.Abandonnee = true;
            return ResultatLecture.Erreur(demande.Commencee && demande.Appel is not null ? EcritureEnCours : message);
        }
    }

    private void RendrePlace(Demande demande)
    {
        if (demande.PlaceRendue) return;
        demande.PlaceRendue = true;
        enCours--;
    }

    public void ExecuterEnAttente(ILecteurContexte lecteur, ITraiteurOutils? outils = null)
    {
        try
        {
            Demande[] passage;
            lock (verrou) passage = demandes.ToArray();
            foreach (var demande in passage)
            {
                lock (verrou)
                {
                    if (ferme || demandes.First is null) return;
                    // Une demande retirée entre-temps compte dans ce passage ; les nouvelles attendent.
                    if (!ReferenceEquals(demandes.First.Value, demande)) continue;
                    demandes.RemoveFirst();
                    // Vérification de l'échéance ici, même si le minuteur n'a pas encore été planifié.
                    if (demande.Abandonnee || demande.Annulation.IsCancellationRequested ||
                        Stopwatch.GetElapsedTime(demande.Debut) >= attente)
                    {
                        demande.Fin.TrySetResult(ResultatLecture.Erreur(Occupe));
                        continue;
                    }
                    demande.Commencee = true;
                }
                try
                {
                    demande.Fin.TrySetResult(demande.Appel is null ? lecteur.Lire() :
                        outils?.Executer(demande.Appel) ?? ResultatLecture.Erreur("Outil indisponible dans cette compilation."));
                }
                catch (Exception e)
                {
                    journal.Noter("Échec du lecteur de contexte Revit.", e);
                    demande.Fin.TrySetResult(ResultatLecture.Erreur("Lecture du contexte impossible. Consultez le journal local."));
                }
                finally
                {
                    lock (verrou)
                    {
                        demande.Terminee = true;
                        if (demande.Abandonnee) RendrePlace(demande);
                    }
                }
            }
        }
        catch (Exception e) { journal.Noter("Échec du traitement de la file Revit.", e); }
    }

    public void Dispose()
    {
        lock (verrou)
        {
            if (ferme) return;
            ferme = true;
            foreach (var demande in demandes)
            {
                demande.Abandonnee = true;
                demande.Fin.TrySetResult(ResultatLecture.Erreur("Revit est en cours de fermeture."));
            }
            demandes.Clear();
            arret.Cancel();
            arret.Dispose();
        }
    }
}
