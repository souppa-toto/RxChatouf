using Chatouf.Revit.Core;
using System.Text.Json;
using System.Security.Cryptography;

static partial class Suite
{
    private static async Task TesterLot7()
    {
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
}
