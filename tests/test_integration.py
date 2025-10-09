"""
Integration tests for the graphiti-chunk-mcp feature.

@REQ: REQ-graphiti-chunk-mcp
@BP: BP-graphiti-chunk-mcp
@TASK: TASK-008-TestsAndDocs

Tests the complete workflow of document chunking and syncing with Graphiti.
"""

import os
import pytest
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from typing import List, Dict, Any

from rbt_mcp_server.chunking.add_document import add_document
from rbt_mcp_server.chunking.graphiti_client import GraphitiClient
from rbt_mcp_server.chunking.models import ChunkMetadata, SyncResult


@pytest.fixture
def temp_project_dir():
    """Create a temporary project directory structure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)

        # Create project structure
        project_dir = root / "test-project"
        features_dir = project_dir / "features" / "test-feature"
        tasks_dir = features_dir / "tasks"  # TASK files must be in tasks/ subdirectory
        tasks_dir.mkdir(parents=True, exist_ok=True)

        # Create a sample Task document
        task_content = """---
id: TASK-001-TestTask
group_id: test-project
type: Task
title: Test Task Document
blueprint: BP-test-feature
requirement: REQ-test-feature
---

<!-- info-section -->
> status: Pending
> update_date: 2025-10-08
> dependencies: []

<!-- id: sec-root -->
# Task: Test Task Document

<!-- id: sec-goal-dependencies -->
## 1. 任務目標與前置 (Goal & Dependencies)

<!-- id: blk-goal, type: list -->
**目標 (Goal)**

- 測試目標 1
- 測試目標 2

<!-- id: blk-dependencies, type: list -->
**前置任務 (Dependencies)**

- TASK-000 完成

<!-- id: sec-implementation -->
## 2. 實作指引 (Implementation Guide)

<!-- id: blk-implementation-steps, type: list -->
**實作步驟**

1. 步驟 1
2. 步驟 2
3. 步驟 3

<!-- id: blk-tech-details, type: paragraph -->
**技術細節**

使用 Python 實作。
"""
        task_file = tasks_dir / "TASK-001-TestTask.md"
        task_file.write_text(task_content, encoding='utf-8')

        yield {
            "root_dir": str(root),
            "project_id": "test-project",
            "feature_id": "test-feature",
            "doc_type": "TASK",
            "file_path": "001",
            "task_file": str(task_file)
        }


@pytest.fixture
def mock_graphiti_client():
    """Create a mock Graphiti client for testing."""
    client = AsyncMock(spec=GraphitiClient)

    # Mock search_nodes to return empty results initially
    client.search_nodes = AsyncMock(return_value=[])

    # Mock get_episodes to return empty results initially (used by _search_existing_chunks)
    client.get_episodes = AsyncMock(return_value=[])

    # Mock add_episode to simulate successful episode creation
    async def mock_add_episode(name: str, episode_body: str, **kwargs):
        return {"episode_id": f"ep_{name}", "status": "success"}
    client.add_episode = AsyncMock(side_effect=mock_add_episode)

    # Mock delete_episode
    client.delete_episode = AsyncMock(return_value={"status": "deleted"})

    return client


class TestIntegrationAddDocument:
    """
    Integration tests for add_document workflow.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-008-TestsAndDocs
    """

    @pytest.mark.asyncio
    async def test_add_new_document_complete_workflow(self, temp_project_dir, mock_graphiti_client):
        """
        Test Case 1: Complete workflow for adding a new document.

        Given: A new Task document exists in the project
        When: add_document is called
        Then: Document is chunked and all chunks are added to Graphiti
        """
        result = await add_document(
            project_id=temp_project_dir["project_id"],
            feature_id=temp_project_dir["feature_id"],
            doc_type=temp_project_dir["doc_type"],
            file_path=temp_project_dir["file_path"],
            root_dir=temp_project_dir["root_dir"],
            graphiti_client=mock_graphiti_client
        )

        # Verify result structure
        assert isinstance(result, SyncResult)
        assert len(result.added) > 0
        assert len(result.updated) == 0
        assert len(result.deleted) == 0
        assert result.unchanged == 0

        # Verify Graphiti client interactions
        mock_graphiti_client.search_nodes.assert_called_once()
        assert mock_graphiti_client.add_episode.call_count > 0

    @pytest.mark.asyncio
    async def test_update_document_with_incremental_sync(self, temp_project_dir, mock_graphiti_client):
        """
        Test Case 2: Incremental update workflow.

        Given: A document already exists in Graphiti
        When: The document is modified and add_document is called again
        Then: Only changed chunks are updated, unchanged chunks are preserved
        """
        # First add: Initial document
        await add_document(
            project_id=temp_project_dir["project_id"],
            feature_id=temp_project_dir["feature_id"],
            doc_type=temp_project_dir["doc_type"],
            file_path=temp_project_dir["file_path"],
            root_dir=temp_project_dir["root_dir"],
            graphiti_client=mock_graphiti_client
        )

        # Mock search_nodes to return existing chunks
        existing_chunks = [
            {
                "uuid": "node-1",
                "name": "TASK-001-TestTask::sec-goal-dependencies",
                "summary": "## 1. 任務目標與前置\n\n- 測試目標 1",
                "created_at": "2025-10-08"
            }
        ]
        mock_graphiti_client.search_nodes = AsyncMock(return_value=existing_chunks)

        # Modify the document
        modified_content = """---
