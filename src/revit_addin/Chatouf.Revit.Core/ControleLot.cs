using System.Collections.ObjectModel;
using System.Globalization;

namespace Chatouf.Revit.Core;

public sealed record Constat(long? IdElement, string Regle, string Attendu, string Releve, string Ecart, string Classement, string CorrectionProposee);
public sealed record ContexteControle(double[] AltitudesNiveauxM, int CouchesDuType, string? ModeConstructif, string[] AvertissementsRevit);

public static class ControleLot
{
    public static ReleveElement[] ElementsConnus(IEnumerable<TraceLot> traces, string cheminDocument) =>
        traces.Where(t => t.Etat is "cree" or "cree_partiel")
            .Where(t => string.Equals(t.CheminDocument, cheminDocument, StringComparison.OrdinalIgnoreCase))
            .SelectMany(t => t.Elements).ToArray();

    public static Constat[] Manquants(IEnumerable<string> idsDemandes, IEnumerable<string?> idsCrees,
        IEnumerable<RefusLot>? refus, string nature = "Voile")
    {
        var crees = idsCrees.Where(id => id is not null).ToHashSet(StringComparer.Ordinal);
        var motifs = (refus ?? []).GroupBy(r => r.IdFiche, StringComparer.Ordinal)
            .ToDictionary(g => g.Key, g => string.Join("; ", g.Select(r => r.Motif)), StringComparer.Ordinal);
        return idsDemandes.Distinct(StringComparer.Ordinal).Where(id => !crees.Contains(id))
            .Select(id => Faire(null, "DEM-PRESENCE", nature + " présent : " + id,
                motifs.TryGetValue(id, out var motif) ? "Refusé : " + motif : "Absent",
                false, "Recréer l'élément demandé : " + id + ".")).ToArray();
    }

    public static Constat[] Ouvertures(IEnumerable<ExtremiteLibreSol> extremites) => extremites.Select(e=>
        Faire(null,"SOL-OUVERT","Réseau fermé",e.IdFiche+" : ("+Nombre(e.Point.X)+" ; "+Nombre(e.Point.Y)+") m",
            false,"Corriger le voile "+e.IdFiche+" puis recréer le lot de sols.",AVerifier)).ToArray();

    /// <summary>Parties de sol écartées et cages sans trémie : à vérifier, jamais créées en silence.</summary>
    public static Constat[] Signalements(IEnumerable<SignalementSol> signalements) => signalements.Select(s=>
        Faire(null,s.Regle,s.Regle=="SOL-CAGE" ? "Trémie de cage" : "Partie de sol créée",s.Objet+" : "+s.Detail,
            false,s.Regle=="SOL-CAGE" ? "Vérifier les voiles de la cage "+s.Objet+" puis recréer le lot de sols."
                : "Vérifier la partie écartée (seuil, limite de zone ou trémie) puis recréer le lot de sols si elle doit exister.",AVerifier)).ToArray();

    public static bool EstConnu(long id, string uniqueId, IEnumerable<ReleveElement> elementsDesTraces) =>
        elementsDesTraces.Any(e => e.Id == id && e.UniqueId == uniqueId);

