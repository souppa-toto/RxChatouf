using Chatouf.Revit.Core;
using System.Security.Cryptography;
using System.Text.Json;

static partial class Suite
{
    private static PointLot[] BoucleSol(params double[] xy)
    {
        var p = Enumerable.Range(0, xy.Length / 2).Select(i => new PointLot(xy[2*i], xy[2*i+1])).ToList();
        if (p[0] != p[^1]) p.Add(p[0]);
        return p.ToArray();
    }
    private static SegmentSol[] AnneauSol(PointLot[] p, string prefixe = "facade", string classe = "exterieur", double epaisseur = .24) =>
        Enumerable.Range(0, p.Length-1).Select(i => new SegmentSol(prefixe+i, p[i], p[i+1], epaisseur, classe)).ToArray();
    private static void PresSol(double a, double b) => Verifier(Math.Abs(a-b) <= .001, $"Attendu {b}, obtenu {a}");
    private static ResultatContoursSols CalculSols(IEnumerable<SegmentSol> s, ZoneSol[]? z = null, ReglagesContoursSols? r = null)
    {
        var calcul = ContoursSols.Calculer(s.ToArray(), z ?? [], r ?? new());
        foreach (var sol in calcul.Sols) {
            ValidationLot.Contours(sol.Contour, sol.Tremies);
            Verifier(ContoursSols.AireSignee(sol.Contour)>0 && sol.Tremies.All(t=>ContoursSols.AireSignee(t)<0), "Orientation");
        }
        return calcul;
    }
    private static async Task TesterLot7Sols()
    {
        var rectangle = AnneauSol(BoucleSol(0,0, 8,0, 8,6, 0,6));
        await Test("sols : rectangle au nu intérieur", () => {
            var r=CalculSols(rectangle); Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0,"Face rectangle");
            PresSol(r.Sols[0].Surface,7.76*5.76); PresSol(r.Sols[0].Contour.Min(p=>p.X),.12);
            Verifier(r.Sols[0].VoilesBord.Length==4,"Provenance des bords"); return Task.CompletedTask;
        });
        await Test("sols : plan en L", () => {
            var r=CalculSols(AnneauSol(BoucleSol(0,0, 8,0, 8,3, 4,3, 4,7, 0,7)));
            Verifier(r.Sols.Length==1,"Face L"); PresSol(r.Sols[0].Surface,7.76*2.76+3.76*4); return Task.CompletedTask;
        });
        await Test("sols : plan en U", () => {
            var r=CalculSols(AnneauSol(BoucleSol(0,0, 9,0, 9,8, 6,8, 6,3, 3,3, 3,8, 0,8)));
            Verifier(r.Sols.Length==1,"Face U"); PresSol(r.Sols[0].Surface,8.76*7.76-3.24*5); return Task.CompletedTask;
        });
        await Test("sols : double joint sans dalle dans son espace", () => {
            var r=CalculSols(rectangle.Concat(new[]{
                new SegmentSol("joint-g",new(3.8,0),new(3.8,6),.24,"joint"),
                new SegmentSol("joint-d",new(4.2,0),new(4.2,6),.24,"joint")}));
            Verifier(r.Sols.Length==2,"Deux ailes attendues");
            PresSol(r.Sols.Sum(s=>s.Surface),2*3.56*5.76);
            Verifier(r.Sols.All(s=>s.Contour.Max(p=>p.X)<=3.681 || s.Contour.Min(p=>p.X)>=4.319),"Sol dans le joint");
            return Task.CompletedTask;
        });
        await Test("sols : cage intérieure au nu intérieur", () => {
            var r=CalculSols(rectangle.Concat(AnneauSol(BoucleSol(2,2, 4,2, 4,4, 2,4),"c","cage")));
            Verifier(r.Sols.Length==1 && r.Sols[0].Tremies.Length==1,"Trémie");
            PresSol(Math.Abs(ContoursSols.AireSignee(r.Sols[0].Tremies[0])),1.76*1.76);
            PresSol(r.Sols[0].Surface,7.76*5.76-1.76*1.76); return Task.CompletedTask;
        });
        await Test("sols : cage contre façade", () => {
            var r=CalculSols(rectangle.Concat(AnneauSol(BoucleSol(.24,2, 2.5,2, 2.5,4.5, .24,4.5),"c","cage")));
            Verifier(r.Sols.Length==1 && r.Sols[0].Tremies.Length==1,"Cage adossée");
            PresSol(r.Sols[0].Tremies[0].Min(p=>p.X),.36); return Task.CompletedTask;
        });
        await Test("sols : cage ouverte signalée sans trémie", () => {
            var cage=AnneauSol(BoucleSol(2,2, 4,2, 4,4, 2,4),"c","cage").Take(3);
            var r=CalculSols(rectangle.Concat(cage));
            Verifier(r.Sols.Length==1 && r.Sols[0].Tremies.Length==0 && r.ExtremitesLibres.Length==2,"Cage ouverte");
            return Task.CompletedTask;
        });
        var zone=new ZoneSol("zone-test",BoucleSol(-1,-1, 4,-1, 4,7, -1,7),.37);
        await Test("sols : zone traversante et décalage absolu", () => {
            var r=CalculSols(rectangle,[zone],new(Decalage:.11));
            Verifier(r.Sols.Length==2,"Découpe zone"); PresSol(r.Sols.Sum(s=>s.Surface),7.76*5.76);
            PresSol(r.Sols.Single(s=>s.Zone==zone.Id).Decalage,.37);
            PresSol(r.Sols.Single(s=>s.Zone is null).Decalage,.11); return Task.CompletedTask;
        });
        await Test("sols : zone intérieure conserve le complément", () => {
            var r=CalculSols(rectangle,[zone with { Contour=BoucleSol(2,2, 4,2, 4,4, 2,4) }]);
            Verifier(r.Sols.Length==2 && r.Sols.Single(s=>s.Zone is null).Tremies.Length==1,"Zone intérieure");
            PresSol(r.Sols.Sum(s=>s.Surface),7.76*5.76); return Task.CompletedTask;
        });
        await Test("sols : intérieur ignoré", () => {
            var r=CalculSols(rectangle.Append(new("interieur",new(4,0),new(4,6),.24,"interieur")));
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0,"Voile intérieur pris en compte"); return Task.CompletedTask;
        });
        await Test("sols : extrémité à cinq centimètres prolongée", () => {
            var s=rectangle.ToArray(); s[0]=s[0] with { Fin=new(7.95,0) };
            var r=CalculSols(s); Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0,"Prolongement");
            PresSol(r.Sols[0].Surface,7.76*5.76); return Task.CompletedTask;
        });
        await Test("sols : partie ouverte de deux mètres et face conservée", () => {
            var ouvert=AnneauSol(BoucleSol(12,0, 18,0, 18,6, 12,6),"ouvert");
            ouvert[0]=ouvert[0] with { Fin=new(16,0) };
            var r=CalculSols(rectangle.Concat(ouvert));
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==2,"Partie ouverte perdue ou inventée");
            Verifier(ControleLot.Ouvertures(r.ExtremitesLibres).All(c=>c.Regle=="SOL-OUVERT" && c.Classement==ControleLot.AVerifier),"Constats ouverts");
            return Task.CompletedTask;
        });
        await Test("sols : branche libre ne détruit pas la face", () => {
            var r=CalculSols(rectangle.Append(new("branche",new(4,0),new(4,2),.24,"exterieur")));
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==1,"Branche"); return Task.CompletedTask;
        });
        await Test("sols : épaisseurs différentes", () => {
            var s=rectangle.ToArray(); s[0]=s[0] with { Epaisseur=.4 }; s[3]=s[3] with { Epaisseur=.32 };
            var r=CalculSols(s); PresSol(r.Sols[0].Contour.Min(p=>p.X),.16); PresSol(r.Sols[0].Contour.Min(p=>p.Y),.2);
            PresSol(r.Sols[0].Surface,7.72*5.68); return Task.CompletedTask;
        });
        await Test("sols : ressaut entre deux épaisseurs colinéaires", () => {
            var s=rectangle.Skip(1).Prepend(new SegmentSol("facade0b",new(4,0),new(8,0),.40,"exterieur"))
                .Prepend(new SegmentSol("facade0a",new(0,0),new(4,0),.24,"exterieur")).ToArray();
            var r=CalculSols(s); Verifier(r.Sols.Length==1,"Une face");
            PresSol(r.Sols[0].Surface,3.88*5.76+3.88*5.68);
            Verifier(r.Sols[0].Contour.Count(p=>Math.Abs(p.X-4)<=.001)==2,"Ressaut vertical à x = 4 attendu");
            return Task.CompletedTask;
        });
        await Test("sols : partie écartée signalée, jamais en silence", () => {
            var zone=new ZoneSol("bande",BoucleSol(-1,-1, .4,-1, .4,7, -1,7),.3);
            var r=CalculSols(rectangle,[zone]);
            Verifier(r.Sols.Length==1 && (r.Signalements??[]).Count(x=>x.Regle=="SOL-ECARTE")==1,"Bande de 0,28 m non signalée");
            var petit=AnneauSol(BoucleSol(12,0, 12.9,0, 12.9,.9, 12,.9),"petit");
            var p=CalculSols(rectangle.Concat(petit),r:new(AireMinSol:1));
            Verifier((p.Signalements??[]).Any(x=>x.Regle=="SOL-ECARTE" && x.Objet.Contains("petit0")),"Petite face non signalée");
            var joint=CalculSols(rectangle.Concat(new[]{
                new SegmentSol("joint-g",new(3.8,0),new(3.8,6),.24,"joint"),new SegmentSol("joint-d",new(4.2,0),new(4.2,6),.24,"joint")}));
            Verifier((joint.Signalements??[]).Length==0,"L'espace d'un joint ne doit pas être signalé");
            Verifier(ControleLot.Signalements(r.Signalements!).All(c=>c.Classement==ControleLot.AVerifier),"Constat à vérifier");
            return Task.CompletedTask;
        });
        await Test("sols : cage fermée par une façade (D-063)", () => {
            var cage=new[]{
                new SegmentSol("c0",new(0,2),new(2.5,2),.24,"cage"),
                new SegmentSol("c1",new(2.5,2),new(2.5,4.5),.24,"cage"),
                new SegmentSol("c2",new(2.5,4.5),new(0,4.5),.24,"cage")};
            var repere=new CageSol("C1",BoucleSol(0,2, 2.5,2, 2.5,4.5, 0,4.5));
            var r=ContoursSols.Calculer(rectangle.Concat(cage).ToArray(),[],new(),[repere]);
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0 && (r.Signalements??[]).Length==0,"Cage adossée");
            PresSol(r.Sols[0].Surface,7.76*5.76-2.26*2.26);
            Verifier(!r.Sols[0].Contour.Any(p=>p.X>.13 && p.X<2.37 && p.Y>2.13 && p.Y<4.37),"Sol dans la trémie");
            var sansVoile=ContoursSols.Calculer(rectangle,[],new(),[repere]);
            Verifier((sansVoile.Signalements??[]).Count(x=>x.Regle=="SOL-CAGE" && x.Objet=="C1")==1 && sansVoile.Sols[0].Tremies.Length==0,"Cage sans voile");
            return Task.CompletedTask;
        });
        await Test("sols : cage ouverte voisine d'une cage fermée par façade", () => {
            var enveloppe=AnneauSol(BoucleSol(0,0, 12,0, 12,8, 0,8));
            var b=BoucleSol(0,1, 2,1, 2,3, 0,3);
            var a=BoucleSol(6,3, 8,3, 8,5, 6,5);
            var voiles=enveloppe.Concat(AnneauSol(b,"b","cage").Take(3))
                .Concat(AnneauSol(a,"a","cage").Take(3))
                .Append(new SegmentSol("a3",new(6,5),new(6,4.5),.24,"cage"))
                .Append(new SegmentSol("a4",new(6,3.5),new(6,3),.24,"cage")).ToArray();
            var r=ContoursSols.Calculer(voiles,[],new(),[new("A",a),new("B",b)]);
            Verifier(r.Sols.Length==1 && r.Sols[0].Tremies.Length==0,"Un seul sol sans boucle intérieure attendu");
            var sol=r.Sols[0]; ValidationLot.Contours(sol.Contour,sol.Tremies);
            PresSol(sol.Surface,11.76*7.76-1.76*1.76);
            // B entaille le contour de la dalle (D-063) : son point intérieur (1, 2)
            // doit rester hors du polygone, vérifié par la parité des intersections.
            var pointB=new PointLot(1,2);
            var dedans=false;
            for(var i=0;i<sol.Contour.Length-1;i++) {
                var debut=sol.Contour[i]; var fin=sol.Contour[i+1];
                if((debut.Y>pointB.Y)!=(fin.Y>pointB.Y) &&
                    pointB.X<(fin.X-debut.X)*(pointB.Y-debut.Y)/(fin.Y-debut.Y)+debut.X)
                    dedans=!dedans;
            }
            Verifier(!dedans,"Le point (1, 2) de la cage B est dans la dalle");
            var signaux=(r.Signalements??[]).Where(s=>s.Regle=="SOL-CAGE").ToArray();
            Verifier(signaux.Length==1 && signaux[0].Objet=="A","SOL-CAGE attendu pour A seulement");
            Verifier(ControleLot.Signalements(signaux).All(c=>c.Classement==ControleLot.AVerifier),"Cage à vérifier");
            return Task.CompletedTask;
        });
        await Test("sols : contour de fiche trop petit pour la face fermée", () => {
            var voiles=rectangle.Concat(AnneauSol(BoucleSol(2,2, 6,2, 6,5, 2,5),"c","cage")).ToArray();
            var r=ContoursSols.Calculer(voiles,[],new(),[new("petite",BoucleSol(3,3, 4,3, 4,4, 3,4))]);
            Verifier(r.Sols.Length==1 && r.Sols[0].Tremies.Length==0,"Face trop grande retenue");
            PresSol(r.Sols[0].Surface,7.76*5.76);
            Verifier((r.Signalements??[]).Count(s=>s.Regle=="SOL-CAGE" && s.Objet=="petite")==1,"Cage incompatible non signalée");
            return Task.CompletedTask;
        });
        await Test("sols : paramètre libre ignoré, géométrie comparée", () => {
            var origine=new ReleveElement(7,"u7","Murs","Type test",new(){["niveau_bas"]="Bas",["param_101"]="",["epingle"]="False"},
                new(){["decalage_bas_m"]=0},[[new(0,0,0),new(4,0,0)]],[],"V1");
            var renseigne=origine with { Valeurs=new(origine.Valeurs){["param_101"]="Coulé en place",["epingle"]="True"}, IdFiche=null };
            Verifier(ComparaisonLot.EcartsGeometrie(origine,renseigne).Length==0,"Paramètre libre bloquant");
            Verifier(ComparaisonLot.Ecarts(origine,renseigne).Length>0,"Comparaison complète inchangée");
            var deplace=origine with { Mesures=new(){["decalage_bas_m"]=.05} };
            Verifier(ComparaisonLot.EcartsGeometrie(origine,deplace).Length==1,"Décalage non vu");
            var autreNiveau=origine with { Valeurs=new(origine.Valeurs){["niveau_bas"]="Autre"} };
            Verifier(ComparaisonLot.EcartsGeometrie(origine,autreNiveau).Length==1,"Niveau non vu");
            return Task.CompletedTask;
        });
        await Test("sols : seuil d'aire réglable", () => {
            Verifier(CalculSols(rectangle,r:new(AireMinSol:60)).Sols.Length==0,"Seuil ignoré"); return Task.CompletedTask;
        });
        await Test("sols : ancien SolLot relu à décalage nul", () => {
            var s=new SolLot("Type test","Niveau test",true,BoucleSol(0,0, 5,0, 5,4, 0,4),[]);
            var json=System.Text.Json.Nodes.JsonNode.Parse(JsonSerializer.Serialize(s,DepotLots.Options))!;
            json.AsObject().Remove("decalage"); PresSol(json.Deserialize<SolLot>(DepotLots.Options)!.Decalage,0);
            return Task.CompletedTask;
        });
        await Test("sols : décalage incorrect contrôlé", () => {
            var s=new SolLot("Type test","Niveau test",true,BoucleSol(0,0, 5,0, 5,4, 0,4),[],.37);
            var segments=Enumerable.Range(0,4).SelectMany(i=>new[]{s.Contour[i],s.Contour[i+1]}).Select(p=>new PointReleve(p.X,p.Y,0)).ToArray();
            var r=new ReleveElement(31,"sol-test","Sol",s.Type,new(){["niveau"]=s.Niveau,["structurel"]="1"},new(){["decalage_m"]=0},[segments],[]);
            var ctx=new ContexteControle([0,4],1,"test",[]);
            Verifier(ControleLot.Sol(s,r,ctx).Any(c=>c.Regle=="DEM-DECALAGE" && c.Classement==ControleLot.Erreur),"Décalage oublié");
            r.Mesures["decalage_m"]=.37;
            Verifier(!ControleLot.Sol(s,r,ctx).Any(c=>c.Regle=="DEM-DECALAGE" && c.Classement==ControleLot.Erreur),"Décalage correct refusé");
            Verifier(ControleLot.Manquants(["sol-1","sol-2"],["sol-1"],null,"Sol").Length==1,"Sol absent");
            return Task.CompletedTask;
        });
        await Test("sols : fiche, zones par niveau et garde EF-11 complète", () => {
            var dossier=DossierTemporaire();
            try {
                var lots=new Dictionary<string,string[]>{["voiles-essai"]=[],["voiles-reste"]=[],["joints"]=[],["cages"]=[]};
                var contenu=new { version_fiche=2,statut="validee",nom="synthese",niveaux=new {bas="Bas test",haut="Haut test"},voiles=Array.Empty<object>(),lots,
                    zones=new[]{new {id=zone.Id,contour=zone.Contour.Select(p=>new[]{p.X,p.Y}),decalage_m=zone.DecalageM}},
                    sols=new[]{new {lot="sols-bas",niveau="Bas test",type="Type test",decalage_m=.11},new {lot="sols-haut",niveau="Haut test",type="Type test",decalage_m=.07}} };
                var chemin=Path.Combine(dossier,"synthese.json"); File.WriteAllText(chemin,JsonSerializer.Serialize(contenu));
                var f=FicheValidee.Lire(dossier,"synthese",Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(chemin))));
                Verifier(f.ZonesPourSol("sols-bas").Length==1 && f.ZonesPourSol("sols-haut").Length==0,"Zone hors niveau bas");
                var haut=CalculSols(rectangle,f.ZonesPourSol("sols-haut"),new(Decalage:f.Sol("sols-haut").DecalageM));
                Verifier(haut.Sols.Length==1,"Sol haut découpé"); PresSol(haut.Sols[0].Decalage,.07);
                RefusLot(()=>f.Sol("sols-inconnu"));
                var traces=new[]{"voiles-essai","voiles-reste","joints","cages"}.ToDictionary(l=>l,l=>new TraceLot("synthese-"+l,"cree","document",[],Fiche:f.Nom,Empreinte:f.Empreinte,Lot:l,DernierControle:new("date","conforme",0,0,0)));
                TraceLot? Lire(string l)=>traces.GetValueOrDefault(l);
                f.AutoriserSols("sols-bas","document",Lire);
                foreach(var lot in new[]{"voiles-essai","voiles-reste","joints"}) {
                    var origine=traces[lot]; traces.Remove(lot); RefusLot(()=>f.AutoriserSols("sols-bas","document",Lire));
                    foreach(var modifie in new[]{origine with {Etat="cree_partiel"},origine with {DernierControle=null},origine with {DernierControle=new("date","erreur",1,0,0)},origine with {CheminDocument="autre"},origine with {Empreinte="autre"}}) {
                        traces[lot]=modifie; RefusLot(()=>f.AutoriserSols("sols-bas","document",Lire));
                    }
                    traces[lot]=origine;
                }
                traces.Remove("cages"); f.AutoriserSols("sols-bas","document",Lire);
                // La garde pure permet de tester également la cage non vide sans créer de maquette.
                foreach(var trace in new TraceLot?[]{null,traces["joints"] with {Lot="cages",DernierControle=new("date","erreur",1,0,0)}})
                    RefusLot(()=>FicheValidee.VerifierPrerequisSol("cages",trace,"document",f.Nom,f.Empreinte));
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
    }
}
