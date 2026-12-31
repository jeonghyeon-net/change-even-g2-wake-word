"""Training only: mine difficult windows per class, not across one pooled set."""

import numpy as np


def mine(scores, groups, count):
    """Return flat indices, in group order. Groups partition a single logit vector."""
    scores = np.asarray(scores)
    groups = tuple(groups)
    if scores.ndim != 1 or not np.isfinite(scores).all():
        raise ValueError('expected finite logits')
    if not isinstance(count, int) or count < 1:
        raise ValueError('invalid quota')
    if (not groups or any(not isinstance(n, (int, np.integer)) or n < count for n in groups)
            or sum(groups) != len(scores)):
        raise ValueError('invalid negative partition')
    start = 0
    selected = []
    for size in groups:
        group = scores[start:start + size]
        selected.append(start + np.argpartition(group, -count)[-count:])
        start += size
    return np.concatenate(selected)


def checkpoint_key(ambient, speech, targets, *, margin, positive):
    """Rank quantized training checkpoints, lower is better. Not a deployment test."""
    bg, other, wake = (np.asarray(a) for a in (ambient, speech, targets))
    for a in (bg, other, wake):
        if a.ndim != 1 or not a.size or not np.isfinite(a).all():
            raise ValueError('missing or non-finite training scores')
    if not np.isfinite([margin, positive]).all() or margin <= 0 or positive <= 0:
        raise ValueError('expected positive margins')
    # A high recall score must never compensate for a background trigger.
    return (int(np.count_nonzero(bg >= 0)),
            int(np.count_nonzero(wake < positive)),
            int(np.count_nonzero(other >= 0)),
            float(np.maximum(0, bg + margin).sum()))
