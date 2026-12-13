# Documentation fournisseur Metrix (Altrad Plettac Mefran)

Relevé fait le 13/12/2026 sur le site public d'Altrad Plettac Mefran (APM) :
<https://www.altradplettacmefran.fr/nos-gammes-produits/echafaudages/fixes/metrix/pieces.html>

## Ce que publie le site

- **Une liste de 319 pièces Metrix** (page « pièces »), rangées par famille. Pour chaque pièce : nom, référence, longueur ou dimensions, poids, une photo et une fiche détaillée.
  Les fiches détaillées n'apportent rien de plus que la liste (même texte, plus une photo et un petit plan).
- **Des PDF** : catalogue, notice de montage, attestation NF, fiches techniques (voir le tableau plus bas).
- **Aucun fichier CAO ou 3D** (ni DWG, ni IFC, ni BIM, ni SketchUp). La demande faite au service technique d'APM reste la seule piste pour des modèles 3D officiels.

## Droits d'utilisation

Les mentions légales du site autorisent la reproduction des documents « à des fins exclusives d'information pour un usage personnel et privé ». Toute autre utilisation demande l'accord préalable d'APM.

En conséquence :

- **les PDF ne sont pas copiés dans ce dépôt**, seuls leurs liens sont donnés ;
- le tableau ne reprend que des données factuelles (référence, désignation courte, famille, longueur, dimensions, poids), sans texte commercial ni images ;
- usage **interne uniquement**, comme le reste des données MTX.

Le `robots.txt` du site ne bloque rien mais demande 10 s entre deux requêtes (`Crawl-delay: 10`). Le relevé s'est fait en une lecture de la page « pièces », plus quelques requêtes espacées pour les PDF.

## Fichiers de ce dossier

| Fichier | Contenu |
|---|---|
| `pieces_metrix_site_apm.csv` | 319 pièces : `reference;designation;famille;sous_famille;longueur_cm;dimensions;poids_kg;url;remarque`. Séparateur `;`, UTF-8 avec BOM, poids en kg avec un **point** décimal. |
| `comparer_catalogues.py` | Compare ce tableau avec `catalogue_metrix.csv` ou directement avec `MTX_catalogue.txt`, et écrit `comparaison_site_mtx.csv` (statuts OK / ECART POIDS / SITE SEUL / MTX SEUL, tolérance 0,15 kg). |

### Lancer la comparaison

Dans une invite de commandes, depuis ce dossier :

```
python comparer_catalogues.py F:\EE-MTX\MTX\MTX_catalogue.txt
```

ou, avec le catalogue nettoyé :

```
python comparer_catalogues.py chemin\vers\catalogue_metrix.csv
```

### Erreurs relevées sur le site

Le site contient des fautes de saisie. Le tableau garde la valeur la plus vraisemblable et signale chaque cas dans la colonne `remarque` (23 lignes). Les principales :

- les poteaux standards sont écrits **KTP1…KTP6** dans le texte, mais les images et MTX disent **KPT** : le tableau utilise `KPT` ;
- KDV2 et KDV5 sont écrits « KDV1 », KPLT6 est écrit « KPLT5 », KCI5D est écrit « KCI4D » ;
- textes recopiés d'une autre pièce : KPG5 (copie de KPG1), KC2D (copie de KC1D) : poids laissé vide ;
- longueurs ou poids incohérents : KLR6N, KMH2/KMH3, KNC5, KCI2D, KCI6D, KPU6, KPE6 ;
- quelques références sont déduites du nom de l'image car le texte n'en donne pas (AEL3, KECH, KES61, KCDM, HAG12, ATT4) ou se répète (tubes UC10, UC25, UC30).

55 pièces n'ont pas de poids publié (surtout les accessoires et les escaliers).

## Documents PDF Metrix publiés (liens seulement)

Base des liens : `https://www.altradplettacmefran.fr/`

