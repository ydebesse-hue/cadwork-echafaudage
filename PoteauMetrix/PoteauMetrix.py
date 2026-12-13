# -*- coding: utf-8 -*-
"""
PoteauMetrix - génère un poteau standard Metrix (KPT1 à KPT8) en vrais cylindres dans cadwork 3D.

Version 0.2 (essai, cotes des plans APM)
  - demande la référence (KPT1 ... KPT8) ou la longueur en mètres ;
  - demande un point dans la vue 3D : c'est le point d'insertion (origine) du poteau ;
  - crée le tube, les rosaces, l'emboîtement (et un axe), en cylindres cadwork ;
  - nomme les éléments, écrit la référence Plettac dans un attribut utilisateur, regroupe le tout.

Convention (identique à Poteau 2m.3dc et aux IFC MTX) :
  - origine (0,0,0) = point d'insertion, poteau vertical selon +Z ;
  - bas du tube à Z = 100 (hauteur d'embase) ;
  - rosaces tous les 500 mm : Z = 500, 1000, ... , longueur ;
  - haut du tube à Z = longueur + 100, emboîtement Ø38 de 200 mm au-dessus ;
  - trous de goupille Ø13,5 à 35 mm du bas du tube et 35 mm au-dessus du haut du tube.

Cotes relevées sur les plans cotés Altrad Plettac Mefran (KPT1, KPT4, KPT6, KEMB). Les cotes marquées
"A CONFIRMER" ne figurent pas sur ces plans.
Unités : millimètres.
"""

import math

# ============================================================================ réglages

ATTRIBUT_REFERENCE = 2            # n° d'attribut utilisateur pour la référence Plettac (pas le 1 : "Usinage")
TITRE_ATTRIBUT = "Référence Plettac"
ATTRIBUT_DESIGNATION = 3          # n° d'attribut utilisateur pour la désignation (0 = ne pas écrire)
TITRE_DESIGNATION = "Désignation Plettac"
REGROUPER = True                  # assemble les éléments du poteau (ils se sélectionnent ensemble)
CREER_AXE = True                  # ligne d'axe de Z 0 à Z longueur (comme dans le .3dc)
PERCER_ROSACES = True             # trous et festons des rosaces (plus réaliste, un peu plus lent)
PERCER_GOUPILLES = True           # trous de goupille Ø13,5 du tube et de l'emboîtement
COULEUR = None                    # n° de couleur cadwork, ou None pour garder la couleur active

# Cotes (mm), relevées sur les plans cotés APM (KPT1, KPT4, KPT6, KEMB) sauf mention "A CONFIRMER"
TUBE_DIAMETRE = 48.3              # 4,83 cm sur le plan
TUBE_EPAISSEUR = 3.2              # A CONFIRMER : pas sur le plan ; 3,2 colle aux poids KPT4 (9,9 kg) et KPT6 (14,4 kg)
HAUTEUR_EMBASE = 100.0            # bas du tube au-dessus de l'origine (.3dc, IFC MTX)
PAS_ROSACES = 500.0               # 50 cm ; 1re rosace à 40 cm du bas du tube, dernière à 10 cm du haut
ROSACE_DIAMETRE = 123.5           # 12,35 cm (plan KEMB, même rosace)
ROSACE_EPAISSEUR = 10.0           # plaque de 10 mm dans le .3dc (environ 9 à 11 mm mesuré sur le plan)
ROSACE_CENTREE = True             # la cote de 50 cm tombe au milieu de la rosace sur le plan
EMBOITEMENT_DIAMETRE = 38.0       # 3,8 cm
EMBOITEMENT_EPAISSEUR = 3.2       # A CONFIRMER (0 = cylindre plein) : le rendu APM montre un emboîtement creux
EMBOITEMENT_LONGUEUR = 200.0      # 20 cm au-dessus du tube (le .3dc avait 180)
TROU_GOUPILLE_DIAMETRE = 13.5     # trous de goupille Ø13,5 traversants
TROU_GOUPILLE_HAUTEUR = 35.0      # à 3,5 cm du bas du tube et à 3,5 cm au-dessus du haut du tube

