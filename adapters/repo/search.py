from sqlalchemy import func, literal_column, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager, joinedload

from db.mapper.tile import map_tile_to_domain
from db.models import Category, Collection, CollectionCategory, Tile
from services.dto import CategorySearchDTO, CollectionSearchDTO, SearchCardKind, TileSearchDTO


class SearchQueryService:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _search_expressions(name, query: str):
        config = literal_column("'russian'")

        # Full-text search
        vector = func.to_tsvector(config, name)
        tsquery = func.websearch_to_tsquery(config, query)

        fts_match = vector.bool_op("@@")(tsquery)
        fts_rank = func.ts_rank(vector, tsquery)

        # Trigram search
        trgm_match = name.bool_op("%>")(query)
        trgm_rank = func.word_similarity(query, name)

        return fts_match, trgm_match, trgm_rank * 0.7 + fts_rank * 0.3

    async def _execute_search(self, stmt, name, query: str, *tie_breakers):
        fts_match, trgm_match, relevance = self._search_expressions(name, query)
        stmt = stmt.order_by(relevance.desc(), name, *tie_breakers)
        if len(query.split(maxsplit=1)) == 1:
            result = await self.session.execute(stmt.where(or_(fts_match, trgm_match)))
            return result.all()

        rows = (await self.session.execute(stmt.where(fts_match))).all()
        if rows:
            return rows
        return (await self.session.execute(stmt.where(trgm_match))).all()

    async def search_categories(
        self, query: str, limit: int | None
    ) -> list[CategorySearchDTO]:
        query = query.strip()
        if not query:
            return []

        stmt = select(Category.id, Category.name)
        rows = await self._execute_search(
            stmt.limit(limit), Category.name, query, Category.id
        )
        return [CategorySearchDTO(*row) for row in rows]

    @staticmethod
    def _collection_scope(stmt):
        return (
            stmt.select_from(Collection)
            .join(CollectionCategory, CollectionCategory.collection_id == Collection.id)
            .join(Category, Category.id == CollectionCategory.category_id)
        )

    @staticmethod
    def _tile_scope(stmt):
        return stmt.select_from(Tile).join(Tile.category)

    async def search_collections(
        self, query: str, limit: int
    ) -> list[CollectionSearchDTO]:
        query = query.strip()
        if not query:
            return []

        stmt = self._collection_scope(
            select(Collection.id, Collection.name, Category.id, Category.name)
        )
        rows = await self._execute_search(
            stmt.limit(limit), Collection.name, query, Collection.id, Category.id
        )
        return [CollectionSearchDTO(*row) for row in rows]

    async def search_tiles(self, query: str, limit: int) -> list[TileSearchDTO]:
        query = query.strip()
        if not query:
            return []

        stmt = self._tile_scope(select(Tile)).options(
            contains_eager(Tile.category), joinedload(Tile.size)
        )
        rows = await self._execute_search(stmt.limit(limit), Tile.name, query, Tile.id)
        results = []
        for (row,) in rows:
            tile = map_tile_to_domain(row)
            results.append(
                TileSearchDTO(
                    id=row.id,
                    name=tile.present,
                    category_id=row.category_id,
                    category_name=tile.category_name,
                )
            )
        return results

    async def search_card_ids(
        self,
        query: str,
        kind: SearchCardKind,
        limit: int,
        *,
        category_id: int | None = None,
        offset: int = 0,
    ) -> list[tuple[int, int]]:
        if kind is SearchCardKind.COLLECTIONS:
            entity_id, name = Collection.id, Collection.name
            category = CollectionCategory.category_id
            scope = self._collection_scope
        else:
            entity_id, name = Tile.id, Tile.name
            category = Tile.category_id
            scope = self._tile_scope

        fts_match, trgm_match, relevance = self._search_expressions(name, query)
        if len(query.split(maxsplit=1)) == 1:
            matches = or_(fts_match, trgm_match)
        else:
            # Decide over the same unpaginated scope used by suggestions.
            has_fts = scope(select(1)).where(fts_match).correlate(None).exists()
            matches = or_(fts_match, ~has_fts & trgm_match)

        order = (relevance.desc(), name, entity_id)
        stmt = scope(select(category.label("category_id"), entity_id.label("item_id")))
        stmt = stmt.where(matches)
        if category_id is None:
            position = func.row_number().over(partition_by=category, order_by=order)
            ranked = stmt.add_columns(position.label("position")).subquery()
            stmt = (
                select(ranked.c.category_id, ranked.c.item_id)
                .where(ranked.c.position <= limit)
                .order_by(ranked.c.category_id, ranked.c.position)
            )
        else:
            stmt = (
                stmt.where(category == category_id)
                .order_by(*order)
                .limit(limit)
                .offset(offset)
            )
        rows = await self.session.execute(stmt)
        return [(parent_id, item_id) for parent_id, item_id in rows]
