"""
Unit tests for add_document functionality.

@REQ: REQ-graphiti-chunk-mcp
@BP: BP-graphiti-chunk-mcp
@TASK: TASK-006-AddDocument
"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, mock_open

from rbt_mcp_server.chunking import (
    add_document,
    ChunkMetadata,
    SyncResult,
    GraphitiClient
)


@pytest.fixture
def mock_graphiti_client():
    """Create a mock GraphitiClient for testing."""
    client = AsyncMock(spec=GraphitiClient)
    client.add_episode = AsyncMock(return_value={"uuid": "test-uuid", "entities_created": 1, "edges_created": 1})
    client.delete_episode = AsyncMock(return_value=True)
    client.search_nodes = AsyncMock(return_value=[])
    client.get_episodes = AsyncMock(return_value=[])
    return client


@pytest.fixture
def sample_rbt_document():
    """Sample RBT document content."""
    return """---
id: TASK-001-TestTask
group_id: knowledge-smith
type: Task
title: Test Task
blueprint: BP-test-feature
requirement: REQ-test-feature
---

<!-- info-section -->
> status: Pending
> update_date: 2025-10-08

<!-- id: sec-root -->
# Task: Test Task

<!-- id: sec-goal-dependencies -->
## 1. 任務目標與前置

<!-- id: blk-goal, type: list -->
**目標 (Goal)**

- Implement test functionality
- Verify integration

<!-- id: sec-implementation -->
## 2. 實作指引

<!-- id: blk-steps, type: list -->
**實作步驟**

1. Step 1: Do something
2. Step 2: Do something else
"""


@pytest.fixture
def sample_markdown_document():
    """Sample general Markdown document content."""
    return """# General Document

## Introduction

This is an introduction section.

### First Topic

Content about the first topic.

### Second Topic

Content about the second topic.
"""


@pytest.mark.asyncio
async def test_add_document_rbt_new_document(mock_graphiti_client, sample_rbt_document, tmp_path):
    """
    Test Case 1: 完整流程 - 新增 RBT 文件

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument
    """
    # Setup: Create a test RBT document file (TASK needs tasks subdirectory)
    project_dir = tmp_path / "knowledge-smith"
    feature_dir = project_dir / "features" / "test-feature"
    tasks_dir = feature_dir / "tasks"
    tasks_dir.mkdir(parents=True)
    doc_file = tasks_dir / "TASK-001-TestTask.md"
    doc_file.write_text(sample_rbt_document)

    # Mock: No existing chunks in Graphiti
    mock_graphiti_client.get_episodes.return_value = []

    # Execute: Add the document
    result = await add_document(
        project_id="knowledge-smith",
        feature_id="test-feature",
        doc_type="TASK",
        file_path="001",  # Just the task number
        root_dir=str(tmp_path),
        graphiti_client=mock_graphiti_client
    )

    # Assert: All chunks should be added
    assert isinstance(result, SyncResult)
    assert len(result.added) > 0, "Should have added chunks"
    assert len(result.updated) == 0, "Should have no updated chunks for new document"
    assert len(result.deleted) == 0, "Should have no deleted chunks for new document"
    assert result.total_chunks > 0, "Should have total chunks"

    # Verify add_episode was called for each added chunk
    assert mock_graphiti_client.add_episode.call_count == len(result.added)


@pytest.mark.asyncio
async def test_add_document_rbt_update_section(mock_graphiti_client, sample_rbt_document, tmp_path):
    """
    Test Case 2: 完整流程 - 更新文件

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument

    Given: RBT 文件修改了某個 section
    When: 重新調用 add_document()
    Then: 只有變更的 section 被更新
    """
    # Setup: Create a test RBT document file
    project_dir = tmp_path / "knowledge-smith"
    feature_dir = project_dir / "features" / "test-feature"
    tasks_dir = feature_dir / "tasks"
    tasks_dir.mkdir(parents=True)
    doc_file = tasks_dir / "TASK-001-TestTask.md"
    doc_file.write_text(sample_rbt_document)

    # Mock: get_episodes returns existing chunks (with one having old content)
    mock_graphiti_client.get_episodes.return_value = [
        {
            'uuid': 'episode-uuid-1',
            'name': 'knowledge-smith+test-feature+sec-goal-dependencies',
            'content': 'OLD CONTENT',  # Different content will trigger update
            'group_id': 'knowledge-smith'
        },
        {
            'uuid': 'episode-uuid-2',
            'name': 'knowledge-smith+test-feature+sec-implementation',
            'content': '**實作步驟**\n\n1. Step 1: Do something\n2. Step 2: Do something else',
            'group_id': 'knowledge-smith'
        }
    ]

    # Execute: Add the document again (with modification)
    result = await add_document(
        project_id="knowledge-smith",
        feature_id="test-feature",
        doc_type="TASK",
        file_path="001",
        root_dir=str(tmp_path),
        graphiti_client=mock_graphiti_client
    )

    # Assert: Should have updates
    assert isinstance(result, SyncResult)
    assert len(result.updated) > 0, "Should have updated chunks"

    # Verify delete and add were called for updated chunks
    assert mock_graphiti_client.delete_episode.call_count == len(result.updated)


@pytest.mark.asyncio
async def test_add_document_rbt_delete_section(mock_graphiti_client, tmp_path):
    """
    Test Case 3: 完整流程 - 刪除 section

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument

    Given: RBT 文件刪除了某個 section
    When: 重新調用 add_document()
    Then: 對應的 chunk 被刪除
    """
    # Setup: Create a test RBT document file (with fewer sections)
    minimal_doc = """---
