"""Helpers to translate recipe form text areas to and from structured data.

The UI keeps ingredients and steps as plain multi-line text (no JavaScript
needed):

- Ingredients: one per line as ``name | quantity | unit`` (quantity and unit
  optional), e.g. ``Flour | 200 | g`` or ``Egg | 2`` or ``Salt``.
- Steps: one instruction per line, with an optional ``@minutes`` timer suffix,
  e.g. ``Bake until golden @30``.

These helpers are shared by the create and edit forms.
"""

from __future__ import annotations

from app.schemas.recipe import IngredientIn, StepIn


def parse_ingredients(text: str) -> list[IngredientIn]:
    items: list[IngredientIn] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        name = parts[0]
        if not name:
            continue
        quantity = None
        if len(parts) > 1 and parts[1]:
            try:
                quantity = float(parts[1])
            except ValueError:
                quantity = None
        unit = parts[2] if len(parts) > 2 and parts[2] else None
        items.append(IngredientIn(name=name, quantity=quantity, unit=unit))
    return items


def parse_steps(text: str) -> list[StepIn]:
    steps: list[StepIn] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        duration = None
        if "@" in line:
            instruction, _, minutes = line.rpartition("@")
            instruction = instruction.strip()
            try:
                duration = int(float(minutes.strip()) * 60)
            except ValueError:
                instruction, duration = line, None
        else:
            instruction = line
        if instruction:
            steps.append(StepIn(instruction=instruction, duration_seconds=duration))
    return steps


def ingredients_to_text(ingredients) -> str:
    """Render stored ingredients back into the editable line format."""

    lines = []
    for item in ingredients:
        parts = [item.name]
        if item.quantity is not None:
            # Drop a trailing ``.0`` for whole numbers.
            qty = item.quantity
            parts.append(str(int(qty)) if float(qty).is_integer() else str(qty))
            if item.unit:
                parts.append(item.unit)
        lines.append(" | ".join(parts))
    return "\n".join(lines)


def steps_to_text(steps) -> str:
    lines = []
    for step in steps:
        line = step.instruction
        if step.duration_seconds:
            line = f"{line} @{step.duration_seconds // 60}"
        lines.append(line)
    return "\n".join(lines)
