#if ECRITURE
using Chatouf.Revit.Core;
using System.Text.Json;
namespace Chatouf.Revit.Addin;
internal static class CatalogueLot5
{
    private static readonly JsonElement Schema = JsonSerializer.SerializeToElement(new {
        type = "object", properties = new { id_lot = new { type = "string", pattern = "^[A-Za-z0-9_-]{1,64}$" } },
        required = new[] { "id_lot" }, additionalProperties = false });
    public static IReadOnlyList<DefinitionOutil> Outils { get; } = new DefinitionOutil[] {
        new("controler_lot", "Charger d'abord le skill bim-voiles ou bim-sols du coffre BIM si ce n'est pas fait. Contrôle le lot actuel sans modifier le document.", Schema, true, false),
        new("creer_vue_controle", "Charger d'abord le skill bim-voiles ou bim-sols du coffre BIM si ce n'est pas fait. Recrée la vue 3D de contrôle du lot dans un document autorisé par documents_ecriture.", Schema, false, false)
    };
}
#endif