    private static bool MemesSegments(PointLot[] demande, PointReleve[] releve)
    {
        var nombre = demande.Length - 1;
        if (nombre < 1 || releve.Length != 2 * nombre) return false;
        var affectations = Enumerable.Repeat(-1, nombre).ToArray();
        bool Apparier(int i, bool[] visites)
        {
            for (var j = 0; j < nombre; j++)
            {
                if (visites[j]) continue;
                var a = releve[2*j]; var b = releve[2*j+1];
                if (!((Proche(demande[i],a) && Proche(demande[i+1],b)) ||
                      (Proche(demande[i],b) && Proche(demande[i+1],a)))) continue;
                visites[j] = true;
                if (affectations[j] < 0 || Apparier(affectations[j], visites))
                { affectations[j] = i; return true; }
            }
            return false;
        }
        return Enumerable.Range(0, nombre).All(i => Apparier(i, new bool[nombre]));
    }
    public const double ToleranceM = 0.01;
    public const string Erreur = "erreur", AVerifier = "a_verifier", AReprendre = "a_reprendre", Conforme = "conforme";
    public static IReadOnlyDictionary<string, string> Regles { get; } = new ReadOnlyDictionary<string,string>(new Dictionary<string,string>
    {
        ["DEM-PRESENCE"]="Présence", ["DEM-TYPE"]="Type demandé", ["DEM-NIVEAU"]="Niveaux demandés",
        ["DEM-DECALAGE"]="Décalage demandé", ["DEM-POSITION"]="Position demandée", ["DEM-CONTOUR"]="Contours demandés", ["SOL-OUVERT"]="Extrémité libre du réseau", ["SOL-ECARTE"]="Partie de sol écartée", ["SOL-CAGE"]="Cage sans trémie",
        ["BIM-VOI-001"]="Voile monocouche", ["BIM-VOI-002"]="Voile structurel", ["BIM-VOI-003"]="Voile niveau par niveau",
        ["BIM-VOI-004"]="Voile sans attache", ["BIM-SOL-001"]="Sol monocouche", ["BIM-SOL-002"]="Sol structurel",
        ["BIM-SOL-003"]="Trémies dans l'esquisse", ["BIM-COM-001"]="Mode constructif", ["REV-AVERT"]="Avertissement"
    });
    private static string Nombre(double n) => n.ToString("G17", CultureInfo.InvariantCulture);
    private static string Valeur(ReleveElement r, string cle) => r.Valeurs.GetValueOrDefault(cle, "absent");
    private static double Mesure(ReleveElement r, string cle) => r.Mesures.GetValueOrDefault(cle, double.NaN);
    private static bool Proche(PointLot a, PointReleve b) =>
        double.IsFinite(a.X) && double.IsFinite(a.Y) && double.IsFinite(b.X) && double.IsFinite(b.Y) && double.IsFinite(b.Z) &&
        Math.Sqrt(Math.Pow(a.X-b.X,2)+Math.Pow(a.Y-b.Y,2)) <= ToleranceM+1e-9;
    private static Constat Faire(long? id, string regle, string attendu, string releve, bool bon, string correction, string classement = Erreur) =>
        new(id, regle, attendu, releve, bon ? "" : "Attendu : "+attendu+" ; relevé : "+releve, bon ? Conforme : classement, bon ? "" : correction);
    private static Constat Absent() => Faire(null,"DEM-PRESENCE","Élément présent","Absent",false,"Recréer l'élément demandé.");
    public static Constat Illisible(long idElement, string motif) =>
        Faire(idElement,"DEM-PRESENCE","Élément lisible","Relevé impossible : "+motif,false,"Rétablir une géométrie et des paramètres lisibles : "+motif+".");
    private static List<Constat> Commun(string type, ReleveElement r, ContexteControle ctx, bool sol)
    {
        var prefixe=sol ? "BIM-SOL-" : "BIM-VOI-";
        var c=new List<Constat>
        {
            Faire(r.Id,"DEM-PRESENCE","Élément présent","Présent",true,""),
            Faire(r.Id,"DEM-TYPE",type,r.Type,string.Equals(type,r.Type,StringComparison.Ordinal),"Remettre le type "+type+"."),
            Faire(r.Id,prefixe+"001","Une couche",ctx.CouchesDuType.ToString(CultureInfo.InvariantCulture),ctx.CouchesDuType==1,"Choisir un type à une seule couche."),
            Faire(r.Id,prefixe+"002","1",Valeur(r,"structurel"),Valeur(r,"structurel")=="1","Activer le caractère structurel de l'élément."),
            Faire(r.Id,"BIM-COM-001","Mode constructif renseigné",ctx.ModeConstructif??"Absent",!string.IsNullOrWhiteSpace(ctx.ModeConstructif),"Renseigner 086EC_Clef ModeConstructif.",AReprendre)
        };
        c.AddRange(ctx.AvertissementsRevit.Select(a=>Faire(r.Id,"REV-AVERT","Aucun avertissement",a,false,"Examiner et résoudre l'avertissement : "+a+".",AVerifier)));
        return c;
    }
    private static Constat Decalage(ReleveElement r, string cle, double attendu)
    {
        var actuel=Mesure(r,cle);
        return Faire(r.Id,"DEM-DECALAGE",Nombre(attendu)+" m",Nombre(actuel)+" m",
            double.IsFinite(attendu)&&double.IsFinite(actuel)&&Math.Abs(actuel-attendu)<0.001,
            "Remettre le décalage à "+Nombre(attendu)+" m.");
    }
    public static Constat[] Voile(VoileLot demande, ReleveElement? actuel, ContexteControle contexte)
    {
        if(actuel is null) return [Absent()];
        var r=actuel; var c=Commun(demande.Type,r,contexte,false);
        var niveaux=demande.NiveauBas+" / "+demande.NiveauHaut;
        c.Add(Faire(r.Id,"DEM-NIVEAU",niveaux,Valeur(r,"niveau_bas")+" / "+Valeur(r,"niveau_haut"),
            Valeur(r,"niveau_bas")==demande.NiveauBas&&Valeur(r,"niveau_haut")==demande.NiveauHaut,"Remettre les niveaux "+niveaux+"."));
        c.Add(Decalage(r,"decalage_haut_m",demande.DecalageHaut));
        c.Add(Decalage(r,"decalage_bas_m",demande.DecalageBas));
        var position=r.Boucles.Length==1 && r.Boucles[0].Length==2 &&
            ((Proche(demande.Debut,r.Boucles[0][0])&&Proche(demande.Fin,r.Boucles[0][1])) ||
             (Proche(demande.Debut,r.Boucles[0][1])&&Proche(demande.Fin,r.Boucles[0][0])));
        string Points(IEnumerable<PointReleve> points) => string.Join("; ",points.Select(p=>$"({Nombre(p.X)}, {Nombre(p.Y)})"));
        c.Add(Faire(r.Id,"DEM-POSITION",$"({Nombre(demande.Debut.X)}, {Nombre(demande.Debut.Y)}) ; ({Nombre(demande.Fin.X)}, {Nombre(demande.Fin.Y)})",
            Points(r.Boucles.SelectMany(b=>b)),position,"Replacer les extrémités sur les coordonnées demandées à 1 cm près."));
        var bas=Mesure(r,"niveau_bas_altitude_m")+Mesure(r,"decalage_bas_m");
        var haut=Mesure(r,"niveau_haut_altitude_m")+Mesure(r,"decalage_haut_m");
        var niveauUnique=double.IsFinite(bas)&&double.IsFinite(haut)&&haut>bas&&contexte.AltitudesNiveauxM.All(double.IsFinite)&&
            !contexte.AltitudesNiveauxM.Any(n=>n>bas+0.001 && n<haut-0.001);
        c.Add(Faire(r.Id,"BIM-VOI-003","Aucun niveau intermédiaire",Nombre(bas)+" à "+Nombre(haut)+" m",niveauUnique,"Découper le voile à chaque niveau intermédiaire."));
        c.Add(Faire(r.Id,"BIM-VOI-004","0 / 0",Valeur(r,"attache_bas")+" / "+Valeur(r,"attache_haut"),
            Valeur(r,"attache_bas")=="0"&&Valeur(r,"attache_haut")=="0","Détacher le haut et le bas du voile."));
        return c.ToArray();
    }
    public static Constat[] Sol(SolLot demande, ReleveElement? actuel, ContexteControle contexte)
    {
        if(actuel is null) return [Absent()];
        var r=actuel; var c=Commun(demande.Type,r,contexte,true);
        c.Add(Faire(r.Id,"DEM-NIVEAU",demande.Niveau,Valeur(r,"niveau"),Valeur(r,"niveau")==demande.Niveau,"Remettre le niveau "+demande.Niveau+"."));
        c.Add(Decalage(r,"decalage_m",demande.Decalage));
        var boucles=new[]{demande.Contour}.Concat(demande.Tremies).ToArray();
        var nombre=r.Boucles.Length==boucles.Length;
        var contours=nombre && boucles.Select((b,i)=>MemesSegments(b,r.Boucles[i])).All(b=>b);
        c.Add(Faire(r.Id,"DEM-CONTOUR","Sommets des boucles demandées à 1 cm près",contours?"Sommets conformes":"Sommet absent, déplacé ou non fini",contours,"Rétablir les sommets du contour et de chaque trémie selon la demande."));
        c.Add(Faire(r.Id,"BIM-SOL-003",boucles.Length+" boucles",r.Boucles.Length+" boucles",nombre,"Rétablir "+demande.Tremies.Length+" trémie(s) dans l'esquisse."));
        return c.ToArray();
    }
    public static string Bilan(IEnumerable<Constat> constats)
    {
        var classes=constats.Select(c=>c.Classement).ToHashSet();
        return new[]{Erreur,AVerifier,AReprendre}.FirstOrDefault(classes.Contains) ?? Conforme;
    }
    public static (byte R, byte V, byte B)? Couleur(string classement) => classement switch
    {
        Erreur => (255,0,0), AVerifier => (255,128,0), AReprendre => (0,112,255), _ => null
    };
}
