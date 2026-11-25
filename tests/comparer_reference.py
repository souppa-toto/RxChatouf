"""Mesure d'exactitude d'une maquette contre la référence (lot 7, section 4 du plan, D-048, D-049).

Entrées : sorties de l'outil lire_elements (une page, une liste de pages ou une liste d'éléments).
Seul endroit où l'exactitude est calculée. Aucune valeur propre à un bâtiment : les exclusions
sont passées en argument et écrites dans le rapport.

    python tests/comparer_reference.py reference.json essai.json [--fiche fiche.json]
        [--exclure-petits-sols NIVEAU SURFACE_M2]... --sortie rapport.json

Calage CLI : --calage auto|aucun|DX,DY[,ANGLE_DEG] (auto par défaut),
--part-min-calage 0.5, --rotation-max-calage-deg 5 (borne du mode auto seulement).
Rotation en degrés autour de l'origine, puis translation en mètres de la référence
vers l'essai, appliquées aux murs et à toutes les boucles des sols. Sans angle : 0°.
Pour des valeurs négatives, utiliser --calage=-12.3,-45.6,-0.5.
La fiche et l'essai conservent leur repère d'origine.

Formes d'un mur retrouvé, par priorité : `meme_forme` (murs colinéaires contenus dans
l'étendue de la référence), `deux_murs` (joint ou mur dédoublé), puis `voile_continu`
(D-073) : des murs colinéaires de même épaisseur et mêmes niveaux couvrent la référence
même s'ils débordent de son étendue ; un même voile peut retrouver plusieurs murs découpés.
Pour chaque voile ainsi utilisé, `excedents` donne la longueur qu'aucun mur colinéaire de
la référence ne couvre (au-delà de la tolérance) : voile posé à travers une baie, par
exemple. Cette liste n'entre pas dans le taux.
L'API comparer conserve calage='aucun' par compatibilité avec les contrôles absolus
existants ; passer calage='auto' explicitement pour estimer le repère.
L'angle vient du vote des directions modulo 180°, pondéré par les longueurs.
Le vote des extrémités initialise la translation (pas de 10 cm), puis une
alternance appariement/directions/moindres carrés sur les normales affine le calage.
Après chaque estimation, les paires résiduelles à plus de 3 cm ou 0,1° sont
écartées des estimations suivantes, sans les exclure de la comparaison finale.
Si ce filtrage laisse trop peu de paires ou des normales mal conditionnées,
le candidat du vote est conservé et soumis au même seuil d'acceptation.
Le seuil porte sur les axes concordants des murs de l'essai (types et niveaux
équivalents, angle à 0,2°, distance perpendiculaire à 1 cm, recouvrement d'au
moins la moitié du plus court segment). Les illisibles restent au dénominateur.
Les raccords longitudinaux n'affectent donc pas ce seuil ; les règles finales de
comparaison restent strictement inchangées et peuvent encore déclarer ces murs
manquants. Avec des axes tous parallèles, la composante tangentielle reste celle
du vote. Une géométrie répétitive peut rendre le repère ambigu.
En cas de refus, dx=dy=angle_deg=0 ; nombre et part décrivent le candidat refusé.
Une transformation nulle acceptée est rapportée comme appliquée.
"""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

TOLERANCE_M = 0.01
ANGLE_MAX_DEG = 0.2
COUVERTURE_MIN = 0.99
SURFACE_RELATIVE_MAX = 0.01
PAS_ECHANTILLON_M = 0.02
PREFIXE_TRAVAIL = 'AI_'
PART_MIN_CALAGE = 0.5
ROTATION_MAX_CALAGE_DEG = 5.0
PAS_VOTE_CALAGE_M = 0.1
DISTANCE_APPARIEMENT_CALAGE_M = 0.25
RESIDU_MAX_CALAGE_M = 0.03
RESIDU_ANGLE_MAX_CALAGE_DEG = 0.1
PAIRES_MIN_AFFINAGE_CALAGE = 2
ITERATIONS_CALAGE_MAX = 20


def translater(elements, dx, dy, angle_deg=0.0):
    """Rotation autour de l'origine, puis translation ; copie sans mutation."""
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    def deplacer(p):
        x, y = point(p)
        x, y = c * x - s * y + dx, s * x + c * y + dy
        return dict(p, x_m=x, y_m=y) if isinstance(p, dict) else [x, y]
    resultat = []
    for e in elements:
        copie = dict(e)
        if not e.get('illisible'):
            if e['categorie'] == 'murs':
                copie.update(debut=deplacer(e['debut']), fin=deplacer(e['fin']))
            else:
                copie['boucles'] = [[deplacer(p) for p in b] for b in e['boucles']]
        resultat.append(copie)
    return resultat


