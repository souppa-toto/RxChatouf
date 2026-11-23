namespace Chatouf.Revit.Core;

public sealed record SegmentSol(string IdFiche, PointLot Debut, PointLot Fin, double Epaisseur, string Classe);
public sealed record ZoneSol(string Id, PointLot[] Contour, double DecalageM);
public sealed record ReglagesContoursSols(double AireMinSol = 1, double Decalage = 0, double FacteurProlongement = 1.75);
public sealed record SolCalcule(PointLot[] Contour, PointLot[][] Tremies, double Surface, double Decalage,
    string[] VoilesBord, string? Zone);
public sealed record ExtremiteLibreSol(string IdFiche, PointLot Point);
/// <summary>Cage confirmée sur la fiche : son contour repère et borne l'espace de la trémie.
/// <paramref name="Voiles"/> : voiles de bord de la fiche ; un voile intérieur listé borde la cage
/// sur une partie de sa longueur et entre dans le réseau des cages (D-070).</summary>
public sealed record CageSol(string Id, PointLot[] Contour, string[]? Voiles = null);
/// <summary>Ligne d'un joint confirmé de la fiche (D-072) : tracé d'une façade à l'autre, ouvertures comprises.
/// <paramref name="Epaisseur"/> : plus grande épaisseur des voiles du joint ; <paramref name="Voiles"/> : ses voiles.
/// La ligne sépare les sols comme un voile de joint ; elle ne crée aucun élément Revit.</summary>
public sealed record JointSol(string Id, PointLot Debut, PointLot Fin, double Epaisseur, string[]? Voiles = null);
/// <summary>Partie non créée qu'il faut montrer à l'utilisateur (règle du constat, objet, détail).</summary>
public sealed record SignalementSol(string Regle, string Objet, string Detail);
public sealed record ResultatContoursSols(SolCalcule[] Sols, ExtremiteLibreSol[] ExtremitesLibres,
    SignalementSol[]? Signalements = null);

/// <summary>Calcul planaire en mètres. Aucune fermeture implicite du réseau de voiles.</summary>
public static class ContoursSols
{
    private const double Epsilon = 1e-8;
    // En mètres : fusion des sommets à moins de 5 mm, au-dessus de la tolérance des courbes Revit.
    private const double ToleranceFusionSommets = .005;
    // En mètres : un sommet à moins de 1 mm de la droite de ses voisins est aligné.
    private const double ToleranceAlignementSommets = .001;
    // En mètres : marge pour ramener un voile de joint sur sa ligne, même valeur que
    // TOLERANCE_JOINT_ALIGNE de la validation. Deux voiles décalés d'exactement une épaisseur
    // placent la ligne médiane à une demi-épaisseur pile de chacun, à quelques dixièmes de mm près.
    private const double ToleranceLigneJoint = .01;
    private sealed record Trait(PointLot A, PointLot B, double Epaisseur, string[] Ids);
    private sealed record Arete(int A, int B, double Epaisseur, string[] Ids);
    private sealed record Face(PointLot[] Contour, Trait[] Bords);
    private sealed record Graphe(PointLot[] Points, Arete[] Aretes);

