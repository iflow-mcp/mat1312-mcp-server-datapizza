"""Configuration management for datapizza MCP server."""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


class Config:
    """Configuration class for managing environment variables and settings."""

    def __init__(self, env_file: Optional[str] = None) -> None:
        """Initialize configuration with optional custom .env file."""
        if env_file:
            load_dotenv(env_file)
        else:
            # Load .env from project root
            project_root = Path(__file__).parent.parent.parent
            env_path = project_root / ".env"
            if env_path.exists():
                load_dotenv(env_path)

    @property
    def openai_api_key(self) -> str:
        """Get OpenAI API key from environment."""
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError(
                "OPENAI_API_KEY environment variable is required. "
                "Please set it in your .env file or environment."
            )
        return key

    @property
    def github_token(self) -> Optional[str]:
        """Get GitHub token from environment (optional)."""
        return os.getenv("GITHUB_TOKEN")

    @property
    def vector_store_path(self) -> str:
        """Get vector store path from environment."""
        return os.getenv("VECTOR_STORE_PATH", "./data/vector_store")

    @property
    def collection_name(self) -> str:
        """Get collection name from environment."""
        return os.getenv("COLLECTION_NAME", "datapizza_docs")

    @property
    def embedding_model(self) -> str:
        """Get embedding model from environment."""
        return os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

    @property
    def embedding_dimensions(self) -> int:
        """Get embedding dimensions from environment."""
        return int(os.getenv("EMBEDDING_DIMENSIONS", "1536"))

    @property
    def chunk_size(self) -> int:
        """Get chunk size for document splitting."""
        return int(os.getenv("CHUNK_SIZE", "1024"))

    @property
    def chunk_overlap(self) -> int:
        """Get chunk overlap for document splitting."""
        return int(os.getenv("CHUNK_OVERLAP", "200"))

    @property
    def max_results(self) -> int:
        """Get maximum number of results to return."""
        return int(os.getenv("MAX_RESULTS", "5"))

    @property
    def mcp_server_name(self) -> str:
        """Get MCP server name."""
        return os.getenv("MCP_SERVER_NAME", "datapizza-docs")

    @property
    def log_level(self) -> str:
        """Get log level."""
        return os.getenv("LOG_LEVEL", "INFO")

    @property
    def datapizza_repo_url(self) -> str:
        """Get datapizza repository URL."""
        return os.getenv(
            "DATAPIZZA_REPO_URL",
            "https://github.com/datapizza-labs/datapizza-ai"
        )

    @property
    def documentation_paths(self) -> list[str]:
        """Get documentation paths to index."""
        paths_str = os.getenv("DOCUMENTATION_PATHS", "README.md,docs/,examples/")
        return [path.strip() for path in paths_str.split(",")]

    @property
    def qdrant_url(self) -> Optional[str]:
        """Get Qdrant URL for remote instances."""
        return os.getenv("QDRANT_URL")

    @property
    def qdrant_api_key(self) -> Optional[str]:
        """Get Qdrant API key for remote instances."""
        return os.getenv("QDRANT_API_KEY")

    @property
    def data_directory(self) -> Path:
        """Get data directory path."""
        project_root = Path(__file__).parent.parent.parent
        return project_root / "data"

    @property
    def raw_data_directory(self) -> Path:
        """Get raw data directory path."""
        return self.data_directory / "raw"

    def ensure_directories(self) -> None:
        """Ensure required directories exist."""
        self.data_directory.mkdir(exist_ok=True)
        self.raw_data_directory.mkdir(exist_ok=True)
        Path(self.vector_store_path).mkdir(parents=True, exist_ok=True)

    def validate(self) -> None:
        """Validate configuration settings."""
        # Check required settings
        self.openai_api_key  # This will raise ValueError if not set

        # Validate paths
        if not self.vector_store_path:
            raise ValueError("VECTOR_STORE_PATH cannot be empty")

        if not self.collection_name:
            raise ValueError("COLLECTION_NAME cannot be empty")

        # Validate dimensions
        if self.embedding_dimensions <= 0:
            raise ValueError("EMBEDDING_DIMENSIONS must be positive")

        if self.chunk_size <= 0:
            raise ValueError("CHUNK_SIZE must be positive")

        if self.chunk_overlap < 0:
            raise ValueError("CHUNK_OVERLAP cannot be negative")

        if self.max_results <= 0:
            raise ValueError("MAX_RESULTS must be positive")

    def __repr__(self) -> str:
        """Return string representation of config (without sensitive data)."""
        return (
            f"Config("
            f"vector_store_path='{self.vector_store_path}', "
            f"collection_name='{self.collection_name}', "
            f"embedding_model='{self.embedding_model}', "
            f"chunk_size={self.chunk_size}, "
            f"max_results={self.max_results}"
            f")"
        )


# Global config instance
config = Config()