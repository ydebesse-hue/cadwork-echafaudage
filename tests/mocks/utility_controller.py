"""utility_controller simulé."""
import cadwork

MESSAGES, ERREURS = [], []
SAISIE = ["KPT4"]
POINT = [cadwork.point_3d(1000, 2000, 300)]


def disable_auto_display_refresh(): pass
def enable_auto_display_refresh(): pass
def print_to_console(m): MESSAGES.append(m)
def print_error(m): ERREURS.append(m)
def get_user_string_with_default_value(message, default): return SAISIE[0]
def get_user_point(): return POINT[0]
