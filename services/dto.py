from dataclasses import dataclass, field
from collections.abc import Iterator, Iterable
from contracts.layers import ImageLayer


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