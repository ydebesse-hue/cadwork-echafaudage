# -*- coding: utf-8 -*-
"""
PaletteEchafaudage - palette de pose de pièces d'échafaudage (.3dc) pour cadwork 3D.

Version 0.2 (prototype)
  - fenêtre calée sur le bord droit de cadwork, toujours au premier plan ;
  - catégories construites automatiquement à partir des noms de fichiers .3dc du catalogue ;
  - vignettes : image PNG du dossier "apercus" (même nom que le .3dc) si elle existe,
    sinon un dessin simple selon le type de pièce ;
  - pose "Au curseur" (glisser natif cadwork : la pièce suit la souris, clic pour la poser),
    "Point" (1 clic) ou "Entre 2 points" (la pièce s'oriente du 1er vers le 2e clic) ;
  - rotation 0/90/180/270° choisie avant la pose + bouton "Tourner la dernière pièce" ;
  - option "Poser en série" : on enchaîne les poses jusqu'à Échap.

Chargement plus rapide (v0.2) :
  - les .3dc sont recopiés une fois du réseau vers un cache local (%LOCALAPPDATA%) ;
  - import sans plans 2D, scènes ni solides d'export ;
  - à partir de la 2e pose d'une même pièce, on COPIE la dernière posée au lieu de relire le fichier.

Convention : chaque .3dc est posé par son ORIGINE (0,0,0) sur le point cliqué
(cf. test Poteau 2m : rosaces à 500/1000/1500/2000 mm de l'origine).
Unités : millimètres.
"""

import os
import math
import shutil
import tempfile
import threading
import tkinter as tk

import cadwork
import element_controller as ec
import attribute_controller as ac
import geometry_controller as gc
import file_controller as fc
import utility_controller as uc

try:
    import visualization_controller as vc
except Exception:  # pragma: no cover
    vc = None


# =========================================================================== réglages

DOSSIER_CATALOGUE = r"O:\Logiciels\BE\1_Cadwork\0_CATALOGUE-USERPROFIL\cadwork.cat\catalog_3d\4-Echafaudage"
SOUS_DOSSIER_CATALOGUE = os.path.join("catalog_3d", "4-Echafaudage")  # relatif au catalogue utilisateur
CACHE_LOCAL = os.path.join(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir(),
                           "PaletteEchafaudage", "cache")

LARGEUR_PANNEAU = 380          # px
NOMMER_ELEMENTS = True         # donne le nom du fichier aux éléments importés sans nom
POSES_MAX_EN_SERIE = 200       # garde-fou

# Catégories : (identifiant, libellé, mots-clés cherchés dans le nom du fichier)
CATEGORIES = [
    ("poteaux", "Poteaux", ("poteau",)),
    ("lisses", "Lisses", ("lisse",)),
    ("pieds", "Pieds & socles", ("embase", "socle", "pied", "verin", "vérin")),
    ("diagonales", "Diagonales", ("diagonale",)),
    ("planchers", "Planchers", ("plancher",)),
    ("gardecorps", "Garde-corps", ("garde", "plinthe")),
    ("poutres", "Poutres", ("poutre",)),
    ("consoles", "Consoles", ("console",)),
    ("accessoires", "Accessoires", ("collier", "amarrage", "ancrage")),
    ("divers", "Divers", ()),
]

# Couleurs (thème sombre proche de cadwork)
C_FOND = "#25272b"
C_FOND_2 = "#2d3035"
C_FOND_3 = "#1d1f22"
C_BORD = "#3b3f45"
C_TEXTE = "#e6e7e9"
C_TEXTE_2 = "#a3a7ad"
C_ACCENT = "#f0b75a"
C_SELECTION = "#3a3420"
C_DESSIN = "#d4d7db"

POLICE = ("Segoe UI", 10)
POLICE_GRAS = ("Segoe UI", 10, "bold")
POLICE_TITRE = ("Segoe UI", 11, "bold")
POLICE_PETITE = ("Segoe UI", 8)


# =========================================================================== catalogue

def sans_accents(texte):
    table = str.maketrans("àâäéèêëîïôöùûüç", "aaaeeeeiioouuuc")
    return texte.lower().translate(table)


