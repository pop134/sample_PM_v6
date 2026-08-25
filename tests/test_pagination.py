from app.core.pagination import Page, resolve_page_params


def test_defaults_and_offset():
    params = resolve_page_params()
    assert params.page == 1
    assert params.size >= 1
    assert params.offset == 0


def test_size_is_capped():
    params = resolve_page_params(page=2, size=10_000)
    assert params.size <= 100
    assert params.offset == params.size  # page 2 -> one page of offset


def test_page_number_floors_at_one():
    assert resolve_page_params(page=-5).page == 1


def test_page_metadata():
    params = resolve_page_params(page=1, size=10)
    page = Page.create(items=[1, 2, 3], total=25, params=params)
    assert page.pages == 3
    assert page.has_next
    assert not page.has_prev
