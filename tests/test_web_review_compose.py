"""Writing, editing and reporting reviews from the cook page."""

import re


def _login(client, username):
    client.cookies.clear()
    client.post(
        "/register",
        data={
            "email": f"{username}@example.com",
            "username": username,
            "password": "strong-pass-1",
        },
    )
    return client.cookies.get("session")


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _squashed(text):
    """Collapse whitespace so assertions do not depend on template wrapping."""

    return re.sub(r"\s+", " ", text)


def _public_cook(client):
    token = _login(client, "baker")
    cook_id = client.post(
        "/api/cooks", headers=_auth(token), json={"title": "Sourdough"}
    ).json()["id"]
    client.patch(
        f"/api/cooks/{cook_id}", headers=_auth(token), json={"is_public": True}
    )
    return cook_id


def _post_review(client, cook_id, rating="4", comment="Lovely crust"):
    return client.post(
        f"/cooks/{cook_id}/reviews",
        data={"rating": rating, "comment": comment},
        follow_redirects=False,
    )


def test_signed_in_stranger_sees_the_compose_form(client):
    cook_id = _public_cook(client)
    _login(client, "taster")

    body = client.get(f"/cooks/{cook_id}").text

    assert "Write a review" in body
    assert f'action="/cooks/{cook_id}/reviews"' in body


def test_anonymous_visitor_is_invited_to_sign_in_instead(client):
    cook_id = _public_cook(client)
    client.cookies.clear()

    body = client.get(f"/cooks/{cook_id}").text

    assert "Write a review" not in body
    assert "Sign in</a> to review this cook." in body


def test_owner_is_not_offered_a_form_for_their_own_cook(client):
    cook_id = _public_cook(client)

    body = client.get(f"/cooks/{cook_id}").text

    assert "Write a review" not in body


def test_posting_a_review_shows_it_on_the_page(client):
    cook_id = _public_cook(client)
    _login(client, "taster")

    response = _post_review(client, cook_id)

    assert response.status_code == 303
    assert response.headers["location"].startswith(f"/cooks/{cook_id}?notice=")
    body = client.get(f"/cooks/{cook_id}").text
    assert "Lovely crust" in body
    assert "4.0 from 1 review" in body


def test_posting_without_a_rating_is_refused_with_a_message(client):
    cook_id = _public_cook(client)
    _login(client, "taster")

    response = _post_review(client, cook_id, rating="")

    assert response.status_code == 303
    assert "error=rating-required" in response.headers["location"]
    body = client.get(f"/cooks/{cook_id}?error=rating-required").text
    assert "Choose a star rating." in body
    assert "No reviews yet." in body


def test_a_second_review_offers_editing_the_first(client):
    cook_id = _public_cook(client)
    _login(client, "taster")
    _post_review(client, cook_id)

    body = client.get(f"/cooks/{cook_id}").text

    assert "Your review" in body
    assert "Write a review" not in body
    assert 'value="4" checked' in _squashed(body)


def test_editing_a_review_updates_the_average(client):
    cook_id = _public_cook(client)
    _login(client, "taster")
    _post_review(client, cook_id)
    review_id = _review_id(client, cook_id)

    client.post(
        f"/reviews/{review_id}/edit",
        data={"cook_id": str(cook_id), "rating": "2", "comment": "Denser than I hoped"},
        follow_redirects=False,
    )

    body = client.get(f"/cooks/{cook_id}").text
    assert "2.0 from 1 review" in body
    assert "Denser than I hoped" in body


def test_removing_your_review_takes_it_off_the_page(client):
    cook_id = _public_cook(client)
    _login(client, "taster")
    _post_review(client, cook_id)
    review_id = _review_id(client, cook_id)

    client.post(
        f"/reviews/{review_id}/delete",
        data={"cook_id": str(cook_id)},
        follow_redirects=False,
    )

    body = client.get(f"/cooks/{cook_id}").text
    assert "Lovely crust" not in body
    assert "No reviews yet." in body


def _review_id(client, cook_id):
    return client.get(f"/api/cooks/{cook_id}/reviews").json()["items"][0]["id"]


def test_report_control_is_offered_on_other_peoples_reviews_only(client):
    cook_id = _public_cook(client)
    _login(client, "taster")
    _post_review(client, cook_id)
    review_id = _review_id(client, cook_id)

    own_view = client.get(f"/cooks/{cook_id}").text
    assert f"/reviews/{review_id}/report" not in own_view

    _login(client, "reader")
    other_view = client.get(f"/cooks/{cook_id}").text
    assert f"/reviews/{review_id}/report" in other_view


def test_reporting_a_review_confirms_without_removing_it(client):
    cook_id = _public_cook(client)
    _login(client, "taster")
    _post_review(client, cook_id)
    review_id = _review_id(client, cook_id)
    _login(client, "reader")

    response = client.post(
        f"/reviews/{review_id}/report",
        data={"cook_id": str(cook_id), "reason": "Abusive language"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert "notice=reported" in response.headers["location"]
    # Reporting asks a moderator to look; it must not take the review down.
    assert "Lovely crust" in client.get(f"/cooks/{cook_id}").text


def test_reporting_twice_is_refused_with_a_message(client):
    cook_id = _public_cook(client)
    _login(client, "taster")
    _post_review(client, cook_id)
    review_id = _review_id(client, cook_id)
    _login(client, "reader")
    payload = {"cook_id": str(cook_id), "reason": "Abusive language"}
    client.post(f"/reviews/{review_id}/report", data=payload, follow_redirects=False)

    response = client.post(
        f"/reviews/{review_id}/report", data=payload, follow_redirects=False
    )

    assert "error=already-reported" in response.headers["location"]


def test_reporting_with_no_reason_is_refused(client):
    cook_id = _public_cook(client)
    _login(client, "taster")
    _post_review(client, cook_id)
    review_id = _review_id(client, cook_id)
    _login(client, "reader")

    response = client.post(
        f"/reviews/{review_id}/report",
        data={"cook_id": str(cook_id), "reason": "   "},
        follow_redirects=False,
    )

    assert "error=reason-required" in response.headers["location"]


def test_anonymous_review_post_is_sent_to_sign_in(client):
    cook_id = _public_cook(client)
    client.cookies.clear()

    response = _post_review(client, cook_id)

    assert response.status_code == 303
    assert response.headers["location"] == f"/login?next=/cooks/{cook_id}/reviews"


def test_an_unknown_message_code_renders_nothing(client):
    """A crafted link must not be able to put arbitrary text on the page."""

    cook_id = _public_cook(client)
    client.cookies.clear()

    body = client.get(f"/cooks/{cook_id}?notice=Your+account+was+deleted").text

    assert "Your account was deleted" not in body
    assert "flash" not in body
