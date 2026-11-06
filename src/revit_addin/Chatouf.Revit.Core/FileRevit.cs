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
}

/// <summary>Seul ExecuterEnAttente est appelé sur le fil de l'API Revit.</summary>
public sealed class FileRevit : IExecuteurRevit, IDisposable
{
    public const string Occupe = "Revit occupé : fermez les boîtes de dialogue ou quittez le mode d'édition, puis réessayez.";
    private readonly object verrou = new();
    private readonly LinkedList<Demande> demandes = new();
    private readonly Action signaler;
    private readonly IJournal journal;
    private readonly TimeSpan attente;
    private readonly CancellationTokenSource arret = new();
    private bool ferme;
    private int enCours;

    private sealed class Demande(CancellationToken annulation)
    {
        public readonly TaskCompletionSource<ResultatLecture> Fin = new(TaskCreationOptions.RunContinuationsAsynchronously);
        public readonly long Debut = Stopwatch.GetTimestamp();
        public readonly CancellationToken Annulation = annulation;
        public bool Abandonnee;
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

    public async Task<ResultatLecture> LireAsync(CancellationToken annulation)
    {
        Demande demande;
        LinkedListNode<Demande> noeud;
        CancellationTokenSource liee;
        lock (verrou)
        {
            if (ferme || annulation.IsCancellationRequested) return ResultatLecture.Erreur("Lecture annulée.");
            if (enCours >= 4) return ResultatLecture.Erreur("Revit occupé : trop de demandes en attente.");
            liee = CancellationTokenSource.CreateLinkedTokenSource(annulation, arret.Token);
            demande = new Demande(liee.Token);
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
            catch (TimeoutException) { return ResultatLecture.Erreur(Occupe); }
            catch (OperationCanceledException) { return ResultatLecture.Erreur("Lecture annulée."); }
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
                    enCours--;
                }
            }
        }
    }

    public void ExecuterEnAttente(ILecteurContexte lecteur)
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
                    // À partir d'ici la lecture est commencée. Une lecture API synchrone déjà
                    // commencée ne peut pas être interrompue ; sa réponse peut être abandonnée.
                }
                try { demande.Fin.TrySetResult(lecteur.Lire()); }
                catch (Exception e)
                {
                    journal.Noter("Échec du lecteur de contexte Revit.", e);
                    demande.Fin.TrySetResult(ResultatLecture.Erreur("Lecture du contexte impossible. Consultez le journal local."));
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
