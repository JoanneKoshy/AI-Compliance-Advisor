import re
from rank_bm25 import BM25Okapi
from app.rag.ingest import collection
from app.rag.retriever import embed_query

# ---------- Load full corpus once at startup for BM25 ----------

_corpus_cache = {"ids": [], "documents": [], "metadatas": [], "bm25": None, "tokenized": []}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _load_corpus():
    if _corpus_cache["bm25"] is not None:
        return  # already loaded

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


def _normalize_scores(scores: list[float]) -> list[float]:
    if not scores:
        return scores
    max_s, min_s = max(scores), min(scores)
    if max_s == min_s:
        return [1.0 for _ in scores]
    return [(s - min_s) / (max_s - min_s) for s in scores]


def retrieve_hybrid(
    query: str,
    top_k: int = 10,
    filters: dict | None = None,
    vector_weight: float = 0.6,
    keyword_weight: float = 0.4,
    candidate_pool: int = 40,
) -> list[dict]:
    """
    Combines vector similarity search + BM25 keyword search + metadata filtering.
    filters example: {"country_region": "EU"} or {"category": "Privacy Law"}
    """
    _load_corpus()

    # ---------- Vector search ----------
    query_embedding = embed_query(query)
    where_clause = filters if filters else None
    vector_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(candidate_pool, len(_corpus_cache["ids"])),
        where=where_clause,
    )
    vector_ids = vector_results.get("ids", [[]])[0]
    vector_distances = vector_results.get("distances", [[]])[0]
    vector_scores_raw = {cid: 1 - dist for cid, dist in zip(vector_ids, vector_distances)}

    # ---------- Keyword (BM25) search, restricted to filtered subset ----------
    query_tokens = _tokenize(query)
    bm25_scores_all = _corpus_cache["bm25"].get_scores(query_tokens)

    keyword_scores_raw = {}
    for idx, cid in enumerate(_corpus_cache["ids"]):
        meta = _corpus_cache["metadatas"][idx]
        if _matches_filter(meta, filters):
            keyword_scores_raw[cid] = bm25_scores_all[idx]

    # take top candidates from keyword side too
    top_keyword_ids = sorted(keyword_scores_raw, key=keyword_scores_raw.get, reverse=True)[:candidate_pool]

    # ---------- Merge candidate pool from both sources ----------
    candidate_ids = set(vector_ids) | set(top_keyword_ids)

    vec_scores_list = [vector_scores_raw.get(cid, 0.0) for cid in candidate_ids]
    kw_scores_list = [keyword_scores_raw.get(cid, 0.0) for cid in candidate_ids]

    norm_vec = dict(zip(candidate_ids, _normalize_scores(vec_scores_list)))
    norm_kw = dict(zip(candidate_ids, _normalize_scores(kw_scores_list)))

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
    return combined[:top_k]


if __name__ == "__main__":
    results = retrieve_hybrid("high-risk AI system requirements", top_k=5)
    for r in results:
        print(f"[{r['metadata']['document_name']}] combined={r['combined_score']} vec={r['vector_score']} kw={r['keyword_score']}")
        print(r["text"][:150])
        print("---")

def reset_corpus_cache():
    """Call after adding new documents so the next search reloads the full corpus."""
    _corpus_cache["bm25"] = None
    _corpus_cache["ids"] = []
    _corpus_cache["documents"] = []
    _corpus_cache["metadatas"] = []
    _corpus_cache["tokenized"] = []
