# Plugin échafaudage Metrix pour cadwork 3D

Plugin Python pour cadwork 3D 2026 (API CwAPI3D) qui reprend les fonctions utiles
de l'extension SketchUp MTX pour le matériel multidirectionnel Metrix (Altrad Plettac Mefran).

Contexte détaillé, conventions et état d'avancement : voir [CLAUDE.md](CLAUDE.md).

## Contenu

| Dossier | Rôle |
|---|---|
| `PaletteEchafaudage/` | Plugin cadwork : palette tkinter de pose des pièces |
| `PoteauMetrix/` | Plugin cadwork : génère un poteau Metrix KPT1 à KPT8 en vrais cylindres (essai) |
| `TestImport3dc/` | Plugin cadwork de test d'import d'un `.3dc` |
| `sketchup/` | Script Ruby `MTX_export_ifc.rb` (conversion des `.skp` MTX) |
| `donnees/` | `catalogue_metrix.csv` (catalogue nettoyé) |
| `tests/` | Tests hors cadwork, avec des modules `cadwork` simulés (`tests/mocks/`) |

## Installation d'un plugin dans cadwork

1. Copier le dossier du plugin (par ex. `PaletteEchafaudage`, qui contient `PaletteEchafaudage.py`)
   dans le dossier des plugins Python du userprofil cadwork (`API.x64`).
2. Redémarrer cadwork : le plugin apparaît dans la barre des plugins.

## Tests hors cadwork

```
python -m pytest tests
```

Les données MTX et la bibliothèque `.skp` appartiennent à leurs auteurs : usage interne uniquement,
elles ne sont pas versionnées ici.
