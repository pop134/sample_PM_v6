from app.web import recipe_forms


def test_parse_ingredients_variants():
    text = "Flour | 200 | g\nEgg | 2\nSalt\n\n  \n"
    items = recipe_forms.parse_ingredients(text)
    assert len(items) == 3
    assert items[0].name == "Flour" and items[0].quantity == 200 and items[0].unit == "g"
    assert items[1].name == "Egg" and items[1].quantity == 2 and items[1].unit is None
    assert items[2].name == "Salt" and items[2].quantity is None


def test_parse_steps_with_timer():
    text = "Mix well\nBake until golden @30\n"
    steps = recipe_forms.parse_steps(text)
    assert steps[0].instruction == "Mix well" and steps[0].duration_seconds is None
    assert steps[1].instruction == "Bake until golden" and steps[1].duration_seconds == 1800


def test_roundtrip_text_helpers():
    ing = recipe_forms.parse_ingredients("Flour | 200 | g\nEgg | 2")
    assert recipe_forms.ingredients_to_text(ing) == "Flour | 200 | g\nEgg | 2"
    steps = recipe_forms.parse_steps("Mix\nBake @30")
    assert recipe_forms.steps_to_text(steps) == "Mix\nBake @30"
