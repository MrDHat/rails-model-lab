"""What RL does with an attempt too long for the training window.

Dropping it, as rounds 1 to 3 did, hides the longest failures from training:
round 3 taught the model nothing about its own loops. Instead:

- an attempt that scored at or above its task's average is still dropped, so
  training never makes a very long attempt more likely;
- one that scored below it is cut at the window's end and pushed down only on
  its last TAIL tokens. Cutting the end keeps each remaining token's context
  exactly as the model saw it, and leaving the earlier tokens alone avoids
  blaming a sensible start for where the attempt ended up.
"""


def fit(seqs, advantage, window, tail):
    """The (ids, labels, count) sequences to train on, or None to drop the attempt.

    count is the number of labelled positions the loss sees, which skips the
    first token because nothing predicts it.
    """
    if all(len(ids) <= window for ids, _ in seqs):
        return [(ids, labels, _count(labels)) for ids, labels in seqs]
    if advantage >= 0:
        return None
    # An attempt is several sequences when the agent framework nudged the model
    # partway. The first one over the window is where it ran long.
    ids, labels = next((ids, labels) for ids, labels in seqs if len(ids) > window)
    start = max(0, window - tail)
    labels = [-100] * start + labels[start:window]
    count = _count(labels)
    return [(ids[:window], labels, count)] if count else None


def _count(labels):
    return sum(label != -100 for label in labels[1:])
