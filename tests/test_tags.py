"""Image tagging and search: request shapes, decoding and validation."""

from __future__ import annotations

from collections.abc import Callable

import pytest

import dreep
from dreep._operations_tags import tag_filter
from tests.support import ASSET_ID, Recorder, body_json, envelope, form_fields

MakeClient = Callable[..., dreep.Dreep]

SEARCH_ITEM = {
    "id": ASSET_ID,
    "url": "https://cdn.dreep.cloud/api/v1/fetch/x.webp",
    "filename": "red-sneaker.webp",
    "type": "image/webp",
    "sizeBytes": "56696",
    "assetType": "image",
    "folder": "products",
    "tags": ["sneaker", "red"],
    "score": 0.31,
}


def test_tag_image_sends_multipart_and_decodes(make_client: MakeClient) -> None:
    rec = Recorder(envelope({"tags": [{"name": "sneaker", "confidence": 98.2}], "cached": False}))
    result = make_client(rec).tag_image(b"img", filename="shoe.jpg", min_confidence=80)
    assert (rec.last.method, rec.last.url.path) == ("POST", "/api/v1/image-tagging")
    assert form_fields(rec.last) == {"minConfidence": "80"}
    assert b'filename="shoe.jpg"' in rec.last.content
    tag = result.tags[0]
    assert (tag.name, tag.confidence, result.cached) == ("sneaker", 98.2, False)


def test_tag_media_posts_and_decodes(make_client: MakeClient) -> None:
    rec = Recorder(
        envelope(
            {
                "tagStatus": "done",
                "tags": [{"name": "red", "confidence": None, "source": "manual"}],
                "cached": True,
            }
        )
    )
    result = make_client(rec).tag_media(ASSET_ID)
    assert (rec.last.method, rec.last.url.path) == ("POST", f"/api/v1/media/{ASSET_ID}/tags")
    assert (result.tag_status, result.cached) == ("done", True)
    assert (result.tags[0].name, result.tags[0].source) == ("red", "manual")


def test_get_media_tags_reads_saved_tags(make_client: MakeClient) -> None:
    rec = Recorder(
        envelope(
            {
                "tagStatus": "pending",
                "tags": [{"name": "beach", "confidence": 91.0, "source": "ai"}],
            }
        )
    )
    result = make_client(rec).get_media_tags(ASSET_ID)
    assert (rec.last.method, rec.last.url.path) == ("GET", f"/api/v1/media/{ASSET_ID}/tags")
    assert result.tags[0].confidence == 91.0


def test_set_media_tags_puts_json_and_returns_saved(make_client: MakeClient) -> None:
    rec = Recorder(
        envelope({"tags": [{"name": "summer sale", "confidence": None, "source": "manual"}]})
    )
    tags = make_client(rec).set_media_tags(ASSET_ID, tags=["Summer Sale"])
    assert (rec.last.method, rec.last.url.path) == ("PUT", f"/api/v1/media/{ASSET_ID}/tags")
    assert body_json(rec.last) == {"tags": ["Summer Sale"]}
    assert tags[0].name == "summer sale"


def test_set_media_tags_accepts_an_empty_list(make_client: MakeClient) -> None:
    rec = Recorder(envelope({"tags": []}))
    assert make_client(rec).set_media_tags(ASSET_ID, tags=[]) == []
    assert body_json(rec.last) == {"tags": []}


def test_list_tags_query_and_counts(make_client: MakeClient) -> None:
    rec = Recorder(envelope({"tags": [{"name": "sneaker", "imageCount": 12}]}))
    tags = make_client(rec).list_tags(query="sne", limit=10)
    assert (rec.last.method, rec.last.url.path) == ("GET", "/api/v1/tags")
    assert dict(rec.last.url.params) == {"limit": "10", "q": "sne"}
    assert (tags[0].name, tags[0].image_count) == ("sneaker", 12)


def test_index_media_posts_and_decodes(make_client: MakeClient) -> None:
    rec = Recorder(envelope({"indexStatus": "pending", "cached": False}))
    result = make_client(rec).index_media(ASSET_ID)
    assert (rec.last.method, rec.last.url.path) == ("POST", f"/api/v1/media/{ASSET_ID}/index")
    assert (result.index_status, result.cached) == ("pending", False)


def test_find_similar_media_query_and_results(make_client: MakeClient) -> None:
    rec = Recorder(envelope({"assets": [SEARCH_ITEM]}))
    results = make_client(rec).find_similar_media(ASSET_ID, limit=8, min_score=0.8)
    assert (rec.last.method, rec.last.url.path) == (
        "GET",
        f"/api/v1/media/{ASSET_ID}/similar",
    )
    assert dict(rec.last.url.params) == {"limit": "8", "minScore": "0.8"}
    assert (results[0].tags, results[0].score, results[0].size_bytes) == (
        ["sneaker", "red"],
        0.31,
        56696,
    )


def test_search_media_query_and_results(make_client: MakeClient) -> None:
    rec = Recorder(envelope({"assets": [SEARCH_ITEM]}))
    results = make_client(rec).search_media("red sneakers", limit=5)
    assert (rec.last.method, rec.last.url.path) == ("GET", "/api/v1/media/search")
    assert dict(rec.last.url.params) == {"limit": "5", "q": "red sneakers"}
    assert results[0].filename == "red-sneaker.webp"


@pytest.mark.parametrize(
    "call",
    [
        lambda c: c.tag_image(b"img", min_confidence=101),
        lambda c: c.set_media_tags(ASSET_ID, tags=["bad_tag"]),
        lambda c: c.set_media_tags(ASSET_ID, tags=["x" * 65]),
        lambda c: c.set_media_tags(ASSET_ID, tags=["t"] * 51),
        lambda c: c.list_tags(limit=201),
        lambda c: c.list_media(match="some"),
        lambda c: c.list_media(tags=[f"t{i}" for i in range(11)]),
        lambda c: c.find_similar_media(ASSET_ID, limit=101),
        lambda c: c.find_similar_media(ASSET_ID, min_score=2),
        lambda c: c.search_media("   "),
        lambda c: c.search_media("x" * 301),
        lambda c: c.search_media("x", min_score=-0.1),
    ],
)
def test_tags_validate_before_sending(make_client: MakeClient, call: object) -> None:
    client = make_client(Recorder())
    with pytest.raises(ValueError, match=r"\w"):
        call(client)  # type: ignore[operator]


def test_tag_models_are_exported() -> None:
    for name in (
        "ImageTag",
        "IndexedMedia",
        "MediaTags",
        "SavedTag",
        "SearchResult",
        "TagCount",
        "TaggedImage",
        "TaggedMedia",
    ):
        assert hasattr(dreep, name)


def test_tag_filter_accepts_a_comma_separated_string() -> None:
    assert tag_filter("dog, beach") == "dog,beach"
    assert tag_filter([]) is None
    assert tag_filter(None) is None
