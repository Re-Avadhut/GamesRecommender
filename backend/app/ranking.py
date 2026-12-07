from math import log10


def worth(positive: int, negative: int) -> float:
    """0-100: the share of positive reviews, pulled toward 50 when there are few,
    so 97% of 200,000 beats 100% of 30."""
    total = positive + negative
    if not total:
        return 50.0
    share = positive / total
    return round(100 * (share - (share - 0.5) * 2 ** -log10(total + 1)), 1)