# Rosace vue de dessus (mesurée sur le plan KEMB, approximée par des cercles) :
#  - 4 petits trous oblongs dans les axes (lisses), environ 14 x 19 mm : 3 cercles Ø14 alignés ;
#  - 4 grands trous à 45° (diagonales), environ 29 mm : un cercle Ø24 ;
#  - contour festonné : 8 encoches de 3 mm entre les lobes.
PETITS_TROUS = (14.0, (38.0, 40.75, 43.5), (0, 90, 180, 270))      # diamètre, distances au centre, angles
GRANDS_TROUS = (24.0, (43.5,), (45, 135, 225, 315))
FESTONS = (40.0, (ROSACE_DIAMETRE / 2.0 + 20.0 - 3.0,), (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5))

DENSITE_ACIER = 7.85e-6           # kg/mm3

# Références Metrix (MTX_catalogue.txt) : longueur en m, poids du plan APM en kg (None = pas relevé)
POTEAUX = {
    "KPT1": (0.5, None),
    "KPT2": (1.0, None),
    "KPT3": (1.5, None),
    "KPT4": (2.0, 9.9),
    "KPT5": (2.5, None),
    "KPT6": (3.0, 14.4),
    "KPT7": (3.5, None),
    "KPT8": (4.0, None),
}


# ============================================================================ calcul (sans cadwork)

def reference_depuis_longueur(longueur_mm):
    """Retourne la référence KPTx d'une longueur, ou '' si elle n'est pas au catalogue."""
    for ref, (lg_m, _poids) in POTEAUX.items():
        if abs(lg_m * 1000.0 - longueur_mm) < 0.5:
            return ref
    return ""


def designation(longueur_mm):
    return "Poteau standard Metrix %s m" % ("%.2f" % (longueur_mm / 1000.0)).replace(".", ",")


def lire_saisie(texte):
    """Interprète la saisie de l'utilisateur : 'KPT4', 'kpt 4', '2', '2,5', '2000'.

    Retourne (référence, longueur_mm) ou lève ValueError.
    """
    t = (texte or "").strip().upper().replace(" ", "").replace(",", ".")
    if not t:
        raise ValueError("saisie vide")
    if t in POTEAUX:
        return t, POTEAUX[t][0] * 1000.0
    valeur = float(t)          # ValueError si ce n'est pas un nombre
    longueur = valeur * 1000.0 if valeur < 20 else valeur   # < 20 : en mètres, sinon en mm
    if longueur <= 0 or abs(longueur / PAS_ROSACES - round(longueur / PAS_ROSACES)) > 1e-6:
        raise ValueError("la longueur doit être un multiple de 0,5 m")
    return reference_depuis_longueur(longueur), longueur


def _outil(diametre, x, y, z, direction, longueur):
    """Cylindre d'enlèvement : départ (x, y, z), direction (dx, dy, dz) unitaire, longueur."""
    return {"diametre": float(diametre), "x": float(x), "y": float(y), "z": float(z),
            "direction": tuple(float(v) for v in direction), "longueur": float(longueur)}


def _outils_rosace(z0, z1):
    outils = [_outil(TUBE_DIAMETRE, 0, 0, z0 - 1, (0, 0, 1), z1 - z0 + 2)]
    if PERCER_ROSACES:
        for diam, rayons, angles in (PETITS_TROUS, GRANDS_TROUS, FESTONS):
            for a in angles:
                c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
                for r in rayons:
                    outils.append(_outil(diam, round(r * c, 6), round(r * s_, 6), z0 - 1,
                                         (0, 0, 1), z1 - z0 + 2))
    return outils


def _outil_goupille(z):
    """Trou de goupille traversant, horizontal selon Y, à la hauteur z."""
    demi = TUBE_DIAMETRE / 2.0 + 5.0
    return _outil(TROU_GOUPILLE_DIAMETRE, 0, -demi, z, (0, 1, 0), 2 * demi)


