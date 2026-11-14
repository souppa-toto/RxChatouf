#if ECRITURE
using Chatouf.Revit.Core;
using System.Text.Json;
namespace Chatouf.Revit.Addin;
internal static class CatalogueLot7
{
    public static IReadOnlyList<DefinitionOutil> Outils { get; } = [new("creer_lot",
        "Crée les voiles d'un lot depuis une fiche validée et son empreinte SHA-256.",
        JsonSerializer.SerializeToElement(new { type="object", properties=new {
            fiche=new { type="string", pattern="^[A-Za-z0-9_-]{1,64}$" },
            empreinte=new { type="string", pattern="^[A-Fa-f0-9]{64}$" },
            lot=new { type="string", @enum=new[]{"voiles-essai","voiles-reste","joints","cages"} }
        }, required=new[]{"fiche","empreinte","lot"}, additionalProperties=false }), false, false)];
}
#endif
