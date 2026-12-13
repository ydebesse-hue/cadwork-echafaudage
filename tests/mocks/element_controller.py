"""element_controller simulé : enregistre les éléments créés."""
ELEMENTS = {}
JOINTS = []
SOUSTRACTIONS = []
_compteur = [0]


def reset():
    ELEMENTS.clear(); JOINTS.clear(); SOUSTRACTIONS.clear(); _compteur[0] = 0


def _nouveau(**data):
    _compteur[0] += 1
    ELEMENTS[_compteur[0]] = data
    return _compteur[0]


def create_circular_beam_vectors(diameter, length, starting_point, x_local_direction, z_local_direction):
    assert isinstance(diameter, float) and isinstance(length, float) and length > 0
    return _nouveau(type="cylindre", diametre=diameter, longueur=length, depart=starting_point,
                    x=x_local_direction, z=z_local_direction)


def create_line_points(first_point, second_point):
    return _nouveau(type="ligne", p1=first_point, p2=second_point)


def subtract_elements(hard_elements, soft_elements):
    for h in hard_elements:
        assert h in ELEMENTS
    for s in soft_elements:
        assert s in ELEMENTS
    SOUSTRACTIONS.append((list(hard_elements), list(soft_elements)))
    return []


def delete_elements(element_id_list):
    for e in element_id_list:
        ELEMENTS.pop(e, None)


def join_elements(element_id_list):
    JOINTS.append(list(element_id_list))