    public static ResultatContoursSols Calculer(IReadOnlyList<SegmentSol> segments, IReadOnlyList<ZoneSol> zones,
        ReglagesContoursSols reglages, IReadOnlyList<CageSol>? cagesFiche = null, IReadOnlyList<JointSol>? jointsFiche = null)
    {
        if (!double.IsFinite(reglages.AireMinSol) || reglages.AireMinSol < 0 || !double.IsFinite(reglages.Decalage) ||
            !double.IsFinite(reglages.FacteurProlongement) || reglages.FacteurProlongement < 1)
            throw new ArgumentException("Réglages de sols invalides.");
        var utiles = segments.ToArray();
        foreach (var s in utiles)
            if (s.Classe is not ("exterieur" or "joint" or "cage" or "interieur") || string.IsNullOrWhiteSpace(s.IdFiche) ||
                !Fini(s.Debut) || !Fini(s.Fin) || !double.IsFinite(s.Epaisseur) || s.Epaisseur <= 0 || Distance(s.Debut,s.Fin) <= Epsilon)
                throw new ArgumentException("Segment de voile invalide : " + s.IdFiche);
        if (utiles.Select(s=>s.IdFiche).Distinct(StringComparer.Ordinal).Count()!=utiles.Length)
            throw new ArgumentException("Identifiant de voile dupliqué.");
        if (zones.Select(z=>z.Id).Distinct(StringComparer.Ordinal).Count()!=zones.Count)
            throw new ArgumentException("Identifiant de zone dupliqué.");
        foreach (var z in zones) {
            if (string.IsNullOrWhiteSpace(z.Id) || !double.IsFinite(z.DecalageM)) throw new ArgumentException("Zone invalide.");
            ValidationLot.Contours(Fermer(z.Contour), []);
        }
        var joints = (jointsFiche ?? []).ToArray();
        foreach (var j in joints)
            if (string.IsNullOrWhiteSpace(j.Id) || !Fini(j.Debut) || !Fini(j.Fin) || !double.IsFinite(j.Epaisseur) ||
                j.Epaisseur <= 0 || Distance(j.Debut,j.Fin) <= Epsilon)
                throw new ArgumentException("Ligne de joint invalide : " + j.Id);
        // Les voiles d'un joint posés dans la bande de sa ligne y sont ramenés : la ligne et ces voiles
        // forment alors un même trait, sans doublon ni face parasite, et le bout d'un voile qui aboutit
        // dans une ouverture se raccorde à la ligne qui le prolonge (D-072).
        utiles = utiles.Select(s=>Projeter(s,joints)).ToArray();
        // Voiles portés par chaque ligne : ceux de la fiche, à défaut l'identifiant du joint.
        var lignes = joints.Select(j=>new Trait(j.Debut,j.Fin,j.Epaisseur,
            j.Voiles is { Length: >0 } ? j.Voiles.Distinct(StringComparer.Ordinal).ToArray() : [j.Id])).ToArray();
        Trait[] Traits(bool cage) => utiles.Where(s=>(s.Classe=="cage")==cage)
            .Select(s=>new Trait(s.Debut,s.Fin,s.Epaisseur,[s.IdFiche])).ToArray();
        var signalements = new List<SignalementSol>();
        var enveloppe = Construire(Traits(false).Concat(lignes).ToArray(), true, reglages.FacteurProlongement);
        var idsInterieurs = utiles.Where(s=>s.Classe=="interieur").Select(s=>s.IdFiche).ToHashSet(StringComparer.Ordinal);
        var idsCages = utiles.Where(s=>s.Classe=="cage").Select(s=>s.IdFiche).ToHashSet(StringComparer.Ordinal);
        // Les voiles extérieurs et de joint peuvent fermer une cage (D-063) : réseau commun.
        // Un voile intérieur listé comme bord d'une cage de la fiche la ferme aussi (D-070).
        var bordsFiche = (cagesFiche ?? []).SelectMany(c=>c.Voiles ?? []).ToHashSet(StringComparer.Ordinal);
        // Une cloison dans une cage, de classe cage depuis D-074, n'est pas un bord. Repérée seulement si
        // chaque cage de la fiche liste ses voiles de bord ; sinon tous les voiles de cage sont des bords.
        var cloisonsCage = cagesFiche is { Count: >0 } && cagesFiche.All(c=>c.Voiles is not null)
            ? idsCages.Where(i=>!bordsFiche.Contains(i)).ToHashSet(StringComparer.Ordinal)
            : new HashSet<string>(StringComparer.Ordinal);
        // Les cloisons restent hors du réseau des cages : elles découperaient la cage en compartiments
        // et la trémie ne retirerait que celui du repère. Sans elles, la trémie couvre toute la cage.
        var reseauCages = Construire(Traits(false).Where(t=>!t.Ids.All(idsInterieurs.Contains) || t.Ids.Any(bordsFiche.Contains))
            .Concat(Traits(true).Where(t=>!t.Ids.All(cloisonsCage.Contains))).ToArray(), true, reglages.FacteurProlongement);
        var complet = Construire(Traits(false).Concat(Traits(true)).Concat(lignes).ToArray(), true, reglages.FacteurProlongement);
        // Comme un voile intérieur, le bout libre d'une cloison de cage n'ouvre aucun contour.
        var libres = Extremites(complet).Where(e=>!idsInterieurs.Contains(e.IdFiche) && !cloisonsCage.Contains(e.IdFiche))
            .Distinct().ToArray();
        var faces = FusionnerFaces(enveloppe, idsInterieurs);
        // Une face plus étroite que 0,50 m est l'espace d'un joint : écartée sans signal.
        foreach (var f in faces.Where(f=>Largeur(f.Contour)>=.50-Epsilon && AireSignee(f.Contour)<reglages.AireMinSol))
            signalements.Add(Ecartee(f.Contour,f.Bords,"aire inférieure au seuil"));
        var bases = faces.Where(f=>AireSignee(f.Contour)>=reglages.AireMinSol && Largeur(f.Contour)>=.50-Epsilon)
            .Select(Decaler).Select(NettoyerFace).ToArray();
        // Les cages ne sont pas soumises au seuil d'aire des sols : un petit espace reste une trémie.
        var trous = Tremies(reseauCages, idsCages, cagesFiche,
            Construire(Traits(true), true, reglages.FacteurProlongement), signalements);
        var sols = new List<SolCalcule>();
        foreach (var face in bases) {
            // Découper au nu intérieur est équivalent au découpage des axes par les arêtes
            // d'épaisseur nulle, et évite d'introduire une épaisseur le long d'une zone.
            var traits = face.Bords.ToList();
            foreach (var trou in trous) traits.AddRange(trou.Bords);
            foreach (var zone in zones) traits.AddRange(Bords(Fermer(zone.Contour), []));
            var partitions = Faces(Construire(traits.ToArray(), false)).ToArray();
            var aires = partitions.Select(f=>AireSignee(f.Contour)).ToArray();
            // Des cycles disjoints emboîtés représentent une face avec des boucles intérieures.
            // Les cycles reliés (zone traversante, cage touchant la façade) sont déjà minimaux.
            var parents = Enumerable.Repeat(-1,partitions.Length).ToArray();
            for (var i=0;i<partitions.Length;i++) {
                var p=Interieur(partitions[i].Contour);
                for (var j=0;j<partitions.Length;j++)
                    if (aires[j]>aires[i]+Epsilon && Dedans(p,partitions[j].Contour) &&
                        (parents[i]<0 || aires[j]<aires[parents[i]])) parents[i]=j;
            }
            for (var i=0;i<partitions.Length;i++) {
                var partie=partitions[i];
                var enfants=Enumerable.Range(0,partitions.Length).Where(j=>parents[j]==i).ToArray();
                var point=Interieur(partie.Contour, enfants.Select(j=>partitions[j].Contour).ToArray());
                if (!Dedans(point,face.Contour) || trous.Any(t=>Dedans(point,t.Contour))) continue;
                var zonesPoint=zones.Where(z=>Dedans(point,Fermer(z.Contour))).ToArray();
                if (zonesPoint.Select(z=>z.DecalageM).Distinct().Count()>1)
                    throw new ArgumentException("Zones de décalages différents superposées : " + string.Join(", ",zonesPoint.Select(z=>z.Id)));
                var tremies=enfants.Select(j=>partitions[j].Contour.Reverse().ToArray()).ToArray();
                var surface=aires[i]-enfants.Sum(j=>aires[j]);
                if (surface<reglages.AireMinSol || Largeur(partie.Contour)<.50-Epsilon) {
                    // Un morceau découpé par une zone ou une trémie manquerait dans la dalle : le montrer.
                    signalements.Add(Ecartee(partie.Contour,partie.Bords.Concat(face.Bords),
                        surface<reglages.AireMinSol ? "aire inférieure au seuil" : "largeur inférieure à 0,50 m"));
                    continue;
                }
                ValidationLot.Contours(partie.Contour,tremies);
                var ids=partie.Bords.Concat(enfants.SelectMany(j=>partitions[j].Bords)).SelectMany(b=>b.Ids)
                    .Distinct(StringComparer.Ordinal).OrderBy(id=>id,StringComparer.Ordinal).ToArray();
                sols.Add(new(partie.Contour,tremies,surface,zonesPoint.FirstOrDefault()?.DecalageM ?? reglages.Decalage,
                    ids,zonesPoint.FirstOrDefault()?.Id));
            }
        }
        return new(sols.OrderBy(s=>s.Contour.Min(p=>p.X)).ThenBy(s=>s.Contour.Min(p=>p.Y)).ToArray(),libres,signalements.ToArray());
    }