| Document | Lien | Taille | Mis en ligne | Intérêt pour le plugin |
|---|---|---|---|---|
| Catalogue METRIX | [pdf_metrix-ea6ac566.pdf](https://www.altradplettacmefran.fr/isotope/p/pdf_metrix-ea6ac566.pdf) | 10,9 Mo | 01/2026 | Références, poids, cotes : source de référence pour vérifier le tableau |
| Notice de montage et d'utilisation METRIX (avril 2025) | [notice-metrix-avril-2025-bd.pdf](https://www.altradplettacmefran.fr/isotope/n/notice-metrix-avril-2025-bd.pdf) | 36,1 Mo | 03/2025 | Règles de montage, charges, ancrages : utile pour la génération de façades et les calculs. Comparer avec la `NOTICE DE MONTAGE METRIX.pdf` de MTX, peut-être plus ancienne |
| Attestation NF METRIX | [id-2027-attestations-nf-…-metrix.pdf](https://www.altradplettacmefran.fr/isotope/i/id-2027-attestations-nf-altrad-plettac-mefran-metrix.pdf) | 0,2 Mo | 12/2026 | Configurations certifiées NF |
| Fiche angle à 90° (planchers d'angle) | [fp-mxangl01-b-7e44bf16.pdf](https://www.altradplettacmefran.fr/isotope/f/fp-mxangl01-b-7e44bf16.pdf) | 3,4 Mo | 04/2025 | KPAC1/KPAC2, KPIR |
| Fiche travées réglables | [fp-mxtrav01-a.pdf](https://www.altradplettacmefran.fr/isotope/f/fp-mxtrav01-a.pdf) | 0,5 Mo | 02/2025 | NVKLCR/NVKLCR1 |
| Tours d'étaiement, listes et plans (série KTE3xx) | [tours-detaiement-serie-kte3.pdf](https://www.altradplettacmefran.fr/isotope/t/tours-detaiement-serie-kte3.pdf) | 11,9 Mo | 06/2024 | Exemples de listes de matériel par configuration |
| Catalogue TOURS ESCALIERS METRIX | [tour_escalier_metrix.pdf](https://www.altradplettacmefran.fr/isotope/t/tour_escalier_metrix.pdf) | 1,8 Mo | 02/2023 | KCD/KCS/KCI 61-62, kits |
| Notice de montage TOURS ESCALIERS METRIX | [notice_metrix_escalier_chantier.pdf](https://www.altradplettacmefran.fr/isotope/n/notice_metrix_escalier_chantier.pdf) | 2,2 Mo | 02/2023 | |
| Catalogue escaliers publics | [escaliers_publics_pdf.pdf](https://www.altradplettacmefran.fr/isotope/e/escaliers_publics_pdf.pdf) | 1,5 Mo | 02/2023 | KMA, KVG/KVD, KXP, KAP, limons |
| Notice de montage escaliers publics | [notice_escalier_publics.pdf](https://www.altradplettacmefran.fr/isotope/n/notice_escalier_publics.pdf) | 1,4 Mo | 02/2023 | |
| Cinématique de montage escalier public | [cinematique-escalier-public.pdf](https://www.altradplettacmefran.fr/isotope/c/cinematique-escalier-public.pdf) | 8,5 Mo | 06/2024 | |
| Recette à matériaux avec barrière écluse | [recette_matériaux_metrix.pdf](https://www.altradplettacmefran.fr/isotope/r/recette_mat%C3%A9riaux_metrix.pdf) | 0,6 Mo | 09/2024 | KRS4/5/6 |
| Cinématique de montage barrière écluse | [montage-barriere-ecluse.pdf](https://www.altradplettacmefran.fr/isotope/m/montage-barriere-ecluse.pdf) | 3,4 Mo | 09/2024 | |
| Fiche produit COVERIX METRIX | [fp-mxcov01-a.pdf](https://www.altradplettacmefran.fr/isotope/f/fp-mxcov01-a.pdf) | 2,4 Mo | 10/2024 | Couverture provisoire |
| Notice COVERIX (avril 2024) | [notice-coverix-avril-2024.pdf](https://www.altradplettacmefran.fr/isotope/n/notice-coverix-avril-2024.pdf) | 18,6 Mo | 06/2024 | |
| Catalogue ALUMETRIX | [pdf_alumetrix-3a68ba9a.pdf](https://www.altradplettacmefran.fr/isotope/p/pdf_alumetrix-3a68ba9a.pdf) | 2,3 Mo | 01/2026 | Version aluminium, hors périmètre actuel |
| Notice ALUMETRIX (2018) | [notice_alumetrix_2018_bd.pdf](https://www.altradplettacmefran.fr/isotope/n/notice_alumetrix_2018_bd.pdf) | 6,0 Mo | 02/2023 | |
| Catalogue Accessoires toutes gammes | [pdf_accessoires_tg.pdf](https://www.altradplettacmefran.fr/isotope/p/pdf_accessoires_tg.pdf) | 2,8 Mo | 01/2026 | Tubes, colliers, amarrages |
| Catalogue général APM 2026 | [catalogue-altrad-plettac-mefran-2026-bd2.pdf](https://www.altradplettacmefran.fr/isotope/c/catalogue-altrad-plettac-mefran-2026-bd2.pdf) | 24,0 Mo | 03/2026 | Toutes gammes |

Page qui regroupe toutes les documentations APM : <https://www.altradplettacmefran.fr/nos-documentations.html>

## Pistes pour la suite

1. Lancer `comparer_catalogues.py` sur `MTX_catalogue.txt` pour repérer les pièces absentes de MTX ou dont le poids a changé.
2. Vérifier les lignes signalées dans `remarque` avec le catalogue METRIX PDF (pages des tableaux de références).
3. Les poids du site pourront servir de valeur par défaut dans la liste de matériel quand MTX n'en donne pas.
