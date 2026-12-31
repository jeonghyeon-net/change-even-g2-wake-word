"""Rebuild the FLEURS ko_kr read-speech sessions real_tr (dev) and real_ho (test) exactly as used in round 66."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from g2paths import REPO, WORK, CC, FLEURS
sys.path.insert(0, str(REPO))
from corpus66 import build_real

if __name__ == '__main__':
    build_real(str(CC/'real_tr'), str(FLEURS/'dev'), 'train', range(2000, 2060), str(WORK), workers=6)
    build_real(str(CC/'real_ho'), str(FLEURS/'test'), 'held', range(8000, 8080), str(WORK), workers=6)
