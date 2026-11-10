using System.Text.Json;

namespace Chatouf.Revit.Core;

public sealed record DefinitionOutil(string Nom, string Description, JsonElement SchemaEntree, bool LectureSeule, bool Destructif);
public sealed record AppelOutil(string Nom, JsonElement Arguments);
public interface ITraiteurOutils
{
    ResultatLecture Executer(AppelOutil appel);
}
