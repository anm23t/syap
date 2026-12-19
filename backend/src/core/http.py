from typing import Annotated

from fastapi import Depends, Path, Query
from pydantic import BaseModel

Identifier = Annotated[int, Path(gt=0, le=2**63 - 1)]


class Meta(BaseModel):
    page: int
    pageSize: int
    total: int


class Page[T](BaseModel):
    items: list[T]
    meta: Meta


class Pagination:
    def __init__(
        self,
        page: int = Query(1, ge=1, le=2**31 - 1),
        page_size: int = Query(20, alias="pageSize", ge=1, le=100),
    ):
        self.page = page
        self.limit = page_size
        self.offset = (page - 1) * page_size

    def meta(self, total: int) -> Meta:
        return Meta(page=self.page, pageSize=self.limit, total=total)


Paging = Annotated[Pagination, Depends()]
