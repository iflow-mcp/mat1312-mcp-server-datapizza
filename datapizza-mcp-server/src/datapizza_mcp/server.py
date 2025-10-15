"""FastMCP server for datapizza-ai documentation."""

import asyncio
import logging
from typing import Any, Dict

import mcp
from mcp.server.fastmcp import FastMCP
from mcp.types import Resource, TextContent

from .config import config
from .retriever import query_documentation, get_retriever
from .indexer import DocumentationIndexer


# Configure logging
logging.basicConfig(
    level=getattr(logging, config.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastMCP app
app = FastMCP(config.mcp_server_name)


@app.tool()
async def query_datapizza(query: str, max_results: int = config.max_results) -> str:
    """
    Cerca nella documentazione di datapizza-ai.

    Questo tool permette di cercare informazioni nella documentazione completa
    di datapizza-ai, inclusi README, esempi di codice e guide.

    Args:
        query: La domanda o ricerca (es. "come creare un agente con OpenAI")
        max_results: Numero massimo di risultati da restituire (default: 5)

    Returns:
        Documentazione formattata con esempi di codice rilevanti
    """
    try:
        logger.info(f"Received query: {query}")

        # Validate input
        if not query or not query.strip():
            return "❌ Errore: La query non può essere vuota."

        if max_results <= 0 or max_results > 20:
            max_results = 5

        # Process query
        result = await query_documentation(query.strip(), max_results)
        return result

    except Exception as e:
        logger.error(f"Error processing query '{query}': {str(e)}")
        return f"❌ Errore durante la ricerca: {str(e)}"


# Removed quickstart and github resources - use query_datapizza tool instead


@app.resource("datapizza://status")
async def get_system_status() -> str:
    """Stato del sistema di documentazione."""
    try:
        retriever = await get_retriever()
        stats = await retriever.get_collection_stats()

        if "error" in stats:
            return f"""# ⚠️ Stato Sistema

**Stato**: Documentazione non disponibile
**Errore**: {stats['error']}

## Risoluzione:
```bash
# Indicizza la documentazione
python -m datapizza_mcp.indexer

# Oppure forza re-indicizzazione
python -m datapizza_mcp.indexer --force
```"""

        vectors_count = stats.get("vectors_count", 0)
        collection_name = stats.get("collection_name", "N/A")

        return f"""# ✅ Stato Sistema

**Stato**: Operativo
**Collection**: {collection_name}
**Documenti indicizzati**: {vectors_count:,}
**Vector Store**: {config.vector_store_path}
**Embedding Model**: {config.embedding_model}

## Configurazione:
- **Max Results**: {config.max_results}
- **Chunk Size**: {config.chunk_size}
- **Repository**: {config.datapizza_repo_url}

Il sistema è pronto per rispondere alle tue domande su datapizza-ai!"""

    except Exception as e:
        logger.error(f"Error getting system status: {str(e)}")
        return f"""# ❌ Errore Sistema

**Errore**: {str(e)}

## Possibili soluzioni:
1. Verifica la configurazione in `.env`
2. Assicurati che OPENAI_API_KEY sia impostata
3. Ri-indicizza la documentazione:
   ```bash
   python -m datapizza_mcp.indexer --force
   ```"""


async def initialize_server() -> None:
    """Initialize server components."""
    try:
        logger.info("Initializing datapizza MCP server...")

        # Validate configuration
        config.validate()
        logger.info("Configuration validated")

        # Skipping directory creation since we use Qdrant Cloud

        # Initialize retriever (this will also validate vector store access)
        retriever = await get_retriever()
        logger.info("Retriever initialized")

        # Check if documentation is indexed
        stats = await retriever.get_collection_stats()
        if "error" not in stats:
            vectors_count = stats.get("vectors_count", 0)
            logger.info(f"Documentation ready with {vectors_count} vectors")
        else:
            logger.warning("Documentation not indexed. Run indexer first.")

        logger.info("datapizza MCP server initialized successfully")

    except Exception as e:
        logger.error(f"Error initializing server: {str(e)}")
        raise


def main() -> None:
    """Main function to run the MCP server."""
    try:
        # Initialize server components
        asyncio.run(initialize_server())

        # Run the server
        logger.info("Starting MCP server...")
        app.run()

    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        raise


if __name__ == "__main__":
    main()