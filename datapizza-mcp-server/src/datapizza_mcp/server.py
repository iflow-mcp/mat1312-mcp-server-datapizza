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
async def query_datapizza(query: str, max_results: int = 5) -> str:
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


@app.resource("datapizza://quickstart")
async def get_quickstart() -> str:
    """Quick start guide per datapizza-ai."""
    return """# 🚀 Quick Start - datapizza-ai

datapizza-ai è un framework Python per costruire agenti AI e pipeline RAG in modo semplice e veloce.

## Installazione
```bash
pip install datapizza-ai
# Per provider specifici
pip install datapizza-ai-clients-openai
pip install datapizza-ai-clients-anthropic
```

## Primo Agente
```python
from datapizza.agents import Agent
from datapizza.clients.openai import OpenAIClient

# Crea client
client = OpenAIClient(api_key="your-key")

# Crea agente
agent = Agent(
    name="Assistant",
    client=client,
    model="gpt-4",
    system_prompt="Sei un assistente utile."
)

# Usa l'agente
response = await agent.run("Ciao, come stai?")
print(response)
```

## Prima Pipeline RAG
```python
from datapizza.pipeline import IngestionPipeline
from datapizza.vectorstores.qdrant import QdrantVectorstore
from datapizza.embedders.openai import OpenAIEmbedder

# Setup componenti
embedder = OpenAIEmbedder(api_key="your-key")
vector_store = QdrantVectorstore(collection_name="docs")

# Crea pipeline
pipeline = IngestionPipeline(
    embedder=embedder,
    vector_store=vector_store
)

# Processa documenti
await pipeline.run(documents)
```

Per maggiori dettagli, usa il tool `query_datapizza` con domande specifiche!"""


@app.resource("datapizza://github")
async def get_github_link() -> str:
    """Link al repository GitHub di datapizza-ai."""
    return f"""# 🔗 Repository GitHub

**datapizza-ai** - Framework Python per agenti AI e RAG

📍 **URL**: {config.datapizza_repo_url}

## Contenuti principali:
- 📚 **README**: Guida completa e setup
- 💻 **examples/**: Esempi pratici di codice
- 📖 **docs/**: Documentazione dettagliata
- 🧪 **tests/**: Test suite completa

## Come contribuire:
1. Fork del repository
2. Crea un branch per la tua feature
3. Commit delle modifiche
4. Apri una Pull Request

Usa il tool `query_datapizza` per cercare informazioni specifiche!"""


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


@app.prompt()
async def create_agent_prompt(provider: str = "openai") -> str:
    """Template per creare un agente datapizza-ai."""
    providers_config = {
        "openai": {
            "client": "OpenAIClient",
            "import": "from datapizza.clients.openai import OpenAIClient",
            "model": "gpt-4",
            "install": "pip install datapizza-ai-clients-openai"
        },
        "anthropic": {
            "client": "AnthropicClient",
            "import": "from datapizza.clients.anthropic import AnthropicClient",
            "model": "claude-3-sonnet-20240229",
            "install": "pip install datapizza-ai-clients-anthropic"
        },
        "ollama": {
            "client": "OllamaClient",
            "import": "from datapizza.clients.ollama import OllamaClient",
            "model": "llama2",
            "install": "pip install datapizza-ai-clients-ollama"
        }
    }

    config_info = providers_config.get(provider.lower(), providers_config["openai"])

    return f"""# Crea Agente datapizza-ai con {provider.title()}

## 1. Installazione
```bash
pip install datapizza-ai
{config_info['install']}
```

## 2. Codice Base
```python
{config_info['import']}
from datapizza.agents import Agent

# Configura client
client = {config_info['client']}(
    api_key="your-api-key-here"  # Sostituisci con la tua API key
)

# Crea agente
agent = Agent(
    name="MyAgent",
    client=client,
    model="{config_info['model']}",
    system_prompt="Sei un assistente specializzato in [TUA_SPECIALIZZAZIONE].",
    max_tokens=1000,
    temperature=0.7
)

# Usa l'agente
async def main():
    response = await agent.run("La tua domanda qui")
    print(response)

# Esegui
import asyncio
asyncio.run(main())
```

## 3. Con Tool Custom
```python
from datapizza.tools import Tool

# Definisci tool custom
def calculate_sum(a: int, b: int) -> int:
    \"\"\"Calcola la somma di due numeri.\"\"\"
    return a + b

# Crea tool
calc_tool = Tool.from_function(calculate_sum)

# Aggiunge tool all'agente
agent.add_tool(calc_tool)

# Ora l'agente può usare il tool
response = await agent.run("Calcola 15 + 27")
```

## 4. Best Practices
- Sempre usa `async/await` per performance
- Configura `max_tokens` appropriatamente
- Usa system prompts specifici per il dominio
- Gestisci eccezioni con try/catch
- Testa con diverse temperature per variare creatività

Per esempi più specifici, chiedi: "Mostrami esempi di [FUNZIONALITÀ_SPECIFICA]" """


