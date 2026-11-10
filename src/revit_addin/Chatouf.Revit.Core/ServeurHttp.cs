using System.Collections.Concurrent;
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Chatouf.Revit.Core;

/// <summary>HTTP/1.1 local : une requête et une réponse par connexion, aucune session.</summary>
public sealed class ServeurHttp : IDisposable, IAsyncDisposable
{
    private const int LimiteEntetes = 16 * 1024;
    private const int LimiteCorps = 1024 * 1024;
    private readonly TcpListener ecoute;
    private readonly byte[] empreinte;
    private readonly ProtocoleMcp protocole;
    private readonly IJournal journal;
    private readonly CancellationTokenSource arret = new();
    private readonly SemaphoreSlim places = new(8, 8);
    private readonly ConcurrentDictionary<long, Task> taches = new();
    private readonly object cycle = new();
    private Task? boucle;
    private Task? fermeture;
    private bool demarre;
    private long prochainId;

    public int Port { get; }
    public ServeurHttp(int port, string jeton, IExecuteurRevit executeur, IJournal journal, IReadOnlyList<DefinitionOutil>? outils = null)
    {
        if (port is < 1 or > 65535) throw new ArgumentOutOfRangeException(nameof(port));
        if (string.IsNullOrWhiteSpace(jeton)) throw new ArgumentException("Jeton absent.", nameof(jeton));
        Port = port;
        this.journal = journal;
        empreinte = SHA256.HashData(Encoding.UTF8.GetBytes(jeton));
        protocole = new(executeur, journal, outils);
        ecoute = new TcpListener(IPAddress.Loopback, port);
        ecoute.Server.ExclusiveAddressUse = true;
    }

    public bool Demarrer()
    {
        lock (cycle)
        {
            if (fermeture is not null) return false;
            if (demarre) return true;
            try
            {
                ecoute.Start(16);
                demarre = true;
                boucle = Task.Run(AccepterAsync);
                journal.Noter($"Serveur MCP démarré sur 127.0.0.1:{Port}/mcp.");
                return true;
            }
            catch (SocketException e) when (e.SocketErrorCode == SocketError.AddressAlreadyInUse)
            {
                journal.Noter($"Serveur non démarré : le port {Port} est déjà occupé. Revit continue normalement.");
            }
            catch (Exception e) { journal.Noter("Serveur non démarré. Revit continue normalement.", e); }
            try { ecoute.Stop(); } catch { }
            return false;
        }
    }

    private async Task AccepterAsync()
    {
        try
        {
            while (!arret.IsCancellationRequested)
            {
                var client = await ecoute.AcceptTcpClientAsync(arret.Token).ConfigureAwait(false);
                if (!places.Wait(0))
                {
                    using (client)
                    using (var limite = CancellationTokenSource.CreateLinkedTokenSource(arret.Token))
                    {
                        limite.CancelAfter(TimeSpan.FromMilliseconds(250));
                        try
                        {
                            await RepondreSansErreurAsync(client.GetStream(), 503, [], limite.Token).ConfigureAwait(false);
                            await TerminerEnvoiAsync(client, limite.Token).ConfigureAwait(false);
                        }
                        catch { }
                    }
                    continue;
                }
                var id = Interlocked.Increment(ref prochainId);
                var tache = ServirAsync(client);
                taches[id] = tache;
                _ = tache.ContinueWith(t => { taches.TryRemove(id, out _); }, CancellationToken.None,
                    TaskContinuationOptions.ExecuteSynchronously, TaskScheduler.Default);
            }
        }
        catch (OperationCanceledException) { }
        catch (ObjectDisposedException) { }
        catch (Exception e) { journal.Noter("Arrêt de l'écoute HTTP.", e); }
    }