def plan_poteau(longueur_mm):
    """Décrit les volumes du poteau, origine au point d'insertion, axe +Z.

    Retourne une liste de dicts : {'role', 'nom', 'diametre', 'z0', 'z1', 'outils'}.
    Chaque pièce est un cylindre vertical d'axe (0, 0) ; 'outils' sont les cylindres à retirer
    (évidement, trous, festons). Les rosaces sont listées de bas en haut.
    """
    if longueur_mm <= 0:
        raise ValueError("longueur invalide")
    pieces = []
    z_bas = HAUTEUR_EMBASE
    z_haut = HAUTEUR_EMBASE + longueur_mm

    outils_tube = [_outil(TUBE_DIAMETRE - 2 * TUBE_EPAISSEUR, 0, 0, z_bas - 1, (0, 0, 1), longueur_mm + 2)]
    if PERCER_GOUPILLES:
        outils_tube.append(_outil_goupille(z_bas + TROU_GOUPILLE_HAUTEUR))
    pieces.append({"role": "tube", "nom": "Tube", "diametre": TUBE_DIAMETRE,
                   "z0": z_bas, "z1": z_haut, "outils": outils_tube})

    nb = int(round(longueur_mm / PAS_ROSACES))
    for k in range(1, nb + 1):
        z = k * PAS_ROSACES
        z0 = z - ROSACE_EPAISSEUR / 2.0 if ROSACE_CENTREE else z
        z1 = z0 + ROSACE_EPAISSEUR
        pieces.append({"role": "rosace", "nom": "Rosace", "diametre": ROSACE_DIAMETRE,
                       "z0": z0, "z1": z1, "outils": _outils_rosace(z0, z1)})

    outils_emb = []
    if EMBOITEMENT_EPAISSEUR > 0:
        outils_emb.append(_outil(EMBOITEMENT_DIAMETRE - 2 * EMBOITEMENT_EPAISSEUR, 0, 0, z_haut - 1,
                                 (0, 0, 1), EMBOITEMENT_LONGUEUR + 2))
    if PERCER_GOUPILLES:
        outils_emb.append(_outil_goupille(z_haut + TROU_GOUPILLE_HAUTEUR))
    pieces.append({"role": "emboitement", "nom": "Emboîtement", "diametre": EMBOITEMENT_DIAMETRE,
                   "z0": z_haut, "z1": z_haut + EMBOITEMENT_LONGUEUR, "outils": outils_emb})
    return pieces


def _aire_section(piece, pas=0.5):
    """Aire (mm2) de la section horizontale d'une pièce, outils verticaux déduits (calcul sur grille)."""
    r = piece["diametre"] / 2.0
    cercles = [(o["x"], o["y"], (o["diametre"] / 2.0) ** 2)
               for o in piece["outils"] if o["direction"] == (0.0, 0.0, 1.0)]
    n = int(math.ceil(r / pas))
    compte = 0
    for i in range(-n, n + 1):
        x = i * pas
        for j in range(-n, n + 1):
            y = j * pas
            if x * x + y * y > r * r:
                continue
            if any((x - cx) ** 2 + (y - cy) ** 2 < r2 for cx, cy, r2 in cercles):
                continue
            compte += 1
    return compte * pas * pas


def poids_estime(longueur_mm):
    """Poids théorique (kg) des volumes générés, pour comparaison avec le plan APM."""
    vol = 0.0
    aire_rosace = None
    for p in plan_poteau(longueur_mm):
        if p["role"] == "rosace":
            if aire_rosace is None:
                aire_rosace = _aire_section(p)
            aire = aire_rosace
        else:
            vert = [o for o in p["outils"] if o["direction"] == (0.0, 0.0, 1.0)]
            aire = math.pi / 4.0 * (p["diametre"] ** 2 - sum(o["diametre"] ** 2 for o in vert))
        vol += aire * (p["z1"] - p["z0"])
    return vol * DENSITE_ACIER


# ============================================================================ création dans cadwork

def _cylindre(ec, cadwork, diametre, x, y, z0, z1):
    return ec.create_circular_beam_vectors(
        float(diametre), float(z1 - z0),
        cadwork.point_3d(float(x), float(y), float(z0)),
        cadwork.point_3d(0.0, 0.0, 1.0),
        cadwork.point_3d(1.0, 0.0, 0.0),
    )


