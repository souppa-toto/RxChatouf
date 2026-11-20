using System.Collections.ObjectModel;
using System.Globalization;
using System.Text.Json;

namespace Chatouf.Revit.Core;

public sealed record Constat(long? IdElement, string Regle, string Attendu, string Releve, string Ecart, string Classement, string CorrectionProposee);
public sealed record ContexteControle(double[] AltitudesNiveauxM, int CouchesDuType, string? ModeConstructif, string[] AvertissementsRevit);

public static class ControleLot
{
    public static ReleveElement[] ElementsConnus(IEnumerable<TraceLot> traces, string cheminDocument) =>
        traces.Where(t => t.Etat is "cree" or "cree_partiel" or "elements_absents")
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
        ["BIM-SOL-003"]="Trémies dans l'esquisse", ["BIM-COM-001"]="Mode constructif", ["REV-AVERT"]="Avertissement",
        ["DEM-PEINTURE"]="Face peinte",
        ["BIM-VOI-006"]="Voiles extérieurs : dessus de dalle à dessus de dalle",
        ["BIM-VOI-007"]="Voiles intérieurs : dessus de dalle à dessous de dalle",
        ["BIM-SOL-005"]="Dalles au nu intérieur des voiles périphériques",
        ["BIM-SOL-007"]="Sols disjoints modélisés séparément"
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
    public static Constat[] Peinture(long idElement, bool peint) => peint
        ? [Faire(idElement,"DEM-PEINTURE","Aucune face peinte","Face peinte",false,
            "Vérifier la peinture ajoutée ; l'annulation du lot est refusée tant qu'une face reste peinte.",AVerifier)] : [];

    /// <summary>Règles de fiche appliquées aux relevés actuels, sans relire ni recalculer la fiche.</summary>
    public static Constat[] DepuisFiche(TraceLot trace, IEnumerable<ReleveElement> actuels)
    {
        if (trace.Fiche is null) return [];
        var demande = trace.Demande ?? throw new ArgumentException("Demande de fiche absente.");
        var parUid = actuels.ToDictionary(e => e.UniqueId, StringComparer.Ordinal);
        var c = new List<Constat>();
        if (demande.TryGetProperty("voiles", out var voiles))
        {
            var parFiche = voiles.EnumerateArray().ToDictionary(v => ValidationLot.Chaine(v,"id_fiche"));
            foreach (var origine in trace.Elements)
            {
                if (!parUid.TryGetValue(origine.UniqueId, out var r)) continue;
                var v = parFiche[origine.IdFiche ?? throw new ArgumentException("Identifiant de fiche absent.")];
                // Anciennes traces : aucune classe inventée à partir du type ou de la hauteur.
                if (!v.TryGetProperty("classement",out var classement) || classement.ValueKind == JsonValueKind.Null) continue;
                var classe = classement.GetString();
                if (classe is not ("exterieur" or "joint" or "cage" or "interieur"))
                    throw new ArgumentException("Classement de voile inconnu dans la trace.");
                var d = v.GetProperty("voile").Deserialize<VoileLot>(DepotLots.Options) ?? throw new ArgumentException("Voile absent.");
                // Pour l'intérieur, FicheValidee.Lot a déjà traduit dalle_superieure_m en décalage négatif.
                var attendu = classe == "interieur" ? d.DecalageHaut : 0;
                var actuel = Mesure(r,"decalage_haut_m");
                var bon = double.IsFinite(attendu) && attendu <= 0 && double.IsFinite(actuel) &&
                    Math.Abs(actuel-attendu) <= ToleranceM+1e-9 && Valeur(r,"niveau_haut") == d.NiveauHaut;
                c.Add(Faire(r.Id,classe == "interieur" ? "BIM-VOI-007" : "BIM-VOI-006",
                    d.NiveauHaut+" ; "+Nombre(attendu)+" m",Valeur(r,"niveau_haut")+" ; "+Nombre(actuel)+" m",bon,
                    "Rétablir le niveau supérieur et le décalage haut demandés."));
            }
        }
        if (demande.TryGetProperty("sols", out var sols))
        {
            var parFiche = sols.EnumerateArray().ToDictionary(s => ValidationLot.Chaine(s,"id_fiche"));
            var releves = new List<ReleveElement>();
            foreach (var origine in trace.Elements)
            {
                if (!parUid.TryGetValue(origine.UniqueId, out var r)) continue;
                var s = parFiche[origine.IdFiche ?? throw new ArgumentException("Identifiant de sol absent.")];
                var d = s.GetProperty("sol").Deserialize<SolLot>(DepotLots.Options) ?? throw new ArgumentException("Sol absent.");
                var bon = r.Boucles.Length > 0 && MemesSegments(d.Contour,r.Boucles[0]);
                c.Add(Faire(r.Id,"BIM-SOL-005","Contour demandé dans la trace à 1 cm par sommet",
                    bon ? "Contour conforme" : "Sommet déplacé, ajouté ou absent",bon,
                    "Rétablir le contour calculé au nu intérieur, conservé dans la trace."));
                releves.Add(r);
            }
            c.AddRange(SolsDisjoints(releves));
        }
        return c.ToArray();
    }

