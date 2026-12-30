"""Utilitas paginasi opsional untuk daftar data."""
from typing import Optional, Sequence, TypeVar

from sqlalchemy.orm import Query

T = TypeVar("T")


def paginate_query(query: Query, skip: int = 0, limit: Optional[int] = None) -> Query:
    if skip:
        query = query.offset(skip)
    if limit is not None:
        query = query.limit(limit)
    return query


def slice_items(items: Sequence[T], skip: int = 0, limit: Optional[int] = None) -> list[T]:
    hasil = list(items)
    if limit is None:
        return hasil[skip:]
    return hasil[skip:skip + limit]
