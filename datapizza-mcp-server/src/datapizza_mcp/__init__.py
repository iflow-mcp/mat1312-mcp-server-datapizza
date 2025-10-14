"""datapizza-mcp-server: MCP server for datapizza-ai documentation."""

__version__ = "0.1.0"
__author__ = "DataPizza MCP Server"
__description__ = "MCP server for datapizza-ai documentation and examples"

from .config import config
from .retriever import query_documentation, get_retriever
from .indexer import DocumentationIndexer

__all__ = [
    "config",
    "query_documentation",
    "get_retriever",
    "DocumentationIndexer",
]