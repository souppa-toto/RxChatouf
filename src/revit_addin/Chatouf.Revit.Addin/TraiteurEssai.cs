#if ECRITURE
using Chatouf.Revit.Core;
namespace Chatouf.Revit.Addin;
internal sealed class TraiteurEssai(ITraiteurOutils lot4, ITraiteurOutils lot5) : ITraiteurOutils
{
    public ResultatLecture Executer(AppelOutil appel) => (Outils.EstLot5(appel.Nom) ? lot5 : lot4).Executer(appel);
}
#endif
