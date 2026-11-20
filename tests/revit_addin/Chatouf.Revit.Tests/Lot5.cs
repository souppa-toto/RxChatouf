using Chatouf.Revit.Core;
using System.Text.Json;

static partial class Suite
{
    private static string DossierTemporaire() => Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "chatouf-lot5-" + Guid.NewGuid().ToString("N"))).FullName;
    private static VoileLot Demande() => new("EC_VOILE_BA_20", "RDC Archi - PH SS1", "R+1 Archi - PH RDC", 0, new(0,0), new(5,0), true);
    private static ReleveElement Base() => new(1, "u1", "Mur", Demande().Type,
        new() { ["structurel"]="1", ["attache_haut"]="0", ["attache_bas"]="0", ["niveau_bas"]=Demande().NiveauBas, ["niveau_haut"]=Demande().NiveauHaut },
        new() { ["niveau_bas_altitude_m"]=48.8, ["niveau_haut_altitude_m"]=51.5, ["decalage_bas_m"]=0, ["decalage_haut_m"]=0 },
        [[new(0,0,48.8), new(5,0,48.8)]], []);
    private static ContexteControle Contexte(int couches = 1) => new([46.1,48.8,51.5,54.2], couches, null, []);
    private static ReleveElement Decale(ReleveElement r, double d) => r with { Boucles = r.Boucles.Select(b => b.Select(p => p with { Y=p.Y+d }).ToArray()).ToArray() };
    private static ReleveElement AvecValeur(ReleveElement r, string cle, string valeur) => r with { Valeurs = new(r.Valeurs) { [cle]=valeur } };
    private static ReleveElement AvecNiveauHaut(ReleveElement r, string nom, double altitude) =>
        AvecValeur(r, "niveau_haut", nom) with { Mesures = new(r.Mesures) { ["niveau_haut_altitude_m"]=altitude } };
    private static string Position(ReleveElement r) => ControleLot.Voile(Demande(), r, Contexte()).Single(c => c.Regle=="DEM-POSITION").Classement;
    private static PointReleve[] Paires(PointLot[] b) => b.Zip(b.Skip(1), (a,z) => new[]{new PointReleve(a.X,a.Y,48.8),new PointReleve(z.X,z.Y,48.8)}).SelectMany(x=>x).ToArray();
    private static async Task TesterLot5()
    {
        foreach (var cas in new[] { (-.10,0d,true,false),(.10,0d,true,false),(-.10,0d,false,true),(0d,.10,true,true),(-.15,0d,true,true) })
            await Test("lot5 : raccord avant sols "+cas,()=>{
                var origine=Base();
                var actuel=origine with { Boucles=[[new(cas.Item1,cas.Item2,48.8),new(5,0,48.8)]], Raccords=cas.Item3 ? [[new(99,.20)],[]] : null };
                Verifier((ComparaisonLot.EcartsGeometrie(origine,actuel).Length>0)==cas.Item4,"Garde avant sols incorrecte");
                if (!cas.Item4) {
                    Verifier(ComparaisonLot.EcartsGeometrie(origine,actuel with { Type="autre" }).Any(e=>e.Contains("Type")),"Type ignoré");
                    Verifier(ComparaisonLot.EcartsGeometrie(origine,AvecValeur(actuel,"niveau_bas","autre")).Any(e=>e.Contains("niveau_bas")),"Niveau ignoré");
                    Verifier(ComparaisonLot.EcartsGeometrie(origine,actuel with { Boucles=[[new(cas.Item1,0,49),new(5,0,48.8)]] }).Length>0,"Altitude ignorée");
                }
                return Task.CompletedTask;
            });
        await Test("lot5 : rapport actif et dernière archive datée",()=>{
            var dossier=DossierTemporaire();
            try {
                var depot=new DepotLots(dossier);
                var trace=new TraceLot("rapport-test","cree","document",[Base()]);
                depot.Ecrire(trace,true);
                var actif=depot.LireRapport(trace.IdLot)!;
                Verifier(!actif.Archivee && actif.DateArchivage is null && actif.Trace.Etat=="cree","Rapport actif changé");
                var ancien=depot.Archiver(trace with { Etat="annule" });
                File.SetLastWriteTimeUtc(ancien,new DateTime(2020,1,1,0,0,0,DateTimeKind.Utc));
                var archive=depot.LireRapport(trace.IdLot)!;
                Verifier(archive.Archivee && archive.DateArchivage!.Value.Year==2020,"Archive/date absente");
                depot.Ecrire(trace with { Elements=[] },true);
                Verifier(!depot.LireRapport(trace.IdLot)!.Archivee,"Archive prioritaire sur trace active");
                depot.Archiver(trace with { Etat="annule",Elements=[] });
                var recente=depot.LireRapport(trace.IdLot)!;
                Verifier(recente.Archivee && recente.Trace.Elements.Length==0 && recente.DateArchivage>archive.DateArchivage,"Mauvaise génération archivée");
                Verifier(depot.LireRapport("rapport") is null,"Lot homonyme retenu");
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
        await Test("lot5 : ancien relevé sans raccords", () => {
            var ancien=System.Text.Json.Nodes.JsonNode.Parse(JsonSerializer.Serialize(Base(),DepotLots.Options))!.AsObject();
            ancien.Remove("raccords");
            var relu=JsonSerializer.Deserialize<ReleveElement>(ancien.ToJsonString(),DepotLots.Options)!;
            Verifier(relu.Raccords is null && Position(relu)=="conforme","Ancien relevé non compatible");
            Verifier(Position(relu with { Boucles=[[new(-.10,0,48.8),new(5,0,48.8)]] })=="erreur","Tolérance élargie sans raccord");
            return Task.CompletedTask;
        });
        foreach (var cas in new[] { (0d,0d,false,true),(-.10,0d,true,true),(.10,0d,true,true),
            (-.10,0d,false,false),(0d,.10,true,false),(-.15,0d,true,false) })
            foreach (var inverse in new[] { false, true })
                await Test($"lot5 : raccord {cas}, inverse {inverse}", () => {
                    var r=Base() with { Boucles=[[new(cas.Item1,cas.Item2,48.8),new(5,0,48.8)]],
                        Raccords=cas.Item3 ? [[new(99,.20)],[]] : null };
                    if (inverse) r=r with { Boucles=[r.Boucles[0].Reverse().ToArray()], Raccords=r.Raccords?.Reverse().ToArray() };
                    var position=ControleLot.PositionVoile(Demande(),r);
                    Verifier(position.Conforme==cas.Item4,"Position raccord incorrecte");
                    if (cas.Item3 && cas.Item4) Verifier(position.Detail.Contains("raccord Revit") && position.Detail.Contains("99"),"Raccord non signalé");
                    Verifier(Position(r)==(cas.Item4 ? "conforme" : "erreur"),"Constat position incorrect");
                    return Task.CompletedTask;
                });
        foreach(var cas in new[]{(0.0,3.0,"erreur"),(0.0,-.20,"conforme"),(-3.0,0.0,"erreur"),(0.0,-3.0,"erreur"),(double.NaN,0.0,"erreur")})
            await Test("lot5 : altitudes effectives "+cas,()=>{
                var r=Base(); r.Mesures["decalage_bas_m"]=cas.Item1; r.Mesures["decalage_haut_m"]=cas.Item2;
                Verifier(ControleLot.Voile(Demande(),r,Contexte()).Single(c=>c.Regle=="BIM-VOI-003").Classement==cas.Item3,"Altitude effective ignoree");
                return Task.CompletedTask;});
        await Test("lot5 : decalage bas absent",()=>{
            var r=Base(); r.Mesures.Remove("decalage_bas_m");
            Verifier(ControleLot.Voile(Demande(),r,Contexte()).Single(c=>c.Regle=="BIM-VOI-003").Classement=="erreur","Mesure absente"); return Task.CompletedTask;});
        PointLot[] contour=[new(0,0),new(6,0),new(6,4),new(0,4),new(2,2),new(0,0)];
        foreach(var cas in new (string Nom,PointReleve[] Points,string Classe)[]{
            ("ordre different",Paires([new(0,0),new(2,2),new(6,0),new(6,4),new(0,4),new(0,0)]),"erreur"),
            ("inverse",Paires(contour.Reverse().ToArray()),"conforme"),
            ("depart different",Paires([new(6,0),new(6,4),new(0,4),new(2,2),new(0,0),new(6,0)]),"conforme"),
            ("5 cm",Paires(contour.Select(p=>p.X==6&&p.Y==0 ? p with {X=6.05}:p).ToArray()),"erreur"),
            ("5 mm",Paires(contour.Select(p=>p.X==6&&p.Y==0 ? p with {X=6.005}:p).ToArray()),"conforme"),
            ("impair",Paires(contour).Append(new(0,0,48.8)).ToArray(),"erreur")})
            await Test("lot5 : segments "+cas.Nom,()=>{
                var d=new SolLot("T",Demande().NiveauBas,true,contour,[]);
                Verifier(ControleLot.Sol(d,Base() with {Boucles=[cas.Points]},Contexte()).Single(c=>c.Regle=="DEM-CONTOUR").Classement==cas.Classe,"Segments incorrects"); return Task.CompletedTask;});
        foreach(var cas in new[]{(1L,"u1",true),(1L,"autre",false),(2L,"u1",false)})
            await Test("lot5 : identite connue "+cas,()=>{
                var methode=typeof(ControleLot).GetMethod("EstConnu");
                Verifier(methode is not null,"EstConnu absent");
                Verifier((bool)methode!.Invoke(null,[cas.Item1,cas.Item2,new[]{Base()}])! == cas.Item3,"Identite incorrecte"); return Task.CompletedTask;});
        foreach(var champ in new[]{"element","unique_id","categorie","type","valeurs","mesures","boucles","avertissements"})
            await Test("lot5 : trace malformee "+champ,()=>{
                var dossier=DossierTemporaire(); var depot=new DepotLots(dossier);
                depot.Ecrire(new("valide","cree",@"C:\ESSAI_LOT5.rvt",[Base()]),true);
                var node=System.Text.Json.Nodes.JsonNode.Parse(JsonSerializer.Serialize(new TraceLot("x","cree",@"C:\ESSAI_LOT5.rvt",[Base()]),DepotLots.Options))!;
                if(champ=="element") node["elements"]![0]=null; else node["elements"]![0]![champ]=null;
                File.WriteAllText(Path.Combine(dossier,"x.json"),node.ToJsonString());
                Verifier(depot.Lister().Count==1,"Trace malformee listee");
                RefusLot(()=>depot.Lire("x")); return Task.CompletedTask;});
        await Test("lot5 : aiguillage entre les deux traiteurs", () => {
            Verifier(Outils.EstLot5("controler_lot") && Outils.EstLot5("creer_vue_controle"), "Outils du lot 5");
            foreach (var nom in new[] { "creer_voiles", "creer_sols", "rapport_lot", "annuler_lot", "lire_contexte", "Controler_Lot", "" })
                Verifier(!Outils.EstLot5(nom), "Aiguillage trop large : " + nom);
            return Task.CompletedTask;
        });
        var emissions = new List<Constat>();
        Constat[] Voile(ReleveElement? r, ContexteControle? contexte = null) { var c=ControleLot.Voile(Demande(),r,contexte ?? Contexte()); emissions.AddRange(c); return c; }
        void Classe(IEnumerable<Constat> c, string regle, string attendu) => Verifier(c.Single(x=>x.Regle==regle).Classement==attendu, regle);
        await Test("lot5 : la trace conserve la demande", () => {
            var dossier=DossierTemporaire(); var depot=new DepotLots(dossier);
            depot.Ecrire(new TraceLot("l5","cree",@"C:\ESSAI_LOT5.rvt",[],Json("""{"id_lot":"l5","voiles":[{"type":"T"}]}""")),true);
            Verifier(depot.Lire("l5")!.Demande!.Value.GetProperty("id_lot").GetString()=="l5","Demande perdue");
            Verifier(Json(File.ReadAllText(Path.Combine(dossier,"l5.json"))).TryGetProperty("demande",out _),"snake_case");
            return Task.CompletedTask; });
        await Test("lot5 : une trace du lot 4, sans demande, reste lisible", () => {
            var dossier=DossierTemporaire();
            File.WriteAllText(Path.Combine(dossier,"ancien.json"),"""{"id_lot":"ancien","etat":"cree","chemin_document":"C:\\ESSAI_LOT4.rvt","elements":[]}""");
            Verifier(new DepotLots(dossier).Lire("ancien")!.Demande is null,"Demande inventée");
            return Task.CompletedTask; });
        await Test("lot5 : Lister ignore un fichier illisible", () => {
            var dossier=DossierTemporaire(); var depot=new DepotLots(dossier);
            foreach(var id in new[]{"a","b"}) depot.Ecrire(new(id,"cree","doc",[]),true);
            File.WriteAllText(Path.Combine(dossier,"corrompu.json"),"{");
            Verifier(depot.Lister().Count==2,"Liste incorrecte"); return Task.CompletedTask; });
        await Test("lot5 : garde de fichier", () => {
            foreach(var t in new[]{"ESSAI_LOT4","essai_lot5","ESSAI_LOT5.rvt"}) ValidationLot.Document(t);
            foreach(var t in new[]{"Projet","ESSAI"}) RefusLot(()=>ValidationLot.Document(t));
            ValidationLot.Document("ESSAI_LOT5", ["ESSAI_LOT5"]);
            RefusLot(()=>ValidationLot.Document("ESSAI_LOT50", ["ESSAI_LOT5"]));
            return Task.CompletedTask; });
        await Test("lot5 : voile conforme, un seul écart voulu", () => {
            var c=Voile(Base()); Verifier(c.All(x=>x.Classement!=ControleLot.Erreur),"Fausse alarme");
            Classe(c,"BIM-COM-001",ControleLot.AReprendre);
            Verifier(ControleLot.Bilan(c)==ControleLot.AReprendre,"Bilan"); return Task.CompletedTask; });
        foreach(var cas in new (string Nom, Func<ReleveElement> Releve, string Regle)[] {
            ("type changé",()=>Base() with {Type="EC_VOILE_BA_25"},"DEM-TYPE"),
            ("déplacé de 5 cm",()=>Decale(Base(),.05),"DEM-POSITION"),
            ("niveau haut changé",()=>AvecNiveauHaut(Base(),"R+2 Archi - PH R+1",54.2),"DEM-NIVEAU"),
            ("non structurel",()=>AvecValeur(Base(),"structurel","0"),"BIM-VOI-002"),
            ("attaché en tête",()=>AvecValeur(Base(),"attache_haut","1"),"BIM-VOI-004") })
            await Test("lot5 : erreur détectée, "+cas.Nom,()=>{Classe(Voile(cas.Releve()),cas.Regle,ControleLot.Erreur);return Task.CompletedTask;});
        await Test("lot5 : voile sur deux niveaux",()=>{Classe(Voile(AvecNiveauHaut(Base(),"R+2 Archi - PH R+1",54.2)),"BIM-VOI-003",ControleLot.Erreur);return Task.CompletedTask;});
        await Test("lot5 : type à trois couches",()=>{Classe(Voile(Base(),Contexte(3)),"BIM-VOI-001",ControleLot.Erreur);return Task.CompletedTask;});
        await Test("lot5 : élément manquant",()=>{var c=Voile(null);Verifier(c.Length==1,"Constat unique");Classe(c,"DEM-PRESENCE",ControleLot.Erreur);return Task.CompletedTask;});
        await Test("lot5 : extrémités inversées, conforme",()=>{Verifier(Position(Base() with {Boucles=[Base().Boucles[0].Reverse().ToArray()]})==ControleLot.Conforme,"Inversion");return Task.CompletedTask;});
        await Test("lot5 : tolérance et bruit numérique",()=>{
            foreach(var d in new[]{.005,.01,.0100000001}) Verifier(Position(Decale(Base(),d))==ControleLot.Conforme,"Tolérance");
            foreach(var d in new[]{.0101,double.NaN,double.PositiveInfinity}) Verifier(Position(Decale(Base(),d))==ControleLot.Erreur,"Écart");
            var r=AvecNiveauHaut(Base(),Demande().NiveauHaut,48.8+2.7000000000000015);
            r=r with {Mesures=new(r.Mesures){["decalage_haut_m"]=1.5e-15}};
            var c=Voile(r); foreach(var regle in new[]{"DEM-NIVEAU","BIM-VOI-003"}) Classe(c,regle,ControleLot.Conforme);
            var decalages=c.Where(x=>x.Regle=="DEM-DECALAGE").ToArray();
            Verifier(decalages.Length==2 && decalages.All(x=>x.Classement==ControleLot.Conforme),"Décalages bas et haut conformes");
            return Task.CompletedTask;});
        await Test("lot5 : sol conforme, trémie supprimée, sol non structurel, sommet déplacé de 5 cm",()=>{
            var d=new SolLot("EC_DALLE_BA_20",Demande().NiveauBas,true,
                [new(10,0),new(16,0),new(16,4),new(10,4),new(10,0)],
                [[new(12,1),new(13,1),new(13,2),new(12,2),new(12,1)]]);
            var r=new ReleveElement(2,"u2","Sol",d.Type,new(){["niveau"]=d.Niveau,["structurel"]="1"},new(){["decalage_m"]=0},
                new[]{d.Contour}.Concat(d.Tremies).Select(b=>Paires(b)).ToArray(),[]);
            Constat[] Sol(ReleveElement? a,ContexteControle? ctx=null){var c=ControleLot.Sol(d,a,ctx??Contexte());emissions.AddRange(c);return c;}
            Verifier(Sol(r).All(c=>c.Classement!=ControleLot.Erreur),"Sol conforme");
            Classe(Sol(r with {Boucles=[r.Boucles[0]]}),"BIM-SOL-003",ControleLot.Erreur);
            Classe(Sol(AvecValeur(r,"structurel","0")),"BIM-SOL-002",ControleLot.Erreur);
            var b=r.Boucles.Select(x=>x.ToArray()).ToArray(); b[0][1]=b[0][1] with {X=16.05};
            Classe(Sol(r with {Boucles=b}),"DEM-CONTOUR",ControleLot.Erreur);
            Classe(Sol(r with {Mesures=new(){["decalage_m"]=.02}}),"DEM-DECALAGE",ControleLot.Erreur);
            Classe(Sol(r,Contexte(3)),"BIM-SOL-001",ControleLot.Erreur);
            Verifier(Sol(null).Length==1,"Sol manquant");return Task.CompletedTask;});
        await Test("lot5 : avertissement Revit classé à vérifier",()=>{
            var c=Voile(Base(),Contexte() with {AvertissementsRevit=["A","B"]});
            Verifier(c.Count(x=>x.Regle=="REV-AVERT" && x.Classement==ControleLot.AVerifier)==2,"Avertissements");
            Verifier(ControleLot.Bilan(c)==ControleLot.AVerifier,"Priorité");return Task.CompletedTask;});
        await Test("lot5 : couleurs",()=>{
            Verifier(ControleLot.Couleur(ControleLot.Erreur)==(255,0,0),"Rouge");
            Verifier(ControleLot.Couleur(ControleLot.AVerifier)==(255,128,0),"Orange");
            Verifier(ControleLot.Couleur(ControleLot.AReprendre)==(0,112,255),"Bleu");
            Verifier(ControleLot.Couleur(ControleLot.Conforme) is null,"Conforme");return Task.CompletedTask;});
        await Test("lot5 : chaque règle émise figure dans ControleLot.Regles",()=>{
            emissions.Add(ControleLot.Illisible(3,"profil courbe"));
            Verifier(emissions.All(c=>ControleLot.Regles.ContainsKey(c.Regle)),"Règle inconnue");
            Verifier(emissions.All(c=>c.Classement==ControleLot.Conforme ? c.CorrectionProposee=="" : !string.IsNullOrWhiteSpace(c.CorrectionProposee)),"Correction");
            Verifier(ControleLot.Bilan(emissions)==ControleLot.Erreur && ControleLot.Bilan([])==ControleLot.Conforme,"Bilan");
            return Task.CompletedTask;});
    }
}
