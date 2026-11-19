using Chatouf.Revit.Core;
using System.Diagnostics;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.Json;

return await Suite.Executer();

static partial class Suite
{
    private static int echecs, total;
    private const string Ping = "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"ping\"}";
    private const string Appel = "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/call\",\"params\":{\"name\":\"lire_contexte\",\"arguments\":{}}}";

    public static async Task<int> Executer()
    {
        await Test("jeton créé, aléatoire, conservé et droits réservés au compte", () =>
        {
            using var a = new Environnement(); using var b = new Environnement();
            Verifier(a.Jeton.Length == 43 && a.Jeton != b.Jeton, "Entropie ou format du jeton");
            Verifier(Convert.FromBase64String(a.Jeton.Replace('-', '+').Replace('_', '/') + "=").Length == 32, "Taille du jeton");
            Verifier(Jeton.ChargerOuCreer(a.Dossier) == a.Jeton, "Jeton non conservé");
            if (OperatingSystem.IsWindows())
            {
                using var identite = WindowsIdentity.GetCurrent();
                var sid = identite.User!;
                var droits = new FileInfo(Path.Combine(a.Dossier, "jeton.txt")).GetAccessControl();
                Verifier(droits.AreAccessRulesProtected, "Héritage du fichier actif");
                var regles = droits.GetAccessRules(true, true, typeof(SecurityIdentifier)).Cast<FileSystemAccessRule>().ToArray();
                Verifier(regles.Length == 1 && !regles[0].IsInherited && regles[0].IdentityReference.Equals(sid) &&
                    regles[0].AccessControlType == AccessControlType.Allow, "Droits du fichier trop larges");
                var dossier = new DirectoryInfo(a.Dossier).GetAccessControl();
                var reglesDossier = dossier.GetAccessRules(true, true, typeof(SecurityIdentifier)).Cast<FileSystemAccessRule>().ToArray();
                Verifier(dossier.AreAccessRulesProtected && reglesDossier.Length == 1 &&
                    reglesDossier[0].IdentityReference.Equals(sid) && !reglesDossier[0].IsInherited, "Droits du dossier trop larges");
            }
            else Verifier(File.GetUnixFileMode(Path.Combine(a.Dossier, "jeton.txt")) ==
                (UnixFileMode.UserRead | UnixFileMode.UserWrite), "Droits du jeton trop larges");
            return Task.CompletedTask;
        });
        await Test("jeton vide refusé sans remplacement", () =>
        {
            using var e = new Environnement();
            File.WriteAllText(Path.Combine(e.Dossier, "jeton.txt"), "");
            Refuse(() => Jeton.ChargerOuCreer(e.Dossier));
            Verifier(new FileInfo(Path.Combine(e.Dossier, "jeton.txt")).Length == 0, "Jeton vide remplacé");
            return Task.CompletedTask;
        });
        await Test("jeton illisible refusé", () =>
        {
            using var e = new Environnement();
            using var verrou = new FileStream(Path.Combine(e.Dossier, "jeton.txt"), FileMode.Open, FileAccess.Read, FileShare.None);
            Refuse(() => Jeton.ChargerOuCreer(e.Dossier));
            return Task.CompletedTask;
        });
        await Test("réglages par défaut et limites", () =>
        {
            using var e = new Environnement();
            Verifier(Reglages.Charger(e.Dossier).Port == 47821 && Reglages.Charger(e.Dossier).AttenteRevitSecondes == 30, "Défauts");
            File.WriteAllText(Path.Combine(e.Dossier, "reglages.json"), "{\"port\":49001,\"attente_revit_secondes\":12}");
            Verifier(Reglages.Charger(e.Dossier).Port == 49001 && Reglages.Charger(e.Dossier).AttenteRevitSecondes == 12, "Réglages ignorés");
            File.WriteAllText(Path.Combine(e.Dossier, "reglages.json"), "{\"port\":0,\"attente_revit_secondes\":60}");
            Refuse(() => Reglages.Charger(e.Dossier)); return Task.CompletedTask;
        });

        var cas = new (string Nom, int Statut, string Methode, string Chemin, Dictionary<string, string?> Changements)[]
        {
            ("Host avant authentification, adresse et méthode",403,"GET","/sante",new(){["Host"]="externe.invalid",["Authorization"]=null}),
            ("Host absent",403,"POST","/mcp",new(){["Host"]=null}),
            ("Host sans port",403,"POST","/mcp",new(){["Host"]="localhost"}),
            ("Origin avant authentification",403,"POST","/mcp",new(){["Origin"]="https://externe.invalid",["Authorization"]=null}),
            ("Origin null",403,"POST","/mcp",new(){["Origin"]="null"}),
            ("Origin port différent",403,"POST","/mcp",new(){["Origin"]="http://localhost:1"}),
            ("jeton absent avant adresse",401,"GET","/sante",new(){["Authorization"]=null}),
            ("jeton absent sur MCP",401,"POST","/mcp",new(){["Authorization"]=null}),
            ("mauvais jeton avant type",401,"POST","/mcp",new(){["Authorization"]="mauvais",["Content-Type"]="text/plain"}),
            ("adresse avant méthode",404,"GET","/sante",new()),
            ("aucune route de santé",404,"POST","/sante",new()),
            ("GET avant type et longueur",405,"GET","/mcp",new(){["Content-Type"]=null,["Content-Length"]=null}),
            ("DELETE refusé",405,"DELETE","/mcp",new()),
            ("type avant transfert",415,"POST","/mcp",new(){["Content-Type"]="text/plain",["Transfer-Encoding"]="chunked"}),
            ("type absent",415,"POST","/mcp",new(){["Content-Type"]=null}),
            ("transfert avant longueur absente",501,"POST","/mcp",new(){["Transfer-Encoding"]="chunked",["Content-Length"]=null}),
            ("transfert et longueur ensemble",501,"POST","/mcp",new(){["Transfer-Encoding"]="identity"}),
            ("longueur obligatoire",411,"POST","/mcp",new(){["Content-Length"]=null}),
            ("longueur négative",400,"POST","/mcp",new(){["Content-Length"]="-1"}),
            ("longueur non entière",400,"POST","/mcp",new(){["Content-Length"]="1.2"}),
            ("chemin avec requête",404,"POST","/mcp?x=1",new()),
            ("JSON avec charset",200,"POST","/mcp",new(){["Content-Type"]="application/json; charset=utf-8"})
        };
        foreach (var c in cas)
            await Test(c.Nom, async () =>
            {
                using var e = new Environnement(); using var serveur = e.Demarrer();
                var changements = new Dictionary<string, string?>(c.Changements);
                if (changements.GetValueOrDefault("Authorization") == "mauvais") changements["Authorization"] = "Bearer " + Aleatoire();
                ControleHttp(e, await Envoyer(e.Port, Requete(e, Ping, c.Methode, c.Chemin, changements)), c.Statut);
            });
        await Test("localhost et origines locales autorisés", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            foreach (var hote in new[] { "127.0.0.1", "localhost" })
                ControleHttp(e, await Envoyer(e.Port, Requete(e, Ping, changements: new()
                    { ["Host"] = $"{hote}:{e.Port}", ["Origin"] = $"http://{hote}:{e.Port}" })), 200);
        });
        await Test("corps supérieur à 1 Mio refusé avant lecture", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            ControleHttp(e, await Envoyer(e.Port, Requete(e, "", changements: new() { ["Content-Length"] = "1048577" }), 3000), 413);
        });
        await Test("corps exactement à la limite accepté", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            ControleHttp(e, await Envoyer(e.Port, Requete(e, Ping.PadRight(1048576))), 200);
        });
        await Test("en-têtes supérieurs à 16 Kio refusés", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            ControleHttp(e, await Envoyer(e.Port, Requete(e, "", changements: new() { ["X-Long"] = new string('a', 16500) })), 431);
        });
        await Test("doublons d'en-tête et syntaxe invalide refusés", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            ControleHttp(e, await Envoyer(e.Port, Requete(e, Ping).Replace("Content-Length:", "Content-Length: 0\r\nContent-Length:")), 400);
            ControleHttp(e, await Envoyer(e.Port, "POST /mcp HTTP/1.0\r\n\r\n"), 400);
        });
        await Test("client lent : en-têtes et corps expirent à dix secondes", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer(); var montre = Stopwatch.StartNew();
            var reponses = await Task.WhenAll(Envoyer(e.Port, "POST /mcp HTTP/1.1\r\n", 14000),
                Envoyer(e.Port, Requete(e, "", changements: new() { ["Content-Length"] = "100" }), 14000));
            foreach (var reponse in reponses) ControleHttp(e, reponse, 408);
            Verifier(montre.Elapsed >= TimeSpan.FromSeconds(9) && montre.Elapsed < TimeSpan.FromSeconds(14), "Délai incorrect");
        });
        await Test("huit connexions au maximum", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer(); var clients = new List<TcpClient>();
            try
            {
                for (var i = 0; i < 8; i++)
                {
                    var client = new TcpClient(); clients.Add(client); await client.ConnectAsync(IPAddress.Loopback, e.Port);
                    await client.GetStream().WriteAsync(Encoding.ASCII.GetBytes("POST /mcp HTTP/1.1\r\n"));
                }
                var limite = Stopwatch.StartNew(); Reponse reponse;
                do
                {
                    reponse = await Envoyer(e.Port, Requete(e, Ping), 3000);
                    if (reponse.Statut == 503) break;
                    await Task.Delay(20);
                } while (limite.Elapsed < TimeSpan.FromSeconds(3));
                ControleHttp(e, reponse, 503);
            }
            finally { foreach (var client in clients) client.Dispose(); }
        });
        await Test("port occupé : refus sans exception", () =>
        {
            using var e = new Environnement(); var reserve = new TcpListener(IPAddress.Loopback, e.Port); reserve.Start();
            try
            {
                using var serveur = new ServeurHttp(e.Port, e.Jeton, e.File, e.Journal);
                Verifier(!serveur.Demarrer(), "Port occupé accepté");
                Verifier(File.ReadAllText(e.CheminJournal).Contains("déjà occupé"), "Diagnostic absent");
            }
            finally { reserve.Stop(); }
            return Task.CompletedTask;
        });
        await Test("écoute limitée à la boucle locale et réseau refusé", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            var ecoutes = IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners().Where(x => x.Port == e.Port).ToArray();
            Verifier(ecoutes.Length == 1 && ecoutes[0].Address.Equals(IPAddress.Loopback), "Écoute non locale");
            var adresses = NetworkInterface.GetAllNetworkInterfaces().Where(x => x.OperationalStatus == OperationalStatus.Up)
                .SelectMany(x => x.GetIPProperties().UnicastAddresses).Select(x => x.Address)
                .Where(x => x.AddressFamily == AddressFamily.InterNetwork && !IPAddress.IsLoopback(x)).Distinct().ToArray();
            if (adresses.Length == 0) Console.WriteLine("  NON APPLICABLE : aucune adresse réseau IPv4.");
            foreach (var adresse in adresses)
            {
                using var client = new TcpClient(); using var delai = new CancellationTokenSource(1500); var connecte = false;
                try { await client.ConnectAsync(adresse, e.Port, delai.Token); connecte = true; }
                catch (SocketException) { } catch (OperationCanceledException) { }
                Verifier(!connecte, "Connexion réseau acceptée");
            }
        });
        await Test("corps refusé sans perte de réponse, connexion suivante acceptée", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            var requete = Requete(e, new string('x', 200000), changements: new()
                { ["Authorization"] = "Bearer " + Aleatoire() });
            ControleHttp(e, await Envoyer(e.Port, requete, lectureStricte: true), 401);
            ControleHttp(e, await Envoyer(e.Port, Requete(e, Ping), lectureStricte: true), 200);
        });
        await Test("corps de 1 500 000 octets refusé sans perte de réponse, 20 essais", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            for (var essai = 0; essai < 20; essai++)
            {
                var requete = Requete(e, new string('x', 1500000), changements: new()
                    { ["Authorization"] = "Bearer " + Aleatoire() });
                ControleHttp(e, await Envoyer(e.Port, requete, lectureStricte: true), 401);
            }
        });
        await TesterMcp(); await TesterFile(); await TesterLot4(); await TesterLot5(); await TesterLot7(); await TesterLot7Sols();
        await TesterPromotionRetouchesLot7(); await TesterRecreationLot7(); await TesterNettoyageTypesLot7();
        Console.WriteLine($"{total - echecs}/{total} contrôles réussis ; {echecs} échec(s). Aucun jeton affiché.");
        return echecs == 0 ? 0 : 1;
    }

    private static async Task TesterMcp()
    {
        await Test("initialize, ping et liste sans le fil Revit", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            foreach (var version in new[] { "2025-06-18", "2025-03-26", "2024-11-05", "inconnue" })
            {
                var message = JsonSerializer.Serialize(new { jsonrpc = "2.0", id = "init", method = "initialize", @params = new { protocolVersion = version } });
                var reponse = await Envoyer(e.Port, Requete(e, message), 2000);
                using var json = JsonDocument.Parse(reponse.Corps); var resultat = json.RootElement.GetProperty("result");
                Verifier(resultat.GetProperty("protocolVersion").GetString() == (version == "inconnue" ? "2025-06-18" : version), "Version MCP");
                Verifier(resultat.GetProperty("serverInfo").GetProperty("name").GetString() == "chatouf-revit", "Nom serveur");
                Verifier(!resultat.GetProperty("capabilities").GetProperty("tools").EnumerateObject().Any(), "Capacités MCP");
            }
            ControleHttp(e, await Envoyer(e.Port, Requete(e, Ping), 2000), 200);
            var liste = await Envoyer(e.Port, Requete(e, "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"tools/list\"}"), 2000);
            using var catalogue = JsonDocument.Parse(liste.Corps);
            var outils = catalogue.RootElement.GetProperty("result").GetProperty("tools");
            Verifier(outils.GetArrayLength() == 1 && outils[0].GetProperty("name").GetString() == "lire_contexte", "Catalogue");
            var schema = outils[0].GetProperty("inputSchema");
            Verifier(schema.GetProperty("type").GetString() == "object" && !schema.GetProperty("properties").EnumerateObject().Any(), "Schéma");
            Verifier(outils[0].GetProperty("annotations").GetProperty("readOnlyHint").GetBoolean() &&
                !outils[0].GetProperty("annotations").GetProperty("destructiveHint").GetBoolean(), "Annotations");
            Verifier(!e.File.ADesDemandes, "Initialisation dans la file Revit");
        });
        await Test("notifications : 202 vide, aucune exécution", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            foreach (var message in new[] { "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}",
                "{\"jsonrpc\":\"2.0\",\"method\":\"tools/call\",\"params\":{\"name\":\"lire_contexte\"}}" })
            {
                var reponse = await Envoyer(e.Port, Requete(e, message)); ControleHttp(e, reponse, 202);
                Verifier(reponse.Corps.Length == 0 && !e.File.ADesDemandes, "Notification exécutée ou non vide");
            }
        });
        var erreurs = new (string Message, int Code)[]
        {
            ("{", -32700), ("[]", -32600), ("42", -32600), ("{}", -32600),
            ("{\"jsonrpc\":\"1.0\",\"id\":1,\"method\":\"ping\"}", -32600),
            ("{\"jsonrpc\":\"2.0\",\"id\":[],\"method\":\"ping\"}", -32600),
            ("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"inconnu\"}", -32601),
            ("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"inconnu\"}}", -32602),
            ("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":[]}", -32602),
            ("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"lire_contexte\",\"arguments\":{\"code\":\"refus\"}}}", -32602)
        };
        for (var i = 0; i < erreurs.Length; i++)
        {
            var cas = erreurs[i];
            await Test($"erreur JSON-RPC {i + 1} ({cas.Code})", async () =>
            {
                using var e = new Environnement(); using var serveur = e.Demarrer();
                var reponse = await Envoyer(e.Port, Requete(e, cas.Message)); ControleHttp(e, reponse, 200);
                using var json = JsonDocument.Parse(reponse.Corps);
                Verifier(json.RootElement.GetProperty("error").GetProperty("code").GetInt32() == cas.Code, "Code JSON-RPC");
            });
        }
        await Test("tools/call : texte JSON et succès", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            var attente = Envoyer(e.Port, Requete(e, Appel)); await Attendre(() => e.File.ADesDemandes);
            e.File.ExecuterEnAttente(new Lecteur(() => ResultatLecture.Succes(new { document = new { titre = "Essai" } })));
            var reponse = await attente; ControleHttp(e, reponse, 200);
            using var json = JsonDocument.Parse(reponse.Corps); var resultat = json.RootElement.GetProperty("result");
            Verifier(!resultat.GetProperty("isError").GetBoolean(), "Lecture en erreur");
            var contenu = resultat.GetProperty("content")[0]; Verifier(contenu.GetProperty("type").GetString() == "text", "Type contenu");
            using var donnees = JsonDocument.Parse(contenu.GetProperty("text").GetString()!);
            Verifier(donnees.RootElement.GetProperty("document").GetProperty("titre").GetString() == "Essai", "Données perdues");
        });
        await Test("exception masquée dans MCP, détail au journal sans jeton", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            var attente = Envoyer(e.Port, Requete(e, Appel)); await Attendre(() => e.File.ADesDemandes);
            e.File.ExecuterEnAttente(new Lecteur(() => throw new InvalidOperationException("DETAIL_INTERNE " + e.Jeton)));
            var reponse = await attente; using var json = JsonDocument.Parse(reponse.Corps);
            Verifier(json.RootElement.GetProperty("result").GetProperty("isError").GetBoolean(), "Exception non signalée");
            Verifier(!reponse.Corps.Contains("DETAIL_INTERNE") && !reponse.Corps.Contains(e.Jeton) &&
                !reponse.Corps.Contains("InvalidOperationException"), "Fuite de détail");
            var journal = File.ReadAllText(e.CheminJournal);
            Verifier(journal.Contains("DETAIL_INTERNE") && !journal.Contains(e.Jeton), "Journal absent ou secret divulgué");
        });
        await Test("octet en trop puis fermeture annulent la lecture et rendent la place", async () =>
        {
            using var e = new Environnement();
            var enFile = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
            using var file = new FileRevit(() => enFile.TrySetResult(), e.Journal);
            using var serveur = new ServeurHttp(e.Port, e.Jeton, file, e.Journal);
            Verifier(serveur.Demarrer(), "Démarrage du serveur de test");
            using (var client = new TcpClient())
            {
                await client.ConnectAsync(IPAddress.Loopback, e.Port);
                await client.GetStream().WriteAsync(Encoding.UTF8.GetBytes(Requete(e, Appel)));
                // Garantit la mise en file avant que l'octet puisse annuler l'appel.
                await enFile.Task.WaitAsync(TimeSpan.FromSeconds(5));
                await client.GetStream().WriteAsync(new byte[] { 120 });
                // L'octet doit suffire, avant même la fermeture du client.
                await Attendre(() => !file.ADesDemandes);
            }
            var executions = 0;
            var lecteur = new Lecteur(() => { executions++; return ResultatLecture.Succes(new { }); });
            file.ExecuterEnAttente(lecteur);
            Verifier(executions == 0, "Demande déconnectée exécutée");
            var suivantes = Enumerable.Range(0, 4).Select(_ => file.LireAsync(CancellationToken.None)).ToArray();
            file.ExecuterEnAttente(lecteur);
            Verifier((await Task.WhenAll(suivantes)).All(r => !r.IsError) && executions == 4, "Place non rendue");
        });
        await Test("déconnexion annule la lecture en attente", async () =>
        {
            using var e = new Environnement(); using var serveur = e.Demarrer();
            using (var client = new TcpClient())
            {
                await client.ConnectAsync(IPAddress.Loopback, e.Port);
                await client.GetStream().WriteAsync(Encoding.UTF8.GetBytes(Requete(e, Appel)));
                await Attendre(() => e.File.ADesDemandes);
            }
            await Attendre(() => !e.File.ADesDemandes); var executions = 0;
            e.File.ExecuterEnAttente(new Lecteur(() => { executions++; return ResultatLecture.Succes(new { }); }));
            Verifier(executions == 0, "Demande déconnectée exécutée");
        });
    }

    private static async Task TesterFile()
    {
        await Test("file bornée par passage malgré les nouvelles demandes", async () =>
        {
            using var e = new Environnement();
            using var file = new FileRevit(() => { }, e.Journal);
            var attentes = new List<Task<ResultatLecture>>
            {
                file.LireAsync(CancellationToken.None), file.LireAsync(CancellationToken.None)
            };
            var executions = 0;
            var lecteur = new Lecteur(() =>
            {
                executions++;
                attentes.Add(file.LireAsync(CancellationToken.None));
                return ResultatLecture.Succes(new { });
            });
            Task passage = Task.CompletedTask;
            try
            {
                passage = Task.Run(() => file.ExecuterEnAttente(lecteur));
                await passage.WaitAsync(TimeSpan.FromSeconds(5));
                Verifier(executions == 2 && file.ADesDemandes, "Premier passage non borné ou nouvelles demandes perdues");
                await Task.WhenAll(attentes.Take(2));
                passage = Task.Run(() => file.ExecuterEnAttente(lecteur));
                await passage.WaitAsync(TimeSpan.FromSeconds(5));
                Verifier(executions == 4 && file.ADesDemandes, "Second passage non borné ou nouvelles demandes perdues");
            }
            finally
            {
                file.Dispose();
                await passage.WaitAsync(TimeSpan.FromSeconds(5));
                await Task.WhenAll(attentes).WaitAsync(TimeSpan.FromSeconds(5));
            }
        });
        await Test("file pleine et expiration transmises en isError par HTTP", async () =>
        {
            using var e = new Environnement();
            using var file = new FileRevit(() => { }, e.Journal, TimeSpan.FromMilliseconds(1500));
            using var serveur = new ServeurHttp(e.Port, e.Jeton, file, e.Journal);
            Verifier(serveur.Demarrer(), "Démarrage du serveur de test");
            using var annulation = new CancellationTokenSource();
            var attentes = Enumerable.Range(0, 4).Select(_ => file.LireAsync(annulation.Token)).ToArray();
            var plein = await Envoyer(e.Port, Requete(e, Appel));
            using (var json = JsonDocument.Parse(plein.Corps))
            {
                var resultat = json.RootElement.GetProperty("result");
                Verifier(resultat.GetProperty("isError").GetBoolean() &&
                    resultat.GetProperty("content")[0].GetProperty("text").GetString()!.Contains("trop de demandes"), "File pleine mal transmise");
            }
            annulation.Cancel(); await Task.WhenAll(attentes);
            var expire = await Envoyer(e.Port, Requete(e, Appel));
            using (var json = JsonDocument.Parse(expire.Corps))
            {
                var resultat = json.RootElement.GetProperty("result");
                Verifier(resultat.GetProperty("isError").GetBoolean() &&
                    resultat.GetProperty("content")[0].GetProperty("text").GetString() == FileRevit.Occupe, "Expiration mal transmise");
            }
            var executions = 0;
            file.ExecuterEnAttente(new Lecteur(() => { executions++; return ResultatLecture.Succes(new { }); }));
            Verifier(executions == 0, "Lecture abandonnée exécutée après la réponse HTTP");
        });
        await Test("file pleine : cinquième refusée, quatre exécutées une fois", async () =>
        {
            using var e = new Environnement();
            var attentes = Enumerable.Range(0, 4).Select(_ => e.File.LireAsync(CancellationToken.None)).ToArray();
            var refus = await e.File.LireAsync(CancellationToken.None);
            Verifier(refus.IsError && refus.Texte.Contains("Revit occupé"), "File non bornée"); var executions = 0;
            e.File.ExecuterEnAttente(new Lecteur(() => ResultatLecture.Succes(new { numero = ++executions })));
            var resultats = await Task.WhenAll(attentes);
            Verifier(executions == 4 && resultats.All(x => !x.IsError), "Demandes perdues ou dupliquées");
        });
        await Test("délai dépassé : jamais exécutée et place rendue", async () =>
        {
            using var e = new Environnement(); using var file = new FileRevit(() => { }, e.Journal, TimeSpan.FromMilliseconds(100));
            var resultat = await file.LireAsync(CancellationToken.None);
            Verifier(resultat.IsError && resultat.Texte == FileRevit.Occupe, "Délai non signalé"); var executions = 0;
            var lecteur = new Lecteur(() => { executions++; return ResultatLecture.Succes(new { }); });
            file.ExecuterEnAttente(lecteur); Verifier(executions == 0, "Demande expirée exécutée");
            var suivante = file.LireAsync(CancellationToken.None); file.ExecuterEnAttente(lecteur);
            Verifier(!(await suivante).IsError && executions == 1, "Place non rendue");
        });
        await Test("annulation et arrêt interdisent une exécution ultérieure", async () =>
        {
            using var e = new Environnement(); using var annulation = new CancellationTokenSource();
            var demande = e.File.LireAsync(annulation.Token); annulation.Cancel(); var executions = 0;
            var lecteur = new Lecteur(() => { executions++; return ResultatLecture.Succes(new { }); });
            // Sans attendre la continuation : le jeton doit être vérifié par le consommateur.
            e.File.ExecuterEnAttente(lecteur);
            Verifier((await demande).IsError && executions == 0, "Demande annulée exécutée");
            var suivante = e.File.LireAsync(CancellationToken.None); e.File.Dispose(); e.File.ExecuterEnAttente(lecteur);
            Verifier((await suivante).IsError && executions == 0, "Exécution après arrêt");
        });
        await Test("arrêt avec demande en file libère le port", async () =>
        {
            using var e = new Environnement(); var serveur = e.Demarrer();
            var attente = Envoyer(e.Port, Requete(e, Appel)); await Attendre(() => e.File.ADesDemandes);
            await serveur.DisposeAsync();
            try { await attente; } catch (IOException) { } catch (SocketException) { }
            await Attendre(() => !e.File.ADesDemandes); using var nouveau = e.Demarrer();
            ControleHttp(e, await Envoyer(e.Port, Requete(e, Ping)), 200);
        });
    }

    private static async Task Test(string nom, Func<Task> action)
    {
        total++;
        try { await action(); Console.WriteLine("OK : " + nom); }
        catch (Exception e) { echecs++; Console.Error.WriteLine("ÉCHEC : " + nom + " (" + e.GetType().FullName + ")"); }
    }
    private static void Verifier(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
    private static void Refuse(Action action)
    {
        var refuse = false;
        try { action(); } catch (IOException) { refuse = true; } catch (UnauthorizedAccessException) { refuse = true; }
        Verifier(refuse, "Opération non refusée");
    }
    private static string Aleatoire() => Convert.ToBase64String(RandomNumberGenerator.GetBytes(32)).TrimEnd('=').Replace('+', '-').Replace('/', '_');
    private static async Task Attendre(Func<bool> condition)
    {
        var montre = Stopwatch.StartNew();
        while (!condition()) { if (montre.Elapsed > TimeSpan.FromSeconds(3)) throw new TimeoutException(); await Task.Delay(5); }
    }
    private static string Requete(Environnement e, string corps, string methode = "POST", string chemin = "/mcp", Dictionary<string, string?>? changements = null)
    {
        var entetes = new Dictionary<string, string?> { ["Host"] = $"127.0.0.1:{e.Port}", ["Authorization"] = "Bearer " + e.Jeton,
            ["Content-Type"] = "application/json", ["Content-Length"] = Encoding.UTF8.GetByteCount(corps).ToString() };
        if (changements is not null) foreach (var (cle, valeur) in changements) entetes[cle] = valeur;
        return $"{methode} {chemin} HTTP/1.1\r\n" + string.Concat(entetes.Where(x => x.Value is not null).Select(x => $"{x.Key}: {x.Value}\r\n")) + "\r\n" + corps;
    }
    private sealed record Reponse(int Statut, Dictionary<string, string> Entetes, string Corps);
    private static async Task<Reponse> Envoyer(int port, string texte, int delaiMs = 15000, bool lectureStricte = false)
    {
        using var delai = new CancellationTokenSource(delaiMs); using var client = new TcpClient();
        await client.ConnectAsync(IPAddress.Loopback, port, delai.Token); var flux = client.GetStream();
        await flux.WriteAsync(Encoding.UTF8.GetBytes(texte), delai.Token);
        using var reponse = new MemoryStream(); var tampon = new byte[8192];
        while (true)
        {
            int lus;
            try { lus = await flux.ReadAsync(tampon, delai.Token); }
            catch (IOException) when (!lectureStricte && reponse.Length > 0) { break; }
            if (lus == 0) break; reponse.Write(tampon, 0, lus);
        }
        var brut = Encoding.UTF8.GetString(reponse.ToArray()); var separateur = brut.IndexOf("\r\n\r\n", StringComparison.Ordinal);
        if (separateur < 0) throw new IOException("Réponse absente ou tronquée.");
        var lignes = brut[..separateur].Split("\r\n");
        return new(int.Parse(lignes[0].Split(' ')[1]), lignes.Skip(1).Select(x => x.Split(':', 2))
            .ToDictionary(x => x[0], x => x[1].Trim(), StringComparer.OrdinalIgnoreCase), brut[(separateur + 4)..]);
    }
    private static void ControleHttp(Environnement e, Reponse r, int statut)
    {
        Verifier(r.Statut == statut, "Statut HTTP");
        Verifier(r.Entetes["Connection"] == "close" && r.Entetes["Content-Type"] == "application/json", "En-têtes réponse");
        Verifier(int.Parse(r.Entetes["Content-Length"]) == Encoding.UTF8.GetByteCount(r.Corps), "Longueur réponse");
        Verifier(!r.Corps.Contains(e.Jeton) && !r.Entetes.ContainsKey("Mcp-Session-Id"), "Secret ou session exposé");
    }
    private sealed class Environnement : IDisposable
    {
        public string Dossier { get; } = Path.Combine(AppContext.BaseDirectory, "essais", Guid.NewGuid().ToString("N"));
        public string Jeton { get; }
        public Journal Journal { get; }
        public FileRevit File { get; }
        public int Port { get; }
        public string CheminJournal => Path.Combine(Dossier, "journal.log");
        public Environnement()
        {
            Jeton = Chatouf.Revit.Core.Jeton.ChargerOuCreer(Dossier); Journal = new Journal(Dossier); Journal.Masquer(Jeton);
            File = new FileRevit(() => { }, Journal);
            var ecoute = new TcpListener(IPAddress.Loopback, 0); ecoute.Start(); Port = ((IPEndPoint)ecoute.LocalEndpoint).Port; ecoute.Stop();
        }
        public ServeurHttp Demarrer()
        {
            var serveur = new ServeurHttp(Port, Jeton, File, Journal);
            if (!serveur.Demarrer()) { serveur.Dispose(); throw new IOException("Démarrage refusé."); }
            return serveur;
        }
        public void Dispose()
        {
            File.Dispose();
            try
            {
                if (System.IO.File.Exists(CheminJournal)) Verifier(!System.IO.File.ReadAllText(CheminJournal).Contains(Jeton), "Jeton au journal");
            }
            finally { Directory.Delete(Dossier, true); }
        }
    }
    private sealed class Lecteur(Func<ResultatLecture> lire) : ILecteurContexte { public ResultatLecture Lire() => lire(); }
}