def dossier_catalogue():
    if os.path.isdir(DOSSIER_CATALOGUE):
        return DOSSIER_CATALOGUE
    try:
        base = uc.get_user_catalog_path()
        for candidat in (os.path.join(base, SOUS_DOSSIER_CATALOGUE),
                         os.path.join(base, "cadwork.cat", SOUS_DOSSIER_CATALOGUE)):
            if os.path.isdir(candidat):
                return candidat
    except Exception:
        pass
    return None


def cle_tri(nom):
    """Tri naturel : 'Poteau 0,5m' < 'Poteau 1m' < 'Poteau 1,5m' < 'Poteau 2m'."""
    import re
    n = sans_accents(nom)
    m = re.search(r"(\d+(?:[.,]\d+)?)", n)
    if not m:
        return (n, 0.0)
    return (n[:m.start()], float(m.group(1).replace(",", ".")), n[m.end():])


def type_de_piece(nom):
    n = sans_accents(nom)
    for mot, genre in (("poteau", "poteau"), ("lisse", "lisse"), ("embase", "embase"),
                       ("socle", "socle"), ("verin", "socle"), ("pied", "pieds"),
                       ("poutre", "poutre"), ("collier", "collier"), ("diagonale", "diagonale"),
                       ("plancher", "plancher")):
        if mot in n:
            return genre
    return "autre"


def lire_catalogue(dossier):
    """Renvoie {id_categorie: [pièce, ...]} ; une pièce = dict(nom, fichier, genre, apercu)."""
    pieces = {c[0]: [] for c in CATEGORIES}
    if not dossier:
        return pieces
    dossier_apercus = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apercus")
    for fichier in sorted(os.listdir(dossier), key=cle_tri):
        if not fichier.lower().endswith(".3dc"):
            continue
        nom = os.path.splitext(fichier)[0]
        n = sans_accents(nom)
        categorie = "divers"
        for cid, _, mots in CATEGORIES:
            if any(sans_accents(m) in n for m in mots):
                categorie = cid
                break
        apercu = os.path.join(dossier_apercus, nom + ".png")
        pieces[categorie].append({
            "nom": nom,
            "fichier": os.path.join(dossier, fichier),
            "genre": type_de_piece(nom),
            "apercu": apercu if os.path.isfile(apercu) else None,
        })
    return pieces


# =========================================================================== pose dans cadwork

def point(x, y, z):
    return cadwork.point_3d(float(x), float(y), float(z))


def axe_principal(ids):
    """Direction horizontale (angle en radians) de l'élément le plus long de la pièce."""
    meilleur, lmax = None, -1.0
    for i in ids:
        try:
            longueur = gc.get_length(i)
            p1, p2 = gc.get_p1(i), gc.get_p2(i)
        except Exception:
            continue
        dx, dy = p2.x - p1.x, p2.y - p1.y
        if math.hypot(dx, dy) < 1.0:   # élément vertical : ne donne pas de direction
            continue
        if longueur > lmax:
            meilleur, lmax = math.atan2(dy, dx), longueur
    return meilleur, lmax


def nommer(ids, nom):
    if not NOMMER_ELEMENTS:
        return
    sans_nom = []
    for i in ids:
        try:
            if not ac.get_name(i):
                sans_nom.append(i)
        except Exception:
            pass
    if sans_nom:
        try:
            ac.set_name(sans_nom, nom)
        except Exception:
            pass


def copie_locale(fichier):
    """Copie le .3dc du réseau vers le cache local (une seule fois, ou s'il a changé)."""
    try:
        os.makedirs(CACHE_LOCAL, exist_ok=True)
        dest = os.path.join(CACHE_LOCAL, os.path.basename(fichier))
        src = os.stat(fichier)
        if (not os.path.isfile(dest) or int(os.path.getmtime(dest)) != int(src.st_mtime)
                or os.path.getsize(dest) != src.st_size):
            shutil.copy2(fichier, dest)
        return dest
    except Exception:
        return fichier


def precharger(catalogue):
    """Remplit le cache local en tâche de fond (simple copie de fichiers, pas d'appel à cadwork)."""
    for pieces in catalogue.values():
        for p in pieces:
            copie_locale(p["fichier"])


def importer(piece):
    chemin = copie_locale(piece["fichier"])
    ids = None
    try:
        options = fc.get_import_3dc_options()
        options.set_import_saved_2d_planes(False)
        options.set_import_saved_scenes(False)
        options.set_import_export_solids(False)
        ids = fc.import_3dc_file_with_options(chemin, options)
    except Exception:
        ids = None
    if not ids:
        ids = fc.import_3dc_file(chemin)
    if not ids:
        raise RuntimeError("aucun élément importé depuis " + os.path.basename(piece["fichier"]))
    return list(ids)


