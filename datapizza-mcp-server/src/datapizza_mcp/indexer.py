"""Documentation indexer for datapizza-ai repository."""

import asyncio
import logging
import re
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any
import aiohttp
import requests

from datapizza.embedders.embedders import ChunkEmbedder
from datapizza.embedders.openai.openai import OpenAIEmbedder
from datapizza.pipeline.pipeline import IngestionPipeline
from datapizza.core.vectorstore.vectorstore import VectorConfig

# Import datapizza components
from datapizza.modules.splitters import RecursiveSplitter
from datapizza.modules.parsers import TextParser
from datapizza.vectorstores.qdrant import QdrantVectorstore
from datapizza.type import Chunk

# Document and Node - local classes for document processing

class Document:
    def __init__(self, content: str, metadata: Dict[str, Any] = None):
        self.content = content
        self.metadata = metadata or {}

class Node:
    def __init__(self, content: str, metadata: Dict[str, Any] = None):
        self.content = content
        self.metadata = metadata or {}

# Custom FileReader component for IngestionPipeline
class FileReader:
    """Custom component to read file content for IngestionPipeline."""

    def __call__(self, file_path: str) -> str:
        """Read file content from path."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            raise

from .config import config


logger = logging.getLogger(__name__)


class LocalDocumentationFetcher:
    """Fetches documentation from local directory."""

    def __init__(self, docs_path: str):
        """Initialize the fetcher with local docs path."""
        self.docs_path = Path(docs_path)
        if not self.docs_path.exists():
            raise ValueError(f"Documentation path does not exist: {docs_path}")

    def fetch_documentation(self) -> List[Document]:
        """Fetch all documentation files from local directory."""
        documents = []

        # Recursively find all markdown files
        for file_path in self.docs_path.rglob("*.md"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Calculate relative path from docs root
                relative_path = file_path.relative_to(self.docs_path)

                doc = Document(
                    content=content,
                    metadata={
                        "source": "local_docs",
                        "filename": file_path.name,
                        "category": "documentation",
                        "file_path": str(relative_path),
                        "full_path": str(file_path),
                        "language": "markdown",
                    }
                )
                documents.append(doc)
                logger.info(f"Fetched local doc: {relative_path}")

            except Exception as e:
                logger.error(f"Error reading {file_path}: {str(e)}")

        return documents


class GitHubDocumentationFetcher:
    """Fetches documentation from GitHub repository."""

    def __init__(self, repo_url: str, github_token: Optional[str] = None):
        """Initialize the fetcher with repository URL and optional token."""
        self.repo_url = repo_url
        self.github_token = github_token
        self.headers = {}
        if github_token:
            self.headers["Authorization"] = f"token {github_token}"

        # Extract owner and repo from URL
        match = re.match(r"https://github\.com/([^/]+)/([^/]+)", repo_url)
        if not match:
            raise ValueError(f"Invalid GitHub repository URL: {repo_url}")

        self.owner, self.repo = match.groups()
        self.api_base = "https://api.github.com"

    async def fetch_file_content(self, file_path: str) -> Optional[str]:
        """Fetch content of a single file from GitHub API."""
        url = f"{self.api_base}/repos/{self.owner}/{self.repo}/contents/{file_path}"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("encoding") == "base64":
                            import base64
                            content = base64.b64decode(data["content"]).decode("utf-8")
                            return content
                        else:
                            return data.get("content", "")
                    else:
                        logger.warning(f"Failed to fetch {file_path}: HTTP {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error fetching {file_path}: {str(e)}")
            return None

    async def list_directory_contents(self, directory_path: str) -> List[Dict[str, Any]]:
        """List contents of a directory from GitHub API."""
        url = f"{self.api_base}/repos/{self.owner}/{self.repo}/contents/{directory_path}"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data if isinstance(data, list) else []
                    else:
                        logger.warning(f"Failed to list {directory_path}: HTTP {response.status}")
                        return []
        except Exception as e:
            logger.error(f"Error listing {directory_path}: {str(e)}")
            return []


    async def fetch_readme(self) -> Optional[Document]:
        """Fetch the main README.md file."""
        content = await self.fetch_file_content("README.md")

        if content:
            doc = Document(
                content=content,
                metadata={
                    "source": "README",
                    "filename": "README.md",
                    "category": "documentation",
                    "file_path": "README.md",
                    "repo_url": self.repo_url,
                    "language": "markdown",
                }
            )
            logger.info("Fetched README.md")
            return doc

        return None

    async def fetch_docs_recursively(self, directory_path: str) -> List[Document]:
        """Recursively fetch all documentation files from a directory."""
        documents = []

        try:
            contents = await self.list_directory_contents(directory_path)

            for item in contents:
                if item.get("type") == "file" and item.get("name", "").endswith((".md", ".rst", ".txt")):
                    file_path = item["path"]
                    content = await self.fetch_file_content(file_path)

                    if content:
                        doc = Document(
                            content=content,
                            metadata={
                                "source": "docs",
                                "filename": item["name"],
                                "category": "documentation",
                                "file_path": file_path,
                                "repo_url": self.repo_url,
                                "language": "markdown" if item["name"].endswith(".md") else "text",
                            }
                        )
                        documents.append(doc)
                        logger.info(f"Fetched doc: {file_path}")

                elif item.get("type") == "dir":
                    # Recursively fetch from subdirectories
                    subdir_docs = await self.fetch_docs_recursively(item["path"])
                    documents.extend(subdir_docs)

        except Exception as e:
            logger.warning(f"Error accessing directory {directory_path}: {str(e)}")

        return documents

    async def fetch_documentation(self) -> List[Document]:
        """Fetch all documentation files."""
        documents = []

        # Fetch README
        readme = await self.fetch_readme()
        if readme:
            documents.append(readme)

        # Recursively fetch docs directory if it exists
        try:
            docs_documents = await self.fetch_docs_recursively("docs")
            documents.extend(docs_documents)
        except Exception as e:
            logger.info(f"No docs directory found or error accessing it: {str(e)}")

        return documents


class DocumentationIndexer:
    """Main indexer class for processing and storing documentation."""

    def __init__(self):
        """Initialize the indexer with configuration."""
        self.config = config
        self.vector_store: Optional[QdrantVectorstore] = None
        self.pipeline: Optional[IngestionPipeline] = None

    def _setup_components(self) -> None:
        """Set up the processing components."""
        # Create OpenAI embedder
        openai_embedder = OpenAIEmbedder(
            api_key=self.config.openai_api_key,
            model_name=self.config.embedding_model
        )

        # Create individual components for manual processing
        self.parser = TextParser()
        self.splitter = RecursiveSplitter(max_char=self.config.chunk_size, overlap=self.config.chunk_overlap)
        self.embedder = ChunkEmbedder(client=openai_embedder)

        # Create vector store
        vector_config = VectorConfig(
            name="embedding_vector",
            dimensions=self.config.embedding_dimensions,
            distance="Cosine"
        )

        # Usa solo Qdrant Cloud
        if not self.config.qdrant_url or not self.config.qdrant_api_key:
            raise ValueError("QDRANT_URL e QDRANT_API_KEY devono essere configurati")

        # Parse URL per estrarre host e porta se necessario
        import urllib.parse
        parsed_url = urllib.parse.urlparse(self.config.qdrant_url)

        self.vector_store = QdrantVectorstore(
            host=parsed_url.hostname,
            port=parsed_url.port or (443 if parsed_url.scheme == 'https' else 6333),
            https=parsed_url.scheme == 'https',
            api_key=self.config.qdrant_api_key
        )

        # Crea la collection
        self.vector_store.create_collection(
            collection_name=self.config.collection_name,
            vector_config=[vector_config]
        )

        # Create comprehensive IngestionPipeline with file reading capability
        self.pipeline = IngestionPipeline(
            modules=[
                FileReader(),                                   # file_path → content
                TextParser(),                                   # content → Node
                RecursiveSplitter(max_char=self.config.chunk_size, overlap=self.config.chunk_overlap), # Node → Chunks
                ChunkEmbedder(client=openai_embedder)           # Chunks + embeddings
            ],
            vector_store=self.vector_store,
            collection_name=self.config.collection_name
        )

    async def index_documentation(self, force_reindex: bool = False) -> bool:
        """Index documentation from datapizza-ai repository."""
        try:
            logger.info("Starting documentation indexing...")

            # Skipping directory creation since we use Qdrant Cloud

            # Set up components
            self._setup_components()

            # Check if collection already exists and has documents
            if not force_reindex and self.vector_store:
                try:
                    # Skip collection check - QdrantVectorstore doesn't have get_collection_info
                    logger.info(f"Proceeding with indexing for collection '{self.config.collection_name}'")
                except Exception:
                    # Collection doesn't exist, continue with indexing
                    pass

            # Try to use local documentation first
            local_docs_path = Path(__file__).parent.parent.parent / "datapizza-docs-md"

            if local_docs_path.exists():
                logger.info(f"Using local documentation from: {local_docs_path}")
                fetcher = LocalDocumentationFetcher(str(local_docs_path))
                documents = fetcher.fetch_documentation()
            else:
                # Fallback to GitHub
                logger.info("Local docs not found, fetching from GitHub")
                fetcher = GitHubDocumentationFetcher(
                    repo_url=self.config.datapizza_repo_url,
                    github_token=self.config.github_token
                )
                documents = await fetcher.fetch_documentation()

            if not documents:
                logger.error("No documents fetched from repository")
                return False

            logger.info(f"Fetched {len(documents)} documents")

            # Process documents using IngestionPipeline with temporary files
            logger.info("Processing documents using IngestionPipeline with FileReader...")

            if not self.pipeline:
                logger.error("IngestionPipeline not initialized")
                return False

            import tempfile
            import os

            for i, document in enumerate(documents):
                logger.info(f"Processing document {i+1}/{len(documents)}: {document.metadata.get('filename', 'Unknown')}")
                logger.info(f"Document content length: {len(document.content)} characters")

                try:
                    # Create temporary file for IngestionPipeline.run()
                    filename = document.metadata.get('filename', f'document_{i+1}')
                    # Determine file extension based on content or filename
                    if filename.endswith(('.md', '.txt', '.rst')):
                        suffix = os.path.splitext(filename)[1]
                    else:
                        suffix = '.md'  # Default to markdown

                    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=suffix, encoding='utf-8') as temp_file:
                        temp_file.write(document.content)
                        temp_file_path = temp_file.name

                    logger.debug(f"Created temporary file: {temp_file_path}")

                    try:
                        # IngestionPipeline now handles: FileReader → TextParser → RecursiveSplitter → ChunkEmbedder → VectorStore
                        result = self.pipeline.run(file_path=temp_file_path, metadata=document.metadata)
                        logger.info(f"Successfully processed document {i+1}")
                        if result:
                            logger.debug(f"Pipeline processed {len(result)} chunks")

                    finally:
                        # Clean up temporary file
                        try:
                            os.unlink(temp_file_path)
                            logger.debug(f"Cleaned up temporary file: {temp_file_path}")
                        except Exception as cleanup_error:
                            logger.warning(f"Could not clean up temporary file {temp_file_path}: {cleanup_error}")

                except Exception as e:
                    logger.error(f"Error processing document {document.metadata.get('filename', 'Unknown')}: {e}")
                    import traceback
                    logger.error(traceback.format_exc())

            logger.info("Indexing completed successfully")
            return True

        except Exception as e:
            logger.error(f"Error during indexing: {str(e)}")
            return False

    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the indexed collection."""
        if not self.vector_store:
            self._setup_components()

        try:
            if self.vector_store:
                # QdrantVectorstore doesn't have get_collection_info method
                info = {"status": "active", "collection_name": self.config.collection_name}
                return info or {}
        except Exception as e:
            logger.error(f"Error getting collection info: {str(e)}")

        return {}


async def main() -> None:
    """Main function for running the indexer."""
    # Enable debug logging for troubleshooting
    import sys
    debug_mode = "--debug" in sys.argv or "-d" in sys.argv
    log_level = logging.DEBUG if debug_mode else getattr(logging, config.log_level.upper())
    logging.basicConfig(level=log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    try:
        config.validate()
        logger.info("Configuration validated successfully")
    except ValueError as e:
        logger.error(f"Configuration error: {str(e)}")
        return

    indexer = DocumentationIndexer()

    # Check for force reindex flag
    import sys
    force_reindex = "--force" in sys.argv or "-f" in sys.argv

    success = await indexer.index_documentation(force_reindex=force_reindex)

    if success:
        logger.info("Documentation indexing completed successfully")

        # Print collection info
        collection_info = indexer.get_collection_info()
        if collection_info:
            logger.info(f"Collection info: {collection_info}")
    else:
        logger.error("Documentation indexing failed")


if __name__ == "__main__":
    asyncio.run(main())