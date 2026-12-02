from dataclasses import dataclass, field
from collections.abc import Iterator, Iterable
from enum import StrEnum

from contracts.layers import ImageLayer
from domain import Category, Collection, Tile


@dataclass(frozen=True, slots=True)
class GeneratedImage:
    layer: ImageLayer
    data: bytes
    #extension: str


class GeneratedVariants:
    __slots__ = ("_images",)

    def __init__(self, images: Iterable[GeneratedImage]):
        self._images = tuple(images)

    def __iter__(self) -> Iterator[GeneratedImage]:
        return iter(self._images)


@dataclass(frozen=True)
class CategorySearchDTO:
    id: int
    name: str


@dataclass(frozen=True)
class CollectionSearchDTO:
    id: int
    name: str
    category_id: int
    category_name: str


@dataclass(frozen=True)
class TileSearchDTO:
    id: int
    name: str
    category_id: int
    category_name: str


@dataclass
class CategorySearchResultDTO:
    category: CategorySearchDTO
    collections: list[CollectionSearchDTO] = field(default_factory=list)
    tiles: list[TileSearchDTO] = field(default_factory=list)


class SearchCardKind(StrEnum):
    COLLECTIONS = "collections"
    TILES = "tiles"


@dataclass
class CatalogSearchGroup:
    category: Category
    collections: list[Collection] = field(default_factory=list)
    tiles: list[Tile] = field(default_factory=list)
    next_collection_offset: int | None = None
    next_tile_offset: int | None = None


@dataclass(frozen=True)
class FilterSizeDTO:
    id: int
    length: int
    width: int
    height: int

    @property
    def present(self) -> str:
        """Для отображения человеку в интерфейсе"""
        return f"{self.length} × {self.width} × {self.height}"

    @property
    def value(self) -> str:
        """Для скрытого поля value в HTML / URL"""
        return f"{self.length} {self.width} {self.height}"


@dataclass(frozen=True)
class FilterColorDTO:
    name: str
    feature: str | None = None


@dataclass
class CatalogFiltersDTO:
    sizes: list[FilterSizeDTO]
    colors: list[FilterColorDTO]
    producers: list[str]
