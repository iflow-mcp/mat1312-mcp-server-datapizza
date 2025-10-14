# DataPizza MCP Server

A Model Context Protocol (MCP) server that provides intelligent access to [datapizza-ai](https://github.com/datapizza-labs/datapizza-ai) documentation through Retrieval-Augmented Generation (RAG). This server enables Claude Code to write accurate code using the datapizza-ai framework by providing contextual documentation and examples.

## Overview

The DataPizza MCP Server automatically indexes datapizza-ai documentation and provides semantic search capabilities through a standardized MCP interface. It processes documentation from GitHub repositories, generates embeddings using OpenAI models, and stores them in Qdrant vector database for efficient retrieval.

### Key Features

- **Intelligent Documentation Search**: Semantic search across complete datapizza-ai documentation
- **Categorized Results**: Automatically categorizes responses into documentation, examples, and quick-start guides
- **Code Examples**: Provides syntax-highlighted code examples with contextual explanations
- **Automatic Indexing**: Downloads and processes documentation from GitHub repositories
- **Claude Code Integration**: Seamless integration with Claude Code for AI-assisted development
- **Flexible Configuration**: Environment-based configuration with sensible defaults

## Prerequisites

- Python 3.10 or higher
- OpenAI API key for embeddings generation
- Qdrant Cloud instance (or local Qdrant server)
- Optional: GitHub token for improved API rate limits

## Installation

### 1. Environment Setup

```bash
# Clone the repository
git clone https://github.com/mat1312/mcp-server-datapizza.git
cd datapizza-mcp-server

# Create virtual environment
uv venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate    # Windows

# Install the package
uv pip install -e .
```

### 2. Configuration

Create a `.env` file in the project root:

```env
# Required
OPENAI_API_KEY=sk-your-openai-api-key-here
QDRANT_URL=https://your-qdrant-cluster.qdrant.io
QDRANT_API_KEY=your-qdrant-api-key

# Optional
GITHUB_TOKEN=ghp_your-github-token-here
COLLECTION_NAME=datapizza_docs
EMBEDDING_MODEL=text-embedding-3-small
CHUNK_SIZE=1024
MAX_RESULTS=5
```

### 3. Documentation Indexing

Before using the server, index the documentation:

```bash
# Initial indexing
python -m datapizza_mcp.indexer

# Force re-indexing (updates documentation)
python -m datapizza_mcp.indexer --force
```

### 4. Server Testing

Test the server locally:

```bash
python -m datapizza_mcp.server
```

## Claude Code Integration

Add the following configuration to your Claude Code settings file (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "datapizza-docs": {
      "command": "uv",
      "args": ["run", "python", "-m", "datapizza_mcp.server"],
      "cwd": "/path/to/datapizza-mcp-server",
      "env": {
        "OPENAI_API_KEY": "sk-your-openai-api-key-here",
        "QDRANT_URL": "https://your-qdrant-cluster.qdrant.io",
        "QDRANT_API_KEY": "your-qdrant-api-key"
      }
    }
  }
}
```

**Configuration file locations:**
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%/Claude/claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

## Usage

### Available Tools

#### `query_datapizza`
Search the datapizza-ai documentation with intelligent categorization and formatting.

```typescript
query_datapizza(
  query: string,        // "how to create an agent with OpenAI"
  max_results?: number  // 5 (default)
)
```

**Example queries:**
- "how to create an agent with OpenAI"
- "RAG pipeline examples"
- "vector store configuration"
- "custom tools for agents"
- "embedding best practices"

### Available Resources

#### `datapizza://status`
Provides system status and statistics about the indexed documentation.

#### `datapizza://quickstart`
Quick start guide for datapizza-ai framework.

#### `datapizza://github`
Repository information and links.

## Architecture

### Core Components

