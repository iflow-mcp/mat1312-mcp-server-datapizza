# 🍕 datapizza-mcp-server

Un server MCP (Model Context Protocol) che espone la documentazione di [datapizza-ai](https://github.com/datapizza-labs/datapizza-ai) tramite RAG, permettendo a Claude Code di scrivere codice corretto usando questo framework.

## 🎯 Obiettivo

Questo server MCP permette di:
- **Indicizzare** automaticamente la documentazione GitHub di datapizza-ai
- **Cercare** in modo intelligente tra docs, esempi e guide
- **Fornire** risposte contestuali con esempi di codice pratici
- **Integrare** seamlessly con Claude Code per development AI-assisted

## ✨ Caratteristiche

- 🔍 **Ricerca semantica** nella documentazione completa
- 💻 **Esempi di codice** con syntax highlighting
- 📚 **Documentazione** categorizzata e strutturata
- 🚀 **Setup automatico** della prima indicizzazione
- ⚡ **Performance** ottimizzate con caching intelligente
- 🔧 **Configurazione** flessibile via variabili ambiente

## 📋 Prerequisiti

- **Python** 3.10 o superiore
- **uv** package manager (raccomandato) o pip
- **OpenAI API Key** per gli embeddings
- **GitHub Token** (opzionale, migliora rate limits)

## 🚀 Installazione

### 1. Setup del progetto

```bash
# Clona o scarica il progetto
git clone <your-repo-url> datapizza-mcp-server
cd datapizza-mcp-server

# Crea ambiente virtuale con uv
uv venv
source .venv/bin/activate  # Linux/Mac
# .venv\\Scripts\\activate  # Windows

# Installa dipendenze
uv pip install -e .
```

### 2. Configurazione

```bash
# Copia template configurazione
cp .env.example .env

# Modifica .env con le tue API keys
nano .env  # o usa il tuo editor preferito
```

**Configurazione minima in `.env`:**
```env
OPENAI_API_KEY=sk-your-openai-api-key-here
GITHUB_TOKEN=ghp_your-github-token-here  # Opzionale ma raccomandato
```

### 3. Prima indicizzazione

```bash
# Indicizza la documentazione (richiesto al primo avvio)
python -m datapizza_mcp.indexer

# Oppure usa lo script dedicato
datapizza-mcp-indexer
```

### 4. Test del server

```bash
# Avvia il server per test
python -m datapizza_mcp.server

# Oppure usa lo script dedicato
datapizza-mcp-server
```

## 🔧 Configurazione Claude Code

Aggiungi questa configurazione al tuo `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "datapizza-docs": {
      "command": "uv",
      "args": ["run", "python", "-m", "datapizza_mcp.server"],
      "cwd": "/path/to/datapizza-mcp-server",
      "env": {
        "OPENAI_API_KEY": "sk-your-openai-api-key-here"
      }
    }
  }
}
```

**Posizione del file di configurazione:**
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%/Claude/claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

## 📖 Utilizzo

### Tool Disponibili

#### `query_datapizza`
Cerca nella documentazione di datapizza-ai.

```typescript
query_datapizza(
  query: string,        // "come creare un agente con OpenAI"
  max_results?: number  // 5 (default)
)
```

**Esempi di query:**
- `"come creare un agente con OpenAI"`
- `"esempi di pipeline RAG"`
- `"configurazione vector store"`
- `"tool custom per agenti"`
- `"best practices embedding"`

### Resources Disponibili

#### `datapizza://quickstart`
Guida rapida per iniziare con datapizza-ai.

#### `datapizza://github`
Link e informazioni sul repository GitHub.

#### `datapizza://status`
Stato del sistema e statistiche sulla documentazione indicizzata.

### Prompts Disponibili

#### `create_agent_prompt`
Template per creare agenti con diversi provider.

```typescript
create_agent_prompt(provider?: "openai" | "anthropic" | "ollama")
```

#### `create_rag_prompt`
Template per creare pipeline RAG complete.

#### `troubleshooting_prompt`
Guida per risolvere problemi comuni.

## 🔄 Aggiornamento Documentazione

```bash
# Re-indicizza forzando download di nuovi contenuti
python -m datapizza_mcp.indexer --force

# Oppure
datapizza-mcp-indexer --force
```

## ⚙️ Configurazione Avanzata

### Variabili Ambiente Complete

```env
# API Keys (Required)
OPENAI_API_KEY=sk-your-openai-api-key-here
GITHUB_TOKEN=ghp_your-github-token-here

# Vector Store
VECTOR_STORE_PATH=./data/vector_store
COLLECTION_NAME=datapizza_docs

# Embedding
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536

# Processing
CHUNK_SIZE=1024
CHUNK_OVERLAP=200
MAX_RESULTS=5

# Server
MCP_SERVER_NAME=datapizza-docs
LOG_LEVEL=INFO

# Repository
DATAPIZZA_REPO_URL=https://github.com/datapizza-labs/datapizza-ai
DOCUMENTATION_PATHS=README.md,docs/,examples/

# Qdrant Remote (Optional)
# QDRANT_URL=http://localhost:6333
# QDRANT_API_KEY=your-qdrant-api-key
```

### Performance Tuning

**Per dataset grandi:**
```env
CHUNK_SIZE=512
CHUNK_OVERLAP=100
MAX_RESULTS=3
```

**Per ricerche più approfondite:**
```env
CHUNK_SIZE=1536
CHUNK_OVERLAP=300
MAX_RESULTS=10
```

## 🧪 Testing

```bash
# Installa dipendenze di development
uv pip install -e ".[dev]"

# Esegui tests
pytest

# Con coverage
pytest --cov=datapizza_mcp

# Type checking
mypy src/datapizza_mcp

# Linting
ruff check src/datapizza_mcp
black --check src/datapizza_mcp
```

## 🐛 Troubleshooting

### Problemi Comuni

#### ❌ "OPENAI_API_KEY environment variable is required"
```bash
# Verifica che .env sia configurato correttamente
cat .env | grep OPENAI_API_KEY

# Oppure esporta direttamente
export OPENAI_API_KEY="sk-your-key-here"
```

#### ❌ "Documentation not indexed"
```bash
# Indicizza la documentazione
python -m datapizza_mcp.indexer

# Se persiste, forza re-indicizzazione
python -m datapizza_mcp.indexer --force
```

#### ❌ "Vector store not accessible"
```bash
# Verifica permessi directory
ls -la data/vector_store

# Rimuovi e ricrea vector store
rm -rf data/vector_store
python -m datapizza_mcp.indexer
```

#### ❌ "GitHub API rate limit"
```bash
# Aggiungi GitHub token in .env
GITHUB_TOKEN=ghp_your-token-here

# Oppure aspetta reset rate limit (1 ora)
```

### Debug Mode

```bash
# Abilita logging dettagliato
LOG_LEVEL=DEBUG python -m datapizza_mcp.server

# Verifica stato sistema
python -c "
from datapizza_mcp import config
config.validate()
print('Configuration OK')
"
```

### Logs Utili

I log sono salvati automaticamente e includono:
- **INFO**: Progress delle operazioni
- **WARNING**: Potenziali problemi
- **ERROR**: Errori che richiedono attenzione
- **DEBUG**: Dettagli tecnici per troubleshooting

## 🏗️ Sviluppo

### Struttura del Progetto

```
datapizza-mcp-server/
├── pyproject.toml              # Configurazione progetto e dipendenze
├── README.md                   # Questa documentazione
├── .env.example                # Template configurazione
├── .gitignore                  # File da ignorare in git
├── data/
│   ├── raw/                   # Documentazione scaricata (gitignored)
│   └── vector_store/          # Database Qdrant (gitignored)
└── src/
    └── datapizza_mcp/
        ├── __init__.py        # Package initialization
        ├── server.py          # FastMCP server principale
        ├── config.py          # Gestione configurazione
        ├── indexer.py         # Download e indicizzazione
        └── retriever.py       # Query e retrieval RAG
```

### Architettura

1. **Indexer** (`indexer.py`):
   - Scarica documentazione da GitHub API
   - Processa e chunka i documenti
   - Genera embeddings con OpenAI
   - Salva nel vector store Qdrant

2. **Retriever** (`retriever.py`):
   - Query semantica sul vector store
   - Ranking e categorizzazione risultati
   - Formatting per Claude Code

3. **Server** (`server.py`):
   - Espone tool MCP per query
   - Gestisce resources e prompts
   - Error handling robusto

4. **Config** (`config.py`):
   - Gestione variabili ambiente
   - Validazione configurazione
   - Default values sensati

### Contribuire

1. **Fork** il repository
2. **Crea** un branch per la feature (`git checkout -b feature/amazing-feature`)
3. **Commit** le modifiche (`git commit -m 'Add amazing feature'`)
4. **Push** al branch (`git push origin feature/amazing-feature`)
5. **Apri** una Pull Request

## 📝 Changelog

### v0.1.0 (Initial Release)
- ✅ Server MCP base con FastMCP
- ✅ Indicizzazione automatica da GitHub
- ✅ RAG query con Qdrant + OpenAI
- ✅ Tool `query_datapizza` funzionale
- ✅ Resources per quick start e status
- ✅ Prompts template per agenti e RAG
- ✅ Configurazione completa via .env
- ✅ Error handling e logging
- ✅ Documentazione completa

## 📄 Licenza

MIT License - vedi [LICENSE](LICENSE) per dettagli.

## 🤝 Supporto

- 🐛 **Bug reports**: Apri un issue su GitHub
- 💡 **Feature requests**: Discussioni su GitHub
- 📧 **Supporto**: Contatta il team datapizza-ai

## 🔗 Links Utili

- 📚 **datapizza-ai**: https://github.com/datapizza-labs/datapizza-ai
- 🔧 **Model Context Protocol**: https://modelcontextprotocol.io/
- 🚀 **Claude Code**: https://claude.com/claude-code
- 📖 **FastMCP**: https://github.com/jlowin/fastmcp

---

Made with ❤️ for the datapizza-ai community