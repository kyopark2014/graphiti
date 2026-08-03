from __future__ import annotations

from graphiti_core import Graphiti
from graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
from graphiti_core.llm_client.config import LLMConfig
from graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient

from lib.config import llm_gateway_settings, neo4j_settings


async def create_graphiti() -> Graphiti:
    """
    Neo4j + LiteLLM gateway for both LLM (gpt-5.5) and embeddings (titan-embed-v2).

    LiteLLM URL/key: agentic-work application/config.json (same as the FastAPI app).
    Embedding model must be registered on the gateway via litellm-guide
    (`python install/register_models.py --embeddings-only`).
    """
    gw = llm_gateway_settings()
    neo4j = neo4j_settings()

    llm_config = LLMConfig(
        api_key=gw["key"],
        model=gw["model"],
        small_model=gw["small_model"],
        base_url=gw["base_url"],
        temperature=1.0,
    )
    llm_client = OpenAIGenericClient(
        config=llm_config,
        structured_output_mode="json_object",
    )

    embedder = OpenAIEmbedder(
        config=OpenAIEmbedderConfig(
            api_key=gw["key"],
            embedding_model=gw["embedding_model"],
            embedding_dim=int(gw["embedding_dim"]),
            base_url=gw["base_url"],
        )
    )

    cross_encoder = OpenAIRerankerClient(client=llm_client, config=llm_config)

    print(
        f"Graphiti LLM via LiteLLM: {gw['url']} model={gw['model']}\n"
        f"Graphiti Embeddings via LiteLLM: model={gw['embedding_model']} "
        f"dim={gw['embedding_dim']}"
    )

    client = Graphiti(
        neo4j["uri"],
        neo4j["user"],
        neo4j["password"],
        llm_client=llm_client,
        embedder=embedder,
        cross_encoder=cross_encoder,
    )
    await client.build_indices_and_constraints()
    return client