- **Indexer** (`indexer.py`): Downloads documentation from GitHub, processes and chunks documents, generates embeddings, and stores in Qdrant vector database
- **Retriever** (`retriever.py`): Performs semantic search queries, categorizes results by type, and formats responses with proper markdown
- **Server** (`server.py`): FastMCP server that exposes tools and resources for Claude Code integration
- **Config** (`config.py`): Environment-based configuration management with validation

### Data Processing Pipeline

1. **Document Fetching**: Retrieves documentation from GitHub API or local files
2. **Text Chunking**: Splits documents into overlapping chunks (default: 1024 characters, 100 overlap)
3. **Embedding Generation**: Creates vector embeddings using OpenAI's text-embedding-3-small model
4. **Vector Storage**: Stores embeddings in Qdrant with metadata for categorization
5. **Query Processing**: Embeds user queries and performs similarity search
6. **Response Formatting**: Categorizes and formats results with markdown syntax highlighting

## Development

### Development Setup

```bash
# Install development dependencies
uv pip install -e ".[dev]"
```

### Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=datapizza_mcp

# Type checking
mypy src/datapizza_mcp

# Code linting
ruff check src/datapizza_mcp

# Code formatting
black src/datapizza_mcp
```

### Project Structure

```
datapizza-mcp-server/
├── pyproject.toml              # Project configuration and dependencies
├── README.md                   # Project documentation
├── CLAUDE.md                   # Claude Code integration guide
├── .env                        # Environment configuration (not in git)
├── data/
│   ├── raw/                   # Downloaded documentation (gitignored)
│   └── vector_store/          # Local Qdrant data (gitignored)
└── src/
    └── datapizza_mcp/
        ├── __init__.py        # Package initialization
        ├── server.py          # MCP server implementation
        ├── config.py          # Configuration management
        ├── indexer.py         # Documentation indexing
        └── retriever.py       # RAG query processing
```

## Configuration Reference

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *Required* | OpenAI API key for embeddings |
| `QDRANT_URL` | *Required* | Qdrant server URL |
| `QDRANT_API_KEY` | *Required* | Qdrant API key |
| `GITHUB_TOKEN` | *Optional* | GitHub token for API rate limits |
| `COLLECTION_NAME` | `datapizza_docs` | Qdrant collection name |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | OpenAI embedding model |
| `EMBEDDING_DIMENSIONS` | `1536` | Embedding vector dimensions |
| `CHUNK_SIZE` | `1024` | Document chunk size in characters |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `MAX_RESULTS` | `5` | Maximum search results |
| `LOG_LEVEL` | `INFO` | Logging level |

### Performance Tuning

**For large datasets:**
```env
CHUNK_SIZE=512
CHUNK_OVERLAP=100
MAX_RESULTS=3
```

**For detailed searches:**
```env
CHUNK_SIZE=1536
CHUNK_OVERLAP=300
MAX_RESULTS=10
```

## Troubleshooting

### Common Issues

**Documentation not indexed:**
```bash
python -m datapizza_mcp.indexer --force
```

**Missing API keys:**
```bash
# Verify environment configuration
cat .env | grep -E "(OPENAI_API_KEY|QDRANT_URL|QDRANT_API_KEY)"
```

**Vector store access issues:**
```bash
# Check Qdrant connectivity
python -c "from datapizza_mcp.config import config; config.validate()"
```

**GitHub API rate limits:**
- Add `GITHUB_TOKEN` to your `.env` file
- Rate limits reset every hour

### Debug Mode

```bash
# Enable detailed logging
LOG_LEVEL=DEBUG python -m datapizza_mcp.server

# Debug indexing process
python -m datapizza_mcp.indexer --debug
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests and linting
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## Related Projects

- [datapizza-ai](https://github.com/datapizza-labs/datapizza-ai) - The main datapizza framework 🍕
- [Model Context Protocol](https://modelcontextprotocol.io/) - MCP specification
- [Claude Code](https://claude.com/claude-code) - AI-powered code editor
- [FastMCP](https://github.com/jlowin/fastmcp) - MCP server framework