@app.prompt()
async def create_rag_prompt() -> str:
    """Template per creare una pipeline RAG con datapizza-ai."""
    return """# Crea Pipeline RAG con datapizza-ai

## 1. Installazione
```bash
pip install datapizza-ai
pip install datapizza-ai-clients-openai  # Per embeddings
```

## 2. Setup Base
```python
from datapizza.pipeline import IngestionPipeline
from datapizza.vectorstores.qdrant import QdrantVectorstore
from datapizza.embedders.openai import OpenAIEmbedder
from datapizza.modules.splitters import NodeSplitter
from datapizza.core.base import Document
from datapizza.core.vectorstore import VectorConfig

# Configura componenti
embedder = OpenAIEmbedder(
    api_key="your-openai-key",
    model="text-embedding-3-small"
)

splitter = NodeSplitter(
    max_char=1024,
    min_char=100,
    overlap=200
)

vector_config = VectorConfig(
    size=1536,  # dimensioni embedding
    distance="cosine"
)

vector_store = QdrantVectorstore(
    collection_name="my_docs",
    vector_config=vector_config,
    path="./vector_store"  # percorso locale
)

# Crea pipeline
pipeline = IngestionPipeline(
    splitter=splitter,
    embedder=embedder,
    vector_store=vector_store
)
```

## 3. Indicizzazione Documenti
```python
# Crea documenti da testo
documents = [
    Document(
        content="Il tuo contenuto qui...",
        metadata={"source": "file1.txt", "category": "docs"}
    ),
    Document(
        content="Altro contenuto...",
        metadata={"source": "file2.txt", "category": "tutorial"}
    )
]

# Processa documenti
await pipeline.run(documents)
print("Documenti indicizzati con successo!")
```

## 4. Query e Retrieval
```python
# Query al vector store
query_embedding = await embedder.embed("la tua query")
results = await vector_store.query(
    query_embedding=query_embedding,
    top_k=5
)

# Processa risultati
for node, score in results:
    print(f"Score: {score:.3f}")
    print(f"Content: {node.content[:200]}...")
    print(f"Metadata: {node.metadata}")
    print("-" * 50)
```

## 5. RAG Completo con Agente
```python
from datapizza.agents import Agent
from datapizza.clients.openai import OpenAIClient

# Setup agente
client = OpenAIClient(api_key="your-openai-key")
agent = Agent(
    name="RAG_Agent",
    client=client,
    model="gpt-4",
    system_prompt="Usa il contesto fornito per rispondere accuratamente."
)

# Funzione RAG
async def rag_query(query: str) -> str:
    # 1. Retrieval
    query_embedding = await embedder.embed(query)
    results = await vector_store.query(query_embedding, top_k=3)

    # 2. Costruisci contesto
    context = "\\n\\n".join([node.content for node, _ in results])

    # 3. Query con contesto
    prompt = f\"\"\"
    Contesto:
    {context}

    Domanda: {query}

    Rispondi basandoti solo sul contesto fornito.
    \"\"\"

    return await agent.run(prompt)

# Uso
response = await rag_query("La tua domanda qui")
print(response)
```

## 6. Best Practices
- Usa chunk size appropriati (512-1024 caratteri)
- Configura overlap per continuità (10-20% chunk size)
- Monitora qualità embeddings con metriche di similarità
- Implementa reranking per migliorare rilevanza
- Usa metadata per filtrare risultati
- Cache embeddings per performance

Per esempi più avanzati, chiedi: "Come implemento [FUNZIONALITÀ_RAG_SPECIFICA]" """


