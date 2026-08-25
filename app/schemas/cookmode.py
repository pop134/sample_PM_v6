"""Schemas for guided cook mode."""

from __future__ import annotations

from pydantic import BaseModel


class CookStep(BaseModel):
    position: int
    instruction: str
    duration_seconds: int | None = None


class CookModeState(BaseModel):
    """The user's current position within a recipe's guided steps."""

    recipe_id: int
    total_steps: int
    current_step: int
    is_finished: bool
    step: CookStep | None = None
