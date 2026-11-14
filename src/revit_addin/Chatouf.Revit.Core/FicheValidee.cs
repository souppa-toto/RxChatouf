using System.Security.Cryptography;
using System.Text.Json;

namespace Chatouf.Revit.Core;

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
        if (lot.StartsWith("sols-", StringComparison.Ordinal)) throw new ArgumentException("lot de sols : disponible à la tâche 4");
        if (lot is not ("voiles-essai" or "voiles-reste" or "joints" or "cages")) throw new ArgumentException("Lot inconnu : " + lot);
    }
    public string[] Identifiants(string lot)
    {
        VerifierLot(lot);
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
    public static void AutoriserSuite(string lot, TraceLot? essai)
    {
        VerifierLot(lot);
        if (lot!="voiles-essai" && (essai?.Etat!="cree" || essai.DernierControle is null || essai.DernierControle.NbErreur!=0))
            throw new ArgumentException("EF-11 : voiles-essai doit être créé et contrôlé sans erreur.");
    }
}
