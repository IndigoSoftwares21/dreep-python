"""Operations that list and delete stored media.

Listing is separate from the upload and processing builders so both modules
stay small; the clients send every operation the same way.
"""

from __future__ import annotations

from collections.abc import Sequence

from . import _constants as c
from ._http import Operation, Request, discard
from ._models import MediaPage
from ._operations_tags import tag_filter
from ._params import check_exclusive, wire_form

__all__ = ["op_delete_media", "op_list_media"]


def op_list_media(
    *,
    page: int | None,
    limit: int | None,
    folder: str | None,
    folder_id: str | None,
    recursive: bool | None,
    tags: Sequence[str] | str | None,
    match: str | None,
) -> Operation[MediaPage]:
    check_exclusive(folder=folder, folder_id=folder_id)
    if match is not None and match not in c.TAG_MATCHES:
        raise ValueError("match must be 'all' or 'any'.")
    query = wire_form(
        page=page,
        limit=limit,
        folder=folder,
        folder_id=folder_id,
        recursive=recursive,
        tags=tag_filter(tags),
        match=match,
    )
    return Operation(Request(c.Method.GET, c.Path.MEDIA, query=query), MediaPage._from_api)


def op_delete_media(media_id: str) -> Operation[None]:
    return Operation(Request(c.Method.DELETE, c.Path.media(media_id)), discard)
