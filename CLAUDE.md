# Module échafaudage Metrix pour cadwork 3D — contexte pour Claude Code

## Objectif

Le bureau d'études dessine aujourd'hui ses échafaudages dans **SketchUp avec l'extension MTX** (matériel multidirectionnel **Metrix** d'Altrad Plettac Mefran).
Le but est de créer un **plugin Python pour cadwork 3D** qui reprend les fonctions utiles de MTX. Dans l'ordre :

1. pose de pièces ;
2. listes de matériel ;
3. puis génération de façades et calculs.

Le développement avance par petites étapes testées une à une dans cadwork par l'utilisateur. Communiquer en **français**.

## Environnement

- **cadwork 3D 2026**, API Python officielle (CwAPI3D), documentée sur https://docs.cadwork.com/projects/cwapi3dpython/
  - Les stubs de l'API sont sur GitHub, dans `cwapi3d/cwapi3dpython` (`src/*_controller/__init__.pyi`). Les consulter pour connaître les signatures exactes.
- **Plugin cadwork** = un dossier qui porte le même nom que son `.py`, placé dans le dossier des plugins Python du userprofil cadwork (`API.x64`).
- **Catalogue 3D cadwork** de l'entreprise : `O:\Logiciels\BE\1_Cadwork\0_CATALOGUE-USERPROFIL\cadwork.cat\catalog_3d\4-Echafaudage`
  - Il contient 11 `.3dc` faits main : Collier, Embase, Lisse 1,5m, Lisse 1m, Pieds, Poteau 0,5m / 1m / 1,5m / 2m, Poutre Métrix 0,5x3m, Socle à vérin + cale.
