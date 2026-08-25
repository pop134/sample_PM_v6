from app.core.pagination import resolve_page_params
from app.core.security import hash_password
from app.models import Recipe, RecipeStep, User
from app.repositories.recipe import RecipeRepository, TagRepository


def _owner(db_session, username="cook"):
    user = User(email=f"{username}@example.com", username=username, password_hash=hash_password("strong-pass-1"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_recipe_steps_are_ordered(db_session):
    owner = _owner(db_session)
    recipe = Recipe(owner_id=owner.id, title="Bread")
    recipe.steps = [
        RecipeStep(position=1, instruction="Bake", duration_seconds=1800),
        RecipeStep(position=0, instruction="Mix"),
    ]
    db_session.add(recipe)
    db_session.commit()
    db_session.refresh(recipe)
    assert [s.instruction for s in recipe.steps] == ["Mix", "Bake"]
    assert recipe.steps[1].duration_seconds == 1800


def test_tags_are_deduplicated(db_session):
    tags = TagRepository(db_session)
    t1 = tags.get_or_create("Vegan")
    t2 = tags.get_or_create("vegan ")
    db_session.commit()
    assert t1.id == t2.id
    assert t1.name == "vegan"


def test_recipe_tag_association(db_session):
    owner = _owner(db_session)
    tags = TagRepository(db_session)
    recipe = Recipe(owner_id=owner.id, title="Curry")
    recipe.tags = [tags.get_or_create("spicy"), tags.get_or_create("dinner")]
    db_session.add(recipe)
    db_session.commit()
    db_session.refresh(recipe)
    assert {t.name for t in recipe.tags} == {"spicy", "dinner"}


def test_list_published_excludes_drafts(db_session):
    owner = _owner(db_session)
    db_session.add(Recipe(owner_id=owner.id, title="Published", is_published=True))
    db_session.add(Recipe(owner_id=owner.id, title="Draft", is_published=False))
    db_session.commit()
    repo = RecipeRepository(db_session)
    page = repo.list_published(resolve_page_params())
    assert page.total == 1
    assert page.items[0].title == "Published"


def test_list_for_owner_includes_drafts(db_session):
    owner = _owner(db_session)
    other = _owner(db_session, username="other")
    db_session.add(Recipe(owner_id=owner.id, title="Mine draft"))
    db_session.add(Recipe(owner_id=owner.id, title="Mine pub", is_published=True))
    db_session.add(Recipe(owner_id=other.id, title="Theirs", is_published=True))
    db_session.commit()
    repo = RecipeRepository(db_session)
    page = repo.list_for_owner(owner.id, resolve_page_params())
    assert page.total == 2
