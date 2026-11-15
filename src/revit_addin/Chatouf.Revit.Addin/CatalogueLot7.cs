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
        }, required=new[]{"fiche","empreinte","lot"}, additionalProperties=false }), false, false),
        new("promouvoir_types",
        "Après accord de l'utilisateur seulement. Relance le contrôle de tous les lots de la fiche dans ce document, refuse s'il reste une erreur sans motif_ecarts_acceptes, puis remet le type de la fiche aux éléments créés dans le type de travail AI_ et supprime les types AI_ devenus inutilisés. Un élément changé de type à la main est signalé et laissé tel quel.",
        JsonSerializer.SerializeToElement(new { type="object", properties=new {
            fiche=new { type="string", pattern="^[A-Za-z0-9_-]{1,64}$" },
            empreinte=new { type="string", pattern="^[A-Fa-f0-9]{64}$" },
            motif_ecarts_acceptes=new { type="string", minLength=1, maxLength=TypesAi.MotifMax }
        }, required=new[]{"fiche","empreinte"}, additionalProperties=false }), false, true),
        new("lire_elements",
        "Lecture seule. Liste les murs droits et les sols horizontaux du document actif, en mètres dans le repère interne du projet, arrondis au dixième de millimètre, triés par identifiant et paginés (suivant). Sert à comparer une maquette à la référence ; ne juge pas la conformité.",
        JsonSerializer.SerializeToElement(new { type="object", properties=new {
            categorie=new { type="string", @enum=new[]{"murs","sols","tous"} },
            limite=new { type="integer", minimum=1, maximum=Comparaison.LimiteMax },
            apres=new { type="integer", minimum=0 }
        }, additionalProperties=false }), true, false)];
}
#endif
