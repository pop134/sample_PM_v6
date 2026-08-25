"""Server-rendered guided cooking screens.

Navigation is done with plain POST forms so the guided cook works without any
client-side scripting; a countdown timer is layered on as a progressive
enhancement.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.models.user import User
from app.services import cookmode as cookmode_service
from app.web.auth import optional_web_user
from app.web.templating import render

router = APIRouter(tags=["web"])


def _render_state(request: Request, user: User, state) -> HTMLResponse:
    return render(request, "cook.html", {"current_user": user, "state": state})


@router.get("/recipes/{recipe_id}/cook", response_class=HTMLResponse)
def cook_page(
    request: Request,
    recipe_id: int,
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    if user is None:
        return RedirectResponse("/login", status_code=303)
    try:
        # Resume if already cooking, otherwise begin at the first step.
        try:
            state = cookmode_service.get_state(db, user, recipe_id)
        except AppError:
            state = cookmode_service.start(db, user, recipe_id)
    except AppError:
        return render(
            request,
            "not_found.html",
            {"current_user": user, "message": "That recipe could not be found."},
            status_code=404,
        )
    return _render_state(request, user, state)


def _action(action):
    def handler(
        recipe_id: int,
        user: User | None = Depends(optional_web_user),
        db: Session = Depends(get_db),
    ):
        if user is None:
            return RedirectResponse("/login", status_code=303)
        try:
            action(db, user, recipe_id)
        except AppError:
            pass
        return RedirectResponse(f"/recipes/{recipe_id}/cook", status_code=303)

    return handler


router.add_api_route(
    "/recipes/{recipe_id}/cook/advance",
    _action(cookmode_service.advance),
    methods=["POST"],
)
router.add_api_route(
    "/recipes/{recipe_id}/cook/back",
    _action(cookmode_service.go_back),
    methods=["POST"],
)
router.add_api_route(
    "/recipes/{recipe_id}/cook/finish",
    _action(cookmode_service.finish),
    methods=["POST"],
)
