"""Scoring and cursor paging for the feed."""

from datetime import datetime, timedelta, timezone

from app.core.pagination import decode_cursor, encode_cursor
from app.core.ranking import engagement_score, rank_score, recency_score

NOW = datetime(2026, 8, 26, 12, 0, tzinfo=timezone.utc)


def test_a_brand_new_item_scores_full_recency():
    assert recency_score(NOW, now=NOW) == 1.0


def test_recency_halves_over_the_half_life():
    two_days_old = NOW - timedelta(days=2)

    assert recency_score(two_days_old, now=NOW) == 0.5


def test_recency_never_reaches_zero():
    ancient = NOW - timedelta(days=3650)

    assert recency_score(ancient, now=NOW) > 0


def test_naive_timestamps_are_treated_as_utc():
    naive = NOW.replace(tzinfo=None) - timedelta(days=2)

    assert recency_score(naive, now=NOW) == 0.5


def test_engagement_rewards_reviews_with_diminishing_returns():
    one = engagement_score(1, 5.0, 0)
    two = engagement_score(2, 5.0, 0)
    ten = engagement_score(10, 5.0, 0)

    assert two > one
    assert (ten - two) < (two - one) * 8


def test_a_better_average_beats_a_worse_one_at_equal_volume():
    assert engagement_score(3, 5.0, 0) > engagement_score(3, 2.0, 0)


def test_an_unreviewed_item_gets_no_quality_credit():
    assert engagement_score(0, 0.0, 0) == 0.0


def test_a_photo_is_a_small_bonus():
    assert engagement_score(0, 0.0, 1) > engagement_score(0, 0.0, 0)


def test_engagement_reorders_items_of_similar_age():
    reviewed = rank_score(NOW, review_count=5, average_rating=5.0, now=NOW)
    ignored = rank_score(NOW, now=NOW)

    assert reviewed > ignored


def test_engagement_cannot_keep_a_stale_item_above_a_fresh_one():
    """Recency multiplies, so age eventually wins whatever the engagement."""

    stale_but_loved = rank_score(
        NOW - timedelta(days=30), review_count=50, average_rating=5.0, now=NOW
    )
    fresh_and_ignored = rank_score(NOW, now=NOW)

    assert fresh_and_ignored > stale_but_loved


def test_a_cursor_round_trips():
    assert decode_cursor(encode_cursor("2026-08-26T12:00:00", 42)) == (
        "2026-08-26T12:00:00",
        42,
    )


def test_an_absent_or_unreadable_cursor_restarts_from_the_beginning():
    assert decode_cursor(None) is None
    assert decode_cursor("") is None
    assert decode_cursor("not-base64-$$$") is None
    assert decode_cursor(encode_cursor("", 1)) is None
