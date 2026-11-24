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
    private static void VerifierContourSolNettoye(PointLot[] contour)
    {
        Verifier(contour.Length>=4 && contour[0]==contour[^1],"Fermeture explicite perdue");
        var nombre=contour.Length-1;
        for(var i=0;i<nombre;i++) {
            var a=contour[(i+nombre-1)%nombre]; var b=contour[i]; var c=contour[i+1];
            Verifier(Math.Sqrt(Math.Pow(c.X-b.X,2)+Math.Pow(c.Y-b.Y,2))>=.005,"Côté de moins de 5 mm");
            var ecart=Math.Abs((c.X-a.X)*(b.Y-a.Y)-(c.Y-a.Y)*(b.X-a.X))/
                Math.Sqrt(Math.Pow(c.X-a.X,2)+Math.Pow(c.Y-a.Y,2));
            Verifier(ecart>=.001,"Sommet aligné conservé");
        }
    }
    private static ResultatContoursSols CalculSols(IEnumerable<SegmentSol> s, ZoneSol[]? z = null, ReglagesContoursSols? r = null,
        JointSol[]? j = null)
    {
        var calcul = ContoursSols.Calculer(s.ToArray(), z ?? [], r ?? new(), null, j);
        foreach (var sol in calcul.Sols) {
            ValidationLot.Contours(sol.Contour, sol.Tremies);
            Verifier(ContoursSols.AireSignee(sol.Contour)>0 && sol.Tremies.All(t=>ContoursSols.AireSignee(t)<0), "Orientation");
            Verifier(Math.Abs(sol.Surface-ContoursSols.AireSignee(sol.Contour)-sol.Tremies.Sum(t=>ContoursSols.AireSignee(t)))<1e-9,
                "Surface incohérente avec les contours renvoyés");
        }
        return calcul;
    }
    private static async Task TesterLot7Sols()
    {
        await TesterReglesSolsReserve();
        await TesterVoilesMixtesSols();
        await TesterLignesJointSols();
        await TesterRaccordAxeAAxe();
        var rectangle = AnneauSol(BoucleSol(0,0, 8,0, 8,6, 0,6));
        await Test("sols : zone triangulaire minuscule écartée sans interrompre le calcul", () => {
            var zone=new ZoneSol("coin-minuscule",BoucleSol(-1,-1, 1.244,-1, -1,1.244),.37);
            var r=CalculSols(rectangle,[zone]);
            Verifier(r.Sols.Length==1 && r.Sols[0].Zone is null,"Sol principal absent");
            Verifier(r.Signalements!.Length==1 && r.Signalements[0].Regle=="SOL-ECARTE","Découpe minuscule non signalée");
            // L'hypoténuse x+y=0,244 coupe le nu x=y=0,12 en deux côtés de 4 mm.
            Verifier(Math.Abs(r.Sols[0].Surface-(7.76*5.76-.004*.004/2))<1e-9,"Partie écartée incorrecte");
            Verifier(r.ExtremitesLibres.Length==0,"Façade ouverte à tort");
            return Task.CompletedTask;
        });
        await Test("sols : ressaut de zone de 3 mm partagé sans fente ni chevauchement", () => {
            // Aucun sommet de zone aux intersections exactes avec les nus y=0,12 et y=5,88.
            var zone=new ZoneSol("gauche",BoucleSol(-1,0, 4,0, 4,3, 4.003,3, 4.003,6, -1,6),.37);
            var r=CalculSols(rectangle,[zone]);
            Verifier(r.Sols.Length==2 && r.Signalements!.Length==0,"Deux partitions sans signalement attendues");
            Verifier(Math.Abs(r.Sols.Sum(s=>s.Surface)-7.76*5.76)<1e-6,"Fente entre les partitions");
            var gauche=r.Sols.Single(s=>s.Zone==zone.Id); var droite=r.Sols.Single(s=>s.Zone is null);
            var bordsG=gauche.Contour.Zip(gauche.Contour.Skip(1),(a,b)=>(a,b)).ToArray();
            var bordsD=droite.Contour.Zip(droite.Contour.Skip(1),(a,b)=>(a,b)).ToArray();
            foreach(var bord in new[]{(new PointLot(4,.12),new PointLot(4,3)),
                (new PointLot(4,3),new PointLot(4.003,3)),(new PointLot(4.003,3),new PointLot(4.003,5.88))}) {
                bool Proche(PointLot a,PointLot b)=>Math.Abs(a.X-b.X)<1e-9 && Math.Abs(a.Y-b.Y)<1e-9;
                Verifier(bordsG.Any(b=>Proche(b.a,bord.Item1) && Proche(b.b,bord.Item2)) &&
                    bordsD.Any(b=>Proche(b.a,bord.Item2) && Proche(b.b,bord.Item1)),"Frontière commune modifiée");
            }
            var demandes=r.Sols.Select(s=>new SolLot("Type test","Niveau test",true,s.Contour,s.Tremies)).ToArray();
            var releves=demandes.Select((s,i)=>new ReleveElement(i+1,"zone-"+i,"Sol",s.Type,new(),new(),
                new[]{s.Contour}.Concat(s.Tremies).Select(Paires).ToArray(),[],"sol-"+(i+1))).ToArray();
            var trace=new TraceLot("zones-nettoyage","cree","document",releves,
                JsonSerializer.SerializeToElement(new { sols=demandes.Select((s,i)=>new { id_fiche="sol-"+(i+1),sol=s }).ToArray() },DepotLots.Options),Fiche:"synthétique");
            var constats=ControleLot.DepuisFiche(trace,releves).Where(c=>c.Regle=="BIM-SOL-007").ToArray();
            Verifier(constats.Length==2 && constats.All(c=>c.Classement==ControleLot.Conforme),"Chevauchement entre les partitions");
            return Task.CompletedTask;
        });
        await Test("sols : nettoyage du rectangle simple conserve exactement ses quatre sommets", () => {
            var sol=CalculSols(rectangle).Sols.Single();
            Verifier(sol.Contour.Length==5,"Rectangle simplifié à tort");
            VerifierContourSolNettoye(sol.Contour);
            foreach(var p in BoucleSol(.12,.12, 7.88,.12, 7.88,5.88, .12,5.88))
                Verifier(sol.Contour.Any(q=>Math.Abs(p.X-q.X)<1e-12 && Math.Abs(p.Y-q.Y)<1e-12),"Coin déplacé");
            PresSol(sol.Surface,7.76*5.76); return Task.CompletedTask;
        });
        await Test("sols : façade à deux épaisseurs proches et deux T nettoyée", () => {
            var facade=AnneauSol(BoucleSol(0,0, 4,0, 8,0, 8,6, 0,6),epaisseur:.2);
            facade[0]=facade[0] with { Epaisseur=.2004 };
            var voiles=facade.Concat(new[]{new SegmentSol("cloison-a",new(2,0),new(2,2),.2,"interieur"),
                new SegmentSol("cloison-b",new(6,0),new(6,2),.2,"interieur")}).ToArray();
            // Changer le point de départ du parcours vérifie aussi la jonction de fermeture.
            foreach(var ordre in new[]{voiles,voiles.Skip(1).Concat(voiles.Take(1)).ToArray()}) {
                var r=CalculSols(ordre); var sol=r.Sols.Single();
                Verifier(sol.Contour.Length==5 && sol.Tremies.Length==0,"Rectangle attendu après nettoyage");
                VerifierContourSolNettoye(sol.Contour);
                PresSol(sol.Surface,7.8*5.8-.0002*3.9);
                Verifier(sol.VoilesBord.Order().SequenceEqual(facade.Select(v=>v.IdFiche).Order()),"Provenance modifiée");
                Verifier(r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Signalement inattendu");
            }
            return Task.CompletedTask;
        });
        await Test("sols : nettoyage des petits ressauts de trémie et surface nette recalculée", () => {
            var cage=AnneauSol(BoucleSol(2,2, 4,2, 6,2, 6,5, 2,5),"c","cage",.2);
            cage[0]=cage[0] with { Epaisseur=.2004 };
            var sol=CalculSols(rectangle.Concat(cage)).Sols.Single();
            Verifier(sol.Tremies.Length==1 && sol.Tremies[0].Length==5,"Trémie non nettoyée");
            VerifierContourSolNettoye(sol.Contour); VerifierContourSolNettoye(sol.Tremies[0]);
            PresSol(sol.Surface,7.76*5.76-(3.8*2.8-.0002*1.9));
            Verifier(sol.VoilesBord.Order().SequenceEqual(rectangle.Concat(cage).Select(v=>v.IdFiche).Order()),"Voiles de trémie perdus");
            return Task.CompletedTask;
        });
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
        await Test("sols : faces fusionnées à travers un intérieur", () => {
            var r=CalculSols(rectangle.Append(new("interieur",new(4,0),new(4,6),.24,"interieur")));
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0,"Faces non fusionnées"); return Task.CompletedTask;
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
        await Test("sols : cage bordée par des voiles intérieurs en partie seulement (D-070)", () => {
            // Deux bords continuent en cloisons au-delà de la cage ; deux voiles intérieurs sont dans la cage.
            var voiles=new[]{
                new SegmentSol("m0",new(0,2),new(6,2),.24,"interieur"),
                new SegmentSol("c1",new(2.5,2),new(2.5,4.5),.24,"interieur"),
                new SegmentSol("m2",new(5,4.5),new(0,4.5),.24,"interieur"),
                new SegmentSol("esc1",new(1,2),new(1,3.5),.24,"interieur"),
                new SegmentSol("esc2",new(1,3.5),new(2,3.5),.24,"interieur")};
            var facade=rectangle.Single(s=>s.Debut.X==0 && s.Fin.X==0).IdFiche;
            var contour=BoucleSol(0,2, 2.5,2, 2.5,4.5, 0,4.5);
            var r=ContoursSols.Calculer(rectangle.Concat(voiles).ToArray(),[],new(),[new CageSol("CM0001",contour,[facade,"m0","c1","m2"])]);
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0 && (r.Signalements??[]).Length==0,"Cage mixte : un sol sans signalement attendu");
            PresSol(r.Sols[0].Surface,7.76*5.76-2.26*2.26);
            Verifier(!r.Sols[0].Contour.Any(p=>p.X>.13 && p.X<2.37 && p.Y>2.13 && p.Y<4.37),"Sol dans la trémie");
            // Sans la liste des voiles de bord, les voiles intérieurs ne ferment pas la cage : comportement antérieur.
            var sansListe=ContoursSols.Calculer(rectangle.Concat(voiles).ToArray(),[],new(),[new CageSol("CM0001",contour)]);
            Verifier((sansListe.Signalements??[]).Count(x=>x.Regle=="SOL-CAGE" && x.Objet=="CM0001")==1 &&
                sansListe.Sols.Length==1 && sansListe.Sols[0].Tremies.Length==0,"SOL-CAGE attendu sans voiles listés");
            PresSol(sansListe.Sols[0].Surface,7.76*5.76);
            return Task.CompletedTask;
        });
        await Test("sols : voiles de cage coupés au bord de la cage (D-074)", () => {
            // Même plan que D-070, après la validation D-074 : les bords mixtes sont coupés en un morceau
            // cage et un morceau intérieur ; le bord entier et les cloisons de la cage deviennent cage.
            var entiers=new[]{
                new SegmentSol("m0",new(0,2),new(6,2),.24,"interieur"),
                new SegmentSol("c1",new(2.5,2),new(2.5,4.5),.24,"interieur"),
                new SegmentSol("m2",new(5,4.5),new(0,4.5),.24,"interieur"),
                new SegmentSol("esc1",new(1,2),new(1,3.5),.24,"interieur"),
                new SegmentSol("esc2",new(1,3.5),new(2,3.5),.24,"interieur")};
            var coupes=new[]{
                new SegmentSol("m0a",new(0,2),new(2.5,2),.24,"cage"),
                new SegmentSol("m0b",new(2.5,2),new(6,2),.24,"interieur"),
                new SegmentSol("c1",new(2.5,2),new(2.5,4.5),.24,"cage"),
                new SegmentSol("m2a",new(5,4.5),new(2.5,4.5),.24,"interieur"),
                new SegmentSol("m2b",new(2.5,4.5),new(0,4.5),.24,"cage"),
                new SegmentSol("esc1",new(1,2),new(1,3.5),.24,"cage"),
                new SegmentSol("esc2",new(1,3.5),new(2,3.5),.24,"cage")};
            var facade=rectangle.Single(s=>s.Debut.X==0 && s.Fin.X==0).IdFiche;
            var contour=BoucleSol(0,2, 2.5,2, 2.5,4.5, 0,4.5);
            var avant=ContoursSols.Calculer(rectangle.Concat(entiers).ToArray(),[],new(),[new CageSol("CM0001",contour,[facade,"m0","c1","m2"])]);
            var apres=ContoursSols.Calculer(rectangle.Concat(coupes).ToArray(),[],new(),[new CageSol("CM0001",contour,[facade,"m0a","c1","m2b"])]);
            Verifier(apres.Sols.Length==1 && apres.ExtremitesLibres.Length==0 && (apres.Signalements??[]).Length==0,
                "Voiles coupés : un sol sans extrémité libre ni signalement attendu");
            // Même contour, sommet par sommet, aux arrondis de calcul près.
            Verifier(avant.Sols.Length==1 && apres.Sols[0].Contour.Length==avant.Sols[0].Contour.Length &&
                apres.Sols[0].Contour.Zip(avant.Sols[0].Contour).All(p=>Math.Abs(p.First.X-p.Second.X)<1e-9 && Math.Abs(p.First.Y-p.Second.Y)<1e-9) &&
                apres.Sols[0].Tremies.Length==avant.Sols[0].Tremies.Length,"Sol différent de celui des voiles entiers");
            PresSol(apres.Sols[0].Surface,avant.Sols[0].Surface); PresSol(apres.Sols[0].Surface,7.76*5.76-2.26*2.26);
            // Le bord du sol le long de la cage est porté par les morceaux de cage.
            Verifier(apres.Sols[0].VoilesBord.Contains("m0a") && apres.Sols[0].VoilesBord.Contains("m2b") &&
                apres.Sols[0].VoilesBord.Contains("c1"),"Morceaux de cage absents des bords");
            // Hauteur : lot cages sans décalage haut, morceaux intérieurs sous la dalle.
            var dossier=DossierTemporaire();
            try {
                object Voile(SegmentSol s) => new Dictionary<string,object>{["id"]=s.IdFiche,["classement"]=s.Classe,
                    ["debut"]=new[]{s.Debut.X,s.Debut.Y},["fin"]=new[]{s.Fin.X,s.Fin.Y},["epaisseur"]=s.Epaisseur,
                    ["type"]="Type test",["decalage_bas_m"]=0,["lot"]=s.Classe=="cage" ? "cages" : "voiles-reste"};
                var contenu=new { version_fiche=2,statut="validee",nom="cage",niveaux=new {bas="Bas test",haut="Haut test"},
                    dalle_superieure_m=.2,voiles=coupes.Select(Voile).ToArray(),
                    lots=new Dictionary<string,string[]>{["voiles-essai"]=[],
                        ["voiles-reste"]=coupes.Where(s=>s.Classe=="interieur").Select(s=>s.IdFiche).ToArray(),["joints"]=[],
                        ["cages"]=coupes.Where(s=>s.Classe=="cage").Select(s=>s.IdFiche).ToArray()} };
                var chemin=Path.Combine(dossier,"cage.json"); File.WriteAllText(chemin,JsonSerializer.Serialize(contenu));
                var f=FicheValidee.Lire(dossier,"cage",Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(chemin))));
                Verifier(f.Lot("cages").Length==5 && f.Lot("cages").All(v=>v.DecalageHaut==0),"Voiles de cage sous la dalle");
                Verifier(f.Lot("voiles-reste").Length==2 && f.Lot("voiles-reste").All(v=>v.DecalageHaut==-.2),"Voiles intérieurs à la hauteur du niveau");
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
        // Deux cloisons de cage découpent la cage en trois compartiments ; le repère (centre du contour)
        // tombe dans un compartiment latéral. La trémie doit couvrir toute la cage (correction 1 de D-074).
        static bool MemeContour(PointLot[] a, PointLot[] b) => a.Length==b.Length &&
            a.Zip(b).All(p=>Math.Abs(p.First.X-p.Second.X)<1e-9 && Math.Abs(p.First.Y-p.Second.Y)<1e-9);
        await Test("sols : cloisons de cage contre la façade, découpe de toute la cage (D-074)", () => {
            var bords=new[]{
                new SegmentSol("m0a",new(0,2),new(2.5,2),.24,"cage"),
                new SegmentSol("m0b",new(2.5,2),new(6,2),.24,"interieur"),
                new SegmentSol("c1",new(2.5,2),new(2.5,4.5),.24,"cage"),
                new SegmentSol("m2a",new(5,4.5),new(2.5,4.5),.24,"interieur"),
                new SegmentSol("m2b",new(2.5,4.5),new(0,4.5),.24,"cage")};
            var cloisons=new[]{
                new SegmentSol("k1",new(1.6,2),new(1.6,4.5),.24,"cage"),
                new SegmentSol("k2",new(2,2),new(2,4.5),.24,"cage")};
            var facade=rectangle.Single(s=>s.Debut.X==0 && s.Fin.X==0).IdFiche;
            var cage=new CageSol("CM0001",BoucleSol(0,2, 2.5,2, 2.5,4.5, 0,4.5),[facade,"m0a","c1","m2b"]);
            var sans=ContoursSols.Calculer(rectangle.Concat(bords).ToArray(),[],new(),[cage]);
            var avec=ContoursSols.Calculer(rectangle.Concat(bords).Concat(cloisons).ToArray(),[],new(),[cage]);
            Verifier(avec.Sols.Length==1 && avec.ExtremitesLibres.Length==0 && (avec.Signalements??[]).Length==0,
                "Un sol sans extrémité libre ni signalement attendu");
            Verifier(sans.Sols.Length==1 && MemeContour(avec.Sols[0].Contour,sans.Sols[0].Contour) &&
                avec.Sols[0].Tremies.Length==0 && sans.Sols[0].Tremies.Length==0,"Cloisons de cage dans le contour du sol");
            PresSol(avec.Sols[0].Surface,7.76*5.76-2.26*2.26);
            Verifier(!avec.Sols[0].VoilesBord.Contains("k1") && !avec.Sols[0].VoilesBord.Contains("k2"),"Cloison de cage en bord de sol");
            return Task.CompletedTask;
        });
        await Test("sols : cloisons de cage au milieu du sol, trémie de toute la cage (D-074)", () => {
            var facades=AnneauSol(BoucleSol(0,0, 10,0, 10,8, 0,8));
            var bords=new[]{
                new SegmentSol("b0",new(3,3),new(6,3),.24,"cage"),
                new SegmentSol("b1a",new(6,3),new(6,6),.24,"cage"),
                new SegmentSol("b1b",new(6,6),new(6,8),.24,"interieur"),
                new SegmentSol("b2",new(6,6),new(3,6),.24,"cage"),
                new SegmentSol("b3",new(3,6),new(3,3),.24,"cage")};
            var cloisons=new[]{
                new SegmentSol("k1",new(3.8,3),new(3.8,6),.24,"cage"),
                new SegmentSol("k2",new(4.2,3),new(4.2,6),.24,"cage")};
            var cage=new CageSol("CM0001",BoucleSol(3,3, 6,3, 6,6, 3,6),["b0","b1a","b2","b3"]);
            var sans=ContoursSols.Calculer(facades.Concat(bords).ToArray(),[],new(),[cage]);
            var avec=ContoursSols.Calculer(facades.Concat(bords).Concat(cloisons).ToArray(),[],new(),[cage]);
            Verifier(avec.Sols.Length==1 && avec.ExtremitesLibres.Length==0 && (avec.Signalements??[]).Length==0,
                "Un sol sans extrémité libre ni signalement attendu");
            Verifier(avec.Sols[0].Tremies.Length==1 && sans.Sols.Length==1 && sans.Sols[0].Tremies.Length==1 &&
                MemeContour(avec.Sols[0].Contour,sans.Sols[0].Contour) &&
                MemeContour(avec.Sols[0].Tremies[0],sans.Sols[0].Tremies[0]),"Trémie réduite à un compartiment");
            var tremie=avec.Sols[0].Tremies[0];
            Verifier(tremie.Length==5 && Math.Abs(tremie.Min(p=>p.X)-3.12)<1e-9 && Math.Abs(tremie.Max(p=>p.X)-5.88)<1e-9 &&
                Math.Abs(tremie.Min(p=>p.Y)-3.12)<1e-9 && Math.Abs(tremie.Max(p=>p.Y)-5.88)<1e-9,"Trémie hors du nu intérieur de la cage");
            PresSol(avec.Sols[0].Surface,9.76*7.76-2.76*2.76);
            Verifier(!avec.Sols[0].VoilesBord.Contains("k1") && !avec.Sols[0].VoilesBord.Contains("k2"),"Cloison de cage en bord de sol");
            return Task.CompletedTask;
        });
        await Test("sols : angles ouverts refermés par prolongement mutuel", () => {
            // Les deux voiles d'un angle s'arrêtent à 10 cm du coin, en deçà de leur épaisseur (0,24 m).
            SegmentSol[] Rect(double retrait) => [
                new("bas",new(retrait,0),new(10-retrait,0),.24,"exterieur"), new("droite",new(10,retrait),new(10,8-retrait),.24,"exterieur"),
                new("haut",new(10-retrait,8),new(retrait,8),.24,"exterieur"), new("gauche",new(0,8-retrait),new(0,retrait),.24,"exterieur")];
            var r=CalculSols(Rect(.10));
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0,"Angles non refermés");
            PresSol(r.Sols[0].Surface,9.76*7.76);
            // Au-delà de 1,75 fois l'épaisseur (0,42 m), rien n'est inventé.
            var loin=CalculSols(Rect(.45));
            Verifier(loin.Sols.Length==0 && loin.ExtremitesLibres.Length==8,"Angle trop ouvert refermé à tort");
            // Une extrémité libre face à un voile sans extrémité libre proche reste libre (pas de prolongement mutuel inventé).
            var seul=CalculSols([new("a",new(0,0),new(4,0),.24,"exterieur"),new("b",new(4.1,.1),new(4.1,3),.24,"exterieur")]);
            Verifier(seul.Sols.Length==0,"Sol inventé sur un réseau ouvert");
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
    private static async Task TesterLignesJointSols()
    {
        // Rectangle de façades de 0,20 m ; joint vertical vers x=5 coupé par une ouverture de 1,50 m (D-072).
        var rectangle=AnneauSol(BoucleSol(0,0, 10,0, 10,8, 0,8),epaisseur:.2);
        SegmentSol[] Joint(double xBas,double xHaut) => [new("j1",new(xBas,0),new(xBas,3),.2,"joint"),
            new("j2",new(xHaut,4.5),new(xHaut,8),.2,"joint")];
        JointSol Ligne(double x,params string[] voiles) => new("JC0001",new(x,0),new(x,8),.2,voiles);
        await Test("sols : ligne de joint à travers une ouverture, deux sols", () => {
            var r=CalculSols(rectangle.Concat(Joint(5,5)),j:[Ligne(5,"j1","j2")]);
            Verifier(r.Sols.Length==2 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Deux sols fermés attendus");
            foreach(var sol in r.Sols) { PresSol(sol.Surface,4.8*7.8); Verifier(sol.Tremies.Length==0,"Trémie inattendue"); }
            PresSol(r.Sols[0].Contour.Max(p=>p.X),4.9); PresSol(r.Sols[1].Contour.Min(p=>p.X),5.1);
            Verifier(r.Sols.All(s=>s.VoilesBord.Contains("j1") && s.VoilesBord.Contains("j2")),"Voiles du joint absents des bords");
            return Task.CompletedTask;
        });
        await Test("sols : voiles de joint décalés en travers ramenés sur la ligne", () => {
            var r=CalculSols(rectangle.Concat(Joint(5,5.15)),j:[Ligne(5.075,"j1","j2")]);
            Verifier(r.Sols.Length==2 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Deux sols fermés attendus");
            PresSol(r.Sols[0].Surface,4.875*7.8); PresSol(r.Sols[1].Surface,4.725*7.8);
            return Task.CompletedTask;
        });
        await Test("sols : voiles de joint décalés d'une épaisseur plus 0,3 mm ramenés sur la ligne", () => {
            var r=CalculSols(rectangle.Concat(Joint(5,5.2003)),j:[Ligne(5.10015,"j1","j2")]);
            Verifier(r.Sols.Length==2 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Deux sols fermés attendus");
            PresSol(r.Sols[0].Surface,4.90015*7.8); PresSol(r.Sols[1].Surface,4.69985*7.8);
            return Task.CompletedTask;
        });
        await Test("sols : sans ligne de joint, l'ouverture laisse un seul sol", () => {
            var r=CalculSols(rectangle.Concat(Joint(5,5)));
            Verifier(r.Sols.Length==1,"Comportement sans joint modifié");
            PresSol(r.Sols[0].Surface,9.8*7.8);
            Verifier(r.ExtremitesLibres.Select(e=>e.IdFiche).OrderBy(i=>i).SequenceEqual(["j1","j2"]),"Bouts libres des voiles de joint attendus");
            return Task.CompletedTask;
        });
        await Test("sols : ligne confondue avec un voile de joint, résultat inchangé", () => {
            var plein=rectangle.Append(new SegmentSol("j",new(5,0),new(5,8),.2,"joint")).ToArray();
            // Paire de voiles de part et d'autre de la ligne : l'espace étroit reste écarté sans signal.
            var paire=rectangle.Concat([new SegmentSol("g",new(4.8,0),new(4.8,8),.2,"joint"),
                new SegmentSol("d",new(5.2,0),new(5.2,8),.2,"joint")]).ToArray();
            foreach(var (voiles,ligne) in new[]{(plein,Ligne(5,"j")),(paire,Ligne(5,"g","d"))}) {
                var avant=CalculSols(voiles); var apres=CalculSols(voiles,j:[ligne]);
                Verifier(avant.Sols.Length==2 && apres.Sols.Length==avant.Sols.Length,"Nombre de sols modifié");
                for(var i=0;i<avant.Sols.Length;i++) {
                    Verifier(apres.Sols[i].Contour.SequenceEqual(avant.Sols[i].Contour) &&
                        apres.Sols[i].VoilesBord.SequenceEqual(avant.Sols[i].VoilesBord) &&
                        Math.Abs(apres.Sols[i].Surface-avant.Sols[i].Surface)<1e-9,"Sol modifié par la ligne");
                }
                Verifier(apres.ExtremitesLibres.Length==0 && apres.Signalements!.Length==avant.Signalements!.Length,"Doublon ou face parasite");
            }
            return Task.CompletedTask;
        });
        await Test("sols : ligne de joint raccordée au coin d'un redent", () => {
            // Le bout bas de la ligne x=6 passe à 5 cm au-delà de l'about de la façade basse gauche.
            var redent=AnneauSol(BoucleSol(0,0, 5.95,0, 5.95,-3, 10,-3, 10,8, 0,8),epaisseur:.2)
                .Append(new SegmentSol("j",new(6,0),new(6,8),.2,"joint")).ToArray();
            var r=CalculSols(redent,j:[new("JC0001",new(6,0),new(6,8),.2,["j"])]);
            Verifier(r.Sols.Length==2 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Deux sols fermés attendus");
            PresSol(r.Sols.Sum(s=>s.Surface),CalculSols(redent).Sols.Sum(s=>s.Surface));
            return Task.CompletedTask;
        });
        await Test("sols : lignes de joint invalides refusées", () => {
            foreach(var ligne in new[]{Ligne(5) with { Epaisseur=0 },Ligne(5) with { Fin=new(5,0) },
                Ligne(5) with { Id=" " },Ligne(5) with { Debut=new(double.NaN,0) }})
                RefusLot(()=>ContoursSols.Calculer(rectangle,[],new(),null,[ligne]));
            return Task.CompletedTask;
        });
        await Test("sols : lignes de joint lues dans la fiche", () => {
            var dossier=DossierTemporaire();
            try {
                object Voile(string id,double[] a,double[] b,double e) => new Dictionary<string,object>{["id"]=id,["classement"]="joint",
                    ["debut"]=a,["fin"]=b,["epaisseur"]=e,["type"]="Type joint",["decalage_bas_m"]=0,["lot"]="joints"};
                var contenu=new { version_fiche=2,statut="validee",nom="joints",niveaux=new {bas="Bas test",haut="Haut test"},
                    voiles=new[]{Voile("j1",[5,0],[5,3],.2),Voile("j2",[5.1,4.5],[5.1,8],.25)},
                    lots=new Dictionary<string,string[]>{["voiles-essai"]=[],["voiles-reste"]=[],["joints"]=["j1","j2"],["cages"]=[]},
                    joints=new[]{new {id="JC0001",voiles=new[]{"j1","j2"},trace=new[]{new[]{5.05,0},new[]{5.05,8}},voiles_coupes=Array.Empty<string>()}} };
                var chemin=Path.Combine(dossier,"joints.json"); File.WriteAllText(chemin,JsonSerializer.Serialize(contenu));
                var f=FicheValidee.Lire(dossier,"joints",Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(chemin))));
                var ligne=f.JointsPourSol().Single();
                Verifier(ligne.Id=="JC0001" && ligne.Debut==new PointLot(5.05,0) && ligne.Fin==new PointLot(5.05,8) &&
                    Math.Abs(ligne.Epaisseur-.25)<1e-12 && ligne.Voiles!.SequenceEqual(["j1","j2"]),"Ligne de joint mal lue");
            } finally { Directory.Delete(dossier,true); }
            return Task.CompletedTask;
        });
    }
    private static async Task TesterVoilesMixtesSols()
    {
        var rectangle=AnneauSol(BoucleSol(0,0, 10,0, 10,8, 0,8),epaisseur:.2);
        await Test("sols : retour mixte de 0,50 m sur un intérieur de 6 m", () => {
            var voiles=AnneauSol(BoucleSol(0,0, 6,0, 6,.5, 10,.5, 10,8, 0,8),epaisseur:.2);
            voiles[1]=voiles[1] with { Fin=new(6,6), Classe="interieur" };
            foreach(var epaisseur in new[]{.2,.4}) {
                voiles[1]=voiles[1] with { Epaisseur=epaisseur };
                var r=CalculSols(voiles);
                Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Retour non fermé ou cloison signalée");
                PresSol(r.Sols[0].Surface,9.8*7.8-(3.9+epaisseur/2)*.5);
                Verifier(r.Sols[0].Tremies.Length==0 && r.Sols[0].VoilesBord.Length==6 &&
                    r.Sols[0].VoilesBord.Contains(voiles[1].IdFiche),"Retour absent des vrais bords");
            }
            return Task.CompletedTask;
        });
        await Test("sols : encoche bordée de trois intérieurs hors du sol", () => {
            var voiles=AnneauSol(BoucleSol(0,0, 10,0, 10,8, 6,8, 6,6, 4,6, 4,8, 0,8),epaisseur:.2);
            foreach(var i in new[]{3,4,5}) voiles[i]=voiles[i] with { Classe="interieur" };
            var r=CalculSols(voiles);
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Encoche");
            PresSol(r.Sols[0].Surface,9.8*7.8-2.2*2);
            Verifier(r.Sols[0].VoilesBord.Length==8 && r.Sols[0].Contour.Contains(new PointLot(6.1,5.9)),"Nu de l'encoche absent");
            return Task.CompletedTask;
        });
        var cloisons=new[]{new SegmentSol("traversante",new(5,0),new(5,8),.2,"interieur"),
            new SegmentSol("libre",new(0,4),new(3,4),.2,"interieur")};
        await Test("sols : cloisons traversante et libre sans trou ni signalement", () => {
            var r=CalculSols(rectangle.Concat(cloisons));
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Cloisons");
            PresSol(r.Sols[0].Surface,9.8*7.8);
            Verifier(r.Sols[0].Tremies.Length==0 && r.Sols[0].VoilesBord.Order().SequenceEqual(rectangle.Select(s=>s.IdFiche).Order()),"Cloisons dans les bords");
            return Task.CompletedTask;
        });
        await Test("sols : anneau intérieur disjoint fusionné sans trou", () => {
            var r=CalculSols(rectangle.Concat(AnneauSol(BoucleSol(2,2, 4,2, 4,4, 2,4),"piece","interieur",.2)));
            Verifier(r.Sols.Length==1 && r.Sols[0].Tremies.Length==0 && r.Sols[0].VoilesBord.Length==4 &&
                r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Anneau intérieur");
            PresSol(r.Sols[0].Surface,9.8*7.8); return Task.CompletedTask;
        });
        await Test("sols : séparation extérieure ou joint conservée même avec intérieur superposé", () => {
            foreach(var classe in new[]{"exterieur","joint"}) {
                var separation=cloisons[0] with { IdFiche="separation", Classe=classe };
                var r=CalculSols(rectangle.Concat(cloisons).Append(separation));
                Verifier(r.Sols.Length==2 && r.ExtremitesLibres.Length==0,"Séparation effacée");
                foreach(var sol in r.Sols) {
                    PresSol(sol.Surface,4.8*7.8);
                    Verifier(sol.VoilesBord.Contains("separation") && !sol.VoilesBord.Contains("libre"),"Bords de séparation");
                }
            }
            return Task.CompletedTask;
        });
        await Test("sols : seuil et largeur appliqués après fusion", () => {
            var r=CalculSols(rectangle.Concat(cloisons).Append(new("bande",new(.4,0),new(.4,8),.2,"interieur")),r:new(AireMinSol:70));
            Verifier(r.Sols.Length==1 && r.Signalements!.Length==0,"Seuil appliqué avant fusion");
            PresSol(r.Sols[0].Surface,9.8*7.8); return Task.CompletedTask;
        });
        await Test("sols : zones et cage après fusion des cloisons", () => {
            var cage=AnneauSol(BoucleSol(2,2, 4,2, 4,4, 2,4),"c","cage",.2);
            // La cloison traverse aussi la cage : elle ne doit pas modifier son réseau.
            var r=CalculSols(rectangle.Concat(cage).Concat(cloisons).Append(new("dans-cage",new(3,0),new(3,8),.2,"interieur")),
                [new("gauche",BoucleSol(-1,-1, 5,-1, 5,9, -1,9),.3)]);
            Verifier(r.Sols.Length==2 && r.ExtremitesLibres.Length==0 && r.Signalements!.Length==0,"Zones/cage");
            PresSol(r.Sols.Sum(s=>s.Surface),9.8*7.8-1.8*1.8);
            Verifier(r.Sols.Single(s=>s.Zone=="gauche").Tremies.Length==1 &&
                r.Sols.All(s=>!s.VoilesBord.Intersect(new[]{"traversante","libre","dans-cage"}).Any()) &&
                cage.All(c=>r.Sols.Single(s=>s.Zone=="gauche").VoilesBord.Contains(c.IdFiche)),"Bords et trémie après fusion");
            return Task.CompletedTask;
        });
        await Test("sols : extrémités extérieures et cage touchant un intérieur non signalées", () => {
            foreach(var classe in new[]{"exterieur","joint","cage"}) {
                var r=CalculSols([new("controle",new(0,0),new(2,0),.2,classe),
                    new("cible",new(2,-2),new(2,2),.2,"interieur")]);
                Verifier(r.ExtremitesLibres.Length==1 && r.ExtremitesLibres[0]==new ExtremiteLibreSol("controle",new(0,0)),"Contact ignoré ou intérieur signalé");
            }
            return Task.CompletedTask;
        });
        await Test("sols : prolongement en T de 0,30 m pour 20 cm", () => {
            var r=CalculSols(rectangle.Append(new("separation",new(5,.3),new(5,8),.2,"exterieur")));
            Verifier(r.Sols.Length==2 && r.ExtremitesLibres.Length==0,"T non raccordé");
            PresSol(r.Sols.Sum(s=>s.Surface),2*4.8*7.8); return Task.CompletedTask;
        });
        await Test("sols : angle ouvert de 0,32 m et 0,10 m fermé aux axes", () => {
            var voiles=rectangle.ToArray();
            voiles[0]=voiles[0] with { Fin=new(9.68,0) };
            voiles[1]=voiles[1] with { Debut=new(10,.1) };
            var r=CalculSols(voiles);
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0,"Angle non raccordé");
            PresSol(r.Sols[0].Surface,9.8*7.8);
            Verifier(r.Sols[0].Contour.Contains(new PointLot(9.9,.1)),"Angle au nu attendu");
            return Task.CompletedTask;
        });
        await Test("sols : intérieur cible et prolongé pour fermer une façade", () => {
            var voiles=rectangle.ToArray();
            voiles[0]=voiles[0] with { Fin=new(9.7,0) };
            voiles[1]=voiles[1] with { Classe="interieur", Fin=new(10,7.7) };
            var r=CalculSols(voiles);
            Verifier(r.Sols.Length==1 && r.ExtremitesLibres.Length==0,"Intérieur non prolongé ou non ciblé");
            PresSol(r.Sols[0].Surface,9.8*7.8); return Task.CompletedTask;
        });
        await Test("sols : limite de prolongement incluse et réglable, au-delà reste libre", () => {
            foreach(var cas in new[]{(Ecart:.35,Facteur:1.75,Ferme:true),(Ecart:.45,Facteur:1.75,Ferme:false),
                (Ecart:.30,Facteur:1.0,Ferme:false),(Ecart:.45,Facteur:2.5,Ferme:true)}) {
                var voiles=rectangle.ToArray(); voiles[0]=voiles[0] with { Fin=new(10-cas.Ecart,0) };
                var r=CalculSols(voiles,r:new(FacteurProlongement:cas.Facteur));
                Verifier(r.Sols.Length==(cas.Ferme?1:0) && r.ExtremitesLibres.Length==(cas.Ferme?0:2),"Limite non respectée");
                if(cas.Ferme) PresSol(r.Sols[0].Surface,9.8*7.8);
                else Verifier(r.ExtremitesLibres.Any(e=>e.IdFiche==voiles[0].IdFiche && e.Point==voiles[0].Fin),"Extrémité trop éloignée déplacée");
            }
            return Task.CompletedTask;
        });
        await Test("sols : angle limité par l'épaisseur de chacun des deux voiles", () => {
            var voiles=rectangle.ToArray();
            voiles[0]=voiles[0] with { Fin=new(9.68,0) };
            voiles[1]=voiles[1] with { Debut=new(10,.3), Epaisseur=.1 };
            var r=CalculSols(voiles);
            Verifier(r.Sols.Length==0 && r.ExtremitesLibres.Length==2,"Limite du second voile ignorée");
            return Task.CompletedTask;
        });
        await Test("sols : facteur invalide refusé par ArgumentException", () => {
            foreach(var facteur in new[]{.5,double.NaN,double.PositiveInfinity,double.NegativeInfinity}) {
                var refuse=false;
                try { CalculSols(rectangle,r:new(FacteurProlongement:facteur)); }
                catch(ArgumentException) { refuse=true; }
                Verifier(refuse,"Facteur invalide accepté");
            }
            return Task.CompletedTask;
        });
    }
    // D-075 : le lecteur raccorde les voiles d'axe à axe ; sols et garde EF-11 inchangés.
    private static async Task TesterRaccordAxeAAxe()
    {
        await Test("sols : façades et voile en T raccordés d'axe à axe, même sol qu'au nu", () => {
            const double e=.2, d=e/2;
            var axeAAxe=AnneauSol(BoucleSol(0,0, 10,0, 10,8, 0,8),epaisseur:e)
                .Append(new SegmentSol("t-interieur",new(5,0),new(5,4),e,"interieur")).ToArray();
            // Mêmes voiles arrêtés chacun au nu du voile rencontré, angles ouverts compris.
            var auNu=new[]{
                new SegmentSol("facade0",new(d,0),new(10-d,0),e,"exterieur"),
                new SegmentSol("facade1",new(10,d),new(10,8-d),e,"exterieur"),
                new SegmentSol("facade2",new(10-d,8),new(d,8),e,"exterieur"),
                new SegmentSol("facade3",new(0,8-d),new(0,d),e,"exterieur"),
                new SegmentSol("t-interieur",new(5,d),new(5,4),e,"interieur")};
            var r=CalculSols(axeAAxe); var nu=CalculSols(auNu);
            foreach(var calcul in new[]{r,nu})
                Verifier(calcul.Sols.Length==1 && calcul.ExtremitesLibres.Length==0 && calcul.Signalements!.Length==0,
                    "Un sol sans extrémité libre ni signalement attendu");
            var sol=r.Sols[0]; var solNu=nu.Sols[0];
            PresSol(sol.Surface,9.8*7.8); PresSol(solNu.Surface,sol.Surface);
            Verifier(sol.Contour.Length==solNu.Contour.Length && sol.Tremies.Length==0 && solNu.Tremies.Length==0,"Contours différents");
            foreach(var p in sol.Contour)
                Verifier(solNu.Contour.Any(q=>Math.Abs(p.X-q.X)<1e-9 && Math.Abs(p.Y-q.Y)<1e-9),"Sommet différent du sol au nu");
            foreach(var p in BoucleSol(d,d, 10-d,d, 10-d,8-d, d,8-d))
                Verifier(sol.Contour.Any(q=>Math.Abs(p.X-q.X)<1e-9 && Math.Abs(p.Y-q.Y)<1e-9),"Contour hors du nu intérieur");
            Verifier(sol.VoilesBord.SequenceEqual(solNu.VoilesBord) &&
                sol.VoilesBord.SequenceEqual(new[]{"facade0","facade1","facade2","facade3"}),"Provenance des bords");
            return Task.CompletedTask;
        });
        await Test("lot7 : garde EF-11, voile créé d'axe à axe relu identique sans erreur de position", () => {
            // Le début du voile est sur l'axe du voile rencontré : Revit le joint sans le déplacer.
            var origine=Base() with { Raccords=[[new(99,.20)],[]] };
            var relu=origine with { Boucles=origine.Boucles.Select(b=>b.ToArray()).ToArray() };
            Verifier(ComparaisonLot.EcartsGeometrie(origine,relu).Length==0,"Écart de géométrie inattendu");
            var position=ControleLot.PositionVoile(Demande(),relu);
            Verifier(position.Conforme && position.Detail.Length==0,"Position non conforme");
            Verifier(ControleLot.Voile(Demande(),relu,Contexte()).Single(c=>c.Regle=="DEM-POSITION").Classement==ControleLot.Conforme,
                "Erreur de position");
            return Task.CompletedTask;
        });
    }

    private static async Task TesterReglesSolsReserve()
    {
        PointLot[] Rectangle(double x,double y,double largeur=6,double hauteur=4) =>
            [new(x,y),new(x+largeur,y),new(x+largeur,y+hauteur),new(x,y+hauteur),new(x,y)];
        ReleveElement Releve(int id,SolLot sol) => new(id,"sol-reserve-"+id,"Sol",sol.Type,new(),new(),
            new[]{sol.Contour}.Concat(sol.Tremies).Select(Paires).ToArray(),[],"sol-"+id);
        TraceLot Trace(SolLot[] demandes,ReleveElement[] releves) => new("sols-reserve","cree","document",releves,
            JsonSerializer.SerializeToElement(new { sols=demandes.Select((s,i)=>new { id_fiche="sol-"+(i+1),sol=s }).ToArray() },DepotLots.Options),Fiche:"synthétique");
        var demande=new SolLot("Type synthétique","Niveau test",true,Rectangle(0,0),[]);
        foreach(var cas in new[]{"conforme","deplace","ajoute","tolerance","inverse","sans_fiche"})
            await Test("réserves : BIM-SOL-005 / "+cas,()=>{
                var points=cas=="ajoute" ? new PointLot[]{new(0,0),new(3,0),new(6,0),new(6,4),new(0,4),new(0,0)} : demande.Contour.ToArray();
                if(cas is "deplace" or "tolerance") points[1]=points[1] with { X=6+(cas=="deplace" ? .02 : .0100000001) };
                if(cas=="inverse") points=points.Reverse().ToArray();
                var r=Releve(1,demande with { Contour=points });
                var trace=Trace([demande],[r]); if(cas=="sans_fiche") trace=trace with { Fiche=null };
                var constats=ControleLot.DepuisFiche(trace,[r]);
                if(cas=="sans_fiche") Verifier(constats.Length==0,"Règles sur lot 4");
                else Verifier(constats.Single(c=>c.Regle=="BIM-SOL-005").Classement==
                    (cas is "deplace" or "ajoute" ? ControleLot.Erreur : ControleLot.Conforme),"Contour BIM incorrect");
                Verifier(constats.All(c=>ControleLot.Regles.ContainsKey(c.Regle)),"Libellé absent");
                return Task.CompletedTask;
            });
        foreach(var cas in new[]{"recouvrement","contact","coin","disjoint","identique","inclus","croix","dans_tremie","bord_tremie","deborde_tremie"})
            await Test("réserves : BIM-SOL-007 / "+cas,()=>{
                var a=demande;
                var b=demande with { Contour=cas switch {
                    "recouvrement"=>Rectangle(3,0), "contact"=>Rectangle(6,0), "coin"=>Rectangle(6,4),
                    "disjoint"=>Rectangle(8,0), "identique"=>Rectangle(0,0), "inclus"=>Rectangle(1,1,2,1),
                    "croix"=>Rectangle(2,-2,1,8), "dans_tremie"=>Rectangle(2,1.5,1,1),
                    "bord_tremie"=>Rectangle(1,1,3,2), _=>Rectangle(2,1.5,3,1) } };
                if(cas is "dans_tremie" or "bord_tremie" or "deborde_tremie") a=a with { Tremies=[Rectangle(1,1,3,2)] };
                var releves=new[]{Releve(1,a),Releve(2,b)};
                var trace=Trace([a,b],releves);
                var constats=ControleLot.DepuisFiche(trace,releves).Where(c=>c.Regle=="BIM-SOL-007").ToArray();
                var recouvre=cas is "recouvrement" or "identique" or "inclus" or "croix" or "deborde_tremie";
                Verifier(constats.Length==2 && constats.All(c=>c.Classement==(recouvre ? ControleLot.Erreur : ControleLot.Conforme)),"Recouvrement incorrect");
                Verifier(ControleLot.DepuisFiche(trace with { Fiche=null },releves).Length==0,"Règles sans fiche");
                return Task.CompletedTask;
            });
    }
}
