from decimal import Decimal

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    UniqueConstraint,
    func,
    literal_column,
)
from sqlalchemy.ext.associationproxy import AssociationProxy, association_proxy
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import DECIMAL

from core import conf


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Tile(Base):
    __tablename__ = "tiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()
    color_name: Mapped[str]
    feature_name: Mapped[str]
    size_id: Mapped[int] = mapped_column(ForeignKey("tile_sizes.id"))
    box_id: Mapped[int] = mapped_column(ForeignKey("boxes.id"))
    surface_name: Mapped[str] = mapped_column(
        ForeignKey("tile_surface.name"), nullable=True
    )
    producer_name: Mapped[str] = mapped_column(ForeignKey("producers.name"))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    boxes_count: Mapped[int]

    color: Mapped["TileColor"] = relationship("TileColor", back_populates="tiles")
    size: Mapped["TileSize"] = relationship("TileSize", back_populates="tiles")
    surface: Mapped["TileSurface"] = relationship("TileSurface", back_populates="tiles")
    producer: Mapped["Producer"] = relationship("Producer", back_populates="tiles")
    box: Mapped["Box"] = relationship("Box", back_populates="tiles")
    images: Mapped[list["TileImage"]] = relationship(
        "TileImage",
        back_populates="tile",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    category: Mapped["Category"] = relationship("Category", back_populates="tiles")
    # collections: Mapped[list["Collection"]] = relationship(
    #     "Collection",
    #     secondary="collection_category",
    #     primaryjoin="Catalog.category_id == CollectionCategory.category_id",
    #     secondaryjoin="CollectionCategory.collection_id == Collection.id",
    #     viewonly=True,  # Только для чтения
    # )

    __table_args__ = (
        ForeignKeyConstraint(
            ["color_name", "feature_name"],
            ["tile_colors.color_name", "tile_colors.feature_name"],
        ),
        Index(
            "idx_tiles_name_fts",
            func.to_tsvector(literal_column("'russian'"), name),
            postgresql_using="gin",
        ),
        Index(
            "idx_tiles_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    tiles: Mapped[list["Tile"]] = relationship("Tile", back_populates="category")

    # collections: Mapped[list["CollectionCategory"]] = relationship(
    #     "CollectionCategory",
    #     back_populates="category",
    #     cascade="all, delete-orphan",
    #     passive_deletes=True,
    # )
    collections: Mapped[list["Collection"]] = relationship(
        "Collection",
        back_populates="categories",
        secondary=lambda: CollectionCategory.__table__,
        passive_deletes=True,
    )

    __table_args__ = (
        Index(
            "idx_categories_name_fts",
            func.to_tsvector(literal_column("'russian'"), name),
            postgresql_using="gin",
        ),
        Index(
            "idx_categories_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )


class TileImage(Base):
    __tablename__ = "tile_images"
    image_id: Mapped[int] = mapped_column(primary_key=True)
    tile_id: Mapped[int] = mapped_column(ForeignKey("tiles.id", ondelete="CASCADE"))
    image_path: Mapped[str] = mapped_column(default=conf.image_path)
    tile: Mapped["Tile"] = relationship("Tile", back_populates="images")


class Collection(Base):
    __tablename__ = "collections"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    image_path: Mapped[str] = mapped_column(unique=True, nullable=True)
    # categories: Mapped[list["CollectionCategory"]] = relationship(
    #     "CollectionCategory",
    #     back_populates="collection",
    #     cascade="all, delete-orphan",
    #     passive_deletes=True,
    # )
    categories: Mapped[list["Category"]] = relationship(
        "Category",
        back_populates="collections",
        secondary=lambda: CollectionCategory.__table__,
        passive_deletes=True,
    )
    # noinspection PyTypeChecker
    # categories_proxy: AssociationProxy[list[int]] = association_proxy(
    #     "categories",
    #     "category_id",
    #     creator=lambda cat_id: CollectionCategory(category_id=cat_id),
    # )

    __table_args__ = (
        Index(
            "idx_collections_name_fts",
            func.to_tsvector(literal_column("'russian'"), name),
            postgresql_using="gin",
        ),
        Index(
            "idx_collections_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )


class CollectionCategory(Base):
    __tablename__ = "collection_category"
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"),
        primary_key=True,
    )

    # category: Mapped["Category"] = relationship(
    #     "Category", back_populates="collections"
    # )
    # collection: Mapped["Collection"] = relationship(
    #     "Collection", back_populates="categories"
    # )


class TileSize(Base):
    __tablename__ = "tile_sizes"
    id: Mapped[int] = mapped_column(primary_key=True)
    length: Mapped[Decimal] = mapped_column(DECIMAL(7, 2))
    height: Mapped[Decimal] = mapped_column(DECIMAL(7, 2))
    width: Mapped[Decimal] = mapped_column(DECIMAL(7, 2))
    tiles: Mapped[list["Tile"]] = relationship(
        "Tile",
        back_populates="size",
    )

    __table_args__ = (UniqueConstraint("length", "width", "height"),)


class TileColor(Base):
    __tablename__ = "tile_colors"
    color_name: Mapped[str] = mapped_column(primary_key=True)
    feature_name: Mapped[str] = mapped_column(primary_key=True, default="")
    tiles: Mapped[list["Tile"]] = relationship(
        "Tile",
        back_populates="color",
    )


class TileSurface(Base):
    __tablename__ = "tile_surface"
    name: Mapped[str] = mapped_column(primary_key=True)
    tiles: Mapped[list["Tile"]] = relationship(
        "Tile",
        back_populates="surface",
    )


class Producer(Base):
    __tablename__ = "producers"
    name: Mapped[str] = mapped_column(primary_key=True)
    tiles: Mapped[list["Tile"]] = relationship(
        "Tile",
        back_populates="producer",
    )


class Box(Base):
    __tablename__ = "boxes"
    id: Mapped[int] = mapped_column(primary_key=True)
    weight: Mapped[Decimal] = mapped_column(DECIMAL(8, 2))
    area: Mapped[Decimal] = mapped_column(DECIMAL(8, 2))
    tiles: Mapped[list["Tile"]] = relationship("Tile", back_populates="box")

    __table_args__ = (UniqueConstraint("weight", "area"),)


class Admin(Base):
    __tablename__ = "admins"
    username: Mapped[str] = mapped_column(primary_key=True)
    password: Mapped[str]
