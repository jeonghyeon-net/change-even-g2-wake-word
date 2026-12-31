from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import numpy as np
def fast(prob, adj=0):
    """Per-slot stock decision (matches event12.Probe output, before queue selection)."""
    v = np.int32(prob.astype(np.float32)*np.float32(1000))
    passed = v > (np.array([567, 460]) + adj)
    ev = []
    for s in (0, 1):
        hit = np.flatnonzero(passed[:, s])
        ev += [(int(i), s) for i in hit[np.diff(hit, prepend=-10) >= 10]]
    return sorted(ev)
