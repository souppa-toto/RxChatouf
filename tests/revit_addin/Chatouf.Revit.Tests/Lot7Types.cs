using Chatouf.Revit.Core;
using System.Text.Json;

static partial class Suite
{
    private static async Task TesterNettoyageTypesLot7()
    {
        foreach (var cas in new[] {
            (Effaces:new long[]{41}, Supprimer:true, Dependants:Array.Empty<long>()),
            (Effaces:new long[]{41,42,43}, Supprimer:false, Dependants:new long[]{42,43}),
            (Effaces:Array.Empty<long>(), Supprimer:false, Dependants:Array.Empty<long>()),
            (Effaces:new long[]{42}, Supprimer:false, Dependants:new long[]{42}) })
            await Test("types : décision de suppression ["+string.Join(",",cas.Effaces)+"]", () => {
                var decision=TypesAi.DeciderSuppression(41,cas.Effaces);
                Verifier(decision.Supprimer==cas.Supprimer,"Décision de suppression incorrecte");
                Verifier(decision.Dependants.SequenceEqual(cas.Dependants),"Dépendants incorrects");
                return Task.CompletedTask;
            });
        await Test("types : nettoyage par identifiant, homonyme d'une autre catégorie conservé", () => {
            var mur=(Id:71L, Nom:"AI_Type test", Categorie:"Mur");
            var sol=(Id:72L, Nom:"AI_Type test", Categorie:"Sol");
            Verifier(mur.Nom==sol.Nom && mur.Categorie!=sol.Categorie,"Contre-exemple sans homonymie");
            // Deux voiles quittent le même type ; un troisième type reste utilisé ailleurs.
            var recherches=new List<long>();
            var nettoyables=TypesAi.TypesSansOccurrences([mur.Id,mur.Id,73], id=>{
                recherches.Add(id); return id==73;
            });
            Verifier(nettoyables.SequenceEqual(new[]{mur.Id}),"Type occupé ou homonyme nettoyé");
            Verifier(!recherches.Contains(sol.Id),"Homonyme étranger recherché pour suppression");
            Verifier(recherches.SequenceEqual(new[]{mur.Id,73L}),"Identifiants non dédoublonnés");
            Verifier(TypesAi.TypesSansOccurrences([], _=>throw new Exception("Aucun candidat attendu")).Length==0,"Type nettoyé sans promotion");
            return Task.CompletedTask;
        });
    }

    private static async Task TesterPromotionRetouchesLot7()
    {
        foreach (var cas in new[]{"commentaire", "marque", "position", "intact"})
            await Test("promotion : relevé " + cas + " avant changement de type", () => {
                var origine=new ReleveElement(41,"uid-test-41","Mur","AI_Type test",
                    new(){["param_commentaire"]="initial",["param_marque"]="A"},new(),
                    [[new(0,0,0),new(5,0,0)]],[],"v-test");
                var actuel=cas switch {
                    "commentaire" => origine with { Valeurs=new(origine.Valeurs){["param_commentaire"]="retouché"} },
                    "marque" => origine with { Valeurs=new(origine.Valeurs){["param_marque"]="B"} },
                    "position" => origine with { Boucles=[[new(.1,0,0),new(5.1,0,0)]] },
                    _ => origine
                };
                // Le classement par nom seul acceptait les trois retouches.
                Verifier(TypesAi.Classer("Type test",actuel.Type)==TypesAi.APromouvoir,"Contre-exemple sans type AI_");
                var decision=TypesAi.DeciderElement(origine,actuel);
                Verifier(decision.Autorisee==(cas=="intact"),"Retouche acceptée par la promotion");
                var trace=new TraceLot("promotion-test","cree","document-test",[origine]);
                var relus=new Dictionary<string,ReleveElement>();
                if (decision.Autorisee) relus.Add(actuel.UniqueId,actuel with { Type="Type test" });
                var promue=TypesAi.TracePromue(trace,relus,"date",null,decision.Autorisee ? [] : [origine.Id]);
                if (cas=="intact") Verifier(promue.Elements[0].Type=="Type test","Élément intact non promu");
                else {
                    Verifier(decision.Raison=="retouché depuis la création","Motif de signalement absent");
                    Verifier(ReferenceEquals(promue.Elements[0],origine),"Relevé d'origine remplacé");
                    Verifier(promue.Promotion!.Signales.SequenceEqual(new[]{origine.Id}),"Élément retouché non signalé");
                    var controle=new ControleElementLot(origine.Id,origine.UniqueId,true,ComparaisonLot.Ecarts(promue.Elements[0],actuel));
                    Verifier(!ComparaisonLot.Annulation(promue,[controle]).Autorisee,"Retouche effacée de la garde d'annulation");
                }
                return Task.CompletedTask;
            });
    }