def direction(m):
    a, b = point(m['debut']), point(m['fin'])
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def angle_modulo(angle):
    return (angle + 90) % 180 - 90


def longueur(m):
    return math.dist(point(m['debut']), point(m['fin']))


def compatibles_calage(r, e):
    return types_equivalents(r['type'], e['type']) and memes_niveaux(r, e)


def apparier_axes(refs, murs, dx, dy, angle, distance):
    """Un axe de référence par mur d'essai ; raccords longitudinaux ignorés.

    Recouvrement d'au moins la moitié du segment le plus court. Cette règle
    sert uniquement au calage, jamais au classement final des éléments.
    """
    transformes = translater(refs, dx, dy, angle)
    paires = []
    for e in murs:
        candidats = []
        for r, t in zip(refs, transformes):
            if not compatibles_calage(r, e):
                continue
            axe = Axe(point(t['debut']), point(t['fin']))
            if not axe.parallele(point(e['debut']), point(e['fin'])):
                continue
            g, d = sorted(axe.abscisse(point(e[k])) for k in ('debut', 'fin'))
            if min(d, axe.longueur) - max(g, 0) < .5 * min(longueur(e), axe.longueur):
                continue
            ecart = max(abs(axe.laterale(point(e[k]))) for k in ('debut', 'fin'))
            if ecart <= distance + 1e-9:
                candidats.append((ecart, r['id'], r))
        if candidats:
            paires.append((min(candidats, key=lambda x: x[:2])[2], e))
    return paires


def affiner_calage(refs, murs, dx, dy, angle):
    """Moindres carrés sur les normales avec rejet itératif des paires aberrantes.

    Seuils fixes : 3 cm laisse une marge à la première estimation biaisée,
    puis le réajustement peut révéler d'autres écarts. Le seuil angulaire
    de 0,1° protège aussi l'estimation sur les segments courts. Ces seuils
    servent uniquement au calage ; aucune tolérance finale n'est modifiée.
    Les rejets sont mémorisés pour ne jamais réintroduire une paire écartée.
    """
    vote = dx, dy, angle
    exclus = set()
    nouveaux_exclus = set()
    for _ in range(ITERATIONS_CALAGE_MAX):
        paires = [(r, e) for r, e in apparier_axes(
            refs, murs, dx, dy, angle, DISTANCE_APPARIEMENT_CALAGE_M)
            if (r['id'], e['id']) not in exclus]
        if exclus and len(paires) < PAIRES_MIN_AFFINAGE_CALAGE:
            return vote
        if not paires:
            break
        poids = [min(longueur(r), longueur(e)) for r, e in paires]
        nouvel_angle = angle + sum(w * angle_modulo(direction(e) - direction(r) - angle)
                                   for (r, e), w in zip(paires, poids)) / sum(poids)
        aa = ab = bb = bx = by = 0.0
        for (r, e), w in zip(paires, poids):
            t = translater([r], dx, dy, nouvel_angle)[0]
            axe = Axe(point(e['debut']), point(e['fin']))
            nx, ny = -axe.u[1], axe.u[0]
            residu = -sum(axe.laterale(point(t[k])) for k in ('debut', 'fin')) / 2
            aa += w * nx * nx
            ab += w * nx * ny
            bb += w * ny * ny
            bx += w * nx * residu
            by += w * ny * residu
        det = aa * bb - ab * ab
        if det > 1e-10 * (aa + bb) ** 2:
            ux, uy = (bb * bx - ab * by) / det, (aa * by - ab * bx) / det
        elif exclus:
            # Ne pas conserver une composante estimée avec les paires rejetées.
            return vote
        else:
            # Axes parallèles : conserver la composante tangentielle issue du vote.
            ux, uy = bx / (aa + bb), by / (aa + bb)
        dx, dy = dx + ux, dy + uy
        stable = math.hypot(ux, uy) < 1e-8 and abs(nouvel_angle - angle) < 1e-8
        angle = nouvel_angle
        nouveaux_exclus = set()
        for r, e in paires:
            t = translater([r], dx, dy, angle)[0]
            axe = Axe(point(e['debut']), point(e['fin']))
            residu = max(abs(axe.laterale(point(t[k]))) for k in ('debut', 'fin'))
            ecart_angle = abs(angle_modulo(direction(e) - direction(r) - angle))
            if (residu > RESIDU_MAX_CALAGE_M + 1e-9
                    or ecart_angle > RESIDU_ANGLE_MAX_CALAGE_DEG + 1e-9):
                nouveaux_exclus.add((r['id'], e['id']))
        exclus.update(nouveaux_exclus)
        # Même une estimation stable doit être recalculée après un rejet.
        if stable and not nouveaux_exclus:
            break
    if nouveaux_exclus:
        # Limite d'itérations : aucun résultat encore influencé par les rejets.
        return vote
    return dx, dy, angle


