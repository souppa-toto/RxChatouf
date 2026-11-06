using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;

namespace Chatouf.Revit.Core;

public static class Jeton
{
    public static string ChargerOuCreer(string dossier)
    {
        var repertoire = new DirectoryInfo(dossier);
        if (repertoire.Exists && repertoire.Attributes.HasFlag(FileAttributes.ReparsePoint))
            throw new IOException("Le dossier du jeton ne doit pas être un lien.");

        var fichier = new FileInfo(Path.Combine(dossier, "jeton.txt"));
        if (fichier.Exists && fichier.Attributes.HasFlag(FileAttributes.ReparsePoint))
            throw new IOException("Le fichier du jeton ne doit pas être un lien.");
        // Un fichier existant illisible ou vide doit arrêter le démarrage, même
        // si le compte possède le droit de réparer sa liste de permissions.
        var existant = fichier.Exists ? LireValide(fichier) : null;

        if (OperatingSystem.IsWindows())
        {
            var identite = WindowsIdentity.GetCurrent();
            using (identite)
            {
                var sid = identite.User ?? throw new IOException("Compte Windows introuvable.");
                var droits = new DirectorySecurity();
                droits.SetAccessRuleProtection(true, false);
                droits.SetOwner(sid);
                droits.AddAccessRule(new FileSystemAccessRule(sid, FileSystemRights.FullControl,
                    InheritanceFlags.ContainerInherit | InheritanceFlags.ObjectInherit,
                    PropagationFlags.None, AccessControlType.Allow));
                if (!repertoire.Exists) repertoire.Create(droits);
                else repertoire.SetAccessControl(droits);
            }
        }
        else
        {
            Directory.CreateDirectory(dossier, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
            File.SetUnixFileMode(dossier, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        }

        if (existant is null)
        {
            using var flux = CreerPrive(fichier);
            var valeur = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32))
                .TrimEnd('=').Replace('+', '-').Replace('/', '_');
            flux.Write(Encoding.ASCII.GetBytes(valeur));
            flux.Flush(true);
        }
        Restreindre(fichier);
        return existant ?? LireValide(fichier);
    }

    private static string LireValide(FileInfo fichier)
    {
        // Pas de valeur dans les exceptions, même si le fichier a été altéré.
        fichier.Refresh();
        if (fichier.Length > 128) throw new IOException("Fichier de jeton invalide.");
        var jeton = File.ReadAllText(fichier.FullName, Encoding.ASCII).Trim();
        if (jeton.Length != 43 || jeton.Any(c => !char.IsAsciiLetterOrDigit(c) && c != '-' && c != '_'))
            throw new IOException("Fichier de jeton vide ou invalide.");
        return jeton;
    }

    private static FileStream CreerPrive(FileInfo fichier)
    {
        if (OperatingSystem.IsWindows())
        {
            using var identite = WindowsIdentity.GetCurrent();
            var sid = identite.User ?? throw new IOException("Compte Windows introuvable.");
            var droits = new FileSecurity();
            droits.SetAccessRuleProtection(true, false);
            droits.SetOwner(sid);
            droits.AddAccessRule(new FileSystemAccessRule(sid, FileSystemRights.FullControl, AccessControlType.Allow));
            return fichier.Create(FileMode.CreateNew, FileSystemRights.FullControl, FileShare.None,
                4096, FileOptions.None, droits);
        }
        return new FileStream(fichier.FullName, new FileStreamOptions
        {
            Mode = FileMode.CreateNew, Access = FileAccess.Write, Share = FileShare.None,
            UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite
        });
    }

    private static void Restreindre(FileInfo fichier)
    {
        if (OperatingSystem.IsWindows())
        {
            using var identite = WindowsIdentity.GetCurrent();
            var sid = identite.User ?? throw new IOException("Compte Windows introuvable.");
            var droits = new FileSecurity();
            droits.SetAccessRuleProtection(true, false);
            droits.SetOwner(sid);
            droits.AddAccessRule(new FileSystemAccessRule(sid, FileSystemRights.FullControl, AccessControlType.Allow));
            fichier.SetAccessControl(droits);
        }
        else File.SetUnixFileMode(fichier.FullName, UnixFileMode.UserRead | UnixFileMode.UserWrite);
    }
}
