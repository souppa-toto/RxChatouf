#if DIAGNOSTIC
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace Chatouf.Revit.Addin;

/// <summary>Diagnostic temporaire, appelé uniquement sur le fil Revit.</summary>
internal static class DiagnosticSols
{
    private const int Limite = 500;

    internal static object Lire(UIApplication application, Document document) => new
    {
        documents = Bloc(() => Liste(application.Application.Documents.Cast<Document>(), d => new
        {
            titre = d.Title, chemin = d.PathName, actif = d.Equals(document),
            lie = d.IsLinked, famille = d.IsFamilyDocument, modifie = d.IsModified,
            workshared = d.IsWorkshared
        })),
        methodes = Bloc(() => new
        {
            of_class_floor_type = Bloc(() => Collecter(document, c => c.OfClass(typeof(FloorType)))),
            categorie_sols = Bloc(() => Collecter(document, c => c.OfCategory(BuiltInCategory.OST_Floors).WhereElementIsElementType())),
            categorie_fondations = Bloc(() => Collecter(document, c => c.OfCategory(BuiltInCategory.OST_StructuralFoundation).WhereElementIsElementType()))
        }),
        recherche_noms = Bloc(() => Rechercher(document, false)),
        couches = Bloc(() => Rechercher(document, true))
    };

    private static object Bloc(Func<object> lire)
    {
        try { return lire(); }
        catch (Exception e) { return new { erreur = $"{e.GetType().FullName} : {e.Message}" }; }
    }

    // Compte tous les résultats mais ne matérialise que les 500 premiers.
    private static object Liste<T>(IEnumerable<T> source, Func<T, object> lire)
    {
        var elements = new List<object>();
        var nombre = 0;
        foreach (var element in source)
        {
            nombre++;
            if (elements.Count < Limite) elements.Add(lire(element));
        }
        var resultat = new Dictionary<string, object> { ["nombre"] = nombre, ["elements"] = elements };
        if (nombre > Limite) resultat["tronque"] = true;
        return resultat;
    }

    private static Dictionary<string, object?> Decrire(Element element) => new()
    {
        ["id"] = element.Id.Value, ["nom"] = element.Name,
        ["classe"] = element.GetType().Name, ["famille"] = (element as ElementType)?.FamilyName ?? "",
        ["categorie"] = element.Category?.Name ?? ""
    };

    private static object Collecter(Document document, Func<FilteredElementCollector, FilteredElementCollector> filtrer)
    {
        using var collecteur = new FilteredElementCollector(document);
        return Liste(filtrer(collecteur), e => Decrire(e));
    }

    private static object Rechercher(Document document, bool couches)
    {
        using var collecteur = new FilteredElementCollector(document);
        var types = collecteur.WhereElementIsElementType().Where(e =>
            e.Name.Contains("DALLE_BA_23", StringComparison.OrdinalIgnoreCase) ||
            e.Name.Contains("DALLE_DAP", StringComparison.OrdinalIgnoreCase));
        if (couches) return Liste(types.OfType<HostObjAttributes>(), t => Bloc(() => Couches(document, t)));
        return Liste(types, e =>
        {
            var resultat = Decrire(e);
            foreach (var parametre in new[] { BuiltInParameter.ALL_MODEL_TYPE_NAME, BuiltInParameter.SYMBOL_NAME_PARAM })
            {
                var valeur = e.get_Parameter(parametre);
                if (valeur is not null) resultat[parametre.ToString()] = valeur.AsString();
            }
            return resultat;
        });
    }

    private static double Metres(double valeur) => UnitUtils.ConvertFromInternalUnits(valeur, UnitTypeId.Meters);

    private static object Couches(Document document, HostObjAttributes type)
    {
        using var structure = type.GetCompoundStructure();
        var resultat = new Dictionary<string, object>
        {
            ["id"] = type.Id.Value, ["nom"] = type.Name, ["structure_nulle"] = structure is null
        };
        if (structure is null) return resultat;
        var couches = structure.GetLayers();
        resultat["nb_couches_getlayers"] = couches.Count;
        resultat["LayerCount"] = structure.LayerCount;
        resultat["largeur_totale_m"] = Metres(structure.GetWidth());
        resultat["premiere_couche_noyau"] = structure.GetFirstCoreLayerIndex();
        resultat["derniere_couche_noyau"] = structure.GetLastCoreLayerIndex();
        resultat["IsVerticallyCompound"] = structure.IsVerticallyCompound;
        resultat["VariableLayerIndex"] = structure.VariableLayerIndex;
        resultat["StructuralMaterialIndex"] = structure.StructuralMaterialIndex;
        resultat["getlayers"] = Liste(couches.Select((c, index) => (c, index)), x => new
        {
            index = x.index, fonction = x.c.Function.ToString(), epaisseur_m = Metres(x.c.Width),
            materiau_id = x.c.MaterialId.Value, materiau = document.GetElement(x.c.MaterialId)?.Name ?? "",
            layer_id = x.c.LayerId
        });
        resultat["par_index"] = Liste(Enumerable.Range(0, structure.LayerCount), index => new
        {
            index, fonction = structure.GetLayerFunction(index).ToString(),
            epaisseur_m = Metres(structure.GetLayerWidth(index)), materiau_id = structure.GetMaterialId(index).Value
        });
        return resultat;
    }
}
#endif
