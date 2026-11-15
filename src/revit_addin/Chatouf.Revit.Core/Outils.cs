using System.Text.Json;

namespace Chatouf.Revit.Core;
public static class Outils
{
    public static bool EstLot7(string nom) => nom is "creer_lot" or "promouvoir_types" or "lire_elements";
    public static bool EstLot5(string nom) => nom is "controler_lot" or "creer_vue_controle";
}

public sealed record DefinitionOutil(string Nom, string Description, JsonElement SchemaEntree, bool LectureSeule, bool Destructif);
public sealed record AppelOutil(string Nom, JsonElement Arguments);
public interface ITraiteurOutils
{
    ResultatLecture Executer(AppelOutil appel);
}