# Dernier exemplaire posé de chaque pièce : fichier -> (ids, origine, rotation en degrés)
MODELES = {}
DERNIERE = {"ids": None, "origine": None, "fichier": None}


def elements_existent(ids):
    try:
        return all(ec.check_element_id(i) for i in ids)
    except Exception:
        return False


def obtenir_exemplaire(piece):
    """Copie la dernière pièce identique posée (rapide) ; sinon importe le fichier."""
    modele = MODELES.get(piece["fichier"])
    if modele and elements_existent(modele[0]):
        try:
            ids = list(ec.copy_elements(modele[0], point(0, 0, 0)))
            if ids:
                return ids, modele[1], modele[2]
        except Exception:
            pass
    return importer(piece), point(0, 0, 0), 0


def orienter(ids, origine, rotation_actuelle, rotation_voulue):
    delta = (rotation_voulue - rotation_actuelle) % 360
    if delta:
        ec.rotate_elements(ids, origine, point(0, 0, 1), math.radians(delta))


def memoriser(piece, ids, origine, rotation):
    MODELES[piece["fichier"]] = (ids, origine, rotation)
    DERNIERE.update(ids=ids, origine=origine, fichier=piece["fichier"])


def poser_au_curseur(piece, rotation_deg):
    """La pièce suit le curseur (glisser natif cadwork) ; renvoie None si la pose est annulée."""
    ids, origine, rot0 = obtenir_exemplaire(piece)
    orienter(ids, origine, rot0, rotation_deg)
    avant = gc.get_p1(ids[0])
    rafraichir()
    ec.glide_elements(ids, origine)
    apres = gc.get_p1(ids[0])
    d = (apres.x - avant.x, apres.y - avant.y, apres.z - avant.z)
    if abs(d[0]) < 0.01 and abs(d[1]) < 0.01 and abs(d[2]) < 0.01:
        # rien n'a bougé : Échap pendant le glisser -> on retire l'exemplaire
        try:
            ec.delete_elements(ids)
        except Exception:
            pass
        return None
    nouvelle_origine = point(origine.x + d[0], origine.y + d[1], origine.z + d[2])
    nommer(ids, piece["nom"])
    memoriser(piece, ids, nouvelle_origine, rotation_deg)
    return ids


def poser_en_point(piece, cible, rotation_deg):
    ids, origine, rot0 = obtenir_exemplaire(piece)
    orienter(ids, origine, rot0, rotation_deg)
    ec.move_element(ids, point(cible.x - origine.x, cible.y - origine.y, cible.z - origine.z))
    nommer(ids, piece["nom"])
    memoriser(piece, ids, point(cible.x, cible.y, cible.z), rotation_deg)
    return ids, ""


def tourner_derniere(angle_deg):
    ids, origine = DERNIERE["ids"], DERNIERE["origine"]
    if not ids or not elements_existent(ids):
        return False
    ec.rotate_elements(ids, origine, point(0, 0, 1), math.radians(angle_deg))
    try:
        ec.add_modified_elements_to_undo(ids)
    except Exception:
        pass
    fichier = DERNIERE["fichier"]
    if fichier in MODELES and MODELES[fichier][0] == ids:
        MODELES[fichier] = (ids, origine, (MODELES[fichier][2] + angle_deg) % 360)
    rafraichir()
    return True


def poser_entre_deux_points(piece, depart, arrivee):
    ids = importer(piece)
    angle_piece, longueur = axe_principal(ids)
    angle_cible = math.atan2(arrivee.y - depart.y, arrivee.x - depart.x)
    if angle_piece is not None:
        ec.rotate_elements(ids, point(0, 0, 0), point(0, 0, 1), angle_cible - angle_piece)
    ec.move_element(ids, point(depart.x, depart.y, depart.z))
    nommer(ids, piece["nom"])
    DERNIERE.update(ids=ids, origine=point(depart.x, depart.y, depart.z), fichier=None)
    distance = math.hypot(arrivee.x - depart.x, arrivee.y - depart.y)
    remarque = ""
    if angle_piece is None:
        remarque = "pièce sans axe horizontal : orientation non modifiée"
    elif abs(distance - longueur) > 5.0:
        remarque = f"écart : {distance:.0f} mm entre les points, pièce de {longueur:.0f} mm"
    return ids, remarque


