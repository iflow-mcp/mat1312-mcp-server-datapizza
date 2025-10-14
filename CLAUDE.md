# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **datapizza-mcp-server** - an MCP (Model Context Protocol) server that provides RAG-based access to datapizza-ai documentation. The server indexes documentation from the datapizza-ai GitHub repository and allows semantic search through Claude Code.

## Architecture

The project is structured in Python with these key components:

- **[datapizza-mcp-server/src/datapizza_mcp/server.py](datapizza-mcp-server/src/datapizza_mcp/server.py)** - FastMCP server with tools, resources, and prompts
- **[datapizza-mcp-server/src/datapizza_mcp/indexer.py](datapizza-mcp-server/src/datapizza_mcp/indexer.py)** - Documentation fetching and indexing from GitHub API
- **[datapizza-mcp-server/src/datapizza_mcp/retriever.py](datapizza-mcp-server/src/datapizza_mcp/retriever.py)** - RAG query processing and response formatting
- **[datapizza-mcp-server/src/datapizza_mcp/config.py](datapizza-mcp-server/src/datapizza_mcp/config.py)** - Environment-based configuration management

### Key Design Patterns

1. **RAG Pipeline**: Documents are fetched from GitHub → chunked → embedded with OpenAI → stored in Qdrant → retrieved via semantic search
2. **MCP Integration**: Exposes `query_datapizza` tool, status resources, and prompt templates for agent/RAG creation
3. **Fallback Classes**: Custom Document/Node/Chunk classes when datapizza-ai imports fail
4. **Async Architecture**: All components use async/await for performance

## Common Commands

### Setup and Installation
```bash
# Create virtual environment with uv (recommended)
uv venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# Install dependencies
uv pip install -e .
```

### Documentation Indexing
```bash
# Initial indexing (required before first use)
python -m datapizza_mcp.indexer

# Force re-indexing
python -m datapizza_mcp.indexer --force

# Using installed script
datapizza-mcp-indexer
datapizza-mcp-indexer --force
```

### Running the Server
```bash
# Start MCP server
python -m datapizza_mcp.server

# Using installed script
datapizza-mcp-server
```

### Development Commands
```bash
# Install dev dependencies
uv pip install -e ".[dev]"

# Run tests
pytest
pytest --cov=datapizza_mcp

# Type checking
mypy src/datapizza_mcp

# Linting and formatting
ruff check src/datapizza_mcp
black --check src/datapizza_mcp
black src/datapizza_mcp  # Format files
```

## Configuration

The project uses environment variables loaded from a `.env` file. Key variables:

- `OPENAI_API_KEY` - **Required** for embeddings
- `GITHUB_TOKEN` - Optional, improves GitHub API rate limits
- `VECTOR_STORE_PATH` - Local Qdrant storage path (default: `./data/vector_store`)
- `COLLECTION_NAME` - Qdrant collection name (default: `datapizza_docs`)
- `EMBEDDING_MODEL` - OpenAI model (default: `text-embedding-3-small`)
- `CHUNK_SIZE` - Document chunk size (default: `1024`)
- `MAX_RESULTS` - Query result limit (default: `5`)

## Development Notes

### Dependencies
The project has complex fallback imports for datapizza-ai packages. If imports fail, it defines minimal local classes. Key dependencies:
- `datapizza-ai-core>=0.0.2`
- `datapizza-ai-clients-openai>=0.0.2`
- `datapizza-ai-embedders-openai>=0.0.2`
- `datapizza-ai-vectorstores-qdrant>=0.0.2`

### Error Handling
- Configuration validation in [config.py:125](datapizza-mcp-server/src/datapizza_mcp/config.py#L125)
- Graceful fallbacks when documentation not indexed
- Comprehensive error logging throughout

### MCP Integration
The server exposes:
- **Tool**: `query_datapizza(query: str, max_results: int = 5)`
- **Resources**: `datapizza://quickstart`, `datapizza://github`, `datapizza://status`
- **Prompts**: `create_agent_prompt`, `create_rag_prompt`, `troubleshooting_prompt`

### Testing Strategy
When working on this codebase:
1. Always test indexing works: `python -m datapizza_mcp.indexer`
2. Verify server starts: `python -m datapizza_mcp.server`
3. Check configuration validation with different .env setups
4. Test MCP tool responses with various queries