def caler(reference, essai, mode, part_min, rotation_max=ROTATION_MAX_CALAGE_DEG):
    """Calage rigide référence vers essai, sans échelle ni symétrie."""
    if not math.isfinite(part_min) or not 0 < part_min <= 1:
        raise ValueError('part_min_calage doit appartenir à ]0, 1].')
    if not math.isfinite(rotation_max) or not 0 < rotation_max < 90:
        raise ValueError('rotation_max_calage_deg doit appartenir à ]0, 90[.')
    refs = [r for r in reference if r['categorie'] == 'murs' and not r.get('illisible') and longueur(r) > 1e-9]
    murs = [e for e in essai if e['categorie'] == 'murs' and not e.get('illisible') and longueur(e) > 1e-9]
    total = sum(e['categorie'] == 'murs' for e in essai)
    dx = dy = angle = 0.0
    raison = None
    if mode == 'auto':
        directions = defaultdict(list)
        for r in refs:
            for e in murs:
                if compatibles_calage(r, e):
                    delta = angle_modulo(direction(e) - direction(r))
                    poids = longueur(r) * longueur(e)
                    cle = round(delta / ANGLE_MAX_DEG)
                    for voisin in (-1, 0, 1):
                        directions[cle + voisin].append((delta, poids))
        if directions:
            cle = min(directions, key=lambda k: (-sum(w for _, w in directions[k]), abs(k), k))
            groupe = directions[cle]
            angle = sum(a * w for a, w in groupe) / sum(w for _, w in groupe)
        votes = defaultdict(list)
        for r in translater(refs, 0, 0, angle):
            for e in murs:
                if not compatibles_calage(r, e) or abs(angle_modulo(direction(e) - direction(r))) > ANGLE_MAX_DEG:
                    continue
                for kr in ('debut', 'fin'):
                    for ke in ('debut', 'fin'):
                        a, b = point(r[kr]), point(e[ke])
                        v = (b[0] - a[0], b[1] - a[1])
                        # Cases voisines : ne pas séparer les votes à une frontière d'arrondi.
                        cle = tuple(round(c / PAS_VOTE_CALAGE_M) for c in v)
                        for i in (-1, 0, 1):
                            for j in (-1, 0, 1):
                                votes[cle[0] + i, cle[1] + j].append(v)
        if votes:
            cle = min(votes, key=lambda k: (-len(votes[k]), k))
            paires = votes[cle]
            dx, dy = (sum(v[i] for v in paires) / len(paires) for i in (0, 1))
            dx, dy, angle = affiner_calage(refs, murs, dx, dy, angle)
        else:
            raison = 'Aucune paire de murs de types et niveaux équivalents.'
    elif mode != 'aucun':
        try:
            valeurs = list(map(float, mode.split(',')))
            if len(valeurs) == 2:
                valeurs.append(0.0)
            dx, dy, angle = valeurs
            if not all(map(math.isfinite, (dx, dy, angle))):
                raise ValueError
        except (ValueError, AttributeError):
            raise ValueError('Calage attendu : auto, aucun ou DX,DY[,ANGLE_DEG].') from None
    nombre = len(apparier_axes(refs, murs, dx, dy, angle, TOLERANCE_M))
    part = nombre / total if total else 0.0
    etat = 'aucun' if mode == 'aucun' else 'appliqué'
    if mode == 'auto' and abs(angle) > rotation_max + 1e-9:
        raison = f'Rotation estimée {angle:.6g}° supérieure à la borne ±{rotation_max:g}°.'
    if mode == 'auto' and (raison or not total or part < part_min):
        etat = 'refusé'
        raison = raison or f'Part concordante {part:.1%} inférieure au minimum {part_min:.1%}.'
        dx = dy = angle = 0.0
    rapport = {'mode': mode, 'dx': dx, 'dy': dy, 'repere': 'reference_vers_essai',
               'angle_deg': angle, 'rotation_max_deg': rotation_max,
               'murs_concordants': nombre, 'part': part, 'part_min': part_min, 'etat': etat}
    if raison:
        rapport['raison'] = raison
    return translater(reference, dx, dy, angle), rapport


