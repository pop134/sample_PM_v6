"""Scoring for ranked listings.

Kept apart from the queries that use it so the weighting can be read, tested
and adjusted on its own, rather than being buried in a SQL expression.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

# How long it takes for age alone to halve an item's score. Two days is short
# enough that a week-old cook does not sit above this morning's, and long
# enough that a good post is not gone by lunchtime.
HALF_LIFE = timedelta(days=2)

# Diminishing credit for engagement: the tenth review should not count as much
# as the first, or one popular cook would hold the top slot indefinitely.
ENGAGEMENT_WEIGHT = 1.0

# A floor on freshness, so an item from the far past still has a comparable
# score instead of underflowing to zero and ordering arbitrarily.
MIN_RECENCY = 1e-6


def recency_score(created: datetime, *, now: datetime | None = None) -> float:
    """Exponential decay by age, 1.0 at the moment of posting."""

    now = now or datetime.now(timezone.utc)
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    age = (now - created).total_seconds()
    if age <= 0:
        return 1.0
    halvings = age / HALF_LIFE.total_seconds()
    return max(MIN_RECENCY, 0.5**halvings)


def engagement_score(review_count: int, average_rating: float, photo_count: int) -> float:
    """Credit for attention received, with diminishing returns.

    ``review_count`` grows logarithmically so a much-reviewed cook cannot
    dominate outright; the average rating tilts between equally-reviewed
    items; a photo is a small, one-off bonus because a cook with a picture is
    worth more to look at than one without.
    """

    from math import log1p

    reviews = log1p(max(0, review_count))
    quality = (average_rating / 5.0) if review_count else 0.0
    illustrated = 0.25 if photo_count else 0.0
    return ENGAGEMENT_WEIGHT * (reviews * (0.5 + quality) + illustrated)


def rank_score(
    created: datetime,
    *,
    review_count: int = 0,
    average_rating: float = 0.0,
    photo_count: int = 0,
    now: datetime | None = None,
) -> float:
    """Combine freshness and engagement into one comparable score.

    Recency multiplies rather than adds, so engagement can reorder items of
    similar age but cannot keep a stale one at the top forever.
    """

    return recency_score(created, now=now) * (
        1.0 + engagement_score(review_count, average_rating, photo_count)
    )