    // Ramener sur la ligne d'un joint un voile de ce joint parallèle à 2° près et dont les deux bouts
    // sont dans la demi-épaisseur de la bande (plus ToleranceLigneJoint) : son bord devient le nu de la bande. Un voile plus éloigné
    // (paire de voiles de part et d'autre du joint) garde sa place ; l'espace étroit est écarté sans signal.
    private static SegmentSol Projeter(SegmentSol s, JointSol[] joints)
    {
        if (s.Classe!="joint") return s;
        foreach (var j in joints) {
            if (j.Voiles is { Length: >0 } && !j.Voiles.Contains(s.IdFiche,StringComparer.Ordinal)) continue;
            var v=Soustraire(j.Fin,j.Debut); var l=Distance(j.Debut,j.Fin); var w=Soustraire(s.Fin,s.Debut);
            if (Math.Abs(Croix(v,w))/(l*Distance(s.Debut,s.Fin))>Math.Sin(2*Math.PI/180)+Epsilon) continue;
            if (new[]{s.Debut,s.Fin}.Any(p=>Math.Abs(Croix(v,Soustraire(p,j.Debut)))/l>j.Epaisseur/2+ToleranceLigneJoint+Epsilon)) continue;
            PointLot Pied(PointLot p) => Ajouter(j.Debut,Multiplier(v,Produit(Soustraire(p,j.Debut),v)/(l*l)));
            return s with { Debut=Pied(s.Debut), Fin=Pied(s.Fin) };
        }
        return s;
    }

