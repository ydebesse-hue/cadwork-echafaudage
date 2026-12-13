# -*- coding: utf-8 -*-
"""
PoteauMetrix - génère un poteau standard Metrix (KPT1 à KPT8) en vrais cylindres dans cadwork 3D.

Version 0.1 (essai)
  - demande la référence (KPT1 ... KPT8) ou la longueur en mètres ;
  - demande un point dans la vue 3D : c'est le point d'insertion (origine) du poteau ;
  - crée le tube, les rosaces, l'emboîtement (et un axe), en cylindres cadwork ;
  - nomme les éléments, écrit la référence Plettac dans un attribut utilisateur, regroupe le tout.

Convention (identique à Poteau 2m.3dc et aux IFC MTX) :
  - origine (0,0,0) = point d'insertion, poteau vertical selon +Z ;
  - bas du tube à Z = 100 (hauteur d'embase) ;
  - rosaces tous les 500 mm : Z = 500, 1000, ... , longueur ;
  - haut du tube à Z = longueur + 100, emboîtement au-dessus.

Les cotes marquées "A CONFIRMER" viennent de l'import du .3dc / de valeurs courantes et doivent
être vérifiées sur le plan coté Altrad Plettac Mefran du KPT4.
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
PERCER_ROSACES = True             # trous dans les rosaces (plus réaliste, un peu plus lent)
COULEUR = None                    # n° de couleur cadwork, ou None pour garder la couleur active

# Cotes (mm)
TUBE_DIAMETRE = 48.3              # tube Ø48,3 (norme EN 39)
TUBE_EPAISSEUR = 3.2              # A CONFIRMER sur le plan (3,2 donne un poids proche des 9,89 kg du KPT4)
HAUTEUR_EMBASE = 100.0            # bas du tube au-dessus de l'origine (vu dans le .3dc et l'IFC)
PAS_ROSACES = 500.0               # entraxe des rosaces
ROSACE_DIAMETRE = 124.0           # A CONFIRMER
ROSACE_EPAISSEUR = 10.0           # plaque de 10 mm dans le .3dc
ROSACE_CENTREE = True             # True : la rosace est centrée sur Z = k x 500 ; False : posée dessus
EMBOITEMENT_DIAMETRE = 38.0       # Ø38 dans le .3dc
EMBOITEMENT_EPAISSEUR = 4.0       # A CONFIRMER (0 = cylindre plein)
EMBOITEMENT_LONGUEUR = 180.0      # partie visible au-dessus du tube (Z 2100 -> 2280 pour KPT4)

# Trous des rosaces : (diamètre, distance au centre, angles en degrés). A CONFIRMER sur le plan.
# 4 petits trous à 90° (lisses) et 4 grands trous à 45° (diagonales), approximés par des cercles.
TROUS_ROSACE = [
    (14.0, 43.0, (0, 90, 180, 270)),
    (20.0, 43.0, (45, 135, 225, 315)),
]

DENSITE_ACIER = 7.85e-6           # kg/mm3

# Références Metrix connues (MTX_catalogue.txt) : longueur en m, poids catalogue en kg (None = inconnu ici)
POTEAUX = {
    "KPT1": (0.5, None),
    "KPT2": (1.0, None),
    "KPT3": (1.5, None),
    "KPT4": (2.0, 9.89),
    "KPT5": (2.5, None),
    "KPT6": (3.0, None),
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


def plan_poteau(longueur_mm):
    """Décrit les volumes du poteau, origine au point d'insertion, axe +Z.

    Retourne une liste de dicts : {'role', 'nom', 'diametre', 'z0', 'z1', 'creux' (Ø intérieur ou 0),
    'trous' (liste de (diamètre, x, y))}. Les rosaces sont listées de bas en haut.
    """
    if longueur_mm <= 0:
        raise ValueError("longueur invalide")
    pieces = []
    z_bas = HAUTEUR_EMBASE
    z_haut = HAUTEUR_EMBASE + longueur_mm
    pieces.append({
        "role": "tube", "nom": "Tube", "diametre": TUBE_DIAMETRE,
        "z0": z_bas, "z1": z_haut,
        "creux": TUBE_DIAMETRE - 2 * TUBE_EPAISSEUR, "trous": [],
    })
    nb = int(round(longueur_mm / PAS_ROSACES))
    trous = []
    if PERCER_ROSACES:
        for diam, rayon, angles in TROUS_ROSACE:
            for a in angles:
                r = math.radians(a)
                trous.append((diam, round(rayon * math.cos(r), 6), round(rayon * math.sin(r), 6)))
    for k in range(1, nb + 1):
        z = k * PAS_ROSACES
        z0 = z - ROSACE_EPAISSEUR / 2.0 if ROSACE_CENTREE else z
        pieces.append({
            "role": "rosace", "nom": "Rosace", "diametre": ROSACE_DIAMETRE,
            "z0": z0, "z1": z0 + ROSACE_EPAISSEUR,
            "creux": TUBE_DIAMETRE, "trous": list(trous),
        })
    creux_emb = EMBOITEMENT_DIAMETRE - 2 * EMBOITEMENT_EPAISSEUR if EMBOITEMENT_EPAISSEUR > 0 else 0.0
    pieces.append({
        "role": "emboitement", "nom": "Emboîtement", "diametre": EMBOITEMENT_DIAMETRE,
        "z0": z_haut, "z1": z_haut + EMBOITEMENT_LONGUEUR,
        "creux": creux_emb, "trous": [],
    })
    return pieces


def poids_estime(longueur_mm):
    """Poids théorique (kg) des volumes générés, pour comparaison avec le catalogue."""
    vol = 0.0
    for p in plan_poteau(longueur_mm):
        h = p["z1"] - p["z0"]
        aire = math.pi / 4.0 * (p["diametre"] ** 2 - p["creux"] ** 2)
        aire -= sum(math.pi / 4.0 * d ** 2 for d, _x, _y in p["trous"])
        vol += aire * h
    return vol * DENSITE_ACIER


# ============================================================================ création dans cadwork

def _cylindre(ec, cadwork, diametre, x, y, z0, z1):
    return ec.create_circular_beam_vectors(
        float(diametre), float(z1 - z0),
        cadwork.point_3d(float(x), float(y), float(z0)),
        cadwork.point_3d(0.0, 0.0, 1.0),
        cadwork.point_3d(1.0, 0.0, 0.0),
    )


def _evider(ec, cadwork, piece_id, diametre, x, y, z0, z1):
    """Retire un cylindre (diamètre, axe vertical en x, y) de la pièce. Retourne True si réussi."""
    outil = _cylindre(ec, cadwork, diametre, x, y, z0 - 1.0, z1 + 1.0)
    if not outil:
        return False
    try:
        morceaux = ec.subtract_elements([outil], [piece_id]) or []
        if morceaux:   # ne devrait pas arriver : on ne garde qu'une pièce
            ec.delete_elements(list(morceaux))
        return True
    except Exception:
        return False
    finally:
        ec.delete_elements([outil])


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
            if p["creux"] > 0 and not _evider(ec, cadwork, eid, p["creux"], ox, oy, z0, z1):
                echecs.append(p["nom"] + " (évidement)")
            for d, x, y in p["trous"]:
                if not _evider(ec, cadwork, eid, d, ox + x, oy + y, z0, z1):
                    echecs.append(p["nom"] + " (trou)")
                    break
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
        msg += ", catalogue %.2f kg" % POTEAUX[reference][1]
    uc.print_to_console(msg + ")")


if __name__ == "__main__":
    main()
