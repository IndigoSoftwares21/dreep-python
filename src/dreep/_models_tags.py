"""Tagging and search response models.

A tag is either one Dreep's AI found (with a confidence) or one you set
yourself (``source="manual"``, no confidence). Search results are media items
with the matched tags and a similarity ``score``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ._decode import ApiModel, raw_field
from ._models import MediaItem

__all__ = [
    "ImageTag",
    "IndexedMedia",
    "MediaTags",
    "SavedTag",
    "SearchResult",
    "TagCount",
    "TaggedImage",
    "TaggedMedia",
]


@dataclass(frozen=True, slots=True, kw_only=True)
class ImageTag(ApiModel):
    """A label found in an image. Names are lowercase; confidence is 0 to 100."""

    name: str
    confidence: float = 0.0
    raw: Mapping[str, Any] = raw_field()


@dataclass(frozen=True, slots=True, kw_only=True)
class SavedTag(ApiModel):
    """A tag saved on a stored image. Your own tags carry no confidence."""

    name: str
    confidence: float | None = None
    #: ``"ai"`` when Dreep added it, ``"manual"`` when you did.
    source: str | None = None
    raw: Mapping[str, Any] = raw_field()


@dataclass(frozen=True, slots=True, kw_only=True)
class TagCount(ApiModel):
    """A project tag and how many images carry it."""

    name: str
    image_count: int = 0
    raw: Mapping[str, Any] = raw_field()


@dataclass(frozen=True, slots=True, kw_only=True)
class TaggedImage(ApiModel):
    """The tags found in an image that isn't stored in Dreep."""

    tags: list[ImageTag] = field(default_factory=list)
    #: ``True`` when the same image was tagged before; you weren't charged.
    cached: bool = False
    raw: Mapping[str, Any] = raw_field()


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaTags(ApiModel):
    """A stored image's saved tags and where tagging has got to."""

    tags: list[SavedTag] = field(default_factory=list)
    #: ``"pending"``, ``"done"``, ``"failed"`` or ``"skipped"``; ``None`` when
    #: tagging was never asked for.
    tag_status: str | None = None
    raw: Mapping[str, Any] = raw_field()


@dataclass(frozen=True, slots=True, kw_only=True)
class TaggedMedia(MediaTags):
    """The tags a stored image has after tagging it."""

    #: ``True`` when the same image was tagged before; you weren't charged.
    cached: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class IndexedMedia(ApiModel):
    """The result of indexing a stored image for search."""

    #: ``"pending"``, ``"done"``, ``"failed"`` or ``"skipped"``.
    index_status: str | None = None
    #: ``True`` when the same image was indexed before; you weren't charged.
    cached: bool = False
    raw: Mapping[str, Any] = raw_field()


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchResult(MediaItem):
    """An image found by :meth:`Dreep.search_media` or :meth:`Dreep.find_similar_media`."""

    #: The image's tag names, empty when it has none.
    tags: list[str] = field(default_factory=list)
    #: How close the match is, up to 1. Similar images usually score 0.8 and
    #: up; text matches score much lower, usually 0.2 to 0.35.
    score: float = 0.0
