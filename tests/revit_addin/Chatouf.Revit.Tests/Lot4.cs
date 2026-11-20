using Chatouf.Revit.Core;
using System.Text;
using System.Text.Json;

static partial class Suite
{
    private static JsonElement Json(string texte) => JsonSerializer.Deserialize<JsonElement>(texte);
    private sealed class Traiteur(Func<AppelOutil, ResultatLecture> action) : ITraiteurOutils
    { public ResultatLecture Executer(AppelOutil appel) => action(appel); }

    private static async Task TesterLot4()
    {
        foreach (var cas in new (bool Sol, bool Cote, bool Auto, long[] References, bool Attendu)[] {
            (true,true,true,[1,2,3,4],true),
            (true,true,true,[1,5],false),
            (true,true,true,[],false),
            (true,true,false,[1,2],false),
            (true,false,true,[1,2],false),
            (false,true,true,[1,2],false)
        })
            await Test($"lot4 : cote automatique esquisse {cas}", () => {
                Verifier(ValidationLot.CoteEsquisseAutorisee(cas.Sol,cas.Cote,cas.Auto,false,cas.References,
                    new HashSet<long>{1,2,3,4})==cas.Attendu,"Garde de cote incorrecte");
                return Task.CompletedTask;
            });
        foreach (var cas in new (bool Sol, bool Cote, bool Auto, bool Appartient, long[] References, bool Attendu)[] {
            (true,true,true,true,[5],true),
            (true,true,true,false,[1,2],true),
            (true,true,true,false,[5],false),
            (true,true,false,true,[1,2],false),
            (true,false,true,true,[1,2],false),
            (false,true,true,true,[1,2],false)
        })
            await Test($"lot4 : appartenance cote esquisse {cas}", () => {
                Verifier(ValidationLot.CoteEsquisseAutorisee(cas.Sol,cas.Cote,cas.Auto,cas.Appartient,
                    cas.References,new HashSet<long>{1,2,3,4})==cas.Attendu,"Garde appartenance incorrecte");
                return Task.CompletedTask;
            });
        foreach (var cas in new (bool Sol, string Classe, bool Categorie, bool Type, bool Attendu)[]
        {
            (Sol: true, Classe: "Element", Categorie: false, Type: false, Attendu: true),
            (false, "Element", false, false, false),
            (true, "Element", true, false, false),
            (true, "Element", false, true, false),
            (true, "FamilyInstance", false, false, false),
            (true, "element", false, false, false)
        })
            await Test($"lot4 : dépendant interne sol {cas}", () =>
            {
                Verifier(ValidationLot.DependantInterneSol(cas.Sol, cas.Classe, cas.Categorie, cas.Type) == cas.Attendu, "Garde de dépendant incorrecte");
                return Task.CompletedTask;
            });
        await Test("lot4 : bornes avant matérialisation et géométrie", () =>
        {
            PointLot[] Cercle(int n) { var p = Enumerable.Range(0, n - 1).Select(i => new PointLot(10 * Math.Cos(2 * Math.PI * i / (n - 1)), 10 * Math.Sin(2 * Math.PI * i / (n - 1)))).ToList(); p.Add(p[0]); return p.ToArray(); }
            JsonElement SolJson(object contour, object trous) => JsonSerializer.SerializeToElement(new { id_lot = "test", sols = new[] { new { type = "T", niveau = "N", structurel = true, contour, tremies = trous } } });
            object[] PointsJson(PointLot[] p) => p.Select(v => (object)new { x_m = v.X, y_m = v.Y }).ToArray();
            void Limite(Action action, string motif) { try { action(); } catch (ArgumentException e) { Verifier(e.Message.Contains(motif), "Mauvais motif"); return; } throw new InvalidOperationException("Limite absente"); }
            ValidationLot.Contours(Cercle(200), []);
            ValidationLot.Sol(SolJson(PointsJson(Cercle(200)), Array.Empty<object>()));
            Limite(() => ValidationLot.Contours(Cercle(201), []), "Trop de sommets");
            Limite(() => ValidationLot.Sol(SolJson(new object[201], Array.Empty<object>())), "Trop de sommets");
            Limite(() => ValidationLot.Sol(SolJson(new object[199], new[] { new object[2] })), "Trop de sommets");
            Limite(() => ValidationLot.Contours(Cercle(199), [Cercle(4)]), "Trop de sommets");
            Limite(() => ValidationLot.Contours(Cercle(4), Enumerable.Range(0, 21).Select(_ => Cercle(4)).ToArray()), "Trop de trémies");
            Limite(() => ValidationLot.Sol(SolJson(new object[4], new object[21])), "Trop de trémies");
            return Task.CompletedTask;
        });
        await Test("lot4 : modification d'un paramètre d'occurrence détectée", () =>
        {
            var initial = new ReleveElement(1, "u", "Mur", "T", new() { ["param_-1010106"] = "" }, new(), [], []);
            Verifier(ComparaisonLot.Ecarts(initial, initial with { Valeurs = new() { ["param_-1010106"] = "essai lot 4" } }).Length == 1, "Commentaires ignorés");
            return Task.CompletedTask;
        });
        await Test("lot4 : catalogue injecté et annotations, arguments transmis", async () =>
        {
            using var e = new Environnement();
            var protocole = new ProtocoleMcp(e.File, e.Journal,
                [new("essai", "Essai", Json("{\"type\":\"object\"}"), false, true)]);
            var liste = await protocole.TraiterAsync(Encoding.UTF8.GetBytes("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}"), default);
            using var doc = JsonDocument.Parse(liste.Corps);
            var outils = doc.RootElement.GetProperty("result").GetProperty("tools");
            Verifier(outils.GetArrayLength() == 2, "Catalogue incomplet");
            var annotations = outils[1].GetProperty("annotations");
            Verifier(!annotations.GetProperty("readOnlyHint").GetBoolean() && annotations.GetProperty("destructiveHint").GetBoolean(), "Annotations perdues");
            var appel = protocole.TraiterAsync(Encoding.UTF8.GetBytes("{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/call\",\"params\":{\"name\":\"essai\",\"arguments\":{\"valeur\":42}}}"), default);
            e.File.ExecuterEnAttente(new Lecteur(() => throw new InvalidOperationException()),
                new Traiteur(a => ResultatLecture.Succes(new { valeur = a.Arguments.GetProperty("valeur").GetInt32(), nom = a.Nom })));
            using var retour = JsonDocument.Parse((await appel).Corps);
            var resultat = retour.RootElement.GetProperty("result");
            Verifier(!resultat.GetProperty("isError").GetBoolean() && resultat.GetProperty("content")[0].GetProperty("text").GetString()!.Contains("42"), "Arguments perdus");
        });
        await Test("lot4 : outil absent du catalogue et arguments non objet refusés", async () =>
        {
            using var e = new Environnement();
            var protocole = new ProtocoleMcp(e.File, e.Journal, [new("essai", "", Json("{}"), true, false)]);
            foreach (var p in new[] { "{\"name\":\"non_liste\",\"arguments\":{}}", "{\"name\":\"essai\",\"arguments\":[]}", "{\"name\":\"essai\",\"arguments\":null}", "{\"name\":\"essai\"}" })
            {
                using var retour = JsonDocument.Parse((await protocole.TraiterAsync(Encoding.UTF8.GetBytes("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":" + p + "}"), default)).Corps);
                Verifier(retour.RootElement.GetProperty("error").GetProperty("code").GetInt32() == -32602 && !e.File.ADesDemandes, "Appel interdit admis");
            }
        });
        await Test("lot4 : catalogue et appel injectés via HTTP", async () =>
        {
            using var e = new Environnement();
            using var serveur = new ServeurHttp(e.Port, e.Jeton, e.File, e.Journal, [new("essai", "", Json("{}"), true, false)]);
            Verifier(serveur.Demarrer(), "Serveur non démarré");
            var appel = Envoyer(e.Port, Requete(e, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/call\",\"params\":{\"name\":\"essai\",\"arguments\":{\"id_lot\":\"test\"}}}"));
            await Attendre(() => e.File.ADesDemandes);
            e.File.ExecuterEnAttente(new Lecteur(() => throw new InvalidOperationException()), new Traiteur(a => ResultatLecture.Succes(a.Arguments)));
            var r = await appel; ControleHttp(e, r, 200);
            using var doc = JsonDocument.Parse(r.Corps);
            var texte = doc.RootElement.GetProperty("result").GetProperty("content")[0].GetProperty("text").GetString()!;
            Verifier(Json(texte).GetProperty("id_lot").GetString() == "test", "Arguments perdus dans HTTP");
        });
        await Test("lot4 : arguments exacts, élément unique, coordonnées finies et longueur non nulle", () =>
        {
            const string voile = "{\"id_lot\":\"v\",\"voiles\":[{\"type\":\"T\",\"niveau_bas\":\"B\",\"niveau_haut\":\"H\",\"decalage_haut_m\":-0.2,\"debut\":{\"x_m\":0,\"y_m\":0},\"fin\":{\"x_m\":5,\"y_m\":0},\"structurel\":true}]}";
            Verifier(ValidationLot.Voile(Json(voile)).DecalageHaut == -0.2, "Décalage non conservé");
            RefusLot(() => ValidationLot.Voile(Json(voile.Replace("\"x_m\":5", "\"x_m\":0"))));
            RefusLot(() => ValidationLot.Voile(Json(voile.Replace("\"x_m\":5", "\"x_m\":1e999"))));
            RefusLot(() => ValidationLot.Voile(Json(voile.Replace("\"structurel\":true", "\"structurel\":1"))));
            RefusLot(() => ValidationLot.Voile(Json("{\"id_lot\":\"v\",\"voiles\":[]}")));
            RefusLot(() => ValidationLot.Objet(Json("{\"id_lot\":\"a\",\"id_lot\":\"b\"}"), "id_lot"));
            RefusLot(() => ValidationLot.Objet(Json("{\"id_lot\":\"a\",\"code\":\"x\"}"), "id_lot"));
            return Task.CompletedTask;
        });
        await Test("lot4 : identifiants sûrs pour un fichier", () =>
        {
            foreach (var id in new[] { "", "..\\x", "../x", "é", "a.b", "a\n", new string('a', 65) })
                RefusLot(() => ValidationLot.Identifiant(id));
            ValidationLot.Identifiant("lot4-TEST_01"); ValidationLot.Identifiant(new string('a', 64));
            return Task.CompletedTask;
        });
        await Test("lot4 : garde par motif", () =>
        {
            foreach (var titre in new[] { "ESSAI_LOT4", "essai_lot4", "Essai_Lot4.RVT" }) ValidationLot.Document(titre);
            foreach (var titre in new[] { "PROJET", " ESSAI_LOT4", "XESSAI_LOT4" }) RefusLot(() => ValidationLot.Document(titre));
            return Task.CompletedTask;
        });
        var contour = new PointLot[] { new(0, 0), new(6, 0), new(6, 4), new(0, 4), new(0, 0) };
        var trou = new PointLot[] { new(2, 1), new(3, 1), new(3, 2), new(2, 2), new(2, 1) };
        await Test("lot4 : contour fermé et trémie acceptés", () => { ValidationLot.Contours(contour, [trou]); return Task.CompletedTask; });
        var invalides = new (string, PointLot[])[]
        {
            ("ouvert", [new(0,0), new(1,0), new(1,1), new(0,1)]),
            ("trop court", [new(0,0), new(1,0), new(0,0)]),
            ("point double", [new(0,0), new(1,0), new(1,0), new(0,1), new(0,0)]),
            ("auto-intersection", [new(0,0), new(3,3), new(0,3), new(3,0), new(0,0)]),
            ("retour sur segment", [new(0,0), new(3,0), new(1,0), new(1,2), new(0,0)]),
            ("non fini", [new(0,0), new(double.NaN,0), new(0,1), new(0,0)])
        };
        foreach (var (nom, points) in invalides)
            await Test("lot4 : contour refusé " + nom, () => { RefusLot(() => ValidationLot.Contours(points, [])); return Task.CompletedTask; });
        await Test("lot4 : trémies extérieures, tangentes, superposées et imbriquées refusées", () =>
        {
            RefusLot(() => ValidationLot.Contours(trou, [contour]));
            RefusLot(() => ValidationLot.Contours(contour, [trou, trou]));
            RefusLot(() => ValidationLot.Contours(contour, [[new(0,1), new(1,1), new(1,2), new(0,2), new(0,1)]]));
            RefusLot(() => ValidationLot.Contours(contour, [trou, [new(2.1,1.1), new(2.9,1.1), new(2.5,1.9), new(2.1,1.1)]]));
            return Task.CompletedTask;
        });
        await Test("lot4 : trace atomique, états, relecture sans jeton", () =>
        {
            using var e = new Environnement(); var depot = new DepotLots(Path.Combine(e.Dossier, "lots"));
            var trace = new TraceLot("lot4", "en_attente", "C:\\ESSAI_LOT4.rvt", []);
            depot.Ecrire(trace, nouveau: true);
            Verifier(depot.Lire("lot4")!.Etat == "en_attente", "État perdu");
            Refuse(() => depot.Ecrire(trace, nouveau: true));
            depot.Ecrire(trace with { Etat = "cree" });
            Verifier(depot.Lire("lot4")!.Etat == "cree", "Remplacement perdu");
            var chemin = Path.Combine(e.Dossier, "lots", "lot4.json");
            using (var flux = new FileStream(chemin, FileMode.Open, FileAccess.Read, FileShare.Read))
                Refuse(() => depot.Ecrire(trace with { Etat = "annule" }));
            Verifier(depot.Lire("lot4")!.Etat == "cree", "Ancienne trace détruite lors d'un échec");
            depot.Ecrire(trace with { Etat = "annule" });
            Verifier(depot.Lire("lot4")!.Etat == "annule", "Annulation perdue");
            RefusLot(() => depot.Ecrire(trace with { Etat = "invalide" }));
            RefusLot(() => depot.Lire("..\\x"));
            Verifier(Directory.GetFiles(Path.GetDirectoryName(chemin)!).Length == 1 && !File.ReadAllText(chemin).Contains(e.Jeton), "Résidu ou secret");
            depot.Supprimer("lot4"); Verifier(depot.Lire("lot4") is null, "Trace non retirée");
            return Task.CompletedTask;
        });
        await Test("lot4 : comparaison des valeurs, identité, géométrie et tolérances", () =>
        {
            var a = new ReleveElement(1, "u1", "Sols", "T", new() { ["niveau"] = "RDC" },
                new() { ["surface_m2"] = 23, ["decalage_m"] = 0 }, [[new(0, 0, 0), new(5, 0, 0)]], []);
            Verifier(ComparaisonLot.Ecarts(a, a).Length == 0, "Relevé identique refusé");
            Verifier(ComparaisonLot.Ecarts(a, a with { Mesures = new() { ["surface_m2"] = 23.0009, ["decalage_m"] = 0.001 } }).Length == 0, "Tolérance non appliquée");
            Verifier(ComparaisonLot.Ecarts(a, a with { Mesures = new() { ["surface_m2"] = 23.0011, ["decalage_m"] = 0 } }).Length == 1, "Surface modifiée acceptée");
            Verifier(ComparaisonLot.Ecarts(a, a with { UniqueId = "u2" }).Length > 0, "Identifiant réutilisé accepté");
            Verifier(ComparaisonLot.Ecarts(a, a with { Valeurs = new() { ["niveau"] = "R+1" } }).Length > 0, "Niveau modifié accepté");
            Verifier(ComparaisonLot.Ecarts(a, a with { Boucles = [[new(0.0009, 0, 0), new(5, 0, 0)]] }).Length == 0, "Tolérance géométrique absente");
            Verifier(ComparaisonLot.Ecarts(a, a with { Boucles = [[new(0.002, 0, 0), new(5, 0, 0)]] }).Length > 0, "Déplacement accepté");
            Verifier(ComparaisonLot.Ecarts(a, a with { Boucles = [[new(double.NaN, 0, 0), new(5, 0, 0)]] }).Length > 0, "Géométrie non finie acceptée");
            return Task.CompletedTask;
        });
        await Test("lot4 : trémie traversant une concavité et trémies partiellement superposées refusées", () =>
        {
            RefusLot(() => ValidationLot.Contours([new(0,0), new(6,0), new(6,6), new(4,6), new(4,2), new(2,2), new(2,6), new(0,6), new(0,0)],
                [[new(1,3), new(5,3), new(5,4), new(1,4), new(1,3)]]));
            RefusLot(() => ValidationLot.Contours(contour, [trou, [new(2.5,1.5), new(4,1.5), new(4,3), new(2.5,3), new(2.5,1.5)]]));
            return Task.CompletedTask;
        });
        await Test("lot4 : borne de quatre partagée, y compris après expiration en cours", async () =>
        {
            using var e = new Environnement(); using var file = new FileRevit(() => { }, e.Journal, TimeSpan.FromMilliseconds(500));
            using var entre = new ManualResetEventSlim(); using var finir = new ManualResetEventSlim();
            var appel = file.AppelerAsync(new("essai", Json("{}")), default);
            var traitement = Task.Run(() => file.ExecuterEnAttente(new Lecteur(() => ResultatLecture.Succes(new { })),
                new Traiteur(_ => { entre.Set(); if (!finir.Wait(5000)) throw new TimeoutException(); return ResultatLecture.Succes(new { }); })));
            try
            {
                Verifier(entre.Wait(3000), "Appel non commencé"); await appel;
                var lectures = Enumerable.Range(0, 3).Select(_ => file.LireAsync(default)).ToArray();
                var refus = await file.AppelerAsync(new("essai", Json("{}")), default);
                Verifier(refus.IsError && refus.Texte.Contains("trop de demandes"), "Une cinquième place a été accordée pendant l'écriture");
                finir.Set(); await traitement;
                file.ExecuterEnAttente(new Lecteur(() => ResultatLecture.Succes(new { })));
                Verifier((await Task.WhenAll(lectures)).All(r => !r.IsError), "Lectures perdues");
            }
            finally { finir.Set(); await traitement; }
        });
        await Test("lot4 : outil expiré avant début jamais exécuté", async () =>
        {
            using var e = new Environnement(); using var file = new FileRevit(() => { }, e.Journal, TimeSpan.FromMilliseconds(100));
            var resultat = await file.AppelerAsync(new("essai", Json("{}")), default); var executions = 0;
            file.ExecuterEnAttente(new Lecteur(() => throw new InvalidOperationException()), new Traiteur(_ => { executions++; return ResultatLecture.Succes(new { }); }));
            Verifier(resultat.IsError && resultat.Texte == FileRevit.Occupe && executions == 0, "Écriture tardive");
        });
        await Test("lot4 : outil expiré après début, message dédié et exécution unique", async () =>
        {
            using var e = new Environnement(); using var file = new FileRevit(() => { }, e.Journal, TimeSpan.FromMilliseconds(500));
            using var entre = new ManualResetEventSlim(); using var finir = new ManualResetEventSlim(); var executions = 0;
            var outil = new Traiteur(_ => { Interlocked.Increment(ref executions); entre.Set(); if (!finir.Wait(5000)) throw new TimeoutException(); return ResultatLecture.Succes(new { }); });
            var appel = file.AppelerAsync(new("essai", Json("{}")), default);
            var traitement = Task.Run(() => file.ExecuterEnAttente(new Lecteur(() => throw new InvalidOperationException()), outil));
            try
            {
                Verifier(entre.Wait(3000), "Appel non démarré"); var resultat = await appel;
                Verifier(resultat.IsError && resultat.Texte == "Écriture peut-être en cours : interrogez rapport_lot avec le même identifiant, sans renvoyer l'écriture.", "Message ambigu");
            }
            finally { finir.Set(); await traitement; }
            file.ExecuterEnAttente(new Lecteur(() => throw new InvalidOperationException()), outil);
            Verifier(executions == 1, "Écriture dupliquée");
        });
    }
    private static void RefusLot(Action action)
    {
        try { action(); } catch (ArgumentException) { return; }
        throw new InvalidOperationException("Entrée invalide acceptée");
    }
}
