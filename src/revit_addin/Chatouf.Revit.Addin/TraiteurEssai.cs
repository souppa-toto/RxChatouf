#if ECRITURE
using Chatouf.Revit.Core;
namespace Chatouf.Revit.Addin;
internal sealed class TraiteurEssai(ITraiteurOutils lot4, ITraiteurOutils lot5, ITraiteurOutils lot7) : ITraiteurOutils
{
    public ResultatLecture Executer(AppelOutil appel) => (Outils.EstLot7(appel.Nom) ? lot7 : Outils.EstLot5(appel.Nom) ? lot5 : lot4).Executer(appel);
}
#endif
