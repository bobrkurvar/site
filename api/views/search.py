from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.templating import Jinja2Templates

from adapters.deps import UowDep
from api.schemas import CollectionCatalogOut, ProductCatalogOut
from services.dto import CatalogSearchGroup, SearchCardKind
from services.search import (
    MAX_SEARCH_LENGTH,
    MIN_SEARCH_LENGTH,
    get_catalog_search,
    get_catalog_search_cards,
)

router = APIRouter(tags=["presentation"], prefix="/search")
templates = Jinja2Templates("templates")

INVALID_QUERY = f"Введите от {MIN_SEARCH_LENGTH} до {MAX_SEARCH_LENGTH} символов."


def _card_context(group: CatalogSearchGroup, kind: SearchCardKind):
    if kind is SearchCardKind.COLLECTIONS:
        return {
            "cards": [CollectionCatalogOut(collection) for collection in group.collections],
            "next_offset": group.next_collection_offset,
        }
    return {
        "cards": [ProductCatalogOut(tile) for tile in group.tiles],
        "next_offset": group.next_tile_offset,
    }


@router.get("", name="catalog_search")
async def search_page(request: Request, uow: UowDep, q: str = ""):
    query = q.strip()
    valid = MIN_SEARCH_LENGTH <= len(query) <= MAX_SEARCH_LENGTH
    categories, groups = await get_catalog_search(uow, query if valid else None)
    return templates.TemplateResponse(
        "search.html",
        {
            "request": request,
            "categories": categories,
            "search_query": q,
            "query": query,
            "error": None if valid else INVALID_QUERY,
            "groups": [
                {
                    "category": group.category,
                    "collections": _card_context(group, SearchCardKind.COLLECTIONS),
                    "tiles": _card_context(group, SearchCardKind.TILES),
                }
                for group in groups
            ],
        },
    )


@router.get("/cards", name="catalog_search_cards")
async def search_cards(
    request: Request,
    uow: UowDep,
    q: str,
    category_id: Annotated[int, Query(gt=0)],
    kind: SearchCardKind,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = q.strip()
    if not MIN_SEARCH_LENGTH <= len(query) <= MAX_SEARCH_LENGTH:
        raise HTTPException(status_code=400, detail=INVALID_QUERY)
    group = await get_catalog_search_cards(uow, query, category_id, kind, offset)
    return templates.TemplateResponse(
        "partials/search_cards.html",
        {
            "request": request,
            "query": query,
            "category": group.category,
            "kind": kind,
            **_card_context(group, kind),
        },
    )
