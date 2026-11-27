from sqlalchemy import func, literal_column, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Category, Collection, CollectionCategory, Tile
from services.read_models import CategorySearchDTO, CollectionSearchDTO, TileSearchDTO


class SearchQueryService:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _apply_search(stmt, name, query: str):
        config = literal_column("'russian'")

        # Full-text search
        vector = func.to_tsvector(config, name)
        tsquery = func.websearch_to_tsquery(config, query)

        fts_match = vector.bool_op("@@")(tsquery)
        fts_rank = func.ts_rank(vector, tsquery)

        # Trigram search
        trgm_match = name.bool_op("%>")(query)
        trgm_rank = func.word_similarity(query, name)

        # Combined search
        relevance = trgm_rank * 0.7 + fts_rank * 0.3

        return (
            stmt
            .where(or_(fts_match, trgm_match))
            .order_by(relevance.desc(), name)
        )

    async def search_categories(
        self, query: str, limit: int
    ) -> list[CategorySearchDTO]:
        query = query.strip()
        if not query:
            return []

        stmt = select(Category.id, Category.name)
        stmt = self._apply_search(stmt, Category.name, query)
        rows = await self.session.execute(stmt.order_by(Category.id).limit(limit))
        return [CategorySearchDTO(*row) for row in rows]

    async def search_collections(
        self, query: str, limit: int
    ) -> list[CollectionSearchDTO]:
        query = query.strip()
        if not query:
            return []

        stmt = (
            select(Collection.id, Collection.name, Category.id, Category.name)
            .select_from(Collection)
            .join(CollectionCategory, CollectionCategory.collection_id == Collection.id)
            .join(Category, Category.id == CollectionCategory.category_id)
        )
        stmt = self._apply_search(stmt, Collection.name, query)
        rows = await self.session.execute(
            stmt.order_by(Collection.id, Category.id).limit(limit)
        )
        return [CollectionSearchDTO(*row) for row in rows]

    async def search_tiles(self, query: str, limit: int) -> list[TileSearchDTO]:
        query = query.strip()
        if not query:
            return []

        stmt = (
            select(Tile.id, Tile.name, Category.id, Category.name)
            .select_from(Tile)
            .join(Category, Category.id == Tile.category_id)
        )
        stmt = self._apply_search(stmt, Tile.name, query)
        rows = await self.session.execute(stmt.order_by(Tile.id).limit(limit))
        return [TileSearchDTO(*row) for row in rows]