    private async Task ServirAsync(TcpClient client)
    {
        try
        {
            using (client)
            using (var lecture = CancellationTokenSource.CreateLinkedTokenSource(arret.Token))
            {
                var flux = client.GetStream();
                lecture.CancelAfter(TimeSpan.FromSeconds(10));
                try
                {
                    var texte = await LireEntetesAsync(flux, lecture.Token).ConfigureAwait(false);
                    var requete = Analyser(texte);
                    var statut = Controler(requete);
                    if (statut != 0)
                    {
                        await RepondreSansErreurAsync(flux, statut, [], arret.Token).ConfigureAwait(false);
                        return;
                    }
                    var corps = new byte[requete.Longueur];
                    await flux.ReadExactlyAsync(corps, lecture.Token).ConfigureAwait(false);
                    lecture.CancelAfter(Timeout.InfiniteTimeSpan);
                    using var appel = CancellationTokenSource.CreateLinkedTokenSource(arret.Token);
                    using var surveillance = CancellationTokenSource.CreateLinkedTokenSource(arret.Token);
                    var deconnexion = SurveillerDeconnexionAsync(flux, appel, surveillance.Token);
                    try
                    {
                        var reponse = await protocole.TraiterAsync(corps, appel.Token).ConfigureAwait(false);
                        surveillance.Cancel();
                        await deconnexion.ConfigureAwait(false);
                        await RepondreSansErreurAsync(flux, reponse.Statut, reponse.Corps, arret.Token).ConfigureAwait(false);
                    }
                    finally
                    {
                        surveillance.Cancel();
                        await deconnexion.ConfigureAwait(false);
                    }
                }
                catch (RefusHttp e) { await RepondreSansErreurAsync(flux, e.Statut, [], arret.Token).ConfigureAwait(false); }
                catch (OperationCanceledException)
                {
                    if (!arret.IsCancellationRequested)
                        await RepondreSansErreurAsync(flux, 408, [], arret.Token).ConfigureAwait(false);
                }
                catch (EndOfStreamException) { await RepondreSansErreurAsync(flux, 400, [], arret.Token).ConfigureAwait(false); }
                catch (IOException) { /* Client déconnecté. Aucun contenu de requête au journal. */ }
                catch (Exception e)
                {
                    journal.Noter("Erreur interne HTTP.", e);
                    await RepondreSansErreurAsync(flux, 500, [], arret.Token).ConfigureAwait(false);
                }
                finally { await TerminerEnvoiAsync(client, arret.Token).ConfigureAwait(false); }
            }
        }
        catch (Exception e) { journal.Noter("Connexion HTTP interrompue.", e); }
        finally { places.Release(); }
    }

    private static async Task TerminerEnvoiAsync(TcpClient client, CancellationToken annulation)
    {
        try
        {
            var flux = client.GetStream();
            client.Client.Shutdown(SocketShutdown.Send);
            using var delai = CancellationTokenSource.CreateLinkedTokenSource(annulation);
            delai.CancelAfter(TimeSpan.FromSeconds(2));
            var tampon = new byte[8192];
            var restant = 2 * 1024 * 1024;
            // Évacuation uniquement : ces octets ne sont ni conservés ni interprétés.
            while (restant > 0)
            {
                var lus = await flux.ReadAsync(tampon.AsMemory(0, Math.Min(tampon.Length, restant)), delai.Token).ConfigureAwait(false);
                if (lus == 0) break;
                restant -= lus;
            }
        }
        catch { /* Aucune erreur de fermeture ne doit atteindre Revit. */ }
    }

    private static async Task SurveillerDeconnexionAsync(NetworkStream flux, CancellationTokenSource appel, CancellationToken annulation)
    {
        try
        {
            var tampon = new byte[1];
            // Une seule requête : fermeture ou octet supplémentaire annulent l'appel.
            await flux.ReadAsync(tampon, annulation).ConfigureAwait(false);
            if (!annulation.IsCancellationRequested) appel.Cancel();
        }
        catch (OperationCanceledException) { }
        catch { try { appel.Cancel(); } catch { } }
    }

    private static async Task<string> LireEntetesAsync(NetworkStream flux, CancellationToken annulation)
    {
        var tampon = new byte[LimiteEntetes];
        for (var n = 0; n < tampon.Length; n++)
        {
            // Lecture exacte : aucun octet du corps n'est lu avant le contrôle de sa taille.
            if (await flux.ReadAsync(tampon.AsMemory(n, 1), annulation).ConfigureAwait(false) == 0)
                throw new RefusHttp(400);
            if (n >= 3 && tampon[n - 3] == 13 && tampon[n - 2] == 10 && tampon[n - 1] == 13 && tampon[n] == 10)
                return Encoding.ASCII.GetString(tampon, 0, n + 1);
            if (tampon[n] > 126 || (tampon[n] < 32 && tampon[n] is not (9 or 10 or 13)))
                throw new RefusHttp(400);
        }
        throw new RefusHttp(431);
    }

    private sealed class Requete(string methode, string chemin, Dictionary<string, string> entetes)
    {
        public string Methode { get; } = methode;
        public string Chemin { get; } = chemin;
        public Dictionary<string, string> Entetes { get; } = entetes;
        public int Longueur { get; set; }
        public string Entete(string cle) => Entetes.GetValueOrDefault(cle, "");
    }

