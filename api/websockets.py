from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder

from adapters.deps import UowDep
from services.search import search_catalog
from .schemas import SearchSuggestionOut


router = APIRouter(prefix="/ws")


@router.websocket("/search")
async def websocket_search(websocket: WebSocket, uow: UowDep):
    await websocket.accept()

    try:
        while True:
            query = (await websocket.receive_text()).strip()

            results = []

            if 3 <= len(query) <= 200:
                results = await search_catalog(
                    uow=uow,
                    query=query,
                    category_limit=5,
                    collection_limit=10,
                    tile_limit=10,
                )

            suggestions = [
                SearchSuggestionOut.from_dto(result)
                for result in results
            ]

            await websocket.send_json({
                "query": query,
                "suggestions": jsonable_encoder(suggestions),
            })

    except WebSocketDisconnect:
        pass