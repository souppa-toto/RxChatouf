using Chatouf.Revit.Core;
using System.Text.Json;

static partial class Suite
{
    // Tâche 7 (brief-7.md) : lecture des éléments pour la comparaison à la référence. Valeurs synthétiques.
    private static async Task TesterLectureElements()
    {
        JsonElement Json(string texte) => JsonDocument.Parse(texte).RootElement.Clone();
        await Test("lecture : arrondi au dixième de millimètre", () => {
            Verifier(Comparaison.Arrondir(1.23456)==1.2346 && Comparaison.Arrondir(-0.00004)==0 && Comparaison.Arrondir(2.00006)==2.0001,"Arrondi incorrect");
            RefusLot(()=>Comparaison.Arrondir(double.NaN));
            return Task.CompletedTask;
        });
        await Test("lecture : arguments", () => {
            var defaut=Comparaison.Arguments(Json("{}"));
            Verifier(defaut.Categorie=="tous" && defaut.Limite==500 && defaut.Apres is null,"Défauts incorrects");
            var choix=Comparaison.Arguments(Json("{\"categorie\":\"sols\",\"limite\":2000,\"apres\":42}"));
            Verifier(choix.Categorie=="sols" && choix.Limite==2000 && choix.Apres==42,"Arguments perdus");
            foreach (var faux in new[]{"{\"categorie\":\"portes\"}","{\"limite\":0}","{\"limite\":2001}","{\"limite\":1.5}","{\"apres\":-1}","{\"apres\":\"12\"}","{\"autre\":1}","[]"})
                RefusLot(()=>Comparaison.Arguments(Json(faux)));
            return Task.CompletedTask;
        });
        await Test("lecture : pagination triée par identifiant", () => {
            long[] ids=[30,10,20,40,50];
            var p1=Comparaison.Pagination(ids,2,null);
            Verifier(p1.Ids.SequenceEqual(new long[]{10,20}) && p1.Suivant==20 && p1.Total==5,"Première page");
            var p2=Comparaison.Pagination(ids,2,p1.Suivant);
            Verifier(p2.Ids.SequenceEqual(new long[]{30,40}) && p2.Suivant==40,"Deuxième page");
            var p3=Comparaison.Pagination(ids,2,p2.Suivant);
            Verifier(p3.Ids.SequenceEqual(new long[]{50}) && p3.Suivant is null && p3.Total==5,"Dernière page");
            var juste=Comparaison.Pagination(ids,5,null);
            Verifier(juste.Ids.Length==5 && juste.Suivant is null,"Page exacte : aucun suivant");
            Verifier(Comparaison.Pagination([],10,null) is { Total: 0, Suivant: null } vide && vide.Ids.Length==0,"Document vide");
            return Task.CompletedTask;
        });
        await Test("lecture : chaînage des boucles de sol", () => {
            var a=new PointM(0,0); var b=new PointM(4,0); var c=new PointM(4,3); var d=new PointM(0,3);
            // Ordre et sens des segments mélangés, comme dans un sketch modifié à la main.
            var boucle=Comparaison.Boucle([(c,b),(a,b),(d,a),(c,d)]);
            Verifier(boucle.Length==5 && boucle[0]==boucle[^1] && boucle.Distinct().Count()==4,"Boucle non fermée ou incomplète");
            for (var i=0;i<4;i++) {
                var p=boucle[i]; var q=boucle[i+1];
                Verifier(Math.Abs(p.XM-q.XM)<1e-9 || Math.Abs(p.YM-q.YM)<1e-9,"Segment inventé");
            }
            RefusLot(()=>Comparaison.Boucle([(a,b),(b,c)]));
            RefusLot(()=>Comparaison.Boucle([(a,b),(c,d)]));
            RefusLot(()=>Comparaison.Boucle([]));
            return Task.CompletedTask;
        });
        await Test("lecture : sérialisation d'un mur, d'un sol et d'un illisible", () => {
            var mur=new MurLu(7,"AI_EC_VOILE_BA_20","RDC",.05,null,0,2.7,.2,new(1.5,2),new(6.5,2),true);
            var sol=new SolLu(8,"EC_DALLE_BA_23","RDC",-.3,.23,12,[[new(0,0),new(4,0),new(4,3),new(0,0)]]);
            var illisible=new ElementIllisible(9,"murs","Mur courbe.");
            var page=new PageElements(3,null,[mur,sol,illisible]);
            var texte=JsonSerializer.Serialize(page,DepotLots.Options);
            var racine=JsonDocument.Parse(texte).RootElement;
            Verifier(racine.GetProperty("total").GetInt32()==3 && racine.GetProperty("suivant").ValueKind==JsonValueKind.Null,"Page mal écrite");
            var e=racine.GetProperty("elements");
            Verifier(e[0].GetProperty("categorie").GetString()=="murs" && e[0].GetProperty("niveau_haut").ValueKind==JsonValueKind.Null &&
                e[0].GetProperty("decalage_bas_m").GetDouble()==.05 && e[0].GetProperty("debut").GetProperty("x_m").GetDouble()==1.5 &&
                e[0].GetProperty("epaisseur_m").GetDouble()==.2 && e[0].GetProperty("structurel").GetBoolean(),"Mur mal écrit");
            Verifier(e[1].GetProperty("categorie").GetString()=="sols" && e[1].GetProperty("surface_m2").GetDouble()==12 &&
                e[1].GetProperty("boucles")[0][1].GetProperty("x_m").GetDouble()==4 && e[1].GetProperty("decalage_m").GetDouble()==-.3,"Sol mal écrit");
            Verifier(e[2].GetProperty("illisible").GetBoolean() && e[2].GetProperty("motif").GetString()=="Mur courbe." && e[2].GetProperty("categorie").GetString()=="murs","Illisible mal écrit");
            return Task.CompletedTask;
        });
        await Test("lecture : aiguillage de lire_elements", () => {
            Verifier(Outils.EstLot7("lire_elements") && !Outils.EstLot5("lire_elements"),"lire_elements non aiguillé vers le lot 7");
            return Task.CompletedTask;
        });
    }
}