# --- Lecture -----------------------------------------------------------------------------------

def elements_de(donnees, nom='fichier'):
    """Accepte une page {total, suivant, elements}, une liste de pages ou une liste d'éléments."""
    if isinstance(donnees, dict):
        donnees = [donnees]
    if not isinstance(donnees, list):
        raise SystemExit(f'{nom} : JSON de lire_elements attendu.')
    if donnees and all(isinstance(p, dict) and 'elements' in p for p in donnees):
        elements = [e for p in donnees for e in p['elements']]
        if donnees[-1].get('suivant') is not None or any(p.get('total') != len(elements) for p in donnees):
            raise SystemExit(f'{nom} : pages incomplètes (suivant non nul ou total différent du nombre lu).')
    else:
        elements = donnees
    ids = [e.get('id') for e in elements]
    if any(not isinstance(e, dict) or e.get('categorie') not in ('murs', 'sols') for e in elements) or len(set(ids)) != len(ids):
        raise SystemExit(f'{nom} : élément sans catégorie murs/sols ou identifiant en double.')
    return elements


def charger(chemin):
    return elements_de(json.loads(Path(chemin).read_text(encoding='utf-8')), str(chemin))


# --- Géométrie ---------------------------------------------------------------------------------

def point(p):
    return (float(p['x_m']), float(p['y_m'])) if isinstance(p, dict) else (float(p[0]), float(p[1]))


def types_equivalents(a, b):
    return a == b or a == PREFIXE_TRAVAIL + b or b == PREFIXE_TRAVAIL + a


def proche(a, b):
    return abs(a - b) <= TOLERANCE_M + 1e-9


class Axe:
    """Repère du mur de référence : abscisse le long de l'axe, ordonnée latérale signée."""

    def __init__(self, a, b):
        self.a = a
        self.longueur = math.dist(a, b)
        self.u = ((b[0] - a[0]) / self.longueur, (b[1] - a[1]) / self.longueur)

    def abscisse(self, p):
        return (p[0] - self.a[0]) * self.u[0] + (p[1] - self.a[1]) * self.u[1]

    def laterale(self, p):
        return self.u[0] * (p[1] - self.a[1]) - self.u[1] * (p[0] - self.a[0])

    def parallele(self, a, b):
        longueur = math.dist(a, b)
        if longueur <= 1e-9:
            return False
        sinus = abs(self.u[0] * (b[1] - a[1]) - self.u[1] * (b[0] - a[0])) / longueur
        return sinus <= math.sin(math.radians(ANGLE_MAX_DEG)) + 1e-12


def memes_niveaux(r, e):
    if r['niveau_bas'] != e['niveau_bas'] or r.get('niveau_haut') != e.get('niveau_haut') or not proche(r['decalage_bas_m'], e['decalage_bas_m']):
        return False
    # Sans contrainte haute, la hauteur saisie fixe le haut du mur : elle remplace le décalage haut.
    if r.get('niveau_haut') is None:
        return proche(r['hauteur_m'], e['hauteur_m'])
    return proche(r['decalage_haut_m'], e['decalage_haut_m'])


def couverture(axe, murs):
    """Part de l'axe couverte et extrémités de la couverture (intervalles non bornés)."""
    intervalles = sorted(sorted((axe.abscisse(point(m['debut'])), axe.abscisse(point(m['fin'])))) for m in murs)
    if not intervalles:
        return 0.0, None, None
    couvert, debut, fin = 0.0, None, None
    for g, d in intervalles:
        g2, d2 = max(g, 0.0), min(d, axe.longueur)
        if fin is None or g2 > fin:
            if fin is not None:
                couvert += fin - debut
            debut, fin = g2, max(d2, g2)
        else:
            fin = max(fin, d2)
    couvert += fin - debut
    return couvert / axe.longueur, min(i[0] for i in intervalles), max(i[1] for i in intervalles)


def couvre(axe, murs, debordants=False):
    """Couverture d'au moins COUVERTURE_MIN, bouts à la tolérance près ; au-delà admis si debordants."""
    part, gauche, droite = couverture(axe, murs)
    if part < COUVERTURE_MIN - 1e-9 or gauche is None:
        return False
    if debordants:
        return gauche <= TOLERANCE_M + 1e-9 and droite >= axe.longueur - TOLERANCE_M - 1e-9
    return abs(gauche) <= TOLERANCE_M + 1e-9 and abs(droite - axe.longueur) <= TOLERANCE_M + 1e-9