    private static Requete Analyser(string texte)
    {
        var lignes = texte.Split("\r\n", StringSplitOptions.None);
        var premiere = lignes[0].Split(' ');
        if (premiere.Length != 3 || premiere[2] != "HTTP/1.1") throw new RefusHttp(400);
        var entetes = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var ligne in lignes.Skip(1).Take(lignes.Length - 3))
        {
            var index = ligne.IndexOf(':');
            if (index <= 0) throw new RefusHttp(400);
            var nom = ligne[..index];
            if (nom.Any(c => !char.IsAsciiLetterOrDigit(c) && !"!#$%&'*+-.^_`|~".Contains(c))) throw new RefusHttp(400);
            if (!entetes.TryAdd(nom, ligne[(index + 1)..].Trim(' ', '\t'))) throw new RefusHttp(400);
        }
        return new(premiere[0], premiere[1], entetes);
    }

    private int Controler(Requete requete)
    {
        var host = requete.Entete("Host");
        if (!string.Equals(host, $"127.0.0.1:{Port}", StringComparison.OrdinalIgnoreCase) &&
            !string.Equals(host, $"localhost:{Port}", StringComparison.OrdinalIgnoreCase)) return 403;
        if (requete.Entetes.TryGetValue("Origin", out var origine))
        {
            if (!Uri.TryCreate(origine, UriKind.Absolute, out var uri) ||
                (uri.Scheme != "http" && uri.Scheme != "https") ||
                (uri.Host != "127.0.0.1" && !uri.Host.Equals("localhost", StringComparison.OrdinalIgnoreCase)) ||
                uri.Port != Port || uri.UserInfo.Length != 0 || uri.AbsolutePath != "/" ||
                uri.Query.Length != 0 || uri.Fragment.Length != 0) return 403;
        }
        var autorisation = requete.Entete("Authorization");
        var bearer = autorisation.StartsWith("Bearer ", StringComparison.OrdinalIgnoreCase);
        var recue = SHA256.HashData(Encoding.UTF8.GetBytes(bearer ? autorisation[7..] : ""));
        var valide = CryptographicOperations.FixedTimeEquals(empreinte, recue);
        if (!bearer || !valide) return 401;
        if (requete.Chemin != "/mcp") return 404;
        if (requete.Methode != "POST") return 405;
        if (!requete.Entete("Content-Type").Split(';')[0].Trim().Equals("application/json", StringComparison.OrdinalIgnoreCase)) return 415;
        if (requete.Entetes.ContainsKey("Transfer-Encoding")) return 501;
        if (!requete.Entetes.TryGetValue("Content-Length", out var longueur)) return 411;
        if (!long.TryParse(longueur, NumberStyles.None, CultureInfo.InvariantCulture, out var taille)) return 400;
        if (taille > LimiteCorps) return 413;
        requete.Longueur = (int)taille;
        return 0;
    }

    private static async Task RepondreSansErreurAsync(NetworkStream flux, int statut, byte[] corps, CancellationToken annulation)
    {
        try
        {
            if (corps.Length == 0 && statut != 202)
                corps = JsonSerializer.SerializeToUtf8Bytes(new { erreur = Message(statut) });
            var entetes = $"HTTP/1.1 {statut} {Raison(statut)}\r\nContent-Type: application/json\r\nContent-Length: {corps.Length}\r\nConnection: close\r\nCache-Control: no-store\r\n";
            if (statut == 401) entetes += "WWW-Authenticate: Bearer\r\n";
            if (statut == 405) entetes += "Allow: POST\r\n";
            using var delai = CancellationTokenSource.CreateLinkedTokenSource(annulation);
            delai.CancelAfter(TimeSpan.FromSeconds(2));
            await flux.WriteAsync(Encoding.ASCII.GetBytes(entetes + "\r\n"), delai.Token).ConfigureAwait(false);
            await flux.WriteAsync(corps, delai.Token).ConfigureAwait(false);
        }
        catch { /* Réponse impossible : la connexion sera fermée. */ }
    }

    private static string Message(int statut) => statut switch
    {
        400 => "Requête HTTP invalide.", 401 => "Authentification requise.", 403 => "Hôte ou origine refusé.",
        404 => "Adresse inconnue.", 405 => "Méthode HTTP refusée.", 408 => "Délai de lecture dépassé.",
        411 => "Longueur du corps requise.", 413 => "Corps trop volumineux.", 415 => "Type de contenu refusé.",
        431 => "En-têtes trop volumineux.", 501 => "Encodage de transfert non pris en charge.",
        503 => "Serveur occupé.", _ => "Erreur interne."
    };
    private static string Raison(int statut) => statut switch
    {
        200 => "OK", 202 => "Accepted", 400 => "Bad Request", 401 => "Unauthorized", 403 => "Forbidden",
        404 => "Not Found", 405 => "Method Not Allowed", 408 => "Request Timeout", 411 => "Length Required",
        413 => "Content Too Large", 415 => "Unsupported Media Type", 431 => "Request Header Fields Too Large",
        501 => "Not Implemented", 503 => "Service Unavailable", _ => "Internal Server Error"
    };
    private sealed class RefusHttp(int statut) : Exception { public int Statut { get; } = statut; }

    public ValueTask DisposeAsync()
    {
        lock (cycle) return new ValueTask(fermeture ??= ArreterAsync());
    }
    public void Dispose() { try { DisposeAsync().AsTask().GetAwaiter().GetResult(); } catch { } }
    private async Task ArreterAsync()
    {
        try
        {
            arret.Cancel();
            ecoute.Stop();
            if (boucle is not null) await boucle.ConfigureAwait(false);
            await Task.WhenAll(taches.Values).ConfigureAwait(false);
            journal.Noter("Serveur MCP arrêté.");
        }
        catch (Exception e) { journal.Noter("Arrêt du serveur HTTP interrompu.", e); }
        finally { places.Dispose(); arret.Dispose(); }
    }
}
