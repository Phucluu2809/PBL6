"""J3 per-window calibration and original adaptive matcher."""
from .j3 import session

MODEL = 'J3_120'
CAL = session.calibration(120)
