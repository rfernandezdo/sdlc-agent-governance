"""Utility helpers for the demo app."""

from __future__ import annotations

import re
from collections.abc import Iterable


def normalize_slug(value: str) -> str:
    """Convert free text into a stable slug."""
    slug = value.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = re.sub(r"-{2,}", "-", slug)
    return slug.strip("-")


def count_work_items(items: Iterable[object]) -> int:
    """Return the number of items in an iterable as a convenience helper."""
    return sum(1 for _ in items)


def estimate_effort(items: Iterable[object]) -> dict[str, int]:
    """Provide a very small, deterministic estimation model for the demo."""
    count = count_work_items(items)
    story_points = max(1, count * 3)
    hours = max(2, count * 4)
    return {"items": count, "story_points": story_points, "hours": hours}
