#if ECRITURE
using Autodesk.Revit.DB;
using Chatouf.Revit.Core;
using System.Globalization;

namespace Chatouf.Revit.Addin;

internal static class RelevesLot4
{
    public static double Metres(double valeur) => UnitUtils.ConvertFromInternalUnits(valeur, UnitTypeId.Meters);
    public static double Interne(double valeur) => UnitUtils.ConvertToInternalUnits(valeur, UnitTypeId.Meters);
    public static Parameter Parametre(Element element, BuiltInParameter nom) => element.get_Parameter(nom)
        ?? throw new InvalidOperationException($"Paramètre requis indisponible : {nom}.");
    private static string Identifiant(ElementId id) => id.Value.ToString(CultureInfo.InvariantCulture);
    private static PointReleve Point(XYZ p) => new(Metres(p.X), Metres(p.Y), Metres(p.Z));

    public static ReleveElement Lire(Document doc, Element element, string[] avertissements)
    {
        var valeurs = new Dictionary<string, string>
        {
            ["type_id"] = Identifiant(element.GetTypeId()),
            ["epingle"] = element.Pinned.ToString(),
            ["groupe_id"] = Identifiant(element.GroupId)
        };
        var mesures = new Dictionary<string, double>();
        foreach (Parameter parametre in element.Parameters)
        {
            if (parametre.IsReadOnly) continue;
            var cle = "param_" + Identifiant(parametre.Id);
            try
            {
                valeurs[cle] = !parametre.HasValue ? "" : parametre.StorageType switch
                {
                    StorageType.String => parametre.AsString() ?? "",
                    StorageType.Integer => parametre.AsInteger().ToString(CultureInfo.InvariantCulture),
                    StorageType.ElementId => Identifiant(parametre.AsElementId()),
                    StorageType.Double => Math.Round(parametre.AsDouble(), 6).ToString("F6", CultureInfo.InvariantCulture),
                    _ => ""
                };
            }
            catch { valeurs[cle] = "illisible"; }
        }
        PointReleve[][] boucles;
        MurRaccorde[][]? raccords = null;
        void Niveau(string cle, ElementId id)
        {
            if (doc.GetElement(id) is not Level niveau) throw new InvalidOperationException("Niveau du relevé introuvable.");
            valeurs[cle] = niveau.Name; valeurs[cle + "_id"] = Identifiant(id);
            mesures[cle + "_altitude_m"] = Metres(niveau.ProjectElevation);
        }
        void Mesure(string cle, BuiltInParameter p) => mesures[cle] = Metres(Parametre(element, p).AsDouble());
        void Entier(string cle, BuiltInParameter p) => valeurs[cle] = Parametre(element, p).AsInteger().ToString(CultureInfo.InvariantCulture);
        if (element is Wall mur)
        {
            Niveau("niveau_bas", Parametre(mur, BuiltInParameter.WALL_BASE_CONSTRAINT).AsElementId());
            var haut = Parametre(mur, BuiltInParameter.WALL_HEIGHT_TYPE).AsElementId();
            valeurs["type_hauteur_id"] = Identifiant(haut);
            valeurs["type_hauteur"] = haut == ElementId.InvalidElementId ? "sans_contrainte" : "niveau";
            if (haut != ElementId.InvalidElementId) Niveau("niveau_haut", haut);
            Mesure("decalage_bas_m", BuiltInParameter.WALL_BASE_OFFSET);
            Mesure("decalage_haut_m", BuiltInParameter.WALL_TOP_OFFSET);
            Mesure("hauteur_m", BuiltInParameter.WALL_USER_HEIGHT_PARAM);
            Entier("structurel", BuiltInParameter.WALL_STRUCTURAL_SIGNIFICANT);
            Entier("attache_haut", BuiltInParameter.WALL_TOP_IS_ATTACHED);
            Entier("attache_bas", BuiltInParameter.WALL_BOTTOM_IS_ATTACHED);
            valeurs["inverse"] = mur.Flipped.ToString();
            if (mur.Location is not LocationCurve position || position.Curve is not Line ligne)
                throw new InvalidOperationException("La courbe du voile n'est plus un segment droit.");
            boucles = [[Point(ligne.GetEndPoint(0)), Point(ligne.GetEndPoint(1))]];
            raccords = Enumerable.Range(0, 2).Select(extremite => position.get_ElementsAtJoin(extremite)
                .Cast<Element>().OfType<Wall>().Where(voisin => voisin.Id != mur.Id)
                .Select(voisin => new MurRaccorde(voisin.Id.Value, Metres(voisin.Width))).ToArray()).ToArray();
        }
        else if (element is Floor sol)
        {
            Niveau("niveau", sol.LevelId);
            Mesure("decalage_m", BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM);
            Entier("structurel", BuiltInParameter.FLOOR_PARAM_IS_STRUCTURAL);
            mesures["surface_m2"] = UnitUtils.ConvertFromInternalUnits(Parametre(sol, BuiltInParameter.HOST_AREA_COMPUTED).AsDouble(), UnitTypeId.SquareMeters);
            // Signature vérifiée dans le paquet. Disponibilité et ordre des boucles à essayer dans Revit.
            if (doc.GetElement(sol.SketchId) is not Sketch sketch) throw new InvalidOperationException("Sketch du sol indisponible.");
            var profils = new List<PointReleve[]>();
            foreach (CurveArray boucle in sketch.Profile)
            {
                var points = new List<PointReleve>();
                foreach (Curve courbe in boucle)
                {
                    if (courbe is not Line) throw new InvalidOperationException("Le profil du sol contient une courbe non droite.");
                    // Conserver chaque extrémité permet aussi de détecter un profil discontinu.
                    points.Add(Point(courbe.GetEndPoint(0))); points.Add(Point(courbe.GetEndPoint(1)));
                }
                profils.Add(points.ToArray());
            }
            boucles = profils.ToArray();
            if (boucles.Length == 0) throw new InvalidOperationException("Profil du sol vide.");
        }
        else throw new InvalidOperationException("Catégorie d'élément du lot inattendue.");
        return new(element.Id.Value, element.UniqueId, element.Category?.Name ?? "",
            doc.GetElement(element.GetTypeId())?.Name ?? "", valeurs, mesures, boucles, avertissements, Raccords: raccords);
    }
}
#endif
