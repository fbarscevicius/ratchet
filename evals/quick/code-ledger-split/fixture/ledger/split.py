"""Splitting an amount of money between parties."""


def split(total_cents, weights):
    """Split total_cents in proportion to weights.

    Known problem: every share is truncated, so the shares can add up to
    less than the total and cents go missing.
    """
    total_weight = sum(weights)
    return [int(total_cents * w / total_weight) for w in weights]