    // Nettoyer les sources une seule fois, avant toute découpe : les frontières communes
    // des partitions restent alors identiques, y compris leurs petits côtés de zone.
    private static Face NettoyerFace(Face face)
    {
        var contour=face.Contour;
        var nombre=contour.Length-1;
        var gardes=Enumerable.Range(0,nombre).ToList();
        bool Supprimer(int i) {
            var avant=gardes[(i+gardes.Count-1)%gardes.Count];
            var apres=gardes[(i+1)%gardes.Count];
            var a=contour[avant]; var v=Soustraire(contour[apres],a); var carre=Produit(v,v);
            if(carre<=Epsilon*Epsilon) return false;
            // Borner aussi l'écart des sommets déjà retirés : les passes successives
            // ne doivent pas cumuler une dérive supérieure aux 5 mm autorisés.
            for(var j=(avant+1)%nombre;j!=apres;j=(j+1)%nombre) {
                var t=Math.Clamp(Produit(Soustraire(contour[j],a),v)/carre,0,1);
                if(Distance(contour[j],Ajouter(a,Multiplier(v,t)))>=ToleranceFusionSommets) return false;
            }
            gardes.RemoveAt(i); return true;
        }
        while(gardes.Count>3) {
            var retire=false;
            // Inclure le dernier côté vers le premier sommet, sans son doublon de fermeture.
            for(var i=0;i<gardes.Count;i++) {
                var suivant=(i+1)%gardes.Count;
                if(Distance(contour[gardes[i]],contour[gardes[suivant]])<ToleranceFusionSommets && Supprimer(suivant)) {
                    retire=true; break;
                }
            }
            if(retire) continue;
            for(var i=0;i<gardes.Count;i++) {
                var avant=contour[gardes[(i+gardes.Count-1)%gardes.Count]];
                var point=contour[gardes[i]]; var apres=contour[gardes[(i+1)%gardes.Count]];
                var v=Soustraire(apres,avant); var longueur=Distance(avant,apres);
                var projection=Produit(Soustraire(point,avant),v);
                // Ne pas confondre un alignement avec un aller-retour sur la même droite.
                if(longueur>Epsilon && projection>=0 && projection<=longueur*longueur &&
                    Math.Abs(Croix(v,Soustraire(point,avant)))/longueur<ToleranceAlignementSommets && Supprimer(i)) {
                    retire=true; break;
                }
            }
            if(!retire) break;
        }
        var resultat=Fermer(gardes.Select(i=>contour[i]).ToArray());
        if(Math.Sign(AireSignee(resultat))!=Math.Sign(AireSignee(contour)) ||
            Enumerable.Range(0,resultat.Length-1).Any(i=>Distance(resultat[i],resultat[i+1])<ToleranceFusionSommets))
            throw new ArgumentException("Contour impossible à nettoyer dans la tolérance de 5 mm.");
        ValidationLot.Contours(resultat,[]);
        var bords=new List<Trait>();
        for(var i=0;i<gardes.Count;i++) {
            var debut=gardes[i]; var fin=gardes[(i+1)%gardes.Count];
            var ids=new HashSet<string>(StringComparer.Ordinal); var epaisseur=0.0;
            // Chaque nouveau côté remplace la chaîne d'origine entre ses deux sommets.
            // Conserver tous ses voiles et la plus grande épaisseur, comme Construire.
            // Après Decaler, les épaisseurs sont nulles : ne pas décaler une seconde fois.
            for(var j=debut;j!=fin;j=(j+1)%nombre) {
                ids.UnionWith(face.Bords[j].Ids); epaisseur=Math.Max(epaisseur,face.Bords[j].Epaisseur);
            }
            bords.Add(new(resultat[i],resultat[i+1],epaisseur,ids.OrderBy(id=>id,StringComparer.Ordinal).ToArray()));
        }
        return new(resultat,bords.ToArray());
    }

    private static string Texte(double v) => v.ToString("0.00",System.Globalization.CultureInfo.InvariantCulture);
    private static SignalementSol Ecartee(PointLot[] contour, IEnumerable<Trait> bords, string motif)
    {
        var ids=bords.SelectMany(b=>b.Ids).Distinct(StringComparer.Ordinal).OrderBy(i=>i,StringComparer.Ordinal).ToArray();
        return new("SOL-ECARTE",ids.Length==0 ? "limite de zone" : string.Join(", ",ids),
            "Partie de "+Texte(Math.Abs(AireSignee(contour)))+" m² non créée ("+motif+"), coin ("+
            Texte(contour.Min(p=>p.X))+" ; "+Texte(contour.Min(p=>p.Y))+") m");
    }

