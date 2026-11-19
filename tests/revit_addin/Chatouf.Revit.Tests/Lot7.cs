using Chatouf.Revit.Core;
using System.Text.Json;
using System.Security.Cryptography;

static partial class Suite
{
    private static async Task TesterRecreationLot7()
    {
        await Test("archives : aucune archive, plusieurs annulations et lot homonyme", () => {
            var dossier=DossierTemporaire();
            try {
                var depot=new DepotLots(dossier);
                Verifier(depot.Archives("test").Count==0,"Archive inventée sans dossier archives");
                var premiere=new TraceLot("test","annule","document",[ElementReserve(1)]);
                var seconde=premiere with { Elements=[ElementReserve(2)] };
                foreach (var trace in new[]{premiere,seconde,premiere with { IdLot="test-autre" }}) {
                    depot.Ecrire(trace with { Etat="cree" },true);
                    depot.Archiver(trace);
                }
                var archives=depot.Archives("test");
                Verifier(archives.Count==2 && archives.All(t=>t.IdLot=="test" && t.Etat=="annule"),"Mauvais lot ou archive perdue");
                Verifier(archives.SelectMany(t=>t.Elements).Select(e=>e.Id).OrderBy(id=>id).SequenceEqual(new long[]{1,2}),"Anciens relevés perdus");
                Verifier(depot.Archives("absent").Count==0,"Archive d'un autre lot retenue");
                Verifier(depot.Lire("test") is null,"Archive encore active");
                var decision=ComparaisonLot.Recreation(archives,"DOCUMENT",uid=>uid=="reserve-1");
                Verifier(!decision.Autorisee && decision.Raison.Contains("reserve-1"),"Élément revenu d'une ancienne annulation accepté");
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
        await Test("recréation : refus du même document, absents et autre document acceptés", () => {
            var trace=new TraceLot("test","annule","document",[ElementReserve(1),ElementReserve(2)]);
            var refuse=ComparaisonLot.Recreation([trace],"DOCUMENT",uid=>uid=="reserve-2");
            Verifier(!refuse.Autorisee && refuse.Raison=="éléments d'un lot annulé encore présents : reserve-2 ; enregistrer ou fermer sans enregistrer, puis annuler de nouveau","Refus ou consigne absent");
            Verifier(ComparaisonLot.Recreation([trace],"document",_=>false).Autorisee,"Absence refusée");
            Verifier(ComparaisonLot.Recreation([],"document",_=>throw new Exception("Aucune recherche attendue")).Autorisee,"Sans archive refusé");
            Verifier(ComparaisonLot.Recreation([trace],"autre document",_=>throw new Exception("Archive étrangère consultée")).Autorisee,"Autre document refusé");
            return Task.CompletedTask;
        });
    }

    private static async Task TesterLot7()
    {
        await TesterReservesLot7();
        await TesterTypesAi();
        await TesterLectureElements();
        await Test("lot7 : contrôle du décalage bas demandé", () => {
            var demande = new VoileLot("Type synthétique", "Bas", "Haut", 0, new(0,0), new(4,0), true, .15);
            var releve = new ReleveElement(11, "synthetique-11", "Mur", demande.Type,
                new() { ["niveau_bas"]="Bas", ["niveau_haut"]="Haut", ["structurel"]="1", ["attache_bas"]="0", ["attache_haut"]="0" },
                new() { ["niveau_bas_altitude_m"]=0, ["niveau_haut_altitude_m"]=4, ["decalage_bas_m"]=.15, ["decalage_haut_m"]=0 },
                [[new(0,0,.15), new(4,0,.15)]], []);
            var contexte = new ContexteControle([0,4], 1, "Synthétique", []);
            Verifier(ControleLot.Bilan(ControleLot.Voile(demande,releve,contexte))==ControleLot.Conforme,"Décalage conforme refusé");
            var modifie = releve with { Mesures = new(releve.Mesures) { ["decalage_bas_m"]=0 } };
            var constats = ControleLot.Voile(demande,modifie,contexte);
            Verifier(constats.Count(c=>c.Regle=="DEM-DECALAGE" && c.Classement==ControleLot.Erreur)==1 && ControleLot.Bilan(constats)==ControleLot.Erreur,"Décalage bas ignoré");
            Verifier(ControleLot.Bilan(ControleLot.Voile(demande with { DecalageBas=0 },modifie,contexte))==ControleLot.Conforme,"Défaut des lots précédents");
            return Task.CompletedTask;
        });
        await Test("lot7 : demandes refusées et absentes comptées", () => {
            string[] demandes = ["test-1","test-2","test-3"];
            var partiel=ControleLot.Manquants(demandes,["test-1","test-2"],[new("test-3","Motif synthétique")]);
            Verifier(partiel.Length==1 && partiel[0].Regle=="DEM-PRESENCE" && partiel[0].Classement==ControleLot.Erreur && partiel[0].Releve.Contains("Motif synthétique"),"Refus non compté");
            var absents=ControleLot.Manquants(demandes,[],null);
            Verifier(absents.Length==3 && ControleLot.Bilan(absents)==ControleLot.Erreur,"Absences sans refus ignorées");
            var tous=ControleLot.Manquants(demandes,[],demandes.Select(id=>new RefusLot(id,"Refus synthétique")));
            var controle=new DernierControleLot("date",ControleLot.Bilan(tous),tous.Count(c=>c.Classement==ControleLot.Erreur),0,0);
            Verifier(controle.Bilan==ControleLot.Erreur && controle.NbErreur==3,"Bilan entièrement refusé incorrect");
            var trace=new TraceLot("test","cree_partiel","document",[],DernierControle:controle);
            RefusLot(()=>FicheValidee.AutoriserSuite("voiles-reste",trace));
            RefusLot(()=>FicheValidee.AutoriserSuite("voiles-reste",trace with { Etat="cree" }));
            Verifier(ControleLot.Manquants(demandes,demandes,null).Length==0,"Lot complet signalé absent");
            return Task.CompletedTask;
        });
        await Test("lot7 : identifiant fiche indépendant du relevé Revit", () => {
            var releve=new ReleveElement(12,"synthetique-12","Mur","Type synthétique",new(),new(),[],[]);
            var origine=releve with { IdFiche="test-12" };
            Verifier(ComparaisonLot.Ecarts(origine,releve).Length==0,"Métadonnée comparée au document");
            var serialise=JsonSerializer.Serialize(origine,DepotLots.Options);
            Verifier(JsonSerializer.Deserialize<ReleveElement>(serialise,DepotLots.Options)!.IdFiche=="test-12","Identifiant non relu");
            var ancien=System.Text.Json.Nodes.JsonNode.Parse(serialise)!;
            ancien.AsObject().Remove("id_fiche");
            Verifier(ancien.Deserialize<ReleveElement>(DepotLots.Options)!.IdFiche is null,"Ancien relevé incompatible");
            return Task.CompletedTask;
        });
        await Test("lot7 : éléments connus des lots partiels du même document", () => {
            ReleveElement Element(long id) => new(id,"synthetique-"+id,"Mur","Type synthétique",new(),new(),[],[]);
            TraceLot[] traces = [new("complet","cree","Document",[Element(1)]),
                new("partiel","cree_partiel","DOCUMENT",[Element(2)]),
                new("autre","cree_partiel","Autre document",[Element(3)]),
                new("annule","annule","Document",[Element(4)]),
                new("attente","en_attente","Document",[Element(5)])];
            var connus=ControleLot.ElementsConnus(traces,"document");
            Verifier(connus.Select(e=>e.Id).SequenceEqual(new long[]{1,2}),"Filtre des traces incorrect");
            Verifier(ControleLot.EstConnu(2,"synthetique-2",connus) && !ControleLot.EstConnu(3,"synthetique-3",connus),"Hors lot incorrect");
            return Task.CompletedTask;
        });
        await Test("lot7 : garde et EF-11", () => {
            ValidationLot.Document("ESSAI_A.rvt");
            RefusLot(() => ValidationLot.Document("PROJET_A"));
            ValidationLot.Document("Projet_X", ["projet_*"]);
            RefusLot(() => ValidationLot.Document("ESSAI_A", []));
            FicheValidee.AutoriserSuite("voiles-essai", null);
            var t = new TraceLot("test", "cree", "projet", []);
            foreach (var lot in new[]{"voiles-reste", "joints", "cages"}) {
                RefusLot(() => FicheValidee.AutoriserSuite(lot, null));
                RefusLot(() => FicheValidee.AutoriserSuite(lot, t));
                RefusLot(() => FicheValidee.AutoriserSuite(lot, t with { DernierControle = new("date", "erreur", 1, 0, 0) }));
                FicheValidee.AutoriserSuite(lot, t with { DernierControle = new("date", "conforme", 0, 0, 0) });
            }
            return Task.CompletedTask;
        });
        await Test("lot7 : fiche, empreinte et affectations", () => {
            var dossier = DossierTemporaire();
            try {
                var voiles = new[]{"exterieur", "interieur", "joint", "cage"}.Select((c,i) => new {
                    id="synthetique"+i, classement=c, debut=new[]{0.0,(double)i}, fin=new[]{4.0,(double)i},
                    epaisseur=.24, type="Type test", decalage_bas_m=.15,
                    lot=i<2?"voiles-essai":i==2?"joints":"cages" }).ToArray();
                var lots = new Dictionary<string,string[]> { ["voiles-essai"]=["synthetique0","synthetique1"],
                    ["voiles-reste"]=[], ["joints"]=["synthetique2"], ["cages"]=["synthetique3"] };
                string Publier(int version=2, string statut="validee") {
                    File.WriteAllText(Path.Combine(dossier,"test.json"), JsonSerializer.Serialize(new {
                        version_fiche=version, statut, nom="test", niveaux=new { bas="Bas test", haut="Haut test" }, dalle_superieure_m=.22, voiles, lots }));
                    return Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(Path.Combine(dossier,"test.json"))));
                }
                var hash=Publier(); var f=FicheValidee.Lire(dossier,"test",hash);
                Verifier(f.Lot("voiles-essai")[1].DecalageHaut==-.22 && f.Lot("voiles-essai")[0].DecalageBas==.15,"Décalages");
                Verifier(f.Lot("joints")[0].DecalageHaut==0 && f.Lot("cages")[0].DecalageHaut==0 && f.Lot("voiles-reste").Length==0,"Classes et vide");
                RefusLot(()=>f.Lot("sols-x")); RefusLot(()=>f.Lot("inconnu"));
                foreach(var nom in new[]{"a/b","a\\b","..","test.json"}) RefusLot(()=>FicheValidee.Lire(dossier,nom,hash));
                File.AppendAllText(Path.Combine(dossier,"test.json")," "); RefusLot(()=>FicheValidee.Lire(dossier,"test",hash));
                hash=Publier(1); RefusLot(()=>FicheValidee.Lire(dossier,"test",hash));
                hash=Publier(2,"brouillon"); RefusLot(()=>FicheValidee.Lire(dossier,"test",hash));
                lots["cages"]=["synthetique0"]; hash=Publier(); RefusLot(()=>FicheValidee.Lire(dossier,"test",hash));
                var depot=new DepotLots(dossier);
                var trace=new TraceLot("trace", "cree_partiel", "test", [], Fiche:"test", Empreinte:hash, Lot:"cages", Refuses:[new("x","motif")], VersionCoffre:"inconnue", DernierControle:new("date","erreur",1,2,3));
                depot.Ecrire(trace,true); Verifier(depot.Lire("trace")!.DernierControle!.NbErreur==1,"Trace enrichie");
                File.WriteAllText(Path.Combine(dossier,"ancien.json"),"{\"id_lot\":\"ancien\",\"etat\":\"cree\",\"chemin_document\":\"test\",\"elements\":[]}");
                Verifier(depot.Lire("ancien")!.Fiche is null,"Trace ancienne");
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
    }
    private static ReleveElement ElementReserve(long id) => new(id, "reserve-"+id, "Mur", "Type synthétique",
        new() { ["niveau_haut"]="Haut test" }, new() { ["decalage_haut_m"]=0 }, [], [], "fiche-"+id);

    private static async Task TesterReservesLot7()
    {
        var elements=Enumerable.Range(1,3).Select(i=>ElementReserve(i)).ToArray();
        var trace=new TraceLot("reserve", "cree", "document", elements);
        foreach (var nombre in new[]{3,2,0})
            await Test("réserves : rejeu avec "+nombre+" présents",()=>{
                var resultat=ComparaisonLot.Rejeu(trace,elements.Take(nombre).Select(e=>e.UniqueId));
                Verifier(resultat.Rejeu && resultat.ElementsAbsents.Length==3-nombre,"Présence incorrecte");
                Verifier(resultat.Etat==(nombre==3 ? "cree" : "elements_absents") && resultat.Trace.Etat==resultat.Etat,"État incorrect");
                Verifier(resultat.ElementsAbsents.Select(e=>e.UniqueId).SequenceEqual(elements.Skip(nombre).Select(e=>e.UniqueId)),"Liste des absents");
                var dossier=DossierTemporaire();
                try { var depot=new DepotLots(dossier); depot.Ecrire(resultat.Trace,true);
                    Verifier(depot.Lire(trace.IdLot)!.Etat==resultat.Etat,"État non relu"); }
                finally { Directory.Delete(dossier,true); }
                return Task.CompletedTask;
            });
        await Test("réserves : un rejeu indéterminé ne libère pas la garde",()=>{
            var resultat=ComparaisonLot.Rejeu(trace with { Etat="en_attente" },[]);
            Verifier(resultat.Etat=="etat_indetermine" && resultat.Trace.Etat=="en_attente","État indéterminé perdu");
            return Task.CompletedTask;
        });
        foreach(var etat in new[]{"cree","cree_partiel","elements_absents"})
        foreach(var cas in new[]{"intact","modifie","peint","absent","tous_absents"})
            await Test("réserves : annulation "+etat+" / "+cas,()=>{
                var controles=elements.Select(e=>new ControleElementLot(e.Id,e.UniqueId,true,Array.Empty<string>())).ToArray();
                if(cas=="modifie") {
                    var modifie=elements[1] with { Valeurs=new(elements[1].Valeurs) { ["param_commentaire"]="Retouché" } };
                    controles[1]=controles[1] with { Ecarts=ComparaisonLot.Ecarts(elements[1],modifie) };
                    Verifier(ComparaisonLot.EcartsGeometrie(elements[1],modifie).Length==0,"Cas de paramètre libre incorrect");
                }
                if(cas=="peint") controles[1]=controles[1] with { Ecarts=ComparaisonLot.Ecarts(elements[1],
                    elements[1] with { Valeurs=new(elements[1].Valeurs) { ["peint"]="true" } }) };
                if(cas=="absent") controles[1]=controles[1] with { Existe=false, Ecarts=["Élément absent."] };
                if(cas=="tous_absents") controles=controles.Select(c=>c with { Existe=false }).ToArray();
                var decision=ComparaisonLot.Annulation(trace with { Etat=etat },controles);
                Verifier(decision.Autorisee==(cas is "intact" or "absent" or "tous_absents"),"Garde d'annulation incorrecte");
                Verifier(decision.IdsASupprimer.Length==(decision.Autorisee ? cas=="tous_absents" ? 0 : cas=="absent" ? 2 : 3 : 0),"Suppression partielle d'un lot refusé");
                if(cas=="peint") Verifier(controles[1].Ecarts.Contains("peinture"),"Écart peinture absent");
                return Task.CompletedTask;
            });
        await Test("réserves : annulation refuse un contrôle incomplet et un état indéterminé",()=>{
            var controles=elements.Select(e=>new ControleElementLot(e.Id,e.UniqueId,true,Array.Empty<string>())).ToArray();
            Verifier(!ComparaisonLot.Annulation(trace,controles[..2]).Autorisee,"Contrôle incomplet accepté");
            Verifier(!ComparaisonLot.Annulation(trace with { Etat="en_attente" },controles).Autorisee,"État indéterminé accepté");
            return Task.CompletedTask;
        });
        await Test("réserves : lot partiel vide archivé, même identifiant recréable",()=>{
            var vide=trace with { Etat="cree_partiel", Elements=[] };
            var decision=ComparaisonLot.Annulation(vide,[]);
            Verifier(decision.Autorisee && decision.IdsASupprimer.Length==0,"Lot vide refusé");
            var dossier=DossierTemporaire();
            try {
                var depot=new DepotLots(dossier); depot.Ecrire(vide,true);
                RefusLot(()=>depot.Archiver(vide));
                var archive=depot.Archiver(vide with { Etat="annule" });
                Verifier(File.Exists(archive) && depot.Lire(vide.IdLot) is null && depot.Lister().Count==0,"Archive encore active ou effacée");
                var relue=JsonSerializer.Deserialize<TraceLot>(File.ReadAllText(archive),DepotLots.Options)!;
                Verifier(relue.IdLot==vide.IdLot && relue.Etat=="annule","Archive non conservée");
                depot.Ecrire(trace,true); Verifier(depot.Lire(trace.IdLot)!.Elements.Length==3,"Nouvelle création interdite");
                var seconde=depot.Archiver(trace with { Etat="annule" });
                Verifier(seconde!=archive && File.Exists(archive),"Archive écrasée");
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
        await Test("réserves : peinture à vérifier",()=>{
            var constat=ControleLot.Peinture(elements[0].Id,true);
            Verifier(constat.Length==1 && constat[0].Regle=="DEM-PEINTURE" && constat[0].Classement==ControleLot.AVerifier,"Peinture non signalée");
            Verifier(ControleLot.Peinture(elements[0].Id,false).Length==0,"Fausse peinture");
            return Task.CompletedTask;
        });
        foreach(var classe in new[]{"exterieur","joint","cage","interieur"})
        foreach(var cas in new[]{"conforme","tolerance","decalage","niveau","sans_classement","sans_fiche"})
            await Test("réserves : hauteur BIM "+classe+" / "+cas,()=>{
                var attendu=classe=="interieur" ? -.27 : 0;
                var voile=new VoileLot("Type synthétique","Bas test","Haut test",attendu,new(0,0),new(7,0),true);
                var demande=cas=="sans_classement"
                    ? JsonSerializer.SerializeToElement(new { voiles=new[]{new { id_fiche="fiche-1", voile }} },DepotLots.Options)
                    : JsonSerializer.SerializeToElement(new { voiles=new[]{new { id_fiche="fiche-1", classement=classe, voile }} },DepotLots.Options);
                var t=trace with { Elements=[elements[0]], Fiche=cas=="sans_fiche" ? null : "test", Demande=demande };
                var r=elements[0] with { Mesures=new() { ["decalage_haut_m"]=attendu+(cas=="decalage" ? .02 : cas=="tolerance" ? .0100000001 : 0) } };
                if(cas=="niveau") r=r with { Valeurs=new(r.Valeurs) { ["niveau_haut"]="Autre niveau" } };
                var constats=ControleLot.DepuisFiche(t,[r]);
                if(cas is "sans_classement" or "sans_fiche") Verifier(constats.Length==0,"Règle sans classement ou fiche");
                else {
                    var c=constats.Single();
                    Verifier(c.Regle==(classe=="interieur" ? "BIM-VOI-007" : "BIM-VOI-006"),"Identifiant BIM incorrect");
                    Verifier(c.Classement==(cas is "decalage" or "niveau" ? ControleLot.Erreur : ControleLot.Conforme),"Hauteur BIM incorrecte");
                    Verifier(ControleLot.Regles.ContainsKey(c.Regle),"Libellé absent");
                }
                return Task.CompletedTask;
            });
        await Test("réserves : descriptions MCP D-042",()=>{
            DirectoryInfo? racine=new DirectoryInfo(Directory.GetCurrentDirectory());
            while(racine is not null && !Directory.Exists(Path.Combine(racine.FullName,"src","revit_addin"))) racine=racine.Parent;
            Verifier(racine is not null,"Lancer depuis le dépôt pour vérifier les catalogues sources");
            const string prefixe="Charger d'abord le skill bim-voiles ou bim-sols du coffre BIM si ce n'est pas fait.";
            foreach(var numero in new[]{4,5,7}) {
                var source=File.ReadAllText(Path.Combine(racine!.FullName,"src","revit_addin","Chatouf.Revit.Addin","CatalogueLot"+numero+".cs"));
                Verifier(!source.Contains("ESSAI_LOT4") && !source.Contains("ESSAI_LOT5"),"Ancienne description de document");
                foreach(var nom in numero==5 ? new[]{"controler_lot","creer_vue_controle"} : numero==7 ? new[]{"creer_lot"} : Array.Empty<string>())
                    Verifier(System.Text.RegularExpressions.Regex.IsMatch(source,"new\\(\\\""+nom+"\\\",\\s*\\\""+System.Text.RegularExpressions.Regex.Escape(prefixe)),"Préfixe absent : "+nom);
            }
            return Task.CompletedTask;
        });
    }
}
