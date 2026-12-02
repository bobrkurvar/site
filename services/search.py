from domain import Category, Collection, Tile

from .dto import CatalogSearchGroup, CategorySearchDTO, CategorySearchResultDTO, SearchCardKind


MIN_SEARCH_LENGTH = 3
MAX_SEARCH_LENGTH = 200
SEARCH_COLLECTIONS_PER_PAGE = 6
SEARCH_TILES_PER_PAGE = 12


async def search_catalog(
    uow,
    query: str,
    category_limit: int,
    collection_limit: int,
    tile_limit: int,
) -> list[CategorySearchResultDTO]:
    async with uow:
        categories = await uow.search.search_categories(query, category_limit)
        collections = await uow.search.search_collections(query, collection_limit)
        tiles = await uow.search.search_tiles(query, tile_limit)

    groups = {
        category.id: CategorySearchResultDTO(category=category)
        for category in categories
    }

    def group_for(category_id: int, category_name: str) -> CategorySearchResultDTO:
        if category_id not in groups:
            groups[category_id] = CategorySearchResultDTO(
                category=CategorySearchDTO(id=category_id, name=category_name)
            )
        return groups[category_id]

    for collection in collections:
        group_for(collection.category_id, collection.category_name).collections.append(
            collection
        )

    for tile in tiles:
        group_for(tile.category_id, tile.category_name).tiles.append(tile)

    return list(groups.values())


async def _load_card_pages(
    uow,
    groups: dict[int, CatalogSearchGroup],
    query: str,
    kind: SearchCardKind,
    *,
    category_id: int | None = None,
    offset: int = 0,
) -> None:
    is_collection = kind is SearchCardKind.COLLECTIONS
    limit = SEARCH_COLLECTIONS_PER_PAGE if is_collection else SEARCH_TILES_PER_PAGE
    model = Collection if is_collection else Tile
    loaded = None if is_collection else ["images", "size", "category"]
    pages: dict[int, list[int]] = {}
    # Эта функция вспомогательная рассчитана на вызов сервисной функцией, поэтому нет управления транзакцией
    for parent_id, item_id in await uow.search.search_card_ids(
        query, kind, limit + 1, category_id=category_id, offset=offset
    ):
        if parent_id in groups:
            pages.setdefault(parent_id, []).append(item_id)

    visible_ids = {item_id for ids in pages.values() for item_id in ids[:limit]}
    if not visible_ids:
        return
    cards = {
        item.id: item
        for item in await uow.db.read(model, id=visible_ids, loaded=loaded)
    }

    for parent_id, ids in pages.items():
        group = groups[parent_id]
        items = [cards[item_id] for item_id in ids[:limit] if item_id in cards]
        next_offset = offset + limit if len(ids) > limit else None
        if is_collection:
            group.collections = items
            group.next_collection_offset = next_offset
        else:
            group.tiles = items
            group.next_tile_offset = next_offset


async def get_catalog_search(uow, query: str | None):
    async with uow:
        categories = await uow.db.read(Category, order_by="name")
        if query is None:
            return categories, []

        groups = {category.id: CatalogSearchGroup(category) for category in categories}
        matched_categories = await uow.search.search_categories(query, limit=None)
        await _load_card_pages(uow, groups, query, SearchCardKind.COLLECTIONS)
        await _load_card_pages(uow, groups, query, SearchCardKind.TILES)

    ordered_groups = {item.id: groups[item.id] for item in matched_categories if item.id in groups}
    for category_id, group in groups.items():
        if group.collections or group.tiles:
            ordered_groups.setdefault(category_id, group)
    return categories, list(ordered_groups.values())


async def get_catalog_search_cards(
    uow, query: str, category_id: int, kind: SearchCardKind, offset: int
) -> CatalogSearchGroup:
    async with uow:
        category = await uow.db.read_one(Category, id=category_id, with_raise=True)
        group = CatalogSearchGroup(category)
        await _load_card_pages(
            uow, {category_id: group}, query, kind, category_id=category_id, offset=offset
        )
    return group