def demander_point(message):
    uc.print_message(message, 1, 1)
    try:
        p = uc.get_user_point()
    except Exception:
        return None
    return p


def rafraichir():
    if vc is not None:
        try:
            vc.refresh()
        except Exception:
            pass


# =========================================================================== vignettes dessinées

def dessiner(canvas, genre, w, h):
    c, s = C_DESSIN, dict(fill=C_DESSIN, width=2)
    cx, cy = w / 2, h / 2
    if genre == "poteau":
        canvas.create_line(cx, 6, cx, h - 6, fill=c, width=5)
        for y in (h * 0.25, h * 0.5, h * 0.75):
            canvas.create_oval(cx - 12, y - 4, cx + 12, y + 4, outline=c, width=2)
    elif genre == "lisse":
        canvas.create_line(16, cy, w - 16, cy, fill=c, width=5)
        canvas.create_rectangle(6, cy - 8, 16, cy + 8, outline=c, width=2)
        canvas.create_rectangle(w - 16, cy - 8, w - 6, cy + 8, outline=c, width=2)
    elif genre == "embase":
        canvas.create_line(cx, 10, cx, h - 14, fill=c, width=5)
        canvas.create_oval(cx - 12, 20, cx + 12, 28, outline=c, width=2)
        canvas.create_rectangle(cx - 10, h - 14, cx + 10, h - 8, outline=c, width=2)
    elif genre == "socle":
        canvas.create_line(cx, 6, cx, h - 26, **s)
        for y in range(12, int(h - 30), 8):
            canvas.create_line(cx - 4, y, cx + 4, y + 4, **s)
        canvas.create_rectangle(cx - 8, h - 30, cx + 8, h - 24, outline=c, width=2)
        canvas.create_rectangle(cx - 16, h - 22, cx + 16, h - 18, outline=c, width=2)
        canvas.create_polygon(cx - 20, h - 6, cx + 20, h - 6, cx + 20, h - 14, outline=c, fill="", width=2)
    elif genre == "pieds":
        canvas.create_line(cx, 8, cx, h - 12, **s)
        canvas.create_rectangle(cx - 18, h - 12, cx + 18, h - 6, outline=c, width=2)
    elif genre == "collier":
        canvas.create_oval(cx - 18, cy - 14, cx + 10, cy + 14, outline=c, width=4)
        canvas.create_line(cx + 10, cy - 6, cx + 22, cy - 6, cx + 22, cy + 6, cx + 10, cy + 6, **s)
    elif genre == "poutre":
        canvas.create_line(8, 12, w - 8, 12, fill=c, width=4)
        canvas.create_line(8, h - 12, w - 8, h - 12, fill=c, width=4)
        pas = (w - 16) / 8
        pts = []
        for k in range(9):
            pts += [8 + k * pas, (h - 12) if k % 2 == 0 else 12]
        canvas.create_line(*pts, **s)
    elif genre == "diagonale":
        canvas.create_line(12, h - 10, w - 12, 10, fill=c, width=4)
    elif genre == "plancher":
        canvas.create_rectangle(10, cy - 10, w - 10, cy + 10, outline=c, width=2)
        for x in range(20, int(w - 10), 14):
            canvas.create_line(x, cy - 10, x, cy + 10, fill=c)
    else:
        canvas.create_rectangle(cx - 18, cy - 18, cx + 18, cy + 18, outline=c, width=2)
        canvas.create_text(cx, cy, text="3dc", fill=c, font=POLICE_PETITE)


def piece_large(genre):
    return genre in ("lisse", "poutre", "diagonale", "plancher")


# =========================================================================== fenêtre

