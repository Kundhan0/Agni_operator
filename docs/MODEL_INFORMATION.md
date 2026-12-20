# Model & Embedding Information

## 1. External LLM Provider
- **Abstraction:** `OpenAICompatibleProvider` (`backend/app/llm/openai_compatible.py`).
- **Configured Default (`.env`):** `nvidia-nim` (`https://integrate.api.nvidia.com/v1`, model `nvidia/nemotron-3.5-lightning-30b-a3b`).
- **Switchability:** Any OpenAI-compatible provider (OpenAI, Groq, OpenRouter, DeepSeek, Together, Ollama, vLLM) can be configured via `LLM_PROVIDER_NAME`, `LLM_BASE_URL`, `LLM_MODEL_NAME`, and `LLM_API_KEY` without code changes.
- **Fallback:** If `LLM_API_KEY` is unset or upstream fails, `ResponseGenerationService` synthesizes a grounded deterministic response from Qdrant + DB tools.

## 2. Embedding Model
- **Default:** `local_tfidf_svd` (`LocalTfidfSvdEmbedder`, 384-dim TF-IDF + TruncatedSVD + L2 normalization, saved at `storage/embedder_lsa.pkl`). Zero external weight downloads required.
- **Alternative:** Set `EMBEDDING_PROVIDER=openai_compatible` in `.env` to use an external `/embeddings` endpoint.
- **Known Limitation:** `local_tfidf_svd` is lexical-semantic LSA; for deep cross-lingual or paraphrase retrieval, configure an external neural embedding model and re-run `scripts/ingest_qdrant.py --force`.
