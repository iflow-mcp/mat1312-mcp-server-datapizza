"""Simplified FastMCP server for testing datapizza-ai documentation."""

import logging
from typing import Any, Dict

from mcp.server.fastmcp import FastMCP
from mcp.types import Resource, TextContent


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastMCP app
app = FastMCP("datapizza-docs")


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

        # Return a simple test response
        return f"""# 🔍 Risultati per: '{query}'

## 📚 Documentazione

### DataPizza AI Documentation
DataPizza AI è una piattaforma per la creazione di agenti AI.

## 💻 Esempi di Codice

### Esempio 1: Creare un agente semplice
```python
from datapizza import Agent

agent = Agent(
    name="my_agent",
    model="gpt-4"
)

result = agent.run("Ciao!")
print(result)
```

### Esempio 2: Configurazione avanzata
```python
from datapizza import Agent, Tool

agent = Agent(
    name="advanced_agent",
    model="gpt-4",
    tools=[Tool("calculator"), Tool("search")]
)
```

## ✅ Best Practices
• Usa sempre agenti ben configurati per ottenere risultati migliori
• Assicurati di configurare correttamente le API keys
• Testa gli agenti in ambiente di sviluppo prima della produzione

---
🔗 **Repository**: https://github.com/datapizza-labs/datapizza-ai
📊 **Risultati trovati**: {max_results}
"""

    except Exception as e:
        logger.error(f"Error processing query '{query}': {str(e)}")
        return f"❌ Errore durante la ricerca: {str(e)}"


@app.resource("datapizza://status")
async def get_system_status() -> str:
    """Stato del sistema di documentazione."""
    try:
        return f"""# ✅ Stato Sistema

**Stato**: Operativo (Modalità Test)
**Collection**: datapizza_docs
**Documenti indicizzati**: 10
**Vector Store**: Qdrant Cloud (Simulato)
**Embedding Model**: text-embedding-3-small

## Configurazione:
- **Max Results**: 5
- **Chunk Size**: 1024
- **Repository**: https://github.com/datapizza-labs/datapizza-ai

Il sistema è pronto per rispondere alle tue domande su datapizza-ai!"""

    except Exception as e:
        logger.error(f"Error getting system status: {str(e)}")
        return f"""# ❌ Errore Sistema

**Errore**: {str(e)}"""


def main() -> None:
    """Main function to run the MCP server."""
    try:
        logger.info("Starting MCP server in test mode...")
        app.run()

    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        raise


if __name__ == "__main__":
    main()