def recouvre_axe(axe, m):
    g, d = sorted((axe.abscisse(point(m['debut'])), axe.abscisse(point(m['fin']))))
    return min(d, axe.longueur) - max(g, 0.0) > TOLERANCE_M


def sans_superpositions(axe, murs):
    """Choisit les intervalles dans un ordre stable, puis retire les devenus redondants."""
    def longueur_couverte(m):
        return couverture(axe, [m])[0] * axe.longueur

    retenus, doublons = [], []
    couvert = 0.0
    for m in sorted(murs, key=lambda m: (-longueur_couverte(m), m['id'])):
        nouveau = couverture(axe, retenus + [m])[0] * axe.longueur
        if nouveau - couvert > TOLERANCE_M + 1e-9:
            retenus.append(m)
            couvert = nouveau
        else:
            doublons.append(m['id'])
    for m in sorted(retenus, key=lambda m: (longueur_couverte(m), m['id'])):
        autres = [r for r in retenus if r is not m]
        nouveau = couverture(axe, autres)[0] * axe.longueur
        if couvert - nouveau <= TOLERANCE_M + 1e-9:
            retenus = autres
            couvert = nouveau
            doublons.append(m['id'])
    return retenus, doublons


def colineaires_a(ref, axe, murs):
    """Murs de même épaisseur et mêmes niveaux que ref, extrémités à la tolérance de l'axe, parallèles."""
    return [m for m in murs if memes_niveaux(ref, m) and proche(m['epaisseur_m'], ref['epaisseur_m'])
            and axe.parallele(point(m['debut']), point(m['fin']))
            and all(abs(axe.laterale(point(m[k]))) <= TOLERANCE_M + 1e-9 for k in ('debut', 'fin'))]


def chercher_mur(ref, murs, doublons=None):
    """Renvoie (ids, forme) si le mur de référence est retrouvé, sinon None.

    Formes, dans l'ordre de priorité : `meme_forme`, `deux_murs`, puis `voile_continu` (D-073).
    """
    axe = Axe(point(ref['debut']), point(ref['fin']))
    # Les murs débordants ne participent à aucune des deux premières formes ni à leurs doublons.
    paralleles = [m for m in murs if memes_niveaux(ref, m) and axe.parallele(point(m['debut']), point(m['fin']))
                  and recouvre_axe(axe, m)
                  and all(-TOLERANCE_M - 1e-9 <= axe.abscisse(point(m[k])) <= axe.longueur + TOLERANCE_M + 1e-9
                          for k in ('debut', 'fin'))]
    # Forme courante : même épaisseur, axes colinéaires ; le découpage n'est pas pénalisé.
    colineaires = colineaires_a(ref, axe, paralleles)
    retenus, copies = sans_superpositions(axe, colineaires)
    if doublons is not None:
        doublons.update(copies)
    if retenus and couvre(axe, colineaires) and couvre(axe, retenus):
        return [m['id'] for m in retenus], 'meme_forme'
    trouve = chercher_deux_murs(ref, axe, paralleles, doublons)
    if trouve:
        return trouve
    # Voile continu (D-073) : le découpage de la référence ne compte pas, les murs débordants sont admis.
    # Un même mur de l'essai peut ainsi retrouver plusieurs références ; ses excédents sont rapportés à part.
    continus = colineaires_a(ref, axe, [m for m in murs if recouvre_axe(axe, m)])
    retenus, copies = sans_superpositions(axe, continus)
    if retenus and couvre(axe, continus, True) and couvre(axe, retenus, True):
        if doublons is not None:
            doublons.update(copies)
        return [m['id'] for m in retenus], 'voile_continu'
    return None


