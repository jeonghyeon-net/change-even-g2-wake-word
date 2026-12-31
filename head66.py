"""Stock-structure keyword head: parse, host forward, quantised training, pack.

Only the stored coefficient values of the existing head change: output biases,
output coefficients, projection values, residual temporal taps and the early
projection values (check31.FIELDS). Sparse masks, hidden and early biases, the
frozen front, NPU commands and the CPU decision table stay stock.
"""
import numpy as np

from check31 import FIELDS, apply
from early39 import pack42, unpack42
from event12 import stock as REPRESENTATIVE
from projection30 import pack, unpack
from stream27 import mask as OUTPUT_MASK

W = 0x958c+0x11bd0
EARLY, PROJ, OUT = 0.0016279220581054688, 0.00101684, 0.00124636
TAPS = W+0x267c
HISTORY = 11


class Head:
    def __init__(self, raw=None):
        raw = REPRESENTATIVE.read_bytes() if raw is None else raw
        self.E, self.Eon = (a.astype('f') for a in unpack42(raw))
        self.B = np.frombuffer(raw, '<f2', 64, W+0x2bfc).astype('f')
        self.taps = np.frombuffer(raw, '<f2', 704, TAPS).astype('f').reshape(11, 64)
        self.M, self.Mon = (a.astype('f') for a in unpack(raw))
        self.b = np.frombuffer(raw, '<f2', 128, W+766).astype('f')
        q = np.zeros((128, 2), 'f')
        q[OUTPUT_MASK] = np.frombuffer(raw, 'u1', 250, W+516).astype('f')-127
        self.q = q
        self.bias = np.frombuffer(raw, '<f2', 2, W).astype('f')

    def params(self):
        return [self.E, self.taps, self.M, self.q, self.bias]

    def quantised(self):
        h = Head.__new__(Head)
        h.__dict__.update(self.__dict__)
        h.E = np.clip(np.rint(self.E), -127, 128)*self.Eon
        h.M = np.clip(np.rint(self.M), -128, 127)*self.Mon
        h.q = np.clip(np.rint(self.q), -127, 128)*OUTPUT_MASK
        h.taps = self.taps.astype('<f2').astype('f')
        h.bias = self.bias.astype('<f2').astype('f')
        return h

    def clipped(self):
        h = Head.__new__(Head)
        h.__dict__.update(self.__dict__)
        h.E = np.clip(self.E, -127, 128)*self.Eon
        h.M = np.clip(self.M, -128, 127)*self.Mon
        h.q = np.clip(self.q, -127, 128)*OUTPUT_MASK
        return h

    def patch(self):
        h = self.quantised()
        out = h.bias.astype('<f2').tobytes()
        out += (h.q[OUTPUT_MASK]+127).astype('u1').tobytes()
        out += pack(h.M, self.Mon.astype(bool))
        out += h.taps.astype('<f2').tobytes()
        out += pack42(h.E, self.Eon.astype(bool))
        assert len(out) == sum(n for _, n in FIELDS)
        return out

    def image(self, component):
        """Apply to a codec component (e.g. the 2.5.1.12 extract)."""
        return apply(component, self.patch(), True, True)

    # ---- host forward ----
    def frames(self, front):
        return front.astype('f')@(self.E*EARLY)+self.B

    def windows(self, h, index):
        """h: per-window early outputs of one stream; index: window numbers >= 10."""
        hist = h[index[:, None]+np.arange(-HISTORY+1, 1)]
        u = hist[:, -1]+np.einsum('ntc,tc->nc', hist, self.taps)
        v = u@(self.M*PROJ)+self.b
        z = np.where(v >= 0, 1.0507*v, 1.7581*np.expm1(np.minimum(v, 0)))
        return z@self.q*OUT+self.bias, (hist, u, v, z)

    def logits(self, front, index=None):
        h = self.frames(front)
        index = np.arange(HISTORY-1, len(front)) if index is None else index
        return self.windows(h, index)[0]


def backward(head, front_hist, cache, g):
    """Gradients for E, taps, M, q, bias given dL/dlogit g (n x 2).

    front_hist: n x 11 x 42 front features (float32).
    """
    hist, u, v, z = cache
    gq = z.T@g*OUT
    gbias = g.sum(0)
    gz = g@(head.q.T*OUT)
    gv = gz*np.where(v >= 0, 1.0507, 1.7581*np.exp(np.minimum(v, 0)))
    gM = u.T@gv*PROJ
    gu = gv@(head.M.T*PROJ)
    gtaps = np.einsum('nc,ntc->tc', gu, hist)
    ghist = gu[:, None, :]*head.taps[None]
    ghist[:, -1] += gu
    gE = np.einsum('ntf,ntc->fc', front_hist, ghist)*EARLY
    return [gE, gtaps, gM, gq, gbias]
