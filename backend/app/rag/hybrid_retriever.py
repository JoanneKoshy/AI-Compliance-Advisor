import re
from rank_bm25 import BM25Okapi
from app.rag.ingest import collection
from app.rag.retriever import embed_query

_corpus_cache = {"ids": [], "documents": [], "metadatas": [], "bm25": None, "tokenized": []}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _load_corpus():
    if _corpus_cache["bm25"] is not None:
        return

    all_data = collection.get(include=["documents", "metadatas"])
    ids = all_data["ids"]
    documents = all_data["documents"]
    metadatas = all_data["metadatas"]

    tokenized = [_tokenize(doc) for doc in documents]
    bm25 = BM25Okapi(tokenized)

    _corpus_cache["ids"] = ids
    _corpus_cache["documents"] = documents
    _corpus_cache["metadatas"] = metadatas
    _corpus_cache["bm25"] = bm25
    _corpus_cache["tokenized"] = tokenized

    print(f"[hybrid_retriever] Loaded {len(ids)} chunks into BM25 keyword index")


def _matches_filter(metadata: dict, filters: dict | None) -> bool:
    if not filters:
        return True
    for key, value in filters.items():
        if metadata.get(key) != value:
            return False
    return True


def _build_chroma_where(filters: dict | None):
    if not filters:
        return None
    if len(filters) == 1:
        return filters
    return {"$and": [{k: v} for k, v in filters.items()]}


def _normalize_raw_map(raw_scores: dict) -> dict:
    if not raw_scores:
        return {}
    values = list(raw_scores.values())
    max_v, min_v = max(values), min(values)
    if max_v == min_v:
        return {k: 1.0 for k in raw_scores}
    return {k: (v - min_v) / (max_v - min_v) for k, v in raw_scores.items()}


def retrieve_hybrid(
    query: str,
    top_k: int = 10,
    filters: dict | None = None,
    vector_weight: float = 0.6,
    keyword_weight: float = 0.4,
    candidate_pool: int = 40,
    max_per_document: int | None = None,
) -> list[dict]:
    _load_corpus()

    query_embedding = embed_query(query)
    where_clause = _build_chroma_where(filters)
    vector_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(candidate_pool, len(_corpus_cache["ids"])),
        where=where_clause,
    )
    vector_ids = vector_results.get("ids", [[]])[0]
    vector_distances = vector_results.get("distances", [[]])[0]
    vector_scores_raw = {cid: 1 - dist for cid, dist in zip(vector_ids, vector_distances)}

    query_tokens = _tokenize(query)
    bm25_scores_all = _corpus_cache["bm25"].get_scores(query_tokens)

    keyword_scores_raw = {}
    for idx, cid in enumerate(_corpus_cache["ids"]):
        meta = _corpus_cache["metadatas"][idx]
        if _matches_filter(meta, filters):
            keyword_scores_raw[cid] = bm25_scores_all[idx]

    top_keyword_ids = sorted(keyword_scores_raw, key=keyword_scores_raw.get, reverse=True)[:candidate_pool]

    candidate_ids = set(vector_ids) | set(top_keyword_ids)

    norm_vec_map = _normalize_raw_map(vector_scores_raw)
    norm_kw_map = _normalize_raw_map(keyword_scores_raw)

    norm_vec = {cid: norm_vec_map.get(cid, 0.0) for cid in candidate_ids}
    norm_kw = {cid: norm_kw_map.get(cid, 0.0) for cid in candidate_ids}

    combined = []
    id_to_idx = {cid: i for i, cid in enumerate(_corpus_cache["ids"])}

    for cid in candidate_ids:
        idx = id_to_idx.get(cid)
        if idx is None:
            continue
        v_score = norm_vec.get(cid, 0.0)
        k_score = norm_kw.get(cid, 0.0)
        final_score = (vector_weight * v_score) + (keyword_weight * k_score)
        combined.append({
            "chunk_id": cid,
            "text": _corpus_cache["documents"][idx],
            "metadata": _corpus_cache["metadatas"][idx],
            "vector_score": round(v_score, 3),
            "keyword_score": round(k_score, 3),
            "combined_score": round(final_score, 3),
        })

    combined.sort(key=lambda x: x["combined_score"], reverse=True)

    if max_per_document is None:
        return combined[:top_k]

    result = []
    per_doc_count = {}
    for c in combined:
        doc_name = c["metadata"]["document_name"]
        if per_doc_count.get(doc_name, 0) >= max_per_document:
            continue
        result.append(c)
        per_doc_count[doc_name] = per_doc_count.get(doc_name, 0) + 1
        if len(result) >= top_k:
            break
    return result


def get_distinct_documents_in_region(region: str) -> list[str]:
    """Returns every distinct document_name tagged with this country_region."""
    _load_corpus()
    names = set()
    for meta in _corpus_cache["metadatas"]:
        if meta.get("country_region") == region:
            names.add(meta["document_name"])
    return sorted(names)


def reset_corpus_cache():
    _corpus_cache["bm25"] = None
    _corpus_cache["ids"] = []
    _corpus_cache["documents"] = []
    _corpus_cache["metadatas"] = []
    _corpus_cache["tokenized"] = []


if __name__ == "__main__":
    results = retrieve_hybrid("high-risk AI system requirements", top_k=5, max_per_document=3)
    for r in results:
        print(f"[{r['metadata']['document_name']}] combined={r['combined_score']} vec={r['vector_score']} kw={r['keyword_score']}")
        print(r["text"][:150])
        print("---")