def chercher_deux_murs(ref, axe, paralleles, doublons=None):
    """Joint ou mur dédoublé : murs parallèles dont l'emprise réunie est celle de la référence."""
    demi = ref['epaisseur_m'] / 2
    bandes = []
    for m in paralleles:
        o = (axe.laterale(point(m['debut'])) + axe.laterale(point(m['fin']))) / 2
        bas, haut = o - m['epaisseur_m'] / 2, o + m['epaisseur_m'] / 2
        if bas >= -demi - TOLERANCE_M - 1e-9 and haut <= demi + TOLERANCE_M + 1e-9:
            bandes.append((o, bas, haut, m))
    if not bandes:
        return None
    if not (proche(min(b[1] for b in bandes), -demi) and proche(max(b[2] for b in bandes), demi)):
        return None
    groupes = []
    for o, _, _, m in sorted(bandes, key=lambda b: b[0]):
        if groupes and abs(o - groupes[-1][0]) <= TOLERANCE_M:
            groupes[-1][1].append(m)
        else:
            groupes.append((o, [m]))
    # Un mur seul relève de la forme courante (épaisseur à ± 1 cm) : l'emprise ne vaut qu'à partir de deux murs.
    if len(groupes) >= 2 and all(couvre(axe, g[1]) for g in groupes):
        ids = []
        for _, groupe in groupes:
            retenus, copies = sans_superpositions(axe, groupe)
            ids.extend(m['id'] for m in retenus)
            if doublons is not None:
                doublons.update(copies)
        return ids, 'deux_murs'
    return None


def ecart_mur(ref, murs):
    axe = Axe(point(ref['debut']), point(ref['fin']))
    voisins = [m for m in murs if axe.parallele(point(m['debut']), point(m['fin'])) and recouvre_axe(axe, m)]
    if not voisins:
        return {}
    m = min(voisins, key=lambda m: max(abs(axe.laterale(point(m[k]))) for k in ('debut', 'fin')))
    candidats = [x for x in voisins if memes_niveaux(ref, x) and proche(x['epaisseur_m'], ref['epaisseur_m'])
                 and all(abs(axe.laterale(point(x[k]))) <= TOLERANCE_M + 1e-9 for k in ('debut', 'fin'))]
    return {'essai': m['id'],
            'distance_laterale_m': round(max(abs(axe.laterale(point(m[k]))) for k in ('debut', 'fin')), 4),
            'ecart_epaisseur_m': round(m['epaisseur_m'] - ref['epaisseur_m'], 4),
            'memes_niveaux_et_decalages': memes_niveaux(ref, m),
            'couverture': round(couverture(axe, candidats)[0], 4)}


def boucles(s):
    return [[point(p) for p in b] for b in s['boucles']]


def segments(s):
    return [(b[i], b[i + 1]) for b in boucles(s) for i in range(len(b) - 1)]


def distance_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = 0.0 if n <= 1e-18 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def echantillons(s):
    for a, b in segments(s):
        n = max(1, math.ceil(math.dist(a, b) / PAS_ECHANTILLON_M))
        for i in range(n + 1):
            yield (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)


def distance_max(s1, s2):
    """Distance maximale entre les contours (toutes boucles), échantillonnés tous les 2 cm."""
    def un_sens(x, y):
        segs = segments(y)
        return max(min(distance_segment(p, a, b) for a, b in segs) for p in echantillons(x))
    return max(un_sens(s1, s2), un_sens(s2, s1))


def sol_identique(ref, s):
    return (types_equivalents(ref['type'], s['type']) and ref['niveau'] == s['niveau'] and proche(ref['decalage_m'], s['decalage_m'])
            and len(ref['boucles']) == len(s['boucles'])
            and abs(s['surface_m2'] - ref['surface_m2']) <= SURFACE_RELATIVE_MAX * ref['surface_m2'] + 1e-9
            and distance_max(ref, s) <= TOLERANCE_M + 1e-9)


def centre(s):
    points = [p for b in boucles(s) for p in b]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


def ecart_sol(ref, sols):
    if not sols:
        return {}
    # Distance coûteuse : calculée seulement pour les trois sols les plus proches, du même niveau si possible.
    voisins = [s for s in sols if s['niveau'] == ref['niveau']] or sols
    voisins = sorted(voisins, key=lambda s: math.dist(centre(ref), centre(s)))[:3]
    s = min(voisins, key=lambda s: distance_max(ref, s))
    return {'essai': s['id'], 'distance_max_m': round(distance_max(ref, s), 4),
            'ecart_surface_relatif': round((s['surface_m2'] - ref['surface_m2']) / ref['surface_m2'], 4) if ref['surface_m2'] else None,
            'type_equivalent': types_equivalents(ref['type'], s['type']), 'meme_niveau': ref['niveau'] == s['niveau'],
            'ecart_decalage_m': round(s['decalage_m'] - ref['decalage_m'], 4)}


# --- Fiche (inventés) -------------------------------------------------------------------------

