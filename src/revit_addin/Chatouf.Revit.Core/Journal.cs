using System.Text;

namespace Chatouf.Revit.Core;

public interface IJournal
{
    void Ecrire(string message, Exception? erreur = null);
}

public sealed class Journal : IJournal
{
    private readonly object verrou = new();
    private readonly string chemin;
    private string secret = "";

    public Journal(string dossier) => chemin = Path.Combine(dossier, "journal.log");
    public void Masquer(string jeton) { lock (verrou) secret = jeton; }

    public void Ecrire(string message, Exception? erreur = null)
    {
        try
        {
            lock (verrou)
            {
                var texte = $"{DateTimeOffset.Now:O} {message}";
                if (erreur is not null) texte += " " + erreur;
                if (secret.Length > 0) texte = texte.Replace(secret, "[masqué]", StringComparison.Ordinal);
                File.AppendAllText(chemin, texte + Environment.NewLine, Encoding.UTF8);
            }
        }
        catch { /* Une panne du journal ne doit jamais atteindre Revit. */ }
    }
}

internal static class JournalSur
{
    internal static void Noter(this IJournal journal, string message, Exception? erreur = null)
    {
        try { journal.Ecrire(message, erreur); } catch { }
    }
}
