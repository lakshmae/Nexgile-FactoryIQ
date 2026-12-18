import math
from typing import Callable, List, Optional, TypeVar
from sqlalchemy.orm import Query

T = TypeVar("T")


def paginate_query(
    query: Query,
    page: int = 1,
    page_size: int = 20,
    serializer: Optional[Callable] = None,
) -> dict:
    page = max(1, page)
    page_size = max(1, min(page_size, 100))
    total = query.count()
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    items: List = [serializer(row) for row in rows] if serializer else rows
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
