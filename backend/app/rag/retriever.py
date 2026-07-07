from app.rag.ingest import collection, azure_client
from app.config import settings


def embed_query(query: str) -> list[float]:
    response = azure_client.embeddings.create(
        model=settings.azure_embedding_deployment,
        input=query,
    )
    return response.data[0].embedding


def retrieve_relevant_chunks(query: str, top_k: int = 8, filters: dict | None = None) -> list[dict]:
    """
    Retrieve top_k most relevant chunks for a query.
    filters example: {"country_region": "EU"} or {"category": "Privacy Law"}
    """
    query_embedding = embed_query(query)

    where_clause = filters if filters else None

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_clause,
    )

    chunks = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for doc_text, meta, dist in zip(docs, metas, distances):
        chunks.append({
            "text": doc_text,
            "metadata": meta,
            "relevance_score": 1 - dist,  # cosine distance -> similarity
        })

    return chunks


if __name__ == "__main__":
    # quick manual test
    test_query = "What are the requirements for high-risk AI systems?"
    results = retrieve_relevant_chunks(test_query, top_k=5)
    for r in results:
        print(f"[{r['metadata']['document_name']}] score={r['relevance_score']:.3f}")
        print(r["text"][:200])
        print("---")
