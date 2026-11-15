#if ECRITURE
using Chatouf.Revit.Core;
using System.Text.Json;
namespace Chatouf.Revit.Addin;
internal static class CatalogueLot7
{
    public static IReadOnlyList<DefinitionOutil> Outils { get; } = [new("creer_lot",
        "Charger d'abord le skill bim-voiles ou bim-sols du coffre BIM si ce n'est pas fait. Crée un lot de voiles ou de sols depuis une fiche validée et son empreinte SHA-256, dans un document autorisé par documents_ecriture. Les sols sont calculés depuis les voiles posés et contrôlés sans erreur (EF-11). Un lot déjà connu est vérifié par UniqueId, jamais recréé.",
        JsonSerializer.SerializeToElement(new { type="object", properties=new {
            fiche=new { type="string", pattern="^[A-Za-z0-9_-]{1,64}$" },
            empreinte=new { type="string", pattern="^[A-Fa-f0-9]{64}$" },
            lot=new { type="string", pattern="^(voiles-essai|voiles-reste|joints|cages|sols-[A-Za-z0-9_-]{1,64})$" }
        }, required=new[]{"fiche","empreinte","lot"}, additionalProperties=false }), false, false)];
}
#endif
