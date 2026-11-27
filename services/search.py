from .read_models import CategorySearchDTO, CategorySearchResultDTO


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
