# RBT MCP Server

MCP Server for editing RBT documents with partial operations. **Reduces token consumption by 80-95%** compared to full file read/write operations. Now includes **Graphiti integration** for intelligent document chunking and knowledge graph management.

## 🎯 Key Features

### RBT Document Editing
- **Token Optimization**: 80-95% reduction in LLM token usage
- **Structured Operations**: Edit specific sections/blocks without loading entire documents
- **Smart Caching**: LRU + TTL cache for frequently accessed documents
- **TASK Fuzzy Search**: Find TASK files by index (e.g., "001" matches "TASK-001-PathResolver.md")
- **Template-based Creation**: Auto-fill placeholders (project-id, feature-id, date)
- **13 MCP Tools**: Complete CRUD operations for RBT documents

### Graphiti Knowledge Graph Integration
- **Intelligent Chunking**: Automatically split documents into semantic chunks based on document structure (sections for RBT, H3 headings for Markdown)
- **Incremental Sync**: Only update changed chunks, preserving unchanged content
- **Neo4j Backend**: Store document chunks as episodes in Graphiti knowledge graph
- **graphiti-memory Compatible**: Drop-in replacement with same search_nodes/search_facts API
- **5 Graphiti Tools**: add_memory, search_nodes, search_facts, get_episodes, delete_episode

## 📦 Installation

### Option 1: Install from source (uv)

```bash
# Clone repository
git clone https://github.com/yourusername/KnowledgeSmith.git
cd KnowledgeSmith

# Install with uv
uv pip install -e .
```

### Option 2: Direct installation

```bash
uv pip install rbt-mcp-server
```

## 🚀 Quick Start

### 1. Configure Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "rbt-document-editor": {
      "type": "stdio",
      "command": "rbt-mcp-server",
      "env": {
        "RBT_ROOT_DIR": "/path/to/your/documents",
        "NEO4J_URI": "bolt://localhost:7687",
        "NEO4J_USER": "neo4j",
        "NEO4J_PASSWORD": "your-password",
        "OPENAI_API_KEY": "your-openai-api-key"
      }
    }
  }
}
```

**Note**:
- `RBT_ROOT_DIR` is required for RBT document editing tools
- `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `OPENAI_API_KEY` are required for Graphiti tools
- If you only need document editing, you can omit the Graphiti environment variables

Or use full uv command:

```json
{
  "mcpServers": {
    "rbt-document-editor": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "rbt-mcp-server"],
      "env": {
        "RBT_ROOT_DIR": "/path/to/your/documents",
        "NEO4J_URI": "bolt://localhost:7687",
        "NEO4J_USER": "neo4j",
        "NEO4J_PASSWORD": "your-password",
        "OPENAI_API_KEY": "your-openai-api-key"
      }
    }
  }
}
```

### 2. Set Environment Variables

```bash
# Required for RBT document editing
export RBT_ROOT_DIR=/path/to/your/documents

# Required for Graphiti integration
export NEO4J_URI=bolt://localhost:7687
export NEO4J_USER=neo4j
export NEO4J_PASSWORD=your-password
export OPENAI_API_KEY=your-openai-api-key
```

### 3. Test the Server

```bash
rbt-mcp-server
```

## 📚 Available MCP Tools

### RBT Document Editing Tools

1. **get_outline** - Get document structure (saves 80% tokens)
2. **read_content** - Read specific section/block (saves 90% tokens)
3. **update_info** - Update status/dependencies
4. **update_section_summary** - Update section summary
5. **create_section** - Create new sub-section
6. **create_block** - Create paragraph/code/list/table
7. **update_block** - Update block content
8. **delete_block** - Delete block
9. **append_list_item** - Add item to list
10. **update_table_row** - Update table row
11. **append_table_row** - Add table row
12. **create_document** - Create from template
13. **clear_cache** - Clear document cache

### Graphiti Knowledge Graph Tools

14. **add_memory** - Add document chunk to knowledge graph with intelligent chunking
15. **search_nodes** - Search knowledge graph nodes (entities, preferences, procedures)
16. **search_facts** - Search knowledge graph facts (relationships)
17. **get_episodes** - Retrieve recent memory episodes
18. **delete_episode** - Delete specific episode
19. **delete_entity_edge** - Delete entity relationship

## 🔗 Graphiti Integration Usage

### Adding Documents to Knowledge Graph

```python
# The add_memory tool automatically chunks documents
await add_memory(
    name="TASK-001-PathResolver",
    episode_body="<document content>",
    group_id="knowledge-smith",
    source="text"
)
```

### Searching Knowledge

```python
# Search for nodes (entities, preferences, procedures)
results = await search_nodes(
    query="documentation preferences",
    group_ids=["knowledge-smith"],
    entity="Preference",
    max_nodes=10
)

# Search for facts (relationships)
facts = await search_facts(
    query="task dependencies",
    group_ids=["knowledge-smith"],
    max_facts=10
)
```

### Difference from graphiti-memory MCP

This MCP server extends the original `graphiti-memory` MCP with document chunking capabilities:

- **Original graphiti-memory**: Stores entire documents as single episodes
- **This MCP (graphiti-chunk-mcp)**: Automatically chunks documents into semantic sections
  - RBT documents: Split by section (sec-*)
  - Markdown documents: Split by H3 headings (###)
  - Incremental updates: Only sync changed chunks

**API Compatibility**: All `search_nodes`, `search_facts`, `get_episodes` functions maintain the same interface as graphiti-memory.

## 📊 Token Savings

| Operation | Traditional | MCP | Savings |
|-----------|------------|-----|---------|
| Read structure | 4,000 | 800 | **80%** |
| Update status | 8,000 | 300 | **96%** |
| Add list item | 8,000 | 1,000 | **88%** |
| Complete TASK | 44,000 | 3,000 | **93%** |

## 🧪 Development

Install development dependencies:
```bash
uv sync --dev
```

Run tests:
```bash
RBT_ROOT_DIR=/test/root uv run pytest -v
```

Test coverage:
```bash
RBT_ROOT_DIR=/test/root uv run pytest --cov=rbt_mcp_server --cov-report=html
```

## 📝 License

MIT License

## 🤝 Contributing

Contributions welcome! Please open an issue or submit a pull request.
