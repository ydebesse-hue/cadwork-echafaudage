"""Module cadwork simulé (tests hors cadwork)."""


class point_3d:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __repr__(self):
        return "point_3d(%g, %g, %g)" % (self.x, self.y, self.z)