class Palette(tk.Frame):

    def __init__(self, racine):
        super().__init__(racine, bg=C_FOND)
        self.racine = racine
        self.dossier = dossier_catalogue()
        self.catalogue = lire_catalogue(self.dossier)
        premiere = next((cid for cid, _, _ in CATEGORIES if self.catalogue[cid]), "poteaux")
        self.categorie = premiere
        self.selection = self.catalogue[premiere][0] if self.catalogue[premiere] else None
        self.mode = tk.StringVar(value="curseur")
        self.rotation = tk.IntVar(value=0)
        self.serie = tk.BooleanVar(value=True)
        self.filtre = tk.StringVar()
        self.filtre.trace_add("write", lambda *a: self.afficher_pieces())
        self.images = []  # garde les PhotoImage en mémoire

        self.construire()
        self.afficher_categories()
        self.afficher_pieces()
        self.afficher_selection()
        if not self.dossier:
            self.statut("Catalogue introuvable : vérifier DOSSIER_CATALOGUE dans le script.", erreur=True)
        else:
            threading.Thread(target=precharger, args=(self.catalogue,), daemon=True).start()

    # ------------------------------------------------------------------ construction

    def construire(self):
        self.pack(fill="both", expand=True)

        titre = tk.Frame(self, bg=C_FOND_2, height=40)
        titre.pack(fill="x")
        tk.Label(titre, text="Échafaudage Metrix", bg=C_FOND_2, fg=C_TEXTE,
                 font=POLICE_TITRE).pack(side="left", padx=12, pady=8)
        tk.Button(titre, text="✕", command=self.racine.destroy, bg=C_FOND_2, fg=C_TEXTE,
                  activebackground=C_BORD, activeforeground=C_TEXTE, relief="flat",
                  bd=0, width=3, cursor="hand2").pack(side="right", padx=6)
        tk.Button(titre, text="⟳", command=self.recharger, bg=C_FOND_2, fg=C_TEXTE,
                  activebackground=C_BORD, activeforeground=C_TEXTE, relief="flat",
                  bd=0, width=3, cursor="hand2").pack(side="right")

        zone_filtre = tk.Frame(self, bg=C_FOND)
        zone_filtre.pack(fill="x", padx=12, pady=10)
        tk.Label(zone_filtre, text="Filtrer", bg=C_FOND, fg=C_TEXTE_2, font=POLICE_PETITE).pack(anchor="w")
        tk.Entry(zone_filtre, textvariable=self.filtre, bg=C_FOND_3, fg=C_TEXTE,
                 insertbackground=C_TEXTE, relief="flat", font=POLICE,
                 highlightthickness=1, highlightbackground=C_BORD,
                 highlightcolor=C_ACCENT).pack(fill="x", ipady=5)

        milieu = tk.Frame(self, bg=C_FOND)
        milieu.pack(fill="both", expand=True)

        self.colonne_categories = tk.Frame(milieu, bg=C_FOND, width=120)
        self.colonne_categories.pack(side="left", fill="y", padx=(8, 0))
        self.colonne_categories.pack_propagate(False)
        tk.Frame(milieu, bg=C_BORD, width=1).pack(side="left", fill="y", padx=(8, 0))

        zone_pieces = tk.Frame(milieu, bg=C_FOND)
        zone_pieces.pack(side="left", fill="both", expand=True)
        self.toile = tk.Canvas(zone_pieces, bg=C_FOND, highlightthickness=0)
        barre = tk.Scrollbar(zone_pieces, orient="vertical", command=self.toile.yview)
        self.toile.configure(yscrollcommand=barre.set)
        barre.pack(side="right", fill="y")
        self.toile.pack(side="left", fill="both", expand=True)
        self.grille = tk.Frame(self.toile, bg=C_FOND)
        self.toile.create_window((0, 0), window=self.grille, anchor="nw")
        self.grille.bind("<Configure>", lambda e: self.toile.configure(scrollregion=self.toile.bbox("all")))
        self.toile.bind_all("<MouseWheel>", lambda e: self.toile.yview_scroll(int(-e.delta / 120), "units"))

        self.construire_bas()

    def construire_bas(self):
        tk.Frame(self, bg=C_BORD, height=1).pack(fill="x")
        bas = tk.Frame(self, bg=C_FOND_2)
        bas.pack(fill="x")
        interieur = tk.Frame(bas, bg=C_FOND_2)
        interieur.pack(fill="x", padx=14, pady=10)

        self.label_selection = tk.Label(interieur, text="", bg=C_FOND_2, fg=C_TEXTE,
                                        font=POLICE_GRAS, anchor="w")
        self.label_selection.pack(fill="x")
        self.label_fichier = tk.Label(interieur, text="", bg=C_FOND_2, fg=C_TEXTE_2,
                                      font=POLICE_PETITE, anchor="w")
        self.label_fichier.pack(fill="x", pady=(0, 8))

        tk.Label(interieur, text="Mode de pose", bg=C_FOND_2, fg=C_TEXTE_2,
                 font=POLICE_PETITE, anchor="w").pack(fill="x")
        ligne = tk.Frame(interieur, bg=C_FOND_2)
        ligne.pack(fill="x", pady=(2, 8))
        self.boutons_mode = {}
        for valeur, texte in (("curseur", "Au curseur"), ("point", "Point"), ("deux", "Entre 2 pts")):
            b = tk.Radiobutton(ligne, text=texte, value=valeur, variable=self.mode,
                               indicatoron=False, command=self.maj_options, font=POLICE,
                               relief="flat", bd=0, cursor="hand2", pady=5)
            b.pack(side="left", fill="x", expand=True, padx=(0, 4))
            self.boutons_mode[valeur] = b

        tk.Label(interieur, text="Rotation dans le plan", bg=C_FOND_2, fg=C_TEXTE_2,
                 font=POLICE_PETITE, anchor="w").pack(fill="x")
        ligne = tk.Frame(interieur, bg=C_FOND_2)
        ligne.pack(fill="x", pady=(2, 8))
        self.boutons_rotation = {}
        for angle in (0, 90, 180, 270):
            b = tk.Radiobutton(ligne, text=f"{angle}°", value=angle, variable=self.rotation,
                               indicatoron=False, command=self.maj_options, font=POLICE,
                               relief="flat", bd=0, cursor="hand2", pady=5)
            b.pack(side="left", fill="x", expand=True, padx=(0, 4))
            self.boutons_rotation[angle] = b
        tk.Button(interieur, text="↻  Tourner la dernière pièce de 90°", command=self.tourner,
                  bg=C_FOND_3, fg=C_TEXTE, activebackground=C_BORD, activeforeground=C_TEXTE,
                  relief="flat", bd=0, font=POLICE, cursor="hand2", pady=5).pack(fill="x", pady=(0, 8))

        tk.Checkbutton(interieur, text="Poser en série (jusqu'à Échap)", variable=self.serie,
                       bg=C_FOND_2, fg=C_TEXTE, selectcolor=C_FOND_3, activebackground=C_FOND_2,
                       activeforeground=C_TEXTE, font=POLICE, anchor="w").pack(fill="x", pady=(0, 8))

        self.bouton_poser = tk.Button(interieur, text="Poser dans la vue", command=self.poser,
                                      bg=C_ACCENT, fg="#1b1d20", activebackground="#ffd08a",
                                      activeforeground="#1b1d20", relief="flat", bd=0,
                                      font=POLICE_GRAS, cursor="hand2", pady=9)
        self.bouton_poser.pack(fill="x")

        self.label_statut = tk.Label(interieur, text="", bg=C_FOND_2, fg=C_TEXTE_2,
                                     font=POLICE_PETITE, anchor="w", justify="left",
                                     wraplength=LARGEUR_PANNEAU - 40)
        self.label_statut.pack(fill="x", pady=(8, 0))
        self.maj_options()

    # ------------------------------------------------------------------ affichage

    def afficher_categories(self):
        for w in self.colonne_categories.winfo_children():
            w.destroy()
        for cid, libelle, _ in CATEGORIES:
            n = len(self.catalogue[cid])
            if cid == "divers" and n == 0:
                continue
            actif = cid == self.categorie
            vide = n == 0
            cadre = tk.Frame(self.colonne_categories, bg=C_SELECTION if actif else C_FOND,
                             cursor="arrow" if vide else "hand2")
            cadre.pack(fill="x", pady=1)
            if actif:
                tk.Frame(cadre, bg=C_ACCENT, width=3).pack(side="left", fill="y")
            texte = tk.Frame(cadre, bg=cadre["bg"])
            texte.pack(side="left", fill="x", padx=8, pady=5)
            l1 = tk.Label(texte, text=libelle, bg=cadre["bg"], font=POLICE,
                          fg="#ffe2b0" if actif else (C_TEXTE_2 if vide else C_TEXTE), anchor="w")
            l1.pack(fill="x")
            l2 = tk.Label(texte, text="à venir" if vide else f"{n} pièce{'s' if n > 1 else ''}",
                          bg=cadre["bg"], fg=C_TEXTE_2, font=POLICE_PETITE, anchor="w")
            l2.pack(fill="x")
            if not vide:
                for w in (cadre, texte, l1, l2):
                    w.bind("<Button-1>", lambda e, c=cid: self.choisir_categorie(c))

    def pieces_visibles(self):
        f = sans_accents(self.filtre.get().strip())
        if f:
            tout = [p for cid, _, _ in CATEGORIES for p in self.catalogue[cid]]
            return [p for p in tout if f in sans_accents(p["nom"])]
        return self.catalogue[self.categorie]

    def afficher_pieces(self):
        for w in self.grille.winfo_children():
            w.destroy()
        self.images = []
        pieces = self.pieces_visibles()
        if not pieces:
            tk.Label(self.grille, text="Aucune pièce", bg=C_FOND, fg=C_TEXTE_2,
                     font=POLICE).grid(row=0, column=0, padx=12, pady=12, sticky="w")
            return
        largeur_carte = 92
        ligne, colonne = 0, 0
        for p in pieces:
            large = piece_large(p["genre"])
            if large and colonne == 1:
                ligne, colonne = ligne + 1, 0
            choisie = self.selection is not None and p["fichier"] == self.selection["fichier"]
            cadre = tk.Frame(self.grille, bg=C_SELECTION if choisie else C_FOND_2,
                             highlightthickness=2,
                             highlightbackground=C_ACCENT if choisie else C_FOND_2,
                             cursor="hand2")
            cadre.grid(row=ligne, column=colonne, columnspan=2 if large else 1,
                       padx=4, pady=4, sticky="nsew")
            w = largeur_carte * 2 + 8 if large else largeur_carte
            dessin = tk.Canvas(cadre, width=w, height=70, bg=C_FOND_3, highlightthickness=0)
            dessin.pack(padx=4, pady=(4, 2))
            if p["apercu"]:
                try:
                    img = tk.PhotoImage(file=p["apercu"])
                    facteur = max(1, int(max(img.width() / w, img.height() / 70) + 0.999))
                    if facteur > 1:
                        img = img.subsample(facteur)
                    self.images.append(img)
                    dessin.create_image(w / 2, 35, image=img)
                except Exception:
                    dessiner(dessin, p["genre"], w, 70)
            else:
                dessiner(dessin, p["genre"], w, 70)
            nom = tk.Label(cadre, text=p["nom"], bg=cadre["bg"], fg=C_TEXTE, font=POLICE,
                           anchor="w", justify="left", wraplength=w)
            nom.pack(fill="x", padx=6, pady=(0, 6))
            for widget in (cadre, dessin, nom):
                widget.bind("<Button-1>", lambda e, piece=p: self.choisir_piece(piece))
                widget.bind("<Double-Button-1>", lambda e, piece=p: (self.choisir_piece(piece), self.poser()))
            if large:
                ligne, colonne = ligne + 1, 0
            else:
                colonne += 1
                if colonne == 2:
                    ligne, colonne = ligne + 1, 0
        self.toile.yview_moveto(0)

    def afficher_selection(self):
        if self.selection:
            self.label_selection.config(text=self.selection["nom"])
            self.label_fichier.config(text=os.path.basename(self.selection["fichier"]))
            self.bouton_poser.config(state="normal")
        else:
            self.label_selection.config(text="Aucune pièce sélectionnée")
            self.label_fichier.config(text="")
            self.bouton_poser.config(state="disabled")

    def maj_options(self):
        for valeur, b in self.boutons_mode.items():
            self.style_bouton(b, self.mode.get() == valeur)
        rotation_active = self.mode.get() in ("curseur", "point")
        for angle, b in self.boutons_rotation.items():
            self.style_bouton(b, rotation_active and self.rotation.get() == angle)
            b.config(state="normal" if rotation_active else "disabled")

    @staticmethod
    def style_bouton(b, actif):
        b.config(bg=C_SELECTION if actif else C_FOND_3, fg="#ffe2b0" if actif else C_TEXTE,
                 selectcolor=C_SELECTION, activebackground=C_BORD, activeforeground=C_TEXTE,
                 disabledforeground="#6b7077")

    def statut(self, texte, erreur=False):
        self.label_statut.config(text=texte, fg="#ff9b8a" if erreur else C_TEXTE_2)

    # ------------------------------------------------------------------ actions

    def choisir_categorie(self, cid):
        self.categorie = cid
        self.filtre.set("")
        self.afficher_categories()
        self.afficher_pieces()

    def choisir_piece(self, piece):
        self.selection = piece
        self.afficher_pieces()
        self.afficher_selection()

    def recharger(self):
        self.dossier = dossier_catalogue()
        self.catalogue = lire_catalogue(self.dossier)
        self.afficher_categories()
        self.afficher_pieces()
        self.statut("Catalogue rechargé.")

    def poser(self):
        if not self.selection:
            return
        piece = self.selection
        en_serie = self.serie.get()
        poses, remarques, dernier = 0, [], None
        self.racine.withdraw()  # libère la vue 3D pendant les clics
        try:
            while poses < POSES_MAX_EN_SERIE:
                remarque = ""
                if self.mode.get() == "curseur":
                    uc.print_message(f"{piece['nom']} : cliquer pour poser (Échap pour terminer)", 1, 1)
                    try:
                        ids = poser_au_curseur(piece, self.rotation.get())
                    except Exception as erreur_glisser:
                        if poses == 0:
                            raise RuntimeError(f"mode « Au curseur » indisponible ({erreur_glisser}) : "
                                               "utiliser le mode Point")
                        raise
                    if ids is None:
                        break
                elif self.mode.get() == "point":
                    cible = demander_point(f"{piece['nom']} : cliquer le point de pose (Échap pour terminer)")
                    if cible is None or (dernier is not None and self.meme_point(cible, dernier)):
                        break
                    ids, remarque = poser_en_point(piece, cible, self.rotation.get())
                    dernier = cible
                else:
                    depart = demander_point(f"{piece['nom']} : 1er point (Échap pour terminer)")
                    if depart is None:
                        break
                    arrivee = demander_point(f"{piece['nom']} : 2e point (direction)")
                    if arrivee is None or self.meme_point(depart, arrivee):
                        break
                    ids, remarque = poser_entre_deux_points(piece, depart, arrivee)
                try:
                    ec.add_created_elements_to_undo(ids)
                except Exception:
                    pass
                rafraichir()
                poses += 1
                if remarque:
                    remarques.append(remarque)
                if not en_serie:
                    break
        except Exception as erreur:
            self.statut(f"Erreur pendant la pose : {erreur}", erreur=True)
            self.reafficher()
            return
        self.reafficher()
        texte = f"{poses} × {piece['nom']} posé{'s' if poses > 1 else ''}."
        if remarques:
            texte += " " + remarques[-1]
        self.statut(texte)

    def tourner(self):
        try:
            ok = tourner_derniere(90)
        except Exception as erreur:
            self.statut(f"Rotation impossible : {erreur}", erreur=True)
            return
        self.statut("Dernière pièce tournée de 90°." if ok else "Aucune pièce posée à tourner.")

    @staticmethod
    def meme_point(a, b):
        return abs(a.x - b.x) < 0.5 and abs(a.y - b.y) < 0.5 and abs(a.z - b.z) < 0.5

    def reafficher(self):
        self.racine.deiconify()
        self.racine.lift()
        self.racine.attributes("-topmost", True)


# =========================================================================== placement

def placer_a_droite(racine):
    """Cale la fenêtre sur le bord droit de la fenêtre principale de cadwork."""
    racine.update_idletasks()
    try:
        g = uc.get_3d_main_window_geometry()
        xs = [g.top_left.x, g.top_right.x, g.bottom_left.x, g.bottom_right.x]
        ys = [g.top_left.y, g.top_right.y, g.bottom_left.y, g.bottom_right.y]
        droite, haut, bas = max(xs), min(ys), max(ys)
        hauteur = int(bas - haut) - 80
        x = int(droite) - LARGEUR_PANNEAU - 8
        y = int(haut) + 60
        if hauteur < 400:
            raise ValueError
    except Exception:
        hauteur = racine.winfo_screenheight() - 140
        x = racine.winfo_screenwidth() - LARGEUR_PANNEAU - 10
        y = 60
    racine.geometry(f"{LARGEUR_PANNEAU}x{hauteur}+{x}+{y}")


def main():
    racine = tk.Tk()
    racine.title("Échafaudage Metrix")
    racine.configure(bg=C_FOND)
    racine.attributes("-topmost", True)
    placer_a_droite(racine)
    Palette(racine)
    racine.mainloop()


main()