@app.prompt()
async def troubleshooting_prompt() -> str:
    """Guida per risolvere problemi comuni con datapizza-ai."""
    return """# 🔧 Troubleshooting datapizza-ai

## Problemi Comuni e Soluzioni

### 1. Errori di Installazione
```bash
# Problema: Conflitti di dipendenze
pip install --upgrade pip
pip install datapizza-ai --force-reinstall

# Problema: Python version incompatible
pip install datapizza-ai --python-version>=3.10
```

### 2. Errori API Keys
```python
# Verifica API key
import os
print("OPENAI_API_KEY:", os.getenv("OPENAI_API_KEY", "NON_TROVATA"))

# Configura in codice
from datapizza.clients.openai import OpenAIClient
client = OpenAIClient(api_key="sk-your-key-here")
```

### 3. Problemi Vector Store
```python
# Reset collection Qdrant
from datapizza.vectorstores.qdrant import QdrantVectorstore

vector_store = QdrantVectorstore(
    collection_name="test_collection",
    path="./new_vector_store"
)

# Verifica connessione
try:
    await vector_store.get_collection_info()
    print("Vector store OK")
except Exception as e:
    print(f"Errore: {e}")
```

### 4. Performance Issues
```python
# Ottimizza chunk size
splitter = NodeSplitter(
    max_char=512,  # Riduci per testi corti
    min_char=50,
    overlap=100    # Riduci overlap
)

# Usa modelli più veloci
embedder = OpenAIEmbedder(
    model="text-embedding-3-small"  # Più veloce di ada-002
)
```

### 5. Debugging
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Abilita logs dettagliati
logger = logging.getLogger("datapizza")
logger.setLevel(logging.DEBUG)
```

### 6. Errori Async/Await
```python
# SBAGLIATO
response = agent.run("query")  # Missing await

# CORRETTO
response = await agent.run("query")

# Per script non-async
import asyncio
response = asyncio.run(agent.run("query"))
```

### 7. Memory Issues
```python
# Processa documenti in batch
batch_size = 10
for i in range(0, len(documents), batch_size):
    batch = documents[i:i+batch_size]
    await pipeline.run(batch)
```

## Logs Utili
- `DEBUG`: Mostra dettagli embedding e chunking
- `INFO`: Progress indicizzazione
- `WARNING`: Potenziali problemi
- `ERROR`: Errori critici

## Comandi Diagnostici
```bash
# Verifica installazione
python -c "import datapizza; print('OK')"

# Test basic functionality
python -c "from datapizza.agents import Agent; print('Agents OK')"

# Check vector store
python -c "from datapizza.vectorstores.qdrant import QdrantVectorstore; print('VectorStore OK')"
```

Per problemi specifici, descrivi l'errore con: "Ho questo errore: [MESSAGGIO_ERRORE]" """


async def initialize_server() -> None:
    """Initialize server components."""
    try:
        logger.info("Initializing datapizza MCP server...")

        # Validate configuration
        config.validate()
        logger.info("Configuration validated")

        # Ensure directories exist
        config.ensure_directories()
        logger.info("Directories ensured")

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


async def main() -> None:
    """Main function to run the MCP server."""
    try:
        # Initialize server components
        await initialize_server()

        # Run the server
        logger.info("Starting MCP server...")
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await app.run(
                read_stream,
                write_stream,
                app.create_initialization_options()
            )

    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        raise


if __name__ == "__main__":
    asyncio.run(main())