id: TASK-001-TestTask
group_id: knowledge-smith
type: Task
title: Test Task
---

<!-- info-section -->
> status: Pending

<!-- id: sec-root -->
# Task: Test Task

<!-- id: sec-goal-dependencies -->
## 1. 任務目標與前置

<!-- id: blk-goal, type: paragraph -->
Only one section now.
"""
    project_dir = tmp_path / "knowledge-smith"
    feature_dir = project_dir / "features" / "test-feature"
    tasks_dir = feature_dir / "tasks"
    tasks_dir.mkdir(parents=True)
    doc_file = tasks_dir / "TASK-001-TestTask.md"
    doc_file.write_text(minimal_doc)

    # Mock: get_episodes returns existing chunks (including one that will be deleted)
    mock_graphiti_client.get_episodes.return_value = [
        {
            'uuid': 'episode-uuid-1',
            'name': 'knowledge-smith+test-feature+sec-goal-dependencies',
            'content': '## 1. 任務目標與前置\n\nOnly one section now.',
            'group_id': 'knowledge-smith'
        },
        {
            'uuid': 'episode-uuid-2',
            'name': 'knowledge-smith+test-feature+sec-implementation',
            'content': '## 2. 實作指引\n\nThis section was deleted',
            'group_id': 'knowledge-smith'
        }
    ]

    # Execute: Add the document (with deleted section)
    result = await add_document(
        project_id="knowledge-smith",
        feature_id="test-feature",
        doc_type="TASK",
        file_path="001",
        root_dir=str(tmp_path),
        graphiti_client=mock_graphiti_client
    )

    # Assert: Should have deletions
    assert isinstance(result, SyncResult)
    assert len(result.deleted) > 0, "Should have deleted chunks"

    # Verify delete was called for deleted chunks
    assert mock_graphiti_client.delete_episode.called


@pytest.mark.asyncio
async def test_add_document_general_markdown(mock_graphiti_client, sample_markdown_document, tmp_path):
    """
    Test Case 4: 完整流程 - 一般 MD 文件

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument

    Given: 一份一般 Markdown 文件
    When: 調用 add_document()
    Then: 按 h3 標題分塊並成功同步
    """
    # Setup: Create a test Markdown document file
    # PathResolver expects general files at: {root_dir}/{project_id}/docs/{file_path}
    docs_dir = tmp_path / "knowledge-smith" / "docs"
    docs_dir.mkdir(parents=True)
    doc_file = docs_dir / "guide.md"
    doc_file.write_text(sample_markdown_document)

    # Mock: No existing chunks
    mock_graphiti_client.get_episodes.return_value = []

    # Execute: Add the document (use file_path for general docs)
    result = await add_document(
        project_id="knowledge-smith",
        feature_id=None,
        doc_type=None,  # None for general documents (will default to "General")
        file_path="guide.md",
        root_dir=str(tmp_path),  # Root dir, PathResolver will append project_id/docs
        graphiti_client=mock_graphiti_client
    )

    # Assert: Should chunk by h3 headings
    assert isinstance(result, SyncResult)
    assert len(result.added) == 2, "Should have 2 chunks (2 h3 headings)"
    assert result.total_chunks == 2


@pytest.mark.asyncio
async def test_add_document_file_not_found(mock_graphiti_client, tmp_path):
    """
    Test: File not found error handling.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument
    """
    # Execute: Try to add non-existent document
    with pytest.raises(FileNotFoundError):
        await add_document(
            project_id="knowledge-smith",
            feature_id="test-feature",
            doc_type="TASK",
            file_path=None,
            root_dir=str(tmp_path),
            graphiti_client=mock_graphiti_client
        )


@pytest.mark.asyncio
async def test_add_document_invalid_params(mock_graphiti_client):
    """
    Test: Invalid parameter handling.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument
    """
    # Execute: Try with missing required parameters
    with pytest.raises(ValueError):
        await add_document(
            project_id="knowledge-smith",
            feature_id=None,
            doc_type=None,  # Missing both doc_type and file_path
            file_path=None,
            root_dir="/tmp",
            graphiti_client=mock_graphiti_client
        )


@pytest.mark.asyncio
async def test_add_document_unchanged_chunks(mock_graphiti_client, sample_rbt_document, tmp_path):
    """
    Test: Document with no changes should result in all unchanged chunks.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument
    """
    # Setup: Create a test RBT document file
    project_dir = tmp_path / "knowledge-smith"
    feature_dir = project_dir / "features" / "test-feature"
    tasks_dir = feature_dir / "tasks"
    tasks_dir.mkdir(parents=True)
    doc_file = tasks_dir / "TASK-001-TestTask.md"
    doc_file.write_text(sample_rbt_document)

    # First, get the chunks that would be created
    from rbt_mcp_server.chunking import RBTChunker
    from rbt_mcp_server.converter import MarkdownConverter

    converter = MarkdownConverter()
    chunker = RBTChunker()
    chunks = chunker.chunk(
        document_content=sample_rbt_document,
        project_id="knowledge-smith",
        feature_id="test-feature",
        doc_type="TASK"
    )

    # Mock: get_episodes returns existing chunks with same content
    mock_graphiti_client.get_episodes.return_value = [
        {
            'uuid': f'episode-uuid-{i}',
            'name': chunk.metadata["chunk_id"],
            'content': chunk.content,
            'group_id': 'knowledge-smith'
        }
        for i, chunk in enumerate(chunks)
    ]

    # Execute: Add the document again (no changes)
    result = await add_document(
        project_id="knowledge-smith",
        feature_id="test-feature",
        doc_type="TASK",
        file_path="001",
        root_dir=str(tmp_path),
        graphiti_client=mock_graphiti_client
    )

    # Assert: All chunks should be unchanged
    assert isinstance(result, SyncResult)
    assert len(result.added) == 0, "Should have no added chunks"
    assert len(result.updated) == 0, "Should have no updated chunks"
    assert len(result.deleted) == 0, "Should have no deleted chunks"
    assert result.unchanged > 0, "Should have unchanged chunks"

    # Verify no modifications were made to Graphiti
    assert mock_graphiti_client.add_episode.call_count == 0
    assert mock_graphiti_client.delete_episode.call_count == 0
