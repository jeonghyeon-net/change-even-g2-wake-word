"""Machine-specific locations for the workspace scripts. Override with environment variables.

G2_WORK        data, models, packages and one-shot transaction markers (default: <repo>/work)
G2_RECORDINGS  the owner's call recordings (default: ~/Downloads)
G2_LAB_IMAGE   reviewed LAB package used by the transfer scripts (default: $G2_WORK/LAB-goraeya-2.5.1.12.bin)
G2_FLASHER     upstream g2flash.py (default: $G2_WORK/g2flash/g2flash.py)
G2_FLEURS      FLEURS ko_kr audio folders dev/ and test/ (default: ~/.cache/g2data/fleurs_ko)
"""
import os
from pathlib import Path

_here = Path(__file__).resolve().parent
REPO = next(p for p in (_here, *_here.parents) if (p/'g2lab').is_dir())
CODE = REPO/'workspace'
WORK = Path(os.environ.get('G2_WORK', REPO/'work')).expanduser()
CC = WORK/'cc'
RECORDINGS = Path(os.environ.get('G2_RECORDINGS', Path.home()/'Downloads')).expanduser()
LAB_IMAGE = Path(os.environ.get('G2_LAB_IMAGE', WORK/'LAB-goraeya-2.5.1.12.bin')).expanduser()
FLASHER = Path(os.environ.get('G2_FLASHER', WORK/'g2flash'/'g2flash.py')).expanduser()
FLEURS = Path(os.environ.get('G2_FLEURS', Path.home()/'.cache'/'g2data'/'fleurs_ko')).expanduser()
