"""attribute_controller simulé."""
NOMS, COMMENTAIRES, ATTRIBUTS, TITRES = {}, {}, {}, {1: "Usinage"}


def reset():
    NOMS.clear(); COMMENTAIRES.clear(); ATTRIBUTS.clear(); TITRES.clear(); TITRES[1] = "Usinage"


def set_name(ids, name):
    for e in ids: NOMS[e] = name


def set_comment(ids, comment):
    for e in ids: COMMENTAIRES[e] = comment


def set_user_attribute(ids, number, value):
    for e in ids: ATTRIBUTS[(e, number)] = value


def get_user_attribute_name(number):
    return TITRES.get(number, "")


def set_user_attribute_name(number, name):
    TITRES[number] = name
