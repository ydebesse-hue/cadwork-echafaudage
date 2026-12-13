import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "mocks"))
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "PoteauMetrix"))
