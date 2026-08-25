from app.core.security import hash_password
from app.models import Ingredient, Recipe, User


def _owner(db_session):
    user = User(email="cook@example.com", username="cook", password_hash=hash_password("strong-pass-1"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_recipe_with_ordered_ingredients(db_session):
    owner = _owner(db_session)
    recipe = Recipe(owner_id=owner.id, title="Tomato Pasta", servings=2)
    recipe.ingredients = [
        Ingredient(position=1, name="Pasta", quantity=200, unit="g"),
        Ingredient(position=0, name="Tomato", quantity=3, unit=None),
    ]
    db_session.add(recipe)
    db_session.commit()
    db_session.refresh(recipe)

    assert recipe.id is not None
    assert recipe.is_published is False
    assert recipe.created_at is not None
    # Ingredients come back ordered by position.
    assert [i.name for i in recipe.ingredients] == ["Tomato", "Pasta"]


def test_deleting_recipe_cascades_to_ingredients(db_session):
    owner = _owner(db_session)
    recipe = Recipe(owner_id=owner.id, title="Soup")
    recipe.ingredients = [Ingredient(position=0, name="Water", quantity=1, unit="l")]
    db_session.add(recipe)
    db_session.commit()

    db_session.delete(recipe)
    db_session.commit()
    assert db_session.query(Ingredient).count() == 0


def test_owner_relationship(db_session):
    owner = _owner(db_session)
    recipe = Recipe(owner_id=owner.id, title="Salad")
    db_session.add(recipe)
    db_session.commit()
    db_session.refresh(recipe)
    assert recipe.owner.username == "cook"
