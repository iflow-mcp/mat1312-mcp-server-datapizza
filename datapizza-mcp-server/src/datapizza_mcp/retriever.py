"""RAG retriever for querying datapizza-ai documentation."""

import logging
from typing import List, Dict, Any, Optional, Tuple
# Aggiornati import basati sulla struttura reale dei moduli datapizza-ai
from datapizza.embedders.openai.openai import OpenAIEmbedder
from datapizza.core.vectorstore.vectorstore import VectorConfig

# Qdrant vectorstore dal pacchetto datapizza (stesso dell'indexer)
try:
    from datapizza.vectorstores.qdrant import QdrantVectorstore
except ImportError:
    try:
        # Fallback al qdrant-client diretto
        from qdrant_client import QdrantClient
        QdrantVectorstore = QdrantClient
    except ImportError:
        QdrantVectorstore = None

# Node - proviamo le posizioni più probabili
try:
    from datapizza.core.models import Node
except ImportError:
    try:
        from datapizza.type.type import Node
    except ImportError:
        # Fallback: definiamo classe base semplice
        from typing import Dict, Any

        class Node:
            def __init__(self, content: str, metadata: Dict[str, Any] = None):
                self.content = content
                self.metadata = metadata or {}

from .config import config


logger = logging.getLogger(__name__)


