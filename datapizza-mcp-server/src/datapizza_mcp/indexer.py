"""Documentation indexer for datapizza-ai repository."""

import asyncio
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
import aiohttp
import requests
# Aggiornati import basati sulla struttura reale dei moduli datapizza-ai
from datapizza.embedders.embedders import ChunkEmbedder
from datapizza.embedders.openai.openai import OpenAIEmbedder
from datapizza.pipeline.pipeline import IngestionPipeline
from datapizza.core.vectorstore.vectorstore import VectorConfig

# NodeSplitter - usiamo il nostro fallback che funziona
from typing import Dict, Any, List

class NodeSplitter:
    def __init__(self, max_char: int = 1024):
        self.max_char = max_char

    def split(self, text: str) -> List['Chunk']:
        # Semplice splitting per caratteri che restituisce Chunk
        chunks = []
        min_char = 50  # minimo hardcoded
        overlap = 100  # overlap hardcoded
        start = 0

        # Safety check per evitare loop infiniti
        max_iterations = len(text) // 50 + 10
        iteration_count = 0

        while start < len(text) and iteration_count < max_iterations:
            iteration_count += 1

            end = start + self.max_char
            if end >= len(text):
                end = len(text)
            else:
                # Cerca l'ultimo spazio prima del limite
                space_pos = text.rfind(' ', start, end)
                if space_pos > start:
                    end = space_pos

            chunk = text[start:end].strip()
            if len(chunk) >= min_char:
                chunks.append(Chunk(content=chunk))

            # Calcola nuovo start evitando loop infiniti
            new_start = end - overlap if overlap > 0 and end > overlap else end

            # Se new_start non avanza, forza l'avanzamento
            if new_start <= start:
                new_start = start + max(1, self.max_char // 2)

            start = new_start

            # Se siamo alla fine del testo, esci
            if start >= len(text):
                break

        return chunks

# Qdrant vectorstore dal pacchetto separato installato
try:
    # Proviamo il pacchetto datapizza-ai-vectorstores-qdrant
    from datapizza_ai_vectorstores_qdrant import QdrantVectorstore
except ImportError:
    try:
        # Fallback al qdrant-client diretto
        from qdrant_client import QdrantClient
        QdrantVectorstore = QdrantClient
    except ImportError:
        QdrantVectorstore = None

# Document, Node e Chunk - usiamo le classi reali di datapizza
try:
    from datapizza.core.models import Document, Node, Chunk
except ImportError:
    try:
        from datapizza.type.type import Document, Node, Chunk
    except ImportError:
        try:
            # Prova import alternative per Chunk
            from datapizza.type import Chunk, Document, Node
        except ImportError:
            try:
                # Prova ancora un'altra posizione
                from datapizza.core import Chunk, Document, Node
            except ImportError:
                # Fallback: definiamo classi base semplici
                from typing import Dict, Any

                class Document:
                    def __init__(self, content: str, metadata: Dict[str, Any] = None):
                        self.content = content
                        self.metadata = metadata or {}

                class Node:
                    def __init__(self, content: str, metadata: Dict[str, Any] = None):
                        self.content = content
                        self.metadata = metadata or {}

                class Chunk:
                    def __init__(self, content: str, metadata: Dict[str, Any] = None):
                        self.content = content
                        self.metadata = metadata or {}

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

    async def fetch_examples(self) -> List[Document]:
        """Fetch Python example files from the examples directory."""
        documents = []

        try:
            contents = await self.list_directory_contents("examples")

            for item in contents:
                if item.get("type") == "file" and item.get("name", "").endswith(".py"):
                    file_path = item["path"]
                    content = await self.fetch_file_content(file_path)

                    if content:
                        # Extract category from directory structure
                        category = "example"
                        if "/" in file_path:
                            category = file_path.split("/")[1] if len(file_path.split("/")) > 2 else "example"

                        doc = Document(
                            content=content,
                            metadata={
                                "source": "example",
                                "filename": item["name"],
                                "category": category,
                                "file_path": file_path,
                                "repo_url": self.repo_url,
                                "language": "python",
                            }
                        )
                        documents.append(doc)
                        logger.info(f"Fetched example: {file_path}")

                elif item.get("type") == "dir":
                    # Recursively fetch from subdirectories
                    subdir_contents = await self.list_directory_contents(item["path"])
                    for subitem in subdir_contents:
                        if subitem.get("type") == "file" and subitem.get("name", "").endswith(".py"):
                            file_path = subitem["path"]
                            content = await self.fetch_file_content(file_path)

                            if content:
                                doc = Document(
                                    content=content,
                                    metadata={
                                        "source": "example",
                                        "filename": subitem["name"],
                                        "category": item["name"],
                                        "file_path": file_path,
                                        "repo_url": self.repo_url,
                                        "language": "python",
                                    }
                                )
                                documents.append(doc)
                                logger.info(f"Fetched example: {file_path}")

        except Exception as e:
            logger.error(f"Error fetching examples: {str(e)}")

        return documents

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

    async def fetch_documentation(self) -> List[Document]:
        """Fetch all documentation files."""
        documents = []

        # Fetch README
        readme = await self.fetch_readme()
        if readme:
            documents.append(readme)

        # Fetch examples
        examples = await self.fetch_examples()
        documents.extend(examples)

        # Try to fetch docs directory if it exists
        try:
            docs_contents = await self.list_directory_contents("docs")
            for item in docs_contents:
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
        except Exception as e:
            logger.info(f"No docs directory found or error accessing it: {str(e)}")

        return documents


class DocumentationIndexer:
    """Main indexer class for processing and storing documentation."""

    def __init__(self):
        """Initialize the indexer with configuration."""
        self.config = config
        self.vector_store: Optional[QdrantVectorstore] = None
        self.embedder: Optional[ChunkEmbedder] = None
        self.splitter: Optional[NodeSplitter] = None
        self.pipeline: Optional[IngestionPipeline] = None

    def _setup_components(self) -> None:
        """Set up the processing components."""
        # Create OpenAI embedder
        openai_embedder = OpenAIEmbedder(
            api_key=self.config.openai_api_key,
            model_name=self.config.embedding_model
        )

        # Create chunk embedder
        self.embedder = ChunkEmbedder(client=openai_embedder)

        # Create splitter
        self.splitter = NodeSplitter(
            max_char=self.config.chunk_size
        )

        # Create vector store
        vector_config = VectorConfig(
            name="embedding_vector",
            dimensions=self.config.embedding_dimensions,
            distance="Cosine"
        )

        self.vector_store = QdrantVectorstore(
            collection_name=self.config.collection_name,
            vector_config=vector_config,
            path=self.config.vector_store_path,
            url=self.config.qdrant_url,
            api_key=self.config.qdrant_api_key
        )

        # Create ingestion pipeline
        self.pipeline = IngestionPipeline(
            modules=[
                self.splitter,
                self.embedder,
            ],
            vector_store=self.vector_store,
            collection_name=self.config.collection_name
        )

    async def index_documentation(self, force_reindex: bool = False) -> bool:
        """Index documentation from datapizza-ai repository."""
        try:
            logger.info("Starting documentation indexing...")

            # Ensure directories exist
            self.config.ensure_directories()

            # Set up components
            self._setup_components()

            # Check if collection already exists and has documents
            if not force_reindex and self.vector_store:
                try:
                    collection_info = await self.vector_store.get_collection_info()
                    if collection_info and collection_info.get("vectors_count", 0) > 0:
                        logger.info(f"Collection '{self.config.collection_name}' already exists with documents. Use force_reindex=True to re-index.")
                        return True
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

            # Process documents manually per ora
            logger.info("Processing documents manually...")
            all_nodes = []

            for i, document in enumerate(documents):
                logger.info(f"Processing document {i+1}/{len(documents)}: {document.metadata.get('filename', 'Unknown')}")

                # Split document into chunks
                if self.splitter:
                    logger.info(f"Using splitter: {type(self.splitter)}")
                    logger.info(f"Document content length: {len(document.content)} characters")

                    # Use our split method
                    try:
                        chunks = self.splitter.split(document.content)
                        logger.info(f"Split document into {len(chunks)} chunks using custom splitter")

                        # Process chunks (our splitter returns Chunk objects)
                        for j, chunk in enumerate(chunks):
                            logger.debug(f"Processing chunk {j+1}/{len(chunks)}")
                            # Update metadata with document metadata
                            chunk.metadata.update(document.metadata)
                            all_nodes.append(chunk)

                    except Exception as e:
                        logger.error(f"Error in splitting document {document.metadata.get('filename', 'Unknown')}: {e}")
                        import traceback
                        logger.error(traceback.format_exc())
                        # Fallback: use document as-is
                        all_nodes.append(Chunk(content=document.content, metadata=document.metadata))
                else:
                    # Use document as-is
                    logger.info("No splitter available, using document as-is")
                    all_nodes.append(Chunk(content=document.content, metadata=document.metadata))

            logger.info(f"Created {len(all_nodes)} chunks")

            # Generate embeddings and store
            if self.embedder and self.vector_store:
                logger.info(f"Starting embedding generation for {len(all_nodes)} chunks...")
                for i, node in enumerate(all_nodes):
                    if i % 5 == 0:
                        logger.info(f"Processing chunk {i+1}/{len(all_nodes)}")

                    try:
                        # Generate embedding
                        logger.debug(f"Generating embedding for chunk {i+1}")
                        embedding = await self.embedder.embed(node)
                        logger.debug(f"Generated embedding with {len(embedding)} dimensions")

                        # Store in vector database
                        logger.debug(f"Storing chunk {i+1} in vector database")
                        await self.vector_store.add_vectors(
                            vectors=[embedding],
                            payloads=[node.metadata],
                            ids=[f"doc_{i}"]
                        )
                        logger.debug(f"Successfully stored chunk {i+1}")

                    except Exception as e:
                        logger.error(f"Error processing chunk {i+1}: {e}")
                        import traceback
                        logger.error(traceback.format_exc())

                logger.info("Indexing completed successfully")
                return True
            else:
                logger.error("Embedder or vector store not initialized")
                return False

        except Exception as e:
            logger.error(f"Error during indexing: {str(e)}")
            return False

    async def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the indexed collection."""
        if not self.vector_store:
            self._setup_components()

        try:
            if self.vector_store:
                info = await self.vector_store.get_collection_info()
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
        collection_info = await indexer.get_collection_info()
        if collection_info:
            logger.info(f"Collection info: {collection_info}")
    else:
        logger.error("Documentation indexing failed")


if __name__ == "__main__":
    asyncio.run(main())