"""Operations for image tags and search: describe requests, never send them.

The builders validate their arguments, name the HTTP request, and pair it with
the parser for the response. The sync and async clients share every one.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from . import _constants as c
from ._errors import DreepError
from ._files import PreparedFile
from ._http import Operation, Request
from ._models_tags import (
    IndexedMedia,
    MediaTags,
    SavedTag,
    SearchResult,
    TagCount,
    TaggedImage,
    TaggedMedia,
)
from ._params import wire_body, wire_form

__all__ = [
    "op_find_similar_media",
    "op_get_media_tags",
    "op_index_media",
    "op_list_tags",
    "op_search_media",
    "op_set_media_tags",
    "op_tag_image",
    "op_tag_media",
    "tag_filter",
]


def _items(payload: Any, wrapper: str) -> list[Any]:
    items = payload.get(wrapper) if isinstance(payload, Mapping) else payload
    if not isinstance(items, list):
        raise DreepError(f"Unexpected response from the API: expected a list of {wrapper}.")
    return items


def _saved_tags(payload: Any) -> list[SavedTag]:
    return [SavedTag._from_api(item) for item in _items(payload, c.TAGS_WRAPPER)]


def _tag_counts(payload: Any) -> list[TagCount]:
    return [TagCount._from_api(item) for item in _items(payload, c.TAGS_WRAPPER)]


def _search_results(payload: Any) -> list[SearchResult]:
    return [SearchResult._from_api(item) for item in _items(payload, c.ASSETS_WRAPPER)]


def tag_filter(tags: Sequence[str] | str | None) -> str | None:
    """The ``tags`` query value: comma-separated, at most ten tags.

    Accepts a list or an already-comma-separated string. ``None`` and an empty
    value both mean "no filter".
    """
    if tags is None:
        return None
    if isinstance(tags, str):
        values = [part.strip() for part in tags.split(c.TAG_SEPARATOR) if part.strip()]
    else:
        values = [str(tag).strip() for tag in tags if str(tag).strip()]
    if not values:
        return None
    if len(values) > c.MAX_TAGS_FILTER:
        raise ValueError(f"Pass at most {c.MAX_TAGS_FILTER} tags; got {len(values)}.")
    return c.TAG_SEPARATOR.join(values)


def _media_tags(tags: Sequence[str]) -> list[str]:
    values = list(tags)
    if len(values) > c.MAX_MEDIA_TAGS:
        raise ValueError(f"Pass at most {c.MAX_MEDIA_TAGS} tags; got {len(values)}.")
    for tag in values:
        if not isinstance(tag, str) or not tag:
            raise ValueError("Every tag must be a non-empty string.")
        if len(tag) > c.MAX_TAG_LENGTH:
            raise ValueError(f"A tag may be at most {c.MAX_TAG_LENGTH} characters: {tag!r}.")
        if not c.TAG_PATTERN.match(tag):
            raise ValueError(f"Invalid tag {tag!r}: use letters, numbers, spaces and hyphens.")
    return values


def _check_score(min_score: float | None) -> None:
    if min_score is not None and not 0 <= min_score <= 1:
        raise ValueError("min_score must be between 0 and 1.")


def op_tag_image(file: PreparedFile, *, min_confidence: float | None) -> Operation[TaggedImage]:
    if min_confidence is not None and not 0 <= min_confidence <= 100:
        raise ValueError("min_confidence must be between 0 and 100.")
    form = wire_form(min_confidence=min_confidence)
    request = Request(c.Method.POST, c.Path.IMAGE_TAGGING, form=form, file=file, is_upload=True)
    return Operation(request, TaggedImage._from_api)


def op_tag_media(media_id: str) -> Operation[TaggedMedia]:
    request = Request(c.Method.POST, c.Path.media_tags(media_id))
    return Operation(request, TaggedMedia._from_api)


def op_get_media_tags(media_id: str) -> Operation[MediaTags]:
    request = Request(c.Method.GET, c.Path.media_tags(media_id))
    return Operation(request, MediaTags._from_api)


def op_set_media_tags(media_id: str, *, tags: Sequence[str]) -> Operation[list[SavedTag]]:
    body = wire_body(tags=_media_tags(tags))
    request = Request(c.Method.PUT, c.Path.media_tags(media_id), json=body)
    return Operation(request, _saved_tags)


def op_list_tags(*, query: str | None, limit: int | None) -> Operation[list[TagCount]]:
    if limit is not None and not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200.")
    query_params = wire_form(q=query, limit=limit)
    return Operation(Request(c.Method.GET, c.Path.TAGS, query=query_params), _tag_counts)


def op_index_media(media_id: str) -> Operation[IndexedMedia]:
    return Operation(Request(c.Method.POST, c.Path.media_index(media_id)), IndexedMedia._from_api)


def op_find_similar_media(
    media_id: str, *, limit: int | None, min_score: float | None
) -> Operation[list[SearchResult]]:
    if limit is not None and not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")
    _check_score(min_score)
    query = wire_form(limit=limit, min_score=min_score)
    request = Request(c.Method.GET, c.Path.media_similar(media_id), query=query)
    return Operation(request, _search_results)


def op_search_media(
    *, query: str, limit: int | None, min_score: float | None
) -> Operation[list[SearchResult]]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query is required.")
    if len(query) > c.MAX_SEARCH_LENGTH:
        raise ValueError(f"query may be at most {c.MAX_SEARCH_LENGTH} characters.")
    if limit is not None and not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")
    _check_score(min_score)
    params = wire_form(q=query, limit=limit, min_score=min_score)
    return Operation(Request(c.Method.GET, c.Path.MEDIA_SEARCH, query=params), _search_results)
