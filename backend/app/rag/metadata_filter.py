"""Metadata filtering for regulatory document retrieval."""

from app.models.schemas import RetrievedChunk
from app.utils.logger import get_logger

logger = get_logger(__name__)


def filter_by_regulation(chunks: list[RetrievedChunk], regulation_ids: list[str]) -> list[RetrievedChunk]:
    if not regulation_ids:
        return chunks
    ids = {r.lower() for r in regulation_ids}
    filtered = [c for c in chunks if c.regulation_id and c.regulation_id.lower() in ids]
    logger.debug("Metadata filter: %d -> %d chunks", len(chunks), len(filtered))
    return filtered


def filter_by_region(chunks: list[RetrievedChunk], regions: list[str]) -> list[RetrievedChunk]:
    if not regions:
        return chunks
    region_set = {r.lower() for r in regions}
    filtered = [
        c for c in chunks
        if c.region and (c.region.lower() in region_set or any(r in c.region.lower() for r in region_set))
    ]
    logger.debug("Region filter: %d -> %d chunks", len(chunks), len(filtered))
    return filtered


def apply_metadata_filters(
    chunks: list[RetrievedChunk],
    regulation_ids: list[str] | None = None,
    regions: list[str] | None = None,
) -> list[RetrievedChunk]:
    result = chunks
    if regulation_ids:
        result = filter_by_regulation(result, regulation_ids)
    if regions:
        result = filter_by_region(result, regions)
    return result
