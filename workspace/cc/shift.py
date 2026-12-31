from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, pickle; sys.path.insert(0,str(REPO))
from train66 import *
src, shift, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
h0=pickle.load(open(src,'rb')); held=prepare(str(CC/'held66'), before=2)
h=calibrate(h0, held, target=2e-4); h.bias[0]+=shift; pickle.dump(h, open(out,'wb')); print(out, h.quantised().bias)