class DocumentationRetriever:
    """Retriever for querying indexed documentation using RAG."""

    def __init__(self):
        """Initialize the retriever with configuration."""
        self.config = config
        self.vector_store: Optional[QdrantVectorstore] = None
        self.embedder: Optional[OpenAIEmbedder] = None
        self._initialized = False

    def _setup_components(self) -> None:
        """Set up the retrieval components."""
        if self._initialized:
            return

        try:
            # Create OpenAI embedder
            self.embedder = OpenAIEmbedder(
                api_key=self.config.openai_api_key,
                model_name=self.config.embedding_model
            )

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

            self._initialized = True
            logger.info("Retriever components initialized successfully")

        except Exception as e:
            logger.error(f"Error setting up retriever components: {str(e)}")
            raise

    async def _embed_query(self, query: str) -> List[float]:
        """Generate embedding for the query."""
        if not self.embedder:
            raise RuntimeError("Embedder not initialized")

        try:
            # Usa il client OpenAI diretto per generare embedding
            from openai import OpenAI
            openai_client = OpenAI(api_key=self.config.openai_api_key)
            response = openai_client.embeddings.create(
                input=query,
                model=self.config.embedding_model
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating query embedding: {str(e)}")
            raise

    async def _search_similar_documents(
        self,
        query_embedding: List[float],
        k: int = 5
    ) -> List[Tuple[Node, float]]:
        """Search for similar documents in the vector store."""
        if not self.vector_store:
            raise RuntimeError("Vector store not initialized")

        try:
            # Usa il client Qdrant diretto per search
            search_results = self.vector_store.client.search(
                collection_name=self.config.collection_name,
                query_vector=query_embedding,
                limit=k
            )

            # Converte i risultati in formato atteso
            results = []
            for result in search_results:
                # Crea Node dal payload
                node = Node(
                    content=result.payload.get('text', ''),
                    metadata=result.payload
                )
                results.append((node, result.score))

            return results
        except Exception as e:
            logger.error(f"Error searching vector store: {str(e)}")
            raise

    def _categorize_results(self, results: List[Tuple[Node, float]]) -> Dict[str, List[Tuple[Node, float]]]:
        """Categorize search results by source type."""
        categorized = {
            "documentation": [],
            "examples": [],
            "readme": []
        }

        for node, score in results:
            source = node.metadata.get("source", "unknown")
            if source == "README":
                categorized["readme"].append((node, score))
            elif source == "example":
                categorized["examples"].append((node, score))
            elif source in ["docs", "documentation"]:
                categorized["documentation"].append((node, score))
            else:
                # Default to documentation
                categorized["documentation"].append((node, score))

        return categorized

    def _format_documentation_section(self, results: List[Tuple[Node, float]]) -> str:
        """Format documentation results."""
        if not results:
            return ""

        content = ["## 📚 Documentazione\n"]

        for node, score in results:
            filename = node.metadata.get("filename", "Unknown")
            file_path = node.metadata.get("file_path", "")

            content.append(f"### {filename}")
            if file_path:
                content.append(f"*Fonte: {file_path}*\n")

            # Clean and format the content
            text = node.content.strip()
            if len(text) > 1000:
                text = text[:1000] + "..."

            content.append(text)
            content.append("")  # Empty line

        return "\n".join(content)

    def _format_examples_section(self, results: List[Tuple[Node, float]]) -> str:
        """Format example code results."""
        if not results:
            return ""

        content = ["## 💻 Esempi di Codice\n"]

        for node, score in results:
            filename = node.metadata.get("filename", "Unknown")
            category = node.metadata.get("category", "general")
            file_path = node.metadata.get("file_path", "")

            content.append(f"### {filename}")
            content.append(f"*Categoria: {category}*")
            if file_path:
                content.append(f"*Percorso: {file_path}*\n")

            # Format as Python code block
            code_content = node.content.strip()
            if len(code_content) > 1500:
                # For long files, try to extract the most relevant part
                lines = code_content.split("\n")
                if len(lines) > 50:
                    # Take first 30 lines and last 10 lines with separator
                    code_content = "\n".join(lines[:30]) + "\n\n# ... (resto del codice) ...\n\n" + "\n".join(lines[-10:])
                else:
                    code_content = code_content[:1500] + "\n\n# ... (resto del codice) ..."

            content.append(f"```python\n{code_content}\n```")
            content.append("")  # Empty line

        return "\n".join(content)

    def _format_readme_section(self, results: List[Tuple[Node, float]]) -> str:
        """Format README results."""
        if not results:
            return ""

        content = ["## 📖 Guida Rapida\n"]

        for node, score in results:
            text = node.content.strip()
            if len(text) > 800:
                text = text[:800] + "..."

            content.append(text)
            content.append("")  # Empty line

        return "\n".join(content)

    def _extract_best_practices(self, results: List[Tuple[Node, float]]) -> str:
        """Extract best practices from the results."""
        practices = []

        for node, score in results:
            content = node.content.lower()

            # Look for best practice indicators
            if any(indicator in content for indicator in [
                "best practice", "raccomandazione", "importante", "attenzione",
                "tip:", "nota:", "warning:", "⚠️", "💡", "✅"
            ]):
                # Extract sentences that contain best practices
                sentences = node.content.split(".")
                for sentence in sentences:
                    if any(indicator in sentence.lower() for indicator in [
                        "best practice", "raccomandazione", "importante", "sempre",
                        "mai", "evita", "usa", "preferisci"
                    ]):
                        practices.append(sentence.strip())

        if practices:
            content = ["## ✅ Best Practices\n"]
            for practice in practices[:3]:  # Limit to top 3
                if practice:
                    content.append(f"• {practice}")
            content.append("")
            return "\n".join(content)

        return ""

    async def query_documentation(self, query: str, max_results: int = 5) -> str:
        """
        Query the documentation and return formatted results.

        Args:
            query: The search query
            max_results: Maximum number of results to return

        Returns:
            Formatted documentation with examples and best practices
        """
        try:
            # Setup components if not already done
            self._setup_components()

            if not self.vector_store or not self.embedder:
                return "❌ Errore: Sistema di recupero non inizializzato correttamente."

            # Check if collection exists and has documents
            try:
                collections_response = self.vector_store.get_collections()
                # Handle CollectionsResponse object
                if hasattr(collections_response, 'collections'):
                    collections = collections_response.collections
                else:
                    collections = collections_response

                collection_names = []
                for col in collections:
                    if hasattr(col, 'name'):
                        collection_names.append(col.name)
                    elif isinstance(col, str):
                        collection_names.append(col)
                    elif isinstance(col, dict) and 'name' in col:
                        collection_names.append(col['name'])

                if self.config.collection_name not in collection_names:
                    return (
                        "⚠️ La documentazione non è ancora stata indicizzata.\n\n"
                        "Per indicizzare la documentazione, esegui:\n"
                        "```bash\n"
                        "python -m datapizza_mcp.indexer\n"
                        "```"
                    )
            except Exception:
                return (
                    "⚠️ Impossibile accedere al database della documentazione.\n\n"
                    "Assicurati che la documentazione sia stata indicizzata:\n"
                    "```bash\n"
                    "python -m datapizza_mcp.indexer\n"
                    "```"
                )

            # Generate embedding for query
            logger.info(f"Processing query: {query}")
            query_embedding = await self._embed_query(query)

            # Search for similar documents
            results = await self._search_similar_documents(
                query_embedding=query_embedding,
                k=max_results
            )

            if not results:
                return f"❌ Nessun risultato trovato per la query: '{query}'"

            # Categorize results
            categorized = self._categorize_results(results)

            # Format response
            response_parts = []

            # Add query header
            response_parts.append(f"# 🔍 Risultati per: '{query}'\n")

            # Add README/Quick start section
            if categorized["readme"]:
                readme_section = self._format_readme_section(categorized["readme"])
                if readme_section:
                    response_parts.append(readme_section)

            # Add documentation section
            if categorized["documentation"]:
                doc_section = self._format_documentation_section(categorized["documentation"])
                if doc_section:
                    response_parts.append(doc_section)

            # Add examples section
            if categorized["examples"]:
                examples_section = self._format_examples_section(categorized["examples"])
                if examples_section:
                    response_parts.append(examples_section)

            # Add best practices section
            best_practices = self._extract_best_practices(results)
            if best_practices:
                response_parts.append(best_practices)

            # Add footer with repository link
            response_parts.append(
                f"---\n"
                f"🔗 **Repository**: {self.config.datapizza_repo_url}\n"
                f"📊 **Risultati trovati**: {len(results)}"
            )

            response = "\n".join(response_parts)
            logger.info(f"Generated response with {len(results)} results")

            return response

        except Exception as e:
            logger.error(f"Error during documentation query: {str(e)}")
            return f"❌ Errore durante la ricerca: {str(e)}"

    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the indexed collection."""
        try:
            self._setup_components()

            if not self.vector_store:
                return {"error": "Vector store not initialized"}

            collections_response = self.vector_store.get_collections()
            # Handle CollectionsResponse object
            if hasattr(collections_response, 'collections'):
                collections = collections_response.collections
            else:
                collections = collections_response

            for col in collections:
                collection_name = None
                if hasattr(col, 'name'):
                    collection_name = col.name
                elif isinstance(col, str):
                    collection_name = col
                elif isinstance(col, dict) and 'name' in col:
                    collection_name = col['name']

                if collection_name == self.config.collection_name:
                    return {"collection_name": collection_name, "status": "found"}
            return {"error": "Collection not found"}

        except Exception as e:
            logger.error(f"Error getting collection stats: {str(e)}")
            return {"error": str(e)}


# Global retriever instance
_retriever: Optional[DocumentationRetriever] = None


async def get_retriever() -> DocumentationRetriever:
    """Get or create global retriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = DocumentationRetriever()
    return _retriever


async def query_documentation(query: str, max_results: int = 5) -> str:
    """Convenience function for querying documentation."""
    retriever = await get_retriever()
    return await retriever.query_documentation(query, max_results)