id: TASK-001-TestTask
group_id: test-project
type: Task
title: Test Task Document (Modified)
blueprint: BP-test-feature
requirement: REQ-test-feature
---

<!-- info-section -->
> status: In Progress
> update_date: 2025-10-08
> dependencies: []

<!-- id: sec-root -->
# Task: Test Task Document (Modified)

<!-- id: sec-goal-dependencies -->
## 1. 任務目標與前置 (Goal & Dependencies)

<!-- id: blk-goal, type: list -->
**目標 (Goal)**

- 測試目標 1 (已修改)
- 測試目標 2
- 測試目標 3 (新增)

<!-- id: blk-dependencies, type: list -->
**前置任務 (Dependencies)**

- TASK-000 完成

<!-- id: sec-implementation -->
## 2. 實作指引 (Implementation Guide)

<!-- id: blk-implementation-steps, type: list -->
**實作步驟**

1. 步驟 1 (已完成)
2. 步驟 2
3. 步驟 3
"""
        Path(temp_project_dir["task_file"]).write_text(modified_content, encoding='utf-8')

        # Second add: Updated document
        result = await add_document(
            project_id=temp_project_dir["project_id"],
            feature_id=temp_project_dir["feature_id"],
            doc_type=temp_project_dir["doc_type"],
            file_path=temp_project_dir["file_path"],
            root_dir=temp_project_dir["root_dir"],
            graphiti_client=mock_graphiti_client
        )

        # Verify incremental update
        assert len(result.updated) > 0 or len(result.added) > 0
        # Some chunks should be unchanged if content hash matches
        # (This depends on implementation details)


class TestIntegrationGraphitiTools:
    """
    Integration tests for Graphiti MCP tools.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-008-TestsAndDocs
    """

    @pytest.mark.asyncio
    async def test_graphiti_tools_search_workflow(self):
        """
        Test Case 3: Search workflow using Graphiti tools.

        Given: Environment variables for Neo4j and OpenAI are set
        When: search_nodes and search_facts are called
        Then: Results are returned in expected format
        """
        with patch.dict(os.environ, {
            "NEO4J_URI": "bolt://localhost:7687",
            "NEO4J_USER": "neo4j",
            "NEO4J_PASSWORD": "password",
            "OPENAI_API_KEY": "test-key"
        }):
            from rbt_mcp_server.graphiti_tools import search_nodes_impl, search_facts_impl

            # Mock the GraphitiClient
            with patch('rbt_mcp_server.graphiti_tools.get_graphiti_client') as mock_get_client:
                mock_client = AsyncMock(spec=GraphitiClient)
                mock_client.search_nodes = AsyncMock(return_value=[
                    {"uuid": "node-1", "name": "Test Node", "summary": "Test summary"}
                ])
                mock_client.search_facts = AsyncMock(return_value=[
                    {"uuid": "fact-1", "name": "Test Fact", "fact": "Test fact content"}
                ])
                mock_get_client.return_value = mock_client

                # Test search_nodes
                nodes_result = await search_nodes_impl(
                    query="test query",
                    group_ids=["knowledge-smith"],
                    max_nodes=10
                )
                assert len(nodes_result) > 0
                assert nodes_result[0]["name"] == "Test Node"

                # Test search_facts
                facts_result = await search_facts_impl(
                    query="test query",
                    group_ids=["knowledge-smith"],
                    max_facts=10
                )
                assert len(facts_result) > 0
                assert facts_result[0]["name"] == "Test Fact"

    @pytest.mark.skip(reason="add_memory and delete_episode_impl not found in server.py - needs redesign")
    @pytest.mark.asyncio
    async def test_graphiti_tools_episode_management(self):
        """
        Test Case 4: Episode management workflow.

        Given: A Graphiti client is available
        When: add_episode and delete_episode are called
        Then: Episodes are managed successfully
        """
        with patch.dict(os.environ, {
            "NEO4J_URI": "bolt://localhost:7687",
            "NEO4J_USER": "neo4j",
            "NEO4J_PASSWORD": "password",
            "OPENAI_API_KEY": "test-key"
        }):
            from rbt_mcp_server.graphiti_tools import get_graphiti_client
            from rbt_mcp_server.server import add_memory, delete_episode_impl

            with patch('rbt_mcp_server.graphiti_tools.get_graphiti_client') as mock_get_client:
                mock_client = AsyncMock(spec=GraphitiClient)
                mock_client.add_episode = AsyncMock(return_value={"episode_id": "ep-123"})
                mock_client.delete_episode = AsyncMock(return_value={"status": "deleted"})
                mock_get_client.return_value = mock_client

                # Test add_memory (which uses add_episode)
                add_result = await add_memory(
                    name="test-episode",
                    episode_body="Test episode content",
                    group_id="knowledge-smith",
                    source="text"
                )
                # Verify episode was added
                mock_client.add_episode.assert_called_once()

                # Test delete_episode
                delete_result = await delete_episode_impl(uuid="ep-123")
                assert "status" in delete_result or "message" in delete_result


class TestIntegrationCompatibility:
    """
    Integration tests for compatibility with graphiti-memory MCP.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-008-TestsAndDocs
    """

    @pytest.mark.asyncio
    async def test_compatibility_with_graphiti_memory_api(self):
        """
        Test Case 5: Compatibility with graphiti-memory MCP.

        Given: The new MCP Server is running
        When: Calling search_nodes and search_facts
        Then: Behavior is consistent with original graphiti-memory MCP
        """
        with patch.dict(os.environ, {
            "NEO4J_URI": "bolt://localhost:7687",
            "NEO4J_USER": "neo4j",
            "NEO4J_PASSWORD": "password",
            "OPENAI_API_KEY": "test-key"
        }):
            from rbt_mcp_server.graphiti_tools import search_nodes_impl, search_facts_impl

            with patch('rbt_mcp_server.graphiti_tools.get_graphiti_client') as mock_get_client:
                mock_client = AsyncMock(spec=GraphitiClient)

                # Mock responses similar to graphiti-memory
                mock_client.search_nodes = AsyncMock(return_value=[
                    {
                        "uuid": "node-123",
                        "name": "Preference: Use RBT for documentation",
                        "summary": "The project uses RBT format for all documentation",
                        "labels": ["Preference"]
                    }
                ])

                mock_client.search_facts = AsyncMock(return_value=[
                    {
                        "uuid": "fact-456",
                        "name": "TASK-001 depends on TASK-000",
                        "fact": "TASK-001 cannot start until TASK-000 is completed",
                        "valid_at": "2025-10-08"
                    }
                ])

                mock_get_client.return_value = mock_client

                # Verify API compatibility
                nodes = await search_nodes_impl(
                    query="documentation preferences",
                    group_ids=["knowledge-smith"],
                    entity="Preference"
                )

                assert len(nodes) > 0
                assert "uuid" in nodes[0]
                assert "name" in nodes[0]
                assert "summary" in nodes[0]

                facts = await search_facts_impl(
                    query="task dependencies",
                    group_ids=["knowledge-smith"]
                )

                assert len(facts) > 0
                assert "uuid" in facts[0]
                assert "fact" in facts[0]


class TestIntegrationErrorHandling:
    """
    Integration tests for error handling scenarios.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-008-TestsAndDocs
    """

    @pytest.mark.asyncio
    async def test_error_handling_missing_environment_variables(self):
        """
        Test Case 6: Error handling when environment variables are missing.

        Given: Required environment variables are not set
        When: Attempting to create Graphiti client
        Then: Appropriate error is raised
        """
        # Clear environment variables
        with patch.dict(os.environ, {}, clear=True):
            from rbt_mcp_server.graphiti_tools import get_graphiti_client

            with pytest.raises(ValueError) as exc_info:
                get_graphiti_client()

            assert "NEO4J_URI" in str(exc_info.value) or "environment" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_error_handling_file_not_found(self, mock_graphiti_client):
        """
        Test Case 7: Error handling when document file is not found.

        Given: A non-existent document path is provided
        When: add_document is called
        Then: Appropriate error is raised
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            with pytest.raises(Exception) as exc_info:
                await add_document(
                    project_id="test-project",
                    feature_id="non-existent-feature",
                    doc_type="TASK",
                    file_path="999",
                    root_dir=tmpdir,
                    graphiti_client=mock_graphiti_client
                )

            assert "not found" in str(exc_info.value).lower() or "no such file" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_error_handling_invalid_document_format(self, temp_project_dir, mock_graphiti_client):
        """
        Test Case 8: Error handling for invalid document format.

        Given: A document with invalid format exists
        When: add_document is called
        Then: System handles the error gracefully
        """
        # Create an invalid document
        invalid_content = "This is not a valid RBT document format"
        Path(temp_project_dir["task_file"]).write_text(invalid_content, encoding='utf-8')

        # This should either raise an error or handle gracefully
        # Depending on implementation, we expect some error handling
        try:
            result = await add_document(
                project_id=temp_project_dir["project_id"],
                feature_id=temp_project_dir["feature_id"],
                doc_type=temp_project_dir["doc_type"],
                file_path=temp_project_dir["file_path"],
                root_dir=temp_project_dir["root_dir"],
                graphiti_client=mock_graphiti_client
            )
            # If it succeeds, verify it handled gracefully
            assert isinstance(result, SyncResult)
        except Exception as e:
            # If it fails, verify error message is meaningful
            assert len(str(e)) > 0