def dans_fiche(e, fiche):
    if e['categorie'] == 'murs':
        a, b = point(e['debut']), point(e['fin'])
        for v in fiche.get('voiles', []):
            if not v.get('lot') or not proche(float(v['epaisseur']), e['epaisseur_m']):
                continue
            c, d = point(v['debut']), point(v['fin'])
            if (math.dist(a, c) <= TOLERANCE_M and math.dist(b, d) <= TOLERANCE_M) or \
               (math.dist(a, d) <= TOLERANCE_M and math.dist(b, c) <= TOLERANCE_M):
                return True
        return False
    # Les contours de sols sont calculés par l'outil, pas écrits dans la fiche : niveau et type suffisent.
    return any(s.get('niveau') == e['niveau'] and types_equivalents(s.get('type', ''), e['type']) for s in fiche.get('sols', []))


# --- Comparaison ------------------------------------------------------------------------------

def comparer(reference, essai, fiche=None, exclusions=(), calage='aucun', part_min_calage=PART_MIN_CALAGE,
             rotation_max_calage_deg=ROTATION_MAX_CALAGE_DEG):
    reference, rapport_calage = caler(reference, essai, calage, part_min_calage, rotation_max_calage_deg)
    illisibles = {'reference': [e for e in reference if e.get('illisible')], 'essai': [e for e in essai if e.get('illisible')]}
    reference = [e for e in reference if not e.get('illisible')]
    essai = [e for e in essai if not e.get('illisible')]
    exclus, comptes = [], []
    murs = [e for e in essai if e['categorie'] == 'murs']
    sols = [e for e in essai if e['categorie'] == 'sols']
    retrouves, manquants, ecarts, utilises, doublons = [], [], [], set(), set()
    for e in reference:
        regle = next(((n, s) for n, s in exclusions if e['categorie'] == 'sols' and e['niveau'] == n and e['surface_m2'] < s), None)
        if regle:
            # Hors dénominateur, mais un sol de l'essai qui le reproduit n'est pas un inventé.
            s = next((s for s in sols if sol_identique(e, s)), None)
            if s:
                utilises.add(s['id'])
            exclus.append({'id': e['id'], 'surface_m2': e['surface_m2'], 'essai': [s['id']] if s else [],
                           'motif': f'Sol du niveau {regle[0]} de moins de {regle[1]:g} m² : exclu du dénominateur.'})
        else:
            comptes.append(e)
    for ref in comptes:
        if ref['categorie'] == 'murs':
            trouve = chercher_mur(ref, murs, doublons)
            if trouve:
                ids, forme = trouve
                retrouves.append({'reference': ref['id'], 'categorie': 'murs', 'essai': ids, 'forme': forme})
                utilises.update(ids)
                for m in (x for x in murs if x['id'] in ids):
                    if not types_equivalents(ref['type'], m['type']):
                        ecarts.append({'reference': ref['id'], 'essai': m['id'], 'champ': 'type', 'valeur_reference': ref['type'], 'valeur_essai': m['type']})
                    if bool(ref.get('structurel')) != bool(m.get('structurel')):
                        ecarts.append({'reference': ref['id'], 'essai': m['id'], 'champ': 'structurel',
                                       'valeur_reference': ref.get('structurel'), 'valeur_essai': m.get('structurel')})
            else:
                manquants.append({'reference': ref['id'], 'categorie': 'murs', 'ecart_proche': ecart_mur(ref, murs)})
        else:
            s = next((s for s in sols if sol_identique(ref, s)), None)
            if s:
                retrouves.append({'reference': ref['id'], 'categorie': 'sols', 'essai': [s['id']], 'forme': 'meme_forme'})
                utilises.add(s['id'])
            else:
                manquants.append({'reference': ref['id'], 'categorie': 'sols', 'ecart_proche': ecart_sol(ref, sols)})
    # Excédents (D-073) : longueur d'un voile continu qu'aucun mur de la référence colinéaire ne couvre,
    # par exemple un voile posé à travers une baie. Hors du taux, à signaler seulement.
    refs_murs = [r for r in comptes if r['categorie'] == 'murs']
    excedents = []
    continus = {i for t in retrouves if t['forme'] == 'voile_continu' for i in t['essai']}
    for m in (x for x in murs if x['id'] in continus):
        axe = Axe(point(m['debut']), point(m['fin']))
        couvrants = colineaires_a(m, axe, refs_murs)
        excedent = axe.longueur * (1 - couverture(axe, couvrants)[0])
        if excedent > TOLERANCE_M + 1e-9:
            excedents.append({'essai': m['id'], 'longueur_m': round(axe.longueur, 3), 'excedent_m': round(excedent, 3)})
    sans_correspondant = [e for e in essai if e['id'] not in utilises]
    doublons.difference_update(utilises)
    # Signalement global seulement : conserver les correspondances et leur taux.
    retenus = [m for m in murs if m['id'] in utilises]
    # Retirer les courts d'abord ; à longueur égale garder le plus petit id.
    for m in sorted(retenus, key=lambda m: (longueur(m), -m['id'])):
        axe = Axe(point(m['debut']), point(m['fin']))
        autres = colineaires_a(m, axe, [r for r in retenus if r is not m])
        manque = axe.longueur * (1 - couverture(axe, autres)[0])
        if manque <= TOLERANCE_M + 1e-9:
            doublons.add(m['id'])
            retenus.remove(m)
    dans = [e['id'] for e in sans_correspondant if e['id'] not in doublons and fiche is not None and dans_fiche(e, fiche)]
    total = len(comptes) + len(illisibles['reference'])
    return {
        'parametres': {'calage': rapport_calage},
        'exactitude': {'retrouves': len(retrouves), 'total': total, 'taux': round(len(retrouves) / total, 4) if total else 0.0},
        'exclus': exclus, 'retrouves': retrouves, 'manquants': manquants,
        'inventes': sorted(e['id'] for e in sans_correspondant if e['id'] not in dans),
        'dans_fiche': sorted(dans), 'doublons': sorted(doublons), 'illisibles': illisibles, 'ecarts_regles': ecarts,
        'excedents': sorted(excedents, key=lambda x: x['essai']),
        'note_illisibles': 'Les références illisibles restent dans le dénominateur et comptent comme non retrouvées ; elles figurent dans illisibles, pas dans manquants.',
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Exactitude d'une maquette contre la référence (sorties de lire_elements).")
    parser.add_argument('reference')
    parser.add_argument('essai')
    parser.add_argument('--fiche')
    parser.add_argument('--calage', default='auto', help='auto (défaut), aucun ou DX,DY[,ANGLE_DEG] : rotation puis translation de la référence vers l’essai')
    parser.add_argument('--part-min-calage', type=float, default=PART_MIN_CALAGE)
    parser.add_argument('--rotation-max-calage-deg', type=float, default=ROTATION_MAX_CALAGE_DEG)
    parser.add_argument('--exclure-petits-sols', nargs=2, action='append', default=[], metavar=('NIVEAU', 'SURFACE_M2'))
    parser.add_argument('--sortie', required=True)
    args = parser.parse_args(argv)
    exclusions = []
    for niveau, seuil in args.exclure_petits_sols:
        try:
            valeur = float(seuil)
        except ValueError:
            parser.error(f'Seuil de surface invalide : {seuil}')
        if not math.isfinite(valeur) or valeur <= 0:
            parser.error(f'Seuil de surface invalide : {seuil}')
        exclusions.append((niveau, valeur))
    fiche = json.loads(Path(args.fiche).read_text(encoding='utf-8')) if args.fiche else None
    try:
        rapport = comparer(charger(args.reference), charger(args.essai), fiche, exclusions, args.calage,
                           args.part_min_calage, args.rotation_max_calage_deg)
    except ValueError as erreur:
        parser.error(str(erreur))
    calage = rapport['parametres']['calage']
    rapport['parametres'] = {'tolerance_m': TOLERANCE_M, 'angle_max_deg': ANGLE_MAX_DEG, 'couverture_min': COUVERTURE_MIN,
                             'surface_relative_max': SURFACE_RELATIVE_MAX, 'pas_echantillon_m': PAS_ECHANTILLON_M,
                             'exclusions': [{'niveau': n, 'surface_max_m2': s} for n, s in exclusions],
                             'reference': str(args.reference), 'essai': str(args.essai), 'fiche': args.fiche, 'calage': calage}
    Path(args.sortie).write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding='utf-8')
    e = rapport['exactitude']
    print(f"Calage : {calage['etat']} ({calage['mode']}, référence vers essai : rotation {calage['angle_deg']:.6g}°, translation {calage['dx']:.6g}, {calage['dy']:.6g} m) ; {calage['murs_concordants']} axes concordants ({calage['part']:.1%}).", end=' ')
    if calage.get('raison'):
        print(calage['raison'], end=' ')
    print(f"Exactitude : {e['retrouves']}/{e['total']} ({e['taux']:.1%}) ; inventés : {len(rapport['inventes'])} ; doublons : {len(rapport['doublons'])} ; exclus : {len(rapport['exclus'])} ; références illisibles comptées non retrouvées : {len(rapport['illisibles']['reference'])}.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