def _usiner(ec, cadwork, piece_id, outils, ox, oy, oz):
    """Retire d'un coup tous les cylindres-outils de la pièce. Retourne True si réussi."""
    ids_outils = []
    for o in outils:
        d = o["direction"]
        oid = ec.create_circular_beam_vectors(
            o["diametre"], o["longueur"],
            cadwork.point_3d(ox + o["x"], oy + o["y"], oz + o["z"]),
            cadwork.point_3d(*d),
            cadwork.point_3d(1.0, 0.0, 0.0) if d[2] else cadwork.point_3d(0.0, 0.0, 1.0),
        )
        if oid:
            ids_outils.append(oid)
    if not ids_outils:
        return not outils
    try:
        morceaux = ec.subtract_elements(ids_outils, [piece_id]) or []
        if morceaux:   # ne devrait pas arriver : on ne garde qu'une pièce
            ec.delete_elements(list(morceaux))
        return len(ids_outils) == len(outils)
    except Exception:
        return False
    finally:
        ec.delete_elements(ids_outils)


def creer_poteau(origine, longueur_mm, reference=""):
    """Crée le poteau dans le modèle, origine = point_3d d'insertion. Retourne la liste des ids."""
    import cadwork
    import element_controller as ec
    import attribute_controller as ac
    import utility_controller as uc
    try:
        import visualization_controller as vc
    except Exception:  # pragma: no cover
        vc = None

    ox, oy, oz = origine.x, origine.y, origine.z
    nom_piece = designation(longueur_mm)
    if reference:
        nom_piece = "%s - %s" % (reference, nom_piece)

    ids = []
    echecs = []
    try:
        uc.disable_auto_display_refresh()
    except Exception:
        pass
    try:
        for p in plan_poteau(longueur_mm):
            z0, z1 = oz + p["z0"], oz + p["z1"]
            eid = _cylindre(ec, cadwork, p["diametre"], ox, oy, z0, z1)
            if not eid:
                echecs.append(p["nom"])
                continue
            if p["outils"] and not _usiner(ec, cadwork, eid, p["outils"], ox, oy, oz):
                echecs.append(p["nom"] + " (perçage)")
            ac.set_comment([eid], p["nom"])
            ids.append(eid)

        if CREER_AXE:
            axe = ec.create_line_points(cadwork.point_3d(ox, oy, oz),
                                        cadwork.point_3d(ox, oy, oz + longueur_mm))
            if axe:
                ac.set_comment([axe], "Axe")
                ids.append(axe)

        if ids:
            ac.set_name(ids, nom_piece)
            if reference:
                ac.set_user_attribute(ids, ATTRIBUT_REFERENCE, reference)
                if not (ac.get_user_attribute_name(ATTRIBUT_REFERENCE) or "").strip():
                    ac.set_user_attribute_name(ATTRIBUT_REFERENCE, TITRE_ATTRIBUT)
            if ATTRIBUT_DESIGNATION:
                ac.set_user_attribute(ids, ATTRIBUT_DESIGNATION, designation(longueur_mm))
                if not (ac.get_user_attribute_name(ATTRIBUT_DESIGNATION) or "").strip():
                    ac.set_user_attribute_name(ATTRIBUT_DESIGNATION, TITRE_DESIGNATION)
            if COULEUR is not None and vc is not None:
                vc.set_color(ids, COULEUR)
            if REGROUPER and len(ids) > 1:
                ec.join_elements(ids)
    finally:
        try:
            uc.enable_auto_display_refresh()
        except Exception:
            pass

    if echecs:
        uc.print_error("PoteauMetrix : problème sur " + ", ".join(echecs))
    return ids


def main():
    import utility_controller as uc

    texte = uc.get_user_string_with_default_value(
        "Poteau Metrix : référence (KPT1 à KPT8) ou longueur en m", "KPT4")
    if not (texte or "").strip():
        return
    try:
        reference, longueur = lire_saisie(texte)
    except ValueError as err:
        uc.print_error("PoteauMetrix : saisie « %s » non comprise (%s)" % (texte, err))
        return

    uc.print_to_console("PoteauMetrix : cliquez le point d'insertion du poteau %s"
                        % (reference or designation(longueur)))
    point = uc.get_user_point()
    ids = creer_poteau(point, longueur, reference)
    poids = poids_estime(longueur)
    msg = "PoteauMetrix : %s créé (%d éléments, %.2f kg théoriques" % (
        reference or designation(longueur), len(ids), poids)
    if reference and POTEAUX[reference][1]:
        msg += ", plan APM %.1f kg" % POTEAUX[reference][1]
    uc.print_to_console(msg + ")")


if __name__ == "__main__":
    main()