    // Tâche 6 (brief-6.md) : types de travail AI_ et promotion. Valeurs synthétiques.
    private static async Task TesterTypesAi()
    {
        await Test("types AI_ : nom de travail", () => {
            Verifier(TypesAi.Nom("EC_VOILE_BA_20")=="AI_EC_VOILE_BA_20","Préfixe AI_ attendu");
            Verifier(TypesAi.Nom("Voile 20 cm")=="AI_Voile 20 cm","Type sans EC_ refusé : Chatouf générique");
            RefusLot(()=>TypesAi.Nom("AI_EC_VOILE_BA_20"));
            RefusLot(()=>TypesAi.Nom(""));
            RefusLot(()=>TypesAi.Nom("  "));
            return Task.CompletedTask;
        });
        await Test("types AI_ : équivalence et classement", () => {
            Verifier(TypesAi.Equivalents("EC_X","EC_X") && TypesAi.Equivalents("EC_X","AI_EC_X"),"Équivalence manquante");
            Verifier(!TypesAi.Equivalents("EC_X","AI_AI_EC_X") && !TypesAi.Equivalents("EC_X","EC_Y") && !TypesAi.Equivalents("EC_X","ai_EC_X"),"Équivalence trop large");
            Verifier(TypesAi.Classer("EC_X","AI_EC_X")==TypesAi.APromouvoir,"Type AI_ non promu");
            Verifier(TypesAi.Classer("EC_X","EC_X")==TypesAi.DejaPromu,"Type déjà promu");
            Verifier(TypesAi.Classer("EC_X","EC_Y")==TypesAi.Inattendu && TypesAi.Classer("EC_X","AI_AI_EC_X")==TypesAi.Inattendu,"Type inattendu non signalé");
            return Task.CompletedTask;
        });
        await Test("types AI_ : décision de promotion", () => {
            var refus=TypesAi.Decider(2,null);
            Verifier(!refus.Autorisee && refus.Motif is null && refus.Raison.Contains("2"),"Erreur sans motif acceptée");
            Verifier(!TypesAi.Decider(1,"   ").Autorisee,"Motif vide accepté");
            var accepte=TypesAi.Decider(1,"Écart de jonction accepté par l'utilisateur");
            Verifier(accepte.Autorisee && accepte.Motif=="Écart de jonction accepté par l'utilisateur","Motif perdu");
            var sansErreur=TypesAi.Decider(0,null);
            Verifier(sansErreur.Autorisee && sansErreur.Motif is null,"Promotion sans erreur refusée");
            RefusLot(()=>TypesAi.Decider(0,new string('x',501)));
            RefusLot(()=>TypesAi.Decider(0,"ligne\u0007"));
            RefusLot(()=>TypesAi.Decider(-1,null));
            return Task.CompletedTask;
        });
        await Test("types AI_ : contrôle conforme au type de travail", () => {
            var demande=new VoileLot("EC_VOILE_BA_20","Bas","Haut",0,new(0,0),new(4,0),true);
            ReleveElement Releve(string type) => new(21,"synthetique-21","Mur",type,
                new() { ["niveau_bas"]="Bas", ["niveau_haut"]="Haut", ["structurel"]="1", ["attache_bas"]="0", ["attache_haut"]="0" },
                new() { ["niveau_bas_altitude_m"]=0, ["niveau_haut_altitude_m"]=4, ["decalage_bas_m"]=0, ["decalage_haut_m"]=0 },
                [[new(0,0,0), new(4,0,0)]], []);
            var contexte=new ContexteControle([0,4],1,"Synthétique",[]);
            string TypeJuge(string type) => ControleLot.Voile(demande,Releve(type),contexte).Single(c=>c.Regle=="DEM-TYPE").Classement;
            Verifier(TypeJuge("AI_EC_VOILE_BA_20")==ControleLot.Conforme,"AI_EC_ non équivalent");
            Verifier(TypeJuge("EC_VOILE_BA_20")==ControleLot.Conforme,"Type promu refusé");
            Verifier(TypeJuge("EC_VOILE_BA_18")==ControleLot.Erreur,"Autre type accepté");
            return Task.CompletedTask;
        });
        await Test("types AI_ : trace promue", () => {
            ReleveElement Element(int id, string type) => new(id,"uid-"+id,"Mur",type,new(){["niveau_bas"]="Bas"},new(),[],[],"v"+id);
            var trace=new TraceLot("fiche-voiles-essai","cree","doc.rvt",[Element(1,"AI_EC_X"),Element(2,"AI_EC_X"),Element(3,"Manuel")],
                Fiche:"fiche",Empreinte:new string('a',64),Lot:"voiles-essai",TypesAi:["AI_EC_X"]);
            var relu=Element(1,"EC_X") with { IdFiche=null };
            var promue=TypesAi.TracePromue(trace,new Dictionary<string,ReleveElement>{["uid-1"]=relu},"2026-11-15T00:00:00Z","motif",[3]);
            Verifier(promue.Elements[0].Type=="EC_X" && promue.Elements[0].IdFiche=="v1","Relevé promu ou IdFiche perdu");
            Verifier(promue.Elements[1]==trace.Elements[1] && promue.Elements[2]==trace.Elements[2],"Relevé non promu modifié");
            Verifier(promue.Promotion is { Date: "2026-11-15T00:00:00Z", Motif: "motif" } && promue.Promotion.Signales.SequenceEqual(new long[]{3}),"Promotion non écrite");
            Verifier(promue.Etat==trace.Etat && promue.TypesAi!.SequenceEqual(trace.TypesAi!),"Trace altérée");
            RefusLot(()=>TypesAi.TracePromue(trace,new Dictionary<string,ReleveElement>{["uid-9"]=relu},"date",null,[]));
            RefusLot(()=>TypesAi.TracePromue(trace,new Dictionary<string,ReleveElement>{["uid-1"]=Element(2,"EC_X")},"date",null,[]));
            return Task.CompletedTask;
        });
        await Test("types AI_ : trace sérialisée et ancienne trace relue", () => {
            var dossier=DossierTemporaire();
            try {
                var depot=new DepotLots(dossier);
                var trace=new TraceLot("types-ai","cree","doc.rvt",[],TypesAi:["AI_EC_X"],Promotion:new("2026-11-15T00:00:00Z",null,[]));
                depot.Ecrire(trace,true);
                var texte=File.ReadAllText(Path.Combine(dossier,"types-ai.json"));
                Verifier(texte.Contains("\"types_ai\"") && texte.Contains("\"promotion\""),"Champs absents du JSON");
                var relue=depot.Lire("types-ai")!;
                Verifier(relue.TypesAi!.Single()=="AI_EC_X" && relue.Promotion!.Motif is null,"Trace non relue");
                File.WriteAllText(Path.Combine(dossier,"ancien.json"),"{\"id_lot\":\"ancien\",\"etat\":\"cree\",\"chemin_document\":\"test\",\"elements\":[]}");
                var ancienne=depot.Lire("ancien")!;
                Verifier(ancienne.TypesAi is null && ancienne.Promotion is null,"Ancienne trace mal relue");
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
        await Test("types AI_ : aiguillage de promouvoir_types", () => {
            Verifier(Outils.EstLot7("creer_lot") && Outils.EstLot7("promouvoir_types"),"promouvoir_types non aiguillé vers le lot 7");
            Verifier(!Outils.EstLot5("promouvoir_types") && !Outils.EstLot7("controler_lot"),"Aiguillage trop large");
            return Task.CompletedTask;
        });
    }
}
