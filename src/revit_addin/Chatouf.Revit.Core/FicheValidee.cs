using System.Security.Cryptography;
using System.Text.Json;

namespace Chatouf.Revit.Core;

public sealed record SolFiche(string Lot, string Niveau, string Type, double DecalageM);

public sealed class FicheValidee
{
    private readonly JsonElement contenu;
    public string Nom { get; }
    public string Empreinte { get; }
    private FicheValidee(JsonElement contenu, string nom, string empreinte)
    { this.contenu = contenu; Nom = nom; Empreinte = empreinte; }
    public static FicheValidee Lire(string dossier, string nom, string empreinte)
    {
        ValidationLot.NomFiche(nom);
        var octets = File.ReadAllBytes(Path.Combine(dossier, nom + ".json"));
        var hash = Convert.ToHexString(SHA256.HashData(octets));
        if (!string.Equals(hash, empreinte, StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("fiche modifiée ou empreinte inexacte");
        using var json = JsonDocument.Parse(octets);
        var c = json.RootElement;
        VerifierDoublons(c);
        if (c.GetProperty("version_fiche").GetInt32() != 2 || ValidationLot.Chaine(c,"statut") != "validee")
            throw new ArgumentException("Fiche validée version 2 requise.");
        if (ValidationLot.Chaine(c,"nom") != nom) throw new ArgumentException("Nom de fiche incohérent.");
        var f = new FicheValidee(c.Clone(), nom, hash.ToLowerInvariant());
        foreach (var lot in new[]{"voiles-essai","voiles-reste","joints","cages"}) f.Lot(lot);
        return f;
    }
    private static void VerifierDoublons(JsonElement c)
    {
        if (c.ValueKind == JsonValueKind.Object) {
            var noms = new HashSet<string>(StringComparer.Ordinal);
            foreach (var p in c.EnumerateObject()) {
                if (!noms.Add(p.Name)) throw new ArgumentException("Clé dupliquée : " + p.Name);
                VerifierDoublons(p.Value);
            }
        } else if (c.ValueKind == JsonValueKind.Array) foreach (var v in c.EnumerateArray()) VerifierDoublons(v);
    }
    public static void VerifierLot(string lot)
    {
        if (lot.StartsWith("sols-", StringComparison.Ordinal) && lot.Length>5) {
            ValidationLot.NomFiche(lot[5..]); return;
        }
        if (lot is not ("voiles-essai" or "voiles-reste" or "joints" or "cages")) throw new ArgumentException("Lot inconnu : " + lot);
    }
    public string[] Identifiants(string lot)
    {
        VerifierLot(lot);
        if (lot.StartsWith("sols-",StringComparison.Ordinal)) throw new ArgumentException("Ce lot contient des sols, pas des voiles : " + lot);
        return contenu.GetProperty("lots").GetProperty(lot).EnumerateArray().Select(i => i.GetString() ?? throw new ArgumentException("Identifiant absent.")).ToArray();
    }
    public VoileLot[] Lot(string lot)
    {
        var ids = Identifiants(lot);
        var murs = contenu.GetProperty("voiles").EnumerateArray().ToDictionary(w => ValidationLot.Chaine(w,"id"));
        if (ids.Distinct().Count()!=ids.Length || murs.Values.Count(w=>ValidationLot.Chaine(w,"lot")==lot)!=ids.Length)
            throw new ArgumentException("Affectations de lot incohérentes.");
        var niveaux=contenu.GetProperty("niveaux");
        var bas=ValidationLot.Chaine(niveaux,"bas"); var haut=ValidationLot.Chaine(niveaux,"haut");
        return ids.Select(id => {
            if (!murs.TryGetValue(id,out var w) || ValidationLot.Chaine(w,"lot")!=lot) throw new ArgumentException("Voile absent ou affecté à un autre lot : " + id);
            ValidationLot.Objet(w,"id","classement","debut","fin","epaisseur","type","decalage_bas_m","lot");
            var classe=ValidationLot.Chaine(w,"classement");
            if (!(lot=="cages" ? classe=="cage" : lot=="joints" ? classe=="joint" : classe is "exterieur" or "interieur")) throw new ArgumentException("Classe incompatible : " + id);
            var dalle=classe=="interieur" ? ValidationLot.Nombre(contenu,"dalle_superieure_m") : 0;
            if (dalle<0 || ValidationLot.Nombre(w,"epaisseur")<=0) throw new ArgumentException("Épaisseur invalide.");
            var a=Point(w.GetProperty("debut")); var b=Point(w.GetProperty("fin"));
            if (Math.Sqrt(Math.Pow(a.X-b.X,2)+Math.Pow(a.Y-b.Y,2))<.30) throw new ArgumentException("Voile trop court : "+id);
            return new VoileLot(ValidationLot.Chaine(w,"type"),bas,haut,-dalle,a,b,true,ValidationLot.Nombre(w,"decalage_bas_m"));
        }).ToArray();
    }
    private static PointLot Point(JsonElement p)
    {
        if (p.ValueKind!=JsonValueKind.Array || p.GetArrayLength()!=2 || !p[0].TryGetDouble(out var x) || !p[1].TryGetDouble(out var y) || !double.IsFinite(x) || !double.IsFinite(y)) throw new ArgumentException("Point invalide.");
        return new(x,y);
    }
    public SolFiche Sol(string lot)
    {
        VerifierLot(lot);
        if (!contenu.TryGetProperty("sols",out var sols) || sols.ValueKind!=JsonValueKind.Array)
            throw new ArgumentException("Lots de sols absents de la fiche.");
        var choix=sols.EnumerateArray().Where(element=>ValidationLot.Chaine(element,"lot")==lot).ToArray();
        if (choix.Length!=1) throw new ArgumentException("Lot de sols absent ou dupliqué dans la fiche : "+lot);
        var s=choix[0];
        return new(lot,ValidationLot.Chaine(s,"niveau"),ValidationLot.Chaine(s,"type"),ValidationLot.Nombre(s,"decalage_m"));
    }
    public ZoneSol[] ZonesPourSol(string lot)
    {
        var sol=Sol(lot);
        if (sol.Niveau!=ValidationLot.Chaine(contenu.GetProperty("niveaux"),"bas")) return [];
        if (!contenu.TryGetProperty("zones",out var zones)) return [];
        return zones.EnumerateArray().Select(z=>new ZoneSol(ValidationLot.Chaine(z,"id"),
            z.GetProperty("contour").EnumerateArray().Select(Point).ToArray(),ValidationLot.Nombre(z,"decalage_m"))).ToArray();
    }
    /// <summary>Cages confirmées de la fiche : leur contour repère l'espace de la trémie (D-063).</summary>
    public CageSol[] CagesPourSol()
    {
        if (!contenu.TryGetProperty("cages",out var cages) || cages.ValueKind!=JsonValueKind.Array) return [];
        return cages.EnumerateArray().Select(c=>new CageSol(ValidationLot.Chaine(c,"id"),
            c.GetProperty("contour").EnumerateArray().Select(Point).ToArray(),
            c.TryGetProperty("voiles",out var v) && v.ValueKind==JsonValueKind.Array
                ? v.EnumerateArray().Select(x=>x.GetString() ?? throw new ArgumentException("Voile de cage invalide.")).ToArray()
                : null)).ToArray();
    }
    /// <summary>Lignes des joints confirmés de la fiche (D-072) : tracé et plus grande épaisseur de leurs voiles.</summary>
    public JointSol[] JointsPourSol()
    {
        if (!contenu.TryGetProperty("joints",out var joints) || joints.ValueKind!=JsonValueKind.Array) return [];
        return joints.EnumerateArray().Select(j=> {
            var id=ValidationLot.Chaine(j,"id");
            var trace=j.GetProperty("trace");
            if (trace.ValueKind!=JsonValueKind.Array || trace.GetArrayLength()!=2) throw new ArgumentException("Tracé de joint invalide : "+id);
            var voiles=j.GetProperty("voiles").EnumerateArray()
                .Select(x=>x.GetString() ?? throw new ArgumentException("Voile de joint invalide : "+id)).ToArray();
            if (voiles.Length==0) throw new ArgumentException("Joint sans voile : "+id);
            return new JointSol(id,Point(trace[0]),Point(trace[1]),voiles.Max(EpaisseurVoile),voiles);
        }).ToArray();
    }
    public string ClasseVoile(string id) => ValidationLot.Chaine(contenu.GetProperty("voiles").EnumerateArray()
        .Single(v=>ValidationLot.Chaine(v,"id")==id),"classement");
    public double EpaisseurVoile(string id) => ValidationLot.Nombre(contenu.GetProperty("voiles").EnumerateArray()
        .Single(v=>ValidationLot.Chaine(v,"id")==id),"epaisseur");

    public TraceLot[] AutoriserSols(string lot, string document, Func<string,TraceLot?> lire)
    {
        Sol(lot); // La fiche doit désigner explicitement le lot demandé.
        var requis=new List<string>{"voiles-essai","voiles-reste","joints"};
        if (Identifiants("cages").Length>0) requis.Add("cages");
        return requis.Select(nom=> {
            var trace=lire(nom) ?? throw new ArgumentException("EF-11 : trace du lot "+nom+" absente.");
            VerifierPrerequisSol(nom,trace,document,Nom,Empreinte);
            var attendus=Identifiants(nom).ToHashSet(StringComparer.Ordinal);
            if (trace.Elements.Length!=attendus.Count || trace.Elements.Any(e=>e.IdFiche is null || !attendus.Remove(e.IdFiche)))
                throw new ArgumentException("EF-11 : éléments de la trace incohérents pour "+nom+".");
            return trace;
        }).ToArray();
    }
    public static void VerifierPrerequisSol(string lot, TraceLot? trace, string document, string fiche, string empreinte)
    {
        if (trace?.Etat!="cree" || trace.DernierControle is null || trace.DernierControle.NbErreur!=0 ||
            !string.Equals(trace.CheminDocument,document,StringComparison.OrdinalIgnoreCase) ||
            !string.Equals(trace.Empreinte,empreinte,StringComparison.OrdinalIgnoreCase) || trace.Fiche!=fiche || trace.Lot!=lot)
            throw new ArgumentException("EF-11 : "+lot+" doit être créé et contrôlé sans erreur sur le même document et la même empreinte.");
    }
    public static void AutoriserSuite(string lot, TraceLot? essai)
    {
        VerifierLot(lot);
        if (lot.StartsWith("sols-",StringComparison.Ordinal)) throw new ArgumentException("EF-11 : les sols exigent le contrôle de tous les lots de voiles.");
        if (lot!="voiles-essai" && (essai?.Etat!="cree" || essai.DernierControle is null || essai.DernierControle.NbErreur!=0))
            throw new ArgumentException("EF-11 : voiles-essai doit être créé et contrôlé sans erreur.");
    }
}