    private static Face[] Tremies(Graphe reseau, HashSet<string> idsCages, IReadOnlyList<CageSol>? cagesFiche,
        Graphe cagesSeules, List<SignalementSol> signalements)
    {
        var faces=Faces(reseau).ToArray();
        // Repères : contours des cages de la fiche ; à défaut, intérieur des anneaux fermés de voiles de cage.
        var reperes=cagesFiche is not null
            ? cagesFiche.Select(c=>(Id:c.Id,Point:Repere(Fermer(c.Contour)),Contour:(PointLot[]?)Fermer(c.Contour),
                Voiles:(c.Voiles ?? []).ToHashSet(StringComparer.Ordinal))).ToArray()
            : Faces(cagesSeules).Select((f,i)=>(Id:"anneau-"+(i+1),Point:Repere(f.Contour),Contour:(PointLot[]?)null,
                Voiles:new HashSet<string>(StringComparer.Ordinal))).ToArray();
        var retenues=new List<Face>();
        foreach (var (id,point,contour,voiles) in reperes) {
            var face=faces.Where(f=>Dedans(point,f.Contour)).OrderBy(f=>AireSignee(f.Contour)).FirstOrDefault();
            if (face is null || !face.Bords.Any(b=>b.Ids.Any(i=>idsCages.Contains(i) || voiles.Contains(i))) ||
                (contour is not null && !CorrespondACage(face,contour))) {
                signalements.Add(new("SOL-CAGE",id,"Cage sans espace fermé par ses voiles : aucune trémie créée."));
                continue;
            }
            if (!retenues.Contains(face)) retenues.Add(face);
        }
        return retenues.Select(Decaler).Select(NettoyerFace).ToArray();
    }

    private static bool CorrespondACage(Face face, PointLot[] contour)
    {
        // Comparaison sur les axes, avant décalage au nu intérieur : une épaisseur entière
        // plus 5 cm absorbe l'écart entre le contour de fiche et les axes des voiles.
        var tolerance=face.Bords.Max(b=>b.Epaisseur)+.05;
        double DistanceAuBord(PointLot p, PointLot a, PointLot b) {
            var v=Soustraire(b,a); var longueurCarree=Produit(v,v);
            if (longueurCarree<=Epsilon*Epsilon) return Distance(p,a);
            var t=Math.Clamp(Produit(Soustraire(p,a),v)/longueurCarree,0,1);
            return Distance(p,Ajouter(a,Multiplier(v,t)));
        }
        if (!face.Contour.All(p=>Dedans(p,contour) ||
            Enumerable.Range(0,contour.Length-1).Any(i=>DistanceAuBord(p,contour[i],contour[i+1])<=tolerance+Epsilon)))
            return false;
        var perimetre=Enumerable.Range(0,contour.Length-1).Sum(i=>Distance(contour[i],contour[i+1]));
        // Marge d'une bande de largeur tolérance sur le périmètre, plus un disque
        // pour les coins : A + P*t + pi*t². Elle borne aussi les faces concaves.
        return Math.Abs(AireSignee(face.Contour))<=Math.Abs(AireSignee(contour))+
            perimetre*tolerance+Math.PI*tolerance*tolerance+Epsilon;
    }

    /// <summary>Centre de gravité s'il est dans le contour (loin des voiles), sinon un point juste à l'intérieur.</summary>
    private static PointLot Repere(PointLot[] contour)
    {
        var aire=AireSignee(contour);
        if (Math.Abs(aire)>Epsilon) {
            double x=0, y=0;
            for (var i=0;i<contour.Length-1;i++) {
                var c=Croix(contour[i],contour[i+1]);
                x+=(contour[i].X+contour[i+1].X)*c; y+=(contour[i].Y+contour[i+1].Y)*c;
            }
            var centre=new PointLot(x/(6*aire),y/(6*aire));
            if (Dedans(centre,contour)) return centre;
        }
        return Interieur(contour);
    }

