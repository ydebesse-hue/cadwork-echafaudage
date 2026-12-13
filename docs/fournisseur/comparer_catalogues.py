# -*- coding: utf-8 -*-
"""
Compare le tableau des pieces du site Altrad Plettac Mefran
(pieces_metrix_site_apm.csv) avec le catalogue MTX.

Utilisation (dans une invite de commandes, depuis ce dossier) :
    python comparer_catalogues.py  chemin\\vers\\catalogue_metrix.csv
    python comparer_catalogues.py  F:\\EE-MTX\\MTX\\MTX_catalogue.txt

Le second fichier peut etre :
  - catalogue_metrix.csv (separateur ;, une colonne de references et,
    si elle existe, une colonne dont l'en-tete contient "poids") ;
  - MTX_catalogue.txt brut (reference,poids,nb_points,DESIGNATION,classe).

Resultat : comparaison_site_mtx.csv a cote de ce script, avec pour chaque
reference : present sur le site, present dans MTX, poids site, poids MTX,
ecart en kg, et un statut (OK / ECART POIDS / SITE SEUL / MTX SEUL).
"""
import csv
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ICI, "pieces_metrix_site_apm.csv")
SORTIE = os.path.join(ICI, "comparaison_site_mtx.csv")
TOLERANCE_KG = 0.15
REF_RE = re.compile(r"^[A-Z0-9][A-Z0-9_+\-]{2,}$")


def nombre(txt):
    txt = (txt or "").strip().replace(",", ".")
    try:
        return float(txt)
    except ValueError:
        return None


def lire_texte(chemin):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            with open(chemin, encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise ValueError("Encodage illisible : " + chemin)


def lire_site():
    with open(SITE, encoding="utf-8-sig", newline="") as f:
        return {r["reference"].upper(): r for r in csv.DictReader(f, delimiter=";")}


def lire_mtx(chemin):
    """Renvoie {reference: (poids ou None, designation)}."""
    texte = lire_texte(chemin)
    lignes = [l for l in texte.splitlines() if l.strip()]
    res = {}
    if chemin.lower().endswith(".txt"):
        # MTX_catalogue.txt : ref,poids,nb_points,DESIGNATION,classe
        for l in lignes:
            p = l.split(",")
            if len(p) >= 4 and REF_RE.match(p[0].strip().upper()):
                res[p[0].strip().upper()] = (nombre(p[1]), p[3].strip())
        return res
    sep = ";" if lignes[0].count(";") >= lignes[0].count(",") else ","
    lecteur = list(csv.reader(lignes, delimiter=sep))
    entete = [c.strip().lower().replace("\u00e9", "e").replace("\ufeff", "") for c in lecteur[0]]
    donnees = lecteur[1:]
    # colonne reference : en-tete "ref..." sinon la 1re colonne qui ressemble a des references
    i_ref = next((i for i, c in enumerate(entete) if c.startswith("ref")), None)
    if i_ref is None:
        i_ref = next(i for i in range(len(entete))
                     if sum(1 for d in donnees[:50] if i < len(d) and REF_RE.match(d[i].strip().upper())) > len(donnees[:50]) // 2)
    i_poids = next((i for i, c in enumerate(entete) if "poids" in c or "kg" in c), None)
    i_des = next((i for i, c in enumerate(entete) if "design" in c or "libel" in c), None)
    for d in donnees:
        if i_ref >= len(d):
            continue
        ref = d[i_ref].strip().upper()
        if not ref:
            continue
        poids = nombre(d[i_poids]) if i_poids is not None and i_poids < len(d) else None
        des = d[i_des].strip() if i_des is not None and i_des < len(d) else ""
        res[ref] = (poids, des)
    return res


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    site = lire_site()
    mtx = lire_mtx(sys.argv[1])
    refs = sorted(set(site) | set(mtx))
    compte = {}
    with open(SORTIE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["reference", "statut", "designation_site", "designation_mtx",
                    "poids_site_kg", "poids_mtx_kg", "ecart_kg", "remarque_site"])
        for ref in refs:
            s = site.get(ref)
            m = mtx.get(ref)
            ps = nombre(s["poids_kg"]) if s else None
            pm = m[0] if m else None
            ecart = round(ps - pm, 2) if ps is not None and pm is not None else ""
            if s and not m:
                statut = "SITE SEUL"
            elif m and not s:
                statut = "MTX SEUL"
            elif ecart != "" and abs(ecart) > TOLERANCE_KG:
                statut = "ECART POIDS"
            else:
                statut = "OK"
            compte[statut] = compte.get(statut, 0) + 1
            w.writerow([ref, statut, s["designation"] if s else "", m[1] if m else "",
                        "" if ps is None else ps, "" if pm is None else pm, ecart,
                        s["remarque"] if s else ""])
    print("References site : %d, MTX : %d" % (len(site), len(mtx)))
    for k in ("OK", "ECART POIDS", "SITE SEUL", "MTX SEUL"):
        print("  %-12s %d" % (k, compte.get(k, 0)))
    print("Resultat : " + SORTIE)


if __name__ == "__main__":
    main()
