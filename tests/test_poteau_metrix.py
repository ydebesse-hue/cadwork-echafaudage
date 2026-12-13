import pytest

import attribute_controller as ac
import cadwork
import element_controller as ec
import utility_controller as uc
import PoteauMetrix as pm


@pytest.fixture(autouse=True)
def propre():
    ec.reset(); ac.reset(); uc.MESSAGES.clear(); uc.ERREURS.clear()


def test_kpt4_identique_au_3dc():
    """Mêmes cotes que l'import de Poteau 2m.3dc / KPT4.ifc."""
    p = pm.plan_poteau(2000)
    tube, emb = p[0], p[-1]
    rosaces = [x for x in p if x["role"] == "rosace"]
    assert (tube["z0"], tube["z1"], tube["diametre"]) == (100, 2100, 48.3)
    assert [(r["z0"] + r["z1"]) / 2 for r in rosaces] == [500, 1000, 1500, 2000]
    assert all(r["z1"] - r["z0"] == 10 for r in rosaces)
    assert (emb["z0"], emb["z1"], emb["diametre"]) == (2100, 2280, 38.0)


@pytest.mark.parametrize("ref", sorted(pm.POTEAUX))
def test_toutes_longueurs(ref):
    lg = pm.POTEAUX[ref][0] * 1000
    p = pm.plan_poteau(lg)
    assert len([x for x in p if x["role"] == "rosace"]) == lg / 500
    assert p[0]["z1"] == lg + 100


def test_poids_kpt4_proche_du_catalogue():
    assert pm.poids_estime(2000) == pytest.approx(9.89, rel=0.06)


@pytest.mark.parametrize("texte,attendu", [
    ("KPT4", ("KPT4", 2000)), ("kpt 4", ("KPT4", 2000)), ("2", ("KPT4", 2000)),
    ("2,5", ("KPT5", 2500)), ("4000", ("KPT8", 4000)), ("4,5", ("", 4500)),
])
def test_lire_saisie(texte, attendu):
    assert pm.lire_saisie(texte) == attendu


@pytest.mark.parametrize("texte", ["", "abc", "2,3", "-1"])
def test_lire_saisie_refus(texte):
    with pytest.raises(ValueError):
        pm.lire_saisie(texte)


def test_creation_dans_cadwork_simule():
    o = cadwork.point_3d(1000, 2000, 300)
    ids = pm.creer_poteau(o, 2000, "KPT4")
    # 1 tube + 4 rosaces + 1 emboîtement + 1 axe ; les outils de perçage sont supprimés
    assert len(ids) == 7
    assert sorted(ec.ELEMENTS) == sorted(ids)
    cyl = [ec.ELEMENTS[i] for i in ids if ec.ELEMENTS[i]["type"] == "cylindre"]
    tube = cyl[0]
    assert (tube["depart"].x, tube["depart"].y, tube["depart"].z) == (1000, 2000, 400)
    assert tube["longueur"] == 2000
    assert all(ac.ATTRIBUTS[(i, 2)] == "KPT4" for i in ids)
    assert ac.TITRES[2] == "Référence Plettac" and ac.TITRES[1] == "Usinage"
    assert ac.NOMS[ids[0]] == "KPT4 - Poteau standard Metrix 2,00 m"
    assert ec.JOINTS == [ids]
    # tube, 4 rosaces (1 évidement + 8 trous), emboîtement creux
    assert len(ec.SOUSTRACTIONS) == 1 + 4 * 9 + 1
    assert not uc.ERREURS


def test_main():
    uc.SAISIE[0] = "KPT2"
    pm.main()
    assert len(ec.ELEMENTS) == 1 + 2 + 1 + 1
    assert "KPT2" in uc.MESSAGES[-1]