    private static bool Fini(PointLot p) => double.IsFinite(p.X) && double.IsFinite(p.Y);
    private static PointLot Ajouter(PointLot a, PointLot b) => new(a.X+b.X,a.Y+b.Y);
    private static PointLot Soustraire(PointLot a, PointLot b) => new(a.X-b.X,a.Y-b.Y);
    private static PointLot Multiplier(PointLot a, double k) => new(a.X*k,a.Y*k);
    private static double Produit(PointLot a, PointLot b) => a.X*b.X+a.Y*b.Y;
    private static double Croix(PointLot a, PointLot b) => a.X*b.Y-a.Y*b.X;
    private static double Distance(PointLot a, PointLot b) => Math.Sqrt(Produit(Soustraire(a,b),Soustraire(a,b)));
    private static PointLot[] Fermer(IReadOnlyList<PointLot> p) => p.Count==0 ? [] : p[0]==p[^1] ? p.ToArray() : p.Append(p[0]).ToArray();
    public static double AireSignee(IReadOnlyList<PointLot> p)
    {
        double aire=0;
        for(var i=1;i<p.Count-1;i++) aire+=Croix(Soustraire(p[i],p[0]),Soustraire(p[i+1],p[0]));
        return aire/2;
    }
    private static bool Intersection(PointLot a, PointLot b, PointLot c, PointLot d, out double t, out double u)
    {
        var ab=Soustraire(b,a); var cd=Soustraire(d,c); var denom=Croix(ab,cd);
        t=u=0;
        if(Math.Abs(denom)<=Epsilon*Distance(a,b)*Distance(c,d)) return false;
        t=Croix(Soustraire(c,a),cd)/denom; u=Croix(Soustraire(c,a),ab)/denom;
        return true;
    }
    private static bool SurTrait(PointLot p, PointLot a, PointLot b)
    {
        var v=Soustraire(b,a); var l=Distance(a,b);
        if(l<=Epsilon) return Distance(p,a)<=Epsilon;
        var t=Produit(Soustraire(p,a),v)/(l*l);
        return t>=-Epsilon/l && t<=1+Epsilon/l && Math.Abs(Croix(v,Soustraire(p,a)))/l<=Epsilon;
    }
    private static Trait[] Prolonger(Trait[] source, double facteur)
    {
        var resultat=source.ToArray();
        for(var i=0;i<source.Length;i++) {
            PointLot Prolongement(PointLot extremite, PointLot oppose) {
                if(source.Where((_,j)=>j!=i).Any(s=>SurTrait(extremite,s.A,s.B))) return extremite;
                var choix=extremite; var distance=facteur*source[i].Epaisseur;
                foreach(var s in source.Where((_,j)=>j!=i)) {
                    if(!Intersection(oppose,extremite,s.A,s.B,out var t,out var u) || t<1 || u < -Epsilon || u>1+Epsilon) continue;
                    var p=Ajouter(oppose,Multiplier(Soustraire(extremite,oppose),t)); var ecart=Distance(extremite,p);
                    if(ecart<=distance+Epsilon) { choix=p; distance=ecart; }
                }
                if(choix!=extremite) return choix;
                // Angle ouvert : les deux voiles s'arrêtent avant le coin. Chacun est prolongé jusqu'au point
                // de rencontre de leurs axes si ce point est, pour chacun, au-delà de son extrémité libre et
                // dans la limite du facteur multiplié par son épaisseur. La règle reste symétrique.
                for(var j=0;j<source.Length;j++) {
                    if(j==i) continue;
                    var s=source[j];
                    foreach(var (bout,autre) in new[]{(s.A,s.B),(s.B,s.A)}) {
                        if(source.Where((_,k)=>k!=j).Any(o=>SurTrait(bout,o.A,o.B))) continue;
                        if(!Intersection(oppose,extremite,autre,bout,out var t,out var u) || t<1 || u<1) continue;
                        var p=Ajouter(oppose,Multiplier(Soustraire(extremite,oppose),t));
                        var ecart=Distance(extremite,p);
                        if(ecart<=distance+Epsilon && Distance(bout,p)<=facteur*s.Epaisseur+Epsilon) { choix=p; distance=ecart; }
                    }
                }
                return choix;
            }
            resultat[i]=source[i] with {A=Prolongement(source[i].A,source[i].B),B=Prolongement(source[i].B,source[i].A)};
        }
        return resultat;
    }
    private static Graphe Construire(Trait[] source, bool ajuster, double facteur = 1)
    {
        var traits=ajuster ? Prolonger(source, facteur) : source;
        var coupes=traits.Select(s=>new List<PointLot>{s.A,s.B}).ToArray();
        for(var i=0;i<traits.Length;i++) for(var j=i+1;j<traits.Length;j++) {
            var a=traits[i]; var b=traits[j];
            if(Intersection(a.A,a.B,b.A,b.B,out var t,out var u) && t>=-Epsilon && t<=1+Epsilon && u>=-Epsilon && u<=1+Epsilon) {
                var p=Ajouter(a.A,Multiplier(Soustraire(a.B,a.A),Math.Clamp(t,0,1)));
                coupes[i].Add(p); coupes[j].Add(p);
            }
            // Recouvrements colinéaires : leurs extrémités sont aussi des coupures.
            foreach(var p in new[]{a.A,a.B}) if(SurTrait(p,b.A,b.B)) coupes[j].Add(p);
            foreach(var p in new[]{b.A,b.B}) if(SurTrait(p,a.A,a.B)) coupes[i].Add(p);
        }
        var points=new List<PointLot>(); var rayons=new List<double>(); var aretes=new Dictionary<(int,int),Arete>();
        int Sommet(PointLot p, double rayon) {
            var meilleur=-1; var distance=double.PositiveInfinity;
            for(var i=0;i<points.Count;i++) {
                var d=Distance(points[i],p);
                if(d<=Math.Max(Epsilon,Math.Max(rayons[i],rayon)) && d<distance) { meilleur=i; distance=d; }
            }
            if(meilleur>=0) { rayons[meilleur]=Math.Max(rayons[meilleur],rayon); return meilleur; }
            points.Add(p); rayons.Add(rayon); return points.Count-1;
        }
        for(var i=0;i<traits.Length;i++) {
            var s=traits[i]; var v=Soustraire(s.B,s.A);
            var ids=coupes[i].OrderBy(p=>Produit(Soustraire(p,s.A),v)).Select(p=>Sommet(p,ajuster?s.Epaisseur/2:0)).ToArray();
            for(var j=0;j<ids.Length-1;j++) {
                var a=ids[j]; var b=ids[j+1]; if(a==b) continue;
                var cle=(Math.Min(a,b),Math.Max(a,b));
                if(aretes.TryGetValue(cle,out var existante)) aretes[cle]=existante with {
                    Epaisseur=Math.Max(existante.Epaisseur,s.Epaisseur), Ids=existante.Ids.Concat(s.Ids).Distinct(StringComparer.Ordinal).ToArray()};
                else aretes.Add(cle,new(a,b,s.Epaisseur,s.Ids));
            }
        }
        // Une fusion peut déplacer une arête : recouper les croisements résultants,
        // sans nouvelle tolérance ni prolongement, pour conserver un graphe planaire.
        if (ajuster) return Construire(aretes.Values.Select(e=>new Trait(points[e.A],points[e.B],e.Epaisseur,e.Ids)).ToArray(),false);
        return new(points.ToArray(),aretes.Values.ToArray());
    }
    private static ExtremiteLibreSol[] Extremites(Graphe g)
    {
        var adj=Adjacences(g);
        return Enumerable.Range(0,g.Points.Length).Where(i=>adj[i].Count==1)
            .SelectMany(i=>g.Aretes[adj[i][0]].Ids.Select(id=>new ExtremiteLibreSol(id,g.Points[i]))).ToArray();
    }
    private static List<int>[] Adjacences(Graphe g)
    {
        var adj=Enumerable.Range(0,g.Points.Length).Select(_=>new List<int>()).ToArray();
        for(var i=0;i<g.Aretes.Length;i++) { adj[g.Aretes[i].A].Add(i); adj[g.Aretes[i].B].Add(i); }
        return adj;
    }
    private static int Autre(Arete e, int sommet) => e.A==sommet?e.B:e.A;
    private static IEnumerable<Face> Faces(Graphe g)
    {
        var adj=Adjacences(g);
        // Éliminer les ponts pour parcourir les faces sans aller-retour le long des branches libres.
        var dates=new int[g.Points.Length]; var bas=new int[g.Points.Length]; var ponts=new HashSet<int>(); var date=0;
        void Visiter(int v,int parent) {
            dates[v]=bas[v]=++date;
            foreach(var e in adj[v]) {
                if(e==parent) continue;
                var w=Autre(g.Aretes[e],v);
                if(dates[w]==0) { Visiter(w,e); bas[v]=Math.Min(bas[v],bas[w]); if(bas[w]>dates[v]) ponts.Add(e); }
                else bas[v]=Math.Min(bas[v],dates[w]);
            }
        }
        for(var i=0;i<dates.Length;i++) if(dates[i]==0) Visiter(i,-1);
        for(var i=0;i<adj.Length;i++) {
            var v=i; adj[i]=adj[i].Where(e=>!ponts.Contains(e)).OrderBy(e=> {
                var p=Soustraire(g.Points[Autre(g.Aretes[e],v)],g.Points[v]); return Math.Atan2(p.Y,p.X);
            }).ToList();
        }
        var vus=new HashSet<(int,int)>();
        for(var i=0;i<g.Aretes.Length;i++) foreach(var depart in new[]{g.Aretes[i].A,g.Aretes[i].B}) {
            if(ponts.Contains(i) || vus.Contains((i,depart))) continue;
            var points=new List<PointLot>(); var bords=new List<Trait>(); var e=i; var v=depart;
            do {
                if(!vus.Add((e,v))) throw new ArgumentException("Réseau de voiles non planaire après fusion.");
                var arete=g.Aretes[e]; var w=Autre(arete,v);
                points.Add(g.Points[v]); bords.Add(new(g.Points[v],g.Points[w],arete.Epaisseur,arete.Ids));
                var index=adj[w].IndexOf(e); e=adj[w][(index+adj[w].Count-1)%adj[w].Count]; v=w;
            } while(e!=i || v!=depart);
            var boucle=Fermer(points);
            if(AireSignee(boucle)>Epsilon) yield return new(boucle,bords.ToArray());
        }
    }
    private static Face[] FusionnerFaces(Graphe g, HashSet<string> idsInterieurs)
    {
        var faces=Faces(g).ToArray();
        var cotesBornes=faces.SelectMany(f=>f.Bords).Select(b=>(b.A,b.B)).ToHashSet();
        bool SeparatriceInterieure(Arete e) {
            if(!e.Ids.All(idsInterieurs.Contains)) return false;
            var a=g.Points[e.A]; var b=g.Points[e.B];
            if(cotesBornes.Contains((a,b)) && cotesBornes.Contains((b,a))) return true;
            // Un anneau disjoint dans une face a aussi deux côtés bornés : le parcours
            // des cycles ne représente pas explicitement le trou de la face qui l'entoure.
            var milieu=Multiplier(Ajouter(a,b),.5);
            return faces.Any(f=>!f.Bords.Any(t=>(t.A==a && t.B==b) || (t.A==b && t.B==a)) &&
                Dedans(milieu,f.Contour));
        }
        // Retirer uniquement ces séparations conserve la planarité et les épaisseurs/IDs
        // des vrais bords. Faces élimine déjà les branches libres avant son parcours.
        var bords=g.Aretes.Where(e=>!SeparatriceInterieure(e)).ToArray();
        return bords.Length==g.Aretes.Length ? faces : Faces(g with { Aretes=bords }).ToArray();
    }
    private static Face Decaler(Face face)
    {
        Trait Decale(Trait t) {
            var v=Soustraire(t.B,t.A); var n=Multiplier(new(-v.Y,v.X),t.Epaisseur/(2*Distance(t.A,t.B)));
            return t with {A=Ajouter(t.A,n),B=Ajouter(t.B,n),Epaisseur=0};
        }
        var lignes=face.Bords.Select(Decale).ToArray(); var points=new List<PointLot>(); var idsSuivants=new List<string[]>();
        for(var i=0;i<lignes.Length;i++) {
            var avant=lignes[(i+lignes.Length-1)%lignes.Length]; var apres=lignes[i];
            if(Intersection(avant.A,avant.B,apres.A,apres.B,out var t,out _)) {
                points.Add(Ajouter(avant.A,Multiplier(Soustraire(avant.B,avant.A),t))); idsSuivants.Add(apres.Ids);
            } else {
                // Droites parallèles voisines d'épaisseurs différentes : ressaut sur la perpendiculaire commune.
                points.Add(avant.B); idsSuivants.Add(apres.Ids);
                if(Distance(avant.B,apres.A)>Epsilon) { points.Add(apres.A); idsSuivants.Add(apres.Ids); }
            }
        }
        // Retirer les sommets confondus (ressaut nul) ; le bord qui suit reste celui du sommet gardé.
        for(var i=points.Count-1;i>0;i--) if(Distance(points[i],points[i-1])<=Epsilon) { points.RemoveAt(i); idsSuivants.RemoveAt(i-1); }
        var contour=Fermer(points);
        if(AireSignee(contour)<=Epsilon) throw new ArgumentException("Contour au nu intérieur dégénéré : " + string.Join(", ",face.Bords.SelectMany(b=>b.Ids).Distinct()));
        ValidationLot.Contours(contour,[]);
        return new(contour,Enumerable.Range(0,points.Count).Select(i=>new Trait(contour[i],contour[i+1],0,idsSuivants[i])).ToArray());
    }
    private static IEnumerable<Trait> Bords(PointLot[] p,string[] ids) =>
        Enumerable.Range(0,p.Length-1).Select(i=>new Trait(p[i],p[i+1],0,ids));
    private static bool Dedans(PointLot p,IReadOnlyList<PointLot> contour)
    {
        var dedans=false;
        for(var i=0;i<contour.Count-1;i++) {
            var a=contour[i]; var b=contour[i+1];
            if((a.Y>p.Y)!=(b.Y>p.Y) && p.X<(b.X-a.X)*(p.Y-a.Y)/(b.Y-a.Y)+a.X) dedans=!dedans;
        }
        return dedans;
    }
    private static PointLot Interieur(PointLot[] contour, PointLot[][]? exclusions=null)
    {
        for(var i=0;i<contour.Length-1;i++) {
            var a=contour[i]; var b=contour[i+1]; var v=Soustraire(b,a); var l=Distance(a,b);
            var milieu=Multiplier(Ajouter(a,b),.5);
            for(var ecart=Math.Min(l/4,.01);ecart>Epsilon;ecart/=10) {
                var p=Ajouter(milieu,Multiplier(new(-v.Y,v.X),ecart/l));
                if(Dedans(p,contour) && !(exclusions??[]).Any(t=>Dedans(p,t))) return p;
            }
        }
        throw new ArgumentException("Point intérieur de face introuvable.");
    }
    private static double Largeur(PointLot[] p)
    {
        // Largeur minimale entre deux droites d'appui parallèles (invariante par rotation).
        var largeur=double.PositiveInfinity;
        for(var i=0;i<p.Length-1;i++) {
            var v=Soustraire(p[i+1],p[i]); var l=Distance(p[i],p[i+1]);
            if(l<=Epsilon) continue;
            var projections=p.Select(q=>Croix(v,Soustraire(q,p[i]))/l).ToArray();
            largeur=Math.Min(largeur,projections.Max()-projections.Min());
        }
        return largeur;
    }
}
