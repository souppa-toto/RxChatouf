using System.Text.Encodings.Web;
using System.Text.Json;

namespace Chatouf.Revit.Core;

public static class JsonContexte
{
    // Ce JSON est transporté comme données MCP et n'est jamais inséré dans du HTML.
    public static JsonSerializerOptions Options { get; } = new()
    {
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping
    };
}