- **Données MTX** sur un disque amovible, `F:\EE-MTX` ou `E:\EE-MTX` selon le PC :
  - `MTX\` : l'installation MTX complète, copiée depuis le dossier Plugins de SketchUp ;
  - `export_ifc\` : les pièces converties en IFC (voir plus bas).
- **SketchUp Pro 2026** est installé sur le PC qui a MTX. Il n'exporte pas en SAT.
- Unités internes de cadwork : **mm**. `rotate_elements` prend un angle en **radians**.

## Fichiers produits

| Fichier | Rôle | État |
|---|---|---|
| `TestImport3dc/TestImport3dc.py` | Importe un `.3dc`, écrit un rapport (éléments, P1/P2, cotes, attributs), puis le pose sur un point cliqué par son origine | **Testé et fonctionnel** dans cadwork 2026 |
| `PaletteEchafaudage/PaletteEchafaudage.py` | Palette tkinter calée à droite de la fenêtre cadwork : catégories automatiques d'après le nom des `.3dc`, vignettes dessinées (ou `apercus/<nom>.png`), filtre, pose | **v0.1 testée et fonctionnelle**. v0.2 livrée, **pas encore de retour utilisateur** |
| `PoteauMetrix/PoteauMetrix.py` | Génère un poteau standard Metrix (KPT1 à KPT8) en cylindres cadwork, d'après les plans cotés APM : tube Ø48,3 creux, rosaces Ø123,5 percées et festonnées tous les 500 mm, emboîtement Ø38 × 200, trous de goupille Ø13,5, axe. Nom, référence en attribut utilisateur 2, désignation en 3, éléments regroupés. Poids théorique KPT4 9,91 kg (plan : 9,9) | v0.2 livrée, testée hors cadwork seulement |
| `MTX_export_ifc.rb` | Script Ruby SketchUp : conversion en lot des `.skp` MTX en IFC, DWG ou OBJ | v3 livrée, voir plus bas |
| `catalogue_metrix.csv` | Catalogue Metrix nettoyé (358 pièces), séparateur `;`, UTF-8 avec BOM | Livré |
| Étude de faisabilité | Doc Claude : inventaire MTX, correspondance avec cadwork, architecture, phasage | Livrée |
| Maquette de la palette | Design Claude (canvas), panneau ancré à droite | Validée (« c'est pas mal ») |

### PaletteEchafaudage v0.2 — fonctionnement

- **Modes de pose :**
  - « Au curseur » : `ec.glide_elements(ids, origine)`, la pièce suit la souris. Une pose est considérée comme annulée par Échap si rien n'a bougé ; la pièce est alors supprimée ;
  - « Point » : `uc.get_user_point()`, puis `move_element` ;
  - « Entre 2 points » : la pièce s'oriente selon l'axe horizontal de son élément le plus long.
- **Rotation** : 0/90/180/270° choisie avant la pose, plus un bouton « Tourner la dernière pièce de 90° ». La rotation *pendant* le glisser n'est pas possible, car l'appel est bloquant.
- **Performance :**
  - cache local des `.3dc` dans `%LOCALAPPDATA%\PaletteEchafaudage\cache`, préchargé dans un thread ;
  - import via `fc.import_3dc_file_with_options` avec `get_import_3dc_options()` et `set_import_saved_2d_planes(False)`, `set_import_saved_scenes(False)`, `set_import_export_solids(False)` ;
  - repli sur `import_3dc_file` ;
  - **copie** (`ec.copy_elements`) de la dernière pièce identique posée au lieu de réimporter. Le dictionnaire `MODELES` garde, par fichier, `(ids, origine, rotation)`.
- Les éléments importés sans nom reçoivent le nom du fichier (`ac.set_name`).
- Placement de la fenêtre : `uc.get_3d_main_window_geometry()`.
- **À valider par l'utilisateur :**
  - le comportement réel de `glide_elements` ;
  - la sortie par Échap de `get_user_point` ;
  - le blocage éventuel de la vue 3D quand la fenêtre tkinter est ouverte.

## Constats techniques

### Test d'import de `Poteau 2m.3dc`

- 7 éléments :
  - tube Ø48,3 de Z 100 à Z 2100 ;
  - 4 rosaces (plaques de 10 mm) à Z 500, 1000, 1500 et 2000 ;
  - emboîtement Ø38 de Z 2100 à Z 2280 ;
  - un élément « Axes » de Z 0 à Z 2000.
- **La pièce arrive à ses coordonnées d'origine, verticale selon Z. L'origine (0,0,0) est le point d'insertion**, et les rosaces sont sur des multiples de 500 mm.
- Convention retenue : **poser l'origine du fichier sur le point cliqué**.
- Aucun nom, groupe ou référence sur les éléments. L'attribut utilisateur 1 (« Usinage ») contient « Layer IFC non défini » : prendre un autre numéro d'attribut pour la référence.
- Les 100 mm sous le tube correspondent probablement à la hauteur d'embase. Question posée à l'utilisateur, sans réponse.

### Plans cotés APM des pièces

- Téléchargés sur le PC de l'utilisateur dans `C:\Users\ydebe\Downloads\EE\doc_APM\5_Plans_pieces\` : `<REF> - 1.jpg` (rendu 3D) et `<REF> - 2.jpg` (plan coté), plus `index.csv`.
- Poteau (plans KPT1, KPT4, KPT6) : tube Ø48,3 ; 1re rosace à 40 cm du bas du tube, puis tous les 50 cm, dernière à 10 cm du haut ; emboîtement Ø38 de 20 cm (le `.3dc` avait 18) ; trous de goupille Ø13,5 à 3,5 cm du bas du tube et 3,5 cm au-dessus du haut. Poids KPT4 9,9 kg, KPT6 14,4 kg.
- Rosace (plan KEMB) : Ø123,5, 4 petits trous oblongs dans les axes, 4 grands trous à 45°, contour à 8 lobes.
- Non cotés : épaisseur du tube (3,2 retenu, cohérent avec les poids), épaisseur de la rosace, forme exacte des trous.

### Données MTX (`EE-MTX\MTX\`)

- `MTX_catalogue.txt` (latin-1), une ligne par pièce : `référence,poids_kg,nb_points_insertion,DÉSIGNATION,classe`. Exemple : `KPT4,9.89,1,POTEAU_STANDARD_METRIX_DE_2.00_M,poteau`.
  - **1 point d'insertion** = pièce verticale (origine).
  - **2 points** = pièce horizontale ou diagonale : le 1er point est l'origine, le 2e sert à orienter.
  - C'est la convention du manuel MTX, p. 332.
- `MTX_bibliotheque_(non_classee)\` : 845 `.skp`, un par référence (`KPT4.skp`…). S'y ajoutent des variantes (`_ser`, `_ecr`, `_bou_`, `+150`…).
- `MTX_bibliotheque_(par_classe)\<classe>\` : 26 classes. Chacune contient une vignette `.jpg` par référence, utilisable dans la palette, et un `<classe>.txt`.
- Autres fichiers utiles :
  - `MTX_charges_admissibles.txt`, `MTX_groupes.txt` (assemblages) ;
  - `NOTICE DE MONTAGE METRIX.pdf` ;
  - notes de calcul `NDC_*.pdf`.
- Exemples de références :
  - poteaux : KPT1…KPT8 (0,5 à 4 m) ;
  - lisses : KLC… ;
  - diagonales : KDV…/KDE… ;
  - planchers : KMC…/KMH… ;
  - plinthes : KPI…/KCI… ;
  - garde-corps : KGH…/KGL… ;
  - embase : KEMB ;
  - poutres : XPC/XPL (H40), KPX (H50), XGC (H70).

### Conversion IFC (`MTX_export_ifc.rb`)

- Les premières versions ouvraient chaque `.skp` (`Sketchup.open_file`) puis exportaient. **466 fichiers sur 844 ont été exportés**, et l'export s'est arrêté après `KRS4`, probablement par saturation de SketchUp.
- **Les IFC sont en IFC4, en mètres, avec un `IfcMember` par pièce nommé par sa référence, et les origines sont conservées :**
  - KPT4 : vertical, Z de 100 à 2280 ;
  - KLC3 : selon X, entre 0 et 1500 ;
  - KDV3 : de (0,0) à (1500,2000).
- La géométrie est un maillage `IfcPolygonalFaceSet`. **L'utilisateur juge le rendu « pas fou »** : les dessins d'origine sont en basse définition (tubes facettés).
- Pièces sorties sans volume, avec seulement une ligne d'axe : **KLC4, KGH4**, et KMA4 presque vide.
- **v3 du script** (non encore lancée par l'utilisateur) :
  - charge chaque `.skp` comme composant (`definitions.load`) dans un modèle vide, exporte, puis purge ;
  - ré-affiche les éléments cachés si la pièce n'a aucune face visible ;
  - utilise les options d'export de SketchUp 2026 (`:ifc_version`, `:tessellated_geometry`…) ;
  - variantes : `ifc4_tess`, `ifc4_body`, `ifc2x3`, `dwg`, `obj` ;
  - `MTXExport.essai_rendu` exporte KPT4, KLC3, KMC3 et KDV3 dans toutes les variantes, dans `export_essais\`, pour comparer dans cadwork ;
  - autres commandes : `MTXExport.lancer` (reprise), `MTXExport.refaire('KLC4',…)`, `MTXExport.tout_refaire`.
- Le script doit rester en **ASCII avec fins de ligne CRLF**. Une version avec accents a provoqué une erreur `NameError … 'w'` à la ligne 1 dans SketchUp.

## Prochaines étapes

1. Récupérer le résultat de `MTXExport.essai_rendu`, choisir la variante d'export, puis lancer l'export complet.
2. Si le rendu reste insuffisant : **générer les pièces courantes directement dans cadwork**, avec de vrais cylindres (`create_circular_beam_vectors`…), à partir du catalogue (référence, longueur, poids). Familles concernées : poteaux, lisses, diagonales, planchers, plinthes, garde-corps. Les pièces complexes (escaliers, consoles, accessoires) restent en IFC.
3. Faire lire `MTX_catalogue.txt` par la palette : classes, désignations, poids, mode de pose selon le nombre de points d'insertion. Vignettes : les `.jpg` « par classe ». Fichiers nommés par référence.
4. Mettre la **référence Plettac en attribut utilisateur** sur chaque pièce posée.
5. Produire une liste de matériel cadwork et un export au format Plettac Vision : fichier texte, 2 colonnes `quantité<TAB>code`.
6. Plus tard : génération automatique d'une façade, descente de charges, colisage.

## Points d'attention

- **Droits** : la bibliothèque `.skp` et les données MTX appartiennent à l'auteur de MTX et à Altrad Plettac Mefran. Un e-mail de demande des fichiers 3D a été préparé pour le service technique d'APM, sans réponse connue à ce jour. Usage **interne uniquement** en attendant.
- L'utilisateur n'est pas développeur : livrer des fichiers complets, prêts à copier, avec des instructions d'installation et de test courtes.
- Tester ce qui peut l'être hors de cadwork, avec des modules `cadwork` simulés. Signaler clairement ce qui n'a pas pu être vérifié dans cadwork.