    private sealed record BordSol(PointLot A, PointLot B);
    private const double PrecisionRecouvrement = 1e-9;
    private static BordSol[] ProfilSol(ReleveElement r)
    {
        // Le relevé contient deux extrémités par segment. Reconstruire les boucles, même si
        // Revit en change le départ ou le sens, puis refuser un profil invalide plutôt que le déclarer disjoint.
        bool Egaux(PointLot a,PointLot b) => Math.Abs(a.X-b.X)<=PrecisionRecouvrement && Math.Abs(a.Y-b.Y)<=PrecisionRecouvrement;
        var boucles = new List<PointLot[]>();
        foreach (var b in r.Boucles)
        {
            if (b.Length < 6 || b.Length%2 != 0 || b.Any(p=>!double.IsFinite(p.X)||!double.IsFinite(p.Y)||!double.IsFinite(p.Z)))
                throw new ArgumentException("Profil de sol invalide.");
            var restants = Enumerable.Range(0,b.Length/2).Select(i=>new BordSol(new(b[2*i].X,b[2*i].Y),new(b[2*i+1].X,b[2*i+1].Y))).ToList();
            var points = new List<PointLot> { restants[0].A, restants[0].B }; restants.RemoveAt(0);
            while (restants.Count>0)
            {
                var i = restants.FindIndex(a=>Egaux(a.A,points[^1]) || Egaux(a.B,points[^1]));
                if(i<0) throw new ArgumentException("Profil discontinu.");
                var suivant=restants[i]; restants.RemoveAt(i);
                points.Add(Egaux(suivant.A,points[^1]) ? suivant.B : suivant.A);
            }
            if(!Egaux(points[0],points[^1])) throw new ArgumentException("Profil ouvert.");
            points[^1]=points[0]; boucles.Add(points.ToArray());
        }
        if(boucles.Count==0) throw new ArgumentException("Profil vide.");
        ValidationLot.Contours(boucles[0],boucles.Skip(1).ToArray());
        return boucles.SelectMany(b=>b.Zip(b.Skip(1),(a,z)=>new BordSol(a,z))).ToArray();
    }
    private static Constat[] SolsDisjoints(IReadOnlyList<ReleveElement> sols)
    {
        var profils=new BordSol[sols.Count][];
        var erreurs=new string?[sols.Count];
        var voisins=Enumerable.Range(0,sols.Count).Select(_=>new List<long>()).ToArray();
        for(var i=0;i<sols.Count;i++)
        {
            try { profils[i]=ProfilSol(sols[i]); }
            catch(ArgumentException e) { profils[i]=[]; erreurs[i]=e.Message; }
        }
        for(var i=0;i<sols.Count;i++) for(var j=i+1;j<sols.Count;j++)
            if(erreurs[i] is null && erreurs[j] is null && Recouvrent(profils[i],profils[j]))
            { voisins[i].Add(sols[j].Id); voisins[j].Add(sols[i].Id); }
        return sols.Select((s,i)=>Faire(s.Id,"BIM-SOL-007","Intérieurs des sols disjoints",
            erreurs[i] ?? (voisins[i].Count==0 ? "Aucun recouvrement" : "Recouvre : "+string.Join(", ",voisins[i])),
            erreurs[i] is null && voisins[i].Count==0,"Corriger les contours des sols en recouvrement ou illisibles.")).ToArray();
    }
    private static bool Recouvrent(BordSol[] a, BordSol[] b)
    {
        // Balayage vertical : entre deux abscisses de sommet ou d'intersection, l'ordre des
        // bords est constant. L'intersection des intervalles ouverts exclut les simples contacts
        // et tient compte des trémies, des contours concaves et des sols identiques ou inclus.
        if (a.Max(e=>Math.Max(e.A.X,e.B.X)) <= b.Min(e=>Math.Min(e.A.X,e.B.X))+PrecisionRecouvrement ||
            b.Max(e=>Math.Max(e.A.X,e.B.X)) <= a.Min(e=>Math.Min(e.A.X,e.B.X))+PrecisionRecouvrement) return false;
        var bords=a.Concat(b).ToArray();
        var xs=bords.SelectMany(e=>new[]{e.A.X,e.B.X}).ToList();
        foreach(var p in a) foreach(var q in b)
        {
            var dx=p.B.X-p.A.X; var dy=p.B.Y-p.A.Y;
            var ex=q.B.X-q.A.X; var ey=q.B.Y-q.A.Y;
            var den=dx*ey-dy*ex;
            if(Math.Abs(den)<1e-15) continue;
            var t=((q.A.X-p.A.X)*ey-(q.A.Y-p.A.Y)*ex)/den;
            var u=((q.A.X-p.A.X)*dy-(q.A.Y-p.A.Y)*dx)/den;
            if(t>=0 && t<=1 && u>=0 && u<=1) xs.Add(p.A.X+t*dx);
        }
        double[] Coupes(BordSol[] profil,double x) => profil
            .Where(e=>x>Math.Min(e.A.X,e.B.X) && x<Math.Max(e.A.X,e.B.X))
            .Select(e=>e.A.Y+(x-e.A.X)*(e.B.Y-e.A.Y)/(e.B.X-e.A.X)).OrderBy(y=>y).ToArray();
        var bornes=xs.Distinct().OrderBy(x=>x).ToArray();
        for(var k=1;k<bornes.Length;k++)
        {
            if(bornes[k]-bornes[k-1]<=PrecisionRecouvrement) continue;
            var x=bornes[k-1]+(bornes[k]-bornes[k-1])/2;
            var ca=Coupes(a,x); var cb=Coupes(b,x);
            for(var i=0;i+1<ca.Length;i+=2) for(var j=0;j+1<cb.Length;j+=2)
                if(Math.Min(ca[i+1],cb[j+1])-Math.Max(ca[i],cb[j])>PrecisionRecouvrement) return true;
        }
        return false;
    }
    private static List<Constat> Commun(string type, ReleveElement r, ContexteControle ctx, bool sol)
    {
        var prefixe=sol ? "BIM-SOL-" : "BIM-VOI-";
        var c=new List<Constat>
        {
            Faire(r.Id,"DEM-PRESENCE","Élément présent","Présent",true,""),
            Faire(r.Id,"DEM-TYPE",type,r.Type,TypesAi.Equivalents(type,r.Type),"Remettre le type "+type+" ou son type de travail "+TypesAi.Prefixe+type+"."),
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
    public static (bool Conforme, string Detail) RaccordVoile(PointLot debut, PointLot fin, PointLot attendu,
        PointReleve point, IReadOnlyCollection<MurRaccorde>? raccords)
    {
        var dx=fin.X-debut.X; var dy=fin.Y-debut.Y;
        var longueur=Math.Sqrt(dx*dx+dy*dy);
        if (!double.IsFinite(point.Z) || !double.IsFinite(longueur) || longueur<=0) return (false, "");
        var voisin=raccords?.Where(m=>double.IsFinite(m.EpaisseurM) && m.EpaisseurM>0)
            .OrderByDescending(m=>m.EpaisseurM).FirstOrDefault();
        if (voisin is null) return (false, "");
        var x=point.X-attendu.X; var y=point.Y-attendu.Y;
        var ecart=Math.Sqrt(x*x+y*y);
        var conforme=Math.Abs(x*dy-y*dx)/longueur<.01 && ecart<=voisin.EpaisseurM/2+.01;
        return (conforme,conforme ? $"raccord Revit : {Nombre(ecart)} m, mur {voisin.Id}" : "");
    }

    public static (bool Conforme, string Detail) PositionVoile(VoileLot demande, ReleveElement r)
    {
        if (r.Boucles.Length != 1 || r.Boucles[0].Length != 2) return (false, "");
        (bool Conforme, string Detail) Extremite(PointLot attendu, int index)
        {
            var point = r.Boucles[0][index];
            if (!double.IsFinite(point.Z)) return (false, "");
            if (Proche(attendu, point)) return (true, "");
            return RaccordVoile(demande.Debut,demande.Fin,attendu,point,r.Raccords is { Length: 2 } ? r.Raccords[index] : null);
        }
        foreach (var inverse in new[] { false, true })
        {
            var a = Extremite(demande.Debut, inverse ? 1 : 0);
            var b = Extremite(demande.Fin, inverse ? 0 : 1);
            if (a.Conforme && b.Conforme) return (true, string.Join(" ; ", new[] { a.Detail, b.Detail }.Where(s => s.Length > 0)));
        }
        return (false, "");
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
        var position=PositionVoile(demande,r);
        string Points(IEnumerable<PointReleve> points) => string.Join("; ",points.Select(p=>$"({Nombre(p.X)}, {Nombre(p.Y)})"));
        c.Add(Faire(r.Id,"DEM-POSITION",$"({Nombre(demande.Debut.X)}, {Nombre(demande.Debut.Y)}) ; ({Nombre(demande.Fin.X)}, {Nombre(demande.Fin.Y)})",
            Points(r.Boucles.SelectMany(b=>b))+(position.Detail.Length>0 ? " ; "+position.Detail : ""),position.Conforme,"Replacer les extrémités sur les coordonnées demandées à 1 cm près."));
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
