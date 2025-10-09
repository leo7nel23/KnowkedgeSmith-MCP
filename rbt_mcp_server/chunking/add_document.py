"""
add_document MCP tool - Main entry point for document chunking and syncing to Graphiti.

@REQ: REQ-graphiti-chunk-mcp
@BP: BP-graphiti-chunk-mcp
@TASK: TASK-006-AddDocument

This module provides the primary interface for adding/updating documents in the Graphiti
knowledge graph. It orchestrates the entire pipeline from document reading to chunk
synchronization.
"""

import logging
from typing import Optional
from pathlib import Path

from ..path_resolver import PathResolver
from .rbt_chunker import RBTChunker
from .markdown_chunker import MarkdownChunker
from .comparator import ChunkComparator
from .graphiti_client import GraphitiClient
from .models import ChunkMetadata, SyncResult

logger = logging.getLogger(__name__)


async def add_document(
    project_id: str,
    feature_id: Optional[str],
    doc_type: Optional[str],
    file_path: Optional[str],
    root_dir: str,
    graphiti_client: GraphitiClient
) -> SyncResult:
    """
    Add or update a document in Graphiti by chunking it and syncing changes.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument

    This is the main entry point for the document chunking and syncing pipeline.
    It performs the following steps:
    1. Resolves document path using PathResolver
    2. Reads document content
    3. Chunks document based on doc_type (RBT or Markdown)
    4. Searches for existing chunks in Graphiti
    5. Compares old and new chunks to identify changes
    6. Synchronizes changes to Graphiti (add/update/delete episodes)
    7. Returns sync results

    Args:
        project_id: Project identifier (e.g., 'knowledge-smith')
        feature_id: Feature identifier (e.g., 'graphiti-chunk-mcp'), optional for general docs
        doc_type: Document type (e.g., 'REQ', 'BP', 'TASK', or custom types like 'Guide')
        file_path: Optional file path for general documents or TASK identifier
        root_dir: Root directory for document resolution
        graphiti_client: GraphitiClient instance for Graphiti operations

    Returns:
        SyncResult containing statistics about added, updated, deleted, and unchanged chunks

    Raises:
        FileNotFoundError: If document file cannot be found
        ValueError: If invalid parameters provided
        RuntimeError: If Graphiti operations fail

    Examples:
        >>> # Add RBT document
        >>> async with GraphitiClient(...) as client:
        ...     result = await add_document(
        ...         project_id="knowledge-smith",
        ...         feature_id="graphiti-chunk-mcp",
        ...         doc_type="TASK",
        ...         file_path="006",
        ...         root_dir="/path/to/docs",
        ...         graphiti_client=client
        ...     )
        ...     print(f"Added: {len(result.added)}, Updated: {len(result.updated)}")

        >>> # Add general Markdown document
        >>> result = await add_document(
        ...     project_id="knowledge-smith",
        ...     feature_id=None,
        ...     doc_type="Guide",
        ...     file_path="architecture/overview.md",
        ...     root_dir="/path/to/docs",
        ...     graphiti_client=client
        ... )
    """
    logger.info(f"Starting add_document: project_id={project_id}, feature_id={feature_id}, "
                f"doc_type={doc_type}, file_path={file_path}")

    try:
        # Step 1: Resolve document path
        logger.debug("Step 1: Resolving document path")
        path_resolver = PathResolver(root_dir=root_dir)
        path_info = path_resolver.resolve(
            project_id=project_id,
            feature_id=feature_id,
            doc_type=doc_type,
            file_path=file_path
        )
        logger.info(f"Resolved path: {path_info.file_path} (is_rbt={path_info.is_rbt}, "
                   f"is_new_file={path_info.is_new_file})")

        # Step 2: Read document content
        logger.debug("Step 2: Reading document content")
        with open(path_info.file_path, 'r', encoding='utf-8') as f:
            document_content = f.read()
        logger.info(f"Read {len(document_content)} characters from document")

        # Step 3: Chunk document based on doc_type
        logger.debug("Step 3: Chunking document")
        new_chunks = _chunk_document(
            document_content=document_content,
            path_info=path_info,
            doc_type=doc_type
        )
        logger.info(f"Created {len(new_chunks)} chunks from document")

        # Step 4: Search for existing chunks in Graphiti
        logger.debug("Step 4: Searching for existing chunks in Graphiti")
        old_chunks = await _search_existing_chunks(
            graphiti_client=graphiti_client,
            new_chunks=new_chunks,
            project_id=project_id
        )
        logger.info(f"Found {len(old_chunks)} existing chunks in Graphiti")

        # Step 5: Compare old and new chunks
        logger.debug("Step 5: Comparing old and new chunks")
        comparator = ChunkComparator()
        sync_result = comparator.compare(old_chunks=old_chunks, new_chunks=new_chunks)
        logger.info(f"Comparison result: {len(sync_result.added)} added, "
                   f"{len(sync_result.updated)} updated, {len(sync_result.deleted)} deleted, "
                   f"{sync_result.unchanged} unchanged")

        # Step 6: Synchronize changes to Graphiti
        logger.debug("Step 6: Synchronizing changes to Graphiti")
        await _sync_chunks_to_graphiti(
            graphiti_client=graphiti_client,
            new_chunks=new_chunks,
            sync_result=sync_result,
            project_id=project_id
        )
        logger.info("Successfully synchronized all changes to Graphiti")

        # Step 7: Return sync results
        logger.info(f"add_document completed successfully. Total chunks: {sync_result.total_chunks}")
        return sync_result

    except FileNotFoundError as e:
        logger.error(f"Document file not found: {e}")
        raise
    except ValueError as e:
        logger.error(f"Invalid parameters: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error in add_document: {e}", exc_info=True)
        raise RuntimeError(f"Failed to add document: {e}") from e


def _chunk_document(
    document_content: str,
    path_info,
    doc_type: Optional[str]
) -> list[ChunkMetadata]:
    """
    Chunk document based on document type.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument

    Args:
        document_content: Raw document content
        path_info: PathInfo object with resolved path information
        doc_type: Document type (None for general markdown files)

    Returns:
        List of ChunkMetadata objects
    """
    # For general files (doc_type=None), derive a type from the file path
    if doc_type is None:
        # Use "General" as default for non-RBT documents
        doc_type = "General"

    # Determine if this is an RBT document
    is_rbt_doc = doc_type in ['REQ', 'BP', 'TASK']

    if is_rbt_doc:
        # Use RBTChunker for RBT documents
        logger.debug(f"Using RBTChunker for doc_type={doc_type}")
        chunker = RBTChunker()
        chunks = chunker.chunk(
            document_content=document_content,
            project_id=path_info.project_id,
            feature_id=path_info.feature_id,
            doc_type=doc_type
        )
    else:
        # Use MarkdownChunker for general documents
        logger.debug(f"Using MarkdownChunker for doc_type={doc_type}")
        chunker = MarkdownChunker()
        chunks = chunker.chunk(
            document_content=document_content,
            project_id=path_info.project_id,
            feature_id=path_info.feature_id,
            doc_type=doc_type,
            file_path=path_info.file_path
        )

    return chunks


async def _search_existing_chunks(
    graphiti_client: GraphitiClient,
    new_chunks: list[ChunkMetadata],
    project_id: str
) -> list[ChunkMetadata]:
    """
    Search for existing chunks in Graphiti by parent_document_id.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument

    This function searches Graphiti for existing chunks that belong to the same
    parent document. It uses the parent_document_id from the new chunks to query.

    Args:
        graphiti_client: GraphitiClient instance
        new_chunks: List of new chunks (used to get parent_document_id)
        project_id: Project identifier for filtering search results

    Returns:
        List of ChunkMetadata objects representing existing chunks
    """
    if not new_chunks:
        return []

    # Get parent_document_id from first chunk (all chunks share the same parent)
    parent_document_id = new_chunks[0].metadata["parent_document_id"]
    logger.debug(f"Searching for existing chunks with parent_document_id={parent_document_id}")

    # Search for chunks with this parent_document_id
    # We search using parent_document_id as the query
    search_results = await graphiti_client.search_nodes(
        query=f"parent_document_id: {parent_document_id}",
        group_ids=[project_id],
        max_nodes=1000  # Set high limit to get all chunks
    )

    # Convert search results back to ChunkMetadata
    # Note: The search returns edge facts, we need to parse chunk metadata from episode content
    old_chunks: list[ChunkMetadata] = []

    # For each search result, we need to get the associated episodes and extract chunk data
    # Since GraphitiClient.search_nodes returns edges, we need a different approach
    # We'll use get_episodes to retrieve chunks stored as episodes
    try:
        episodes = await graphiti_client.get_episodes(
            group_ids=[project_id],
            last_n=1000  # Get many episodes to ensure we capture all chunks
        )

        # Filter episodes by parent_document_id and reconstruct ChunkMetadata
        # Extract project_id+feature_id prefix from parent_document_id for matching
        # Format: parent_document_id = {project_id}+{feature_id}+{doc_type}
        # Format: chunk_id = {project_id}+{feature_id}+{section_id}
        # We match by checking if episode name starts with the same project_id+feature_id prefix
        parent_parts = parent_document_id.split('+')
        if len(parent_parts) < 2:
            logger.warning(f"Invalid parent_document_id format: {parent_document_id}")
            return []

        # Build prefix: project_id + feature_id
        prefix = '+'.join(parent_parts[:2])

        for episode in episodes:
            episode_name = episode.get('name', '')

            # Check if this episode belongs to the same document (same project+feature prefix)
            if episode_name.startswith(prefix + '+'):
                # Try to reconstruct chunk from episode
                # The episode name should be the chunk_id
                chunk_id = episode['name']

                # We need to extract chunk metadata from episode content
                # For simplicity, we'll create a minimal ChunkMetadata
                # In a real implementation, we might store chunk metadata in the episode

                old_chunks.append(ChunkMetadata(
                    metadata={
                        "chunk_id": chunk_id,
                        "parent_document_id": parent_document_id,
                        "project_id": project_id,
                        "feature_id": None,  # Will be parsed from chunk_id
                        "doc_type": '',  # Will be parsed from parent_document_id
                        "section_id": None,
                        "section_title": None,
                        "section_summary": None,
                        "document_metadata": {},
                        "document_info": {}
                    },
                    content=episode.get('content', '')
                ))

    except Exception as e:
        logger.warning(f"Failed to retrieve existing chunks: {e}. Treating as new document.")
        return []

    logger.debug(f"Retrieved {len(old_chunks)} existing chunks")
    return old_chunks


async def _sync_chunks_to_graphiti(
    graphiti_client: GraphitiClient,
    new_chunks: list[ChunkMetadata],
    sync_result: SyncResult,
    project_id: str
) -> None:
    """
    Synchronize chunk changes to Graphiti.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-006-AddDocument

    This function applies the changes identified by ChunkComparator to Graphiti:
    - Added chunks: Create new episodes
    - Updated chunks: Delete old episode and create new one
    - Deleted chunks: Remove episodes

    Args:
        graphiti_client: GraphitiClient instance
        new_chunks: List of new ChunkMetadata objects
        sync_result: SyncResult from comparison
        project_id: Project identifier for group_id

    Raises:
        RuntimeError: If any Graphiti operation fails
    """
    # Build chunk lookup map
    chunk_map = {chunk.metadata["chunk_id"]: chunk for chunk in new_chunks}

    # Handle added chunks
    for chunk_id in sync_result.added:
        chunk = chunk_map[chunk_id]
        logger.debug(f"Adding chunk: {chunk_id}")

        await graphiti_client.add_episode(
            name=chunk.metadata["chunk_id"],
            episode_body=chunk.content,
            source_description=f"Document chunk from {chunk.metadata['doc_type']}",
            group_id=project_id,
            uuid=None  # Let Graphiti generate UUID
        )
        logger.info(f"Added chunk: {chunk_id}")

    # Handle updated chunks
    for chunk_id in sync_result.updated:
        chunk = chunk_map[chunk_id]
        logger.debug(f"Updating chunk: {chunk_id}")

        # Delete old version
        # Note: We need to find the episode UUID for this chunk_id
        # Since we stored chunks with chunk_id as the episode name,
        # we need to search for the episode by name
        try:
            episodes = await graphiti_client.get_episodes(
                group_ids=[project_id],
                last_n=1000
            )

            # Find episode with matching name
            old_episode_uuid = None
            for episode in episodes:
                if episode.get('name') == chunk_id:
                    old_episode_uuid = episode.get('uuid')
                    break

            if old_episode_uuid:
                await graphiti_client.delete_episode(old_episode_uuid)
                logger.debug(f"Deleted old episode for chunk: {chunk_id}")
            else:
                logger.warning(f"Could not find old episode for chunk: {chunk_id}")

        except Exception as e:
            logger.warning(f"Failed to delete old episode for {chunk_id}: {e}")

        # Add new version
        await graphiti_client.add_episode(
            name=chunk.metadata["chunk_id"],
            episode_body=chunk.content,
            source_description=f"Document chunk from {chunk.metadata['doc_type']}",
            group_id=project_id,
            uuid=None
        )
        logger.info(f"Updated chunk: {chunk_id}")

    # Handle deleted chunks
    for chunk_id in sync_result.deleted:
        logger.debug(f"Deleting chunk: {chunk_id}")

        # Find and delete the episode
        try:
            episodes = await graphiti_client.get_episodes(
                group_ids=[project_id],
                last_n=1000
            )

            # Find episode with matching name
            episode_uuid = None
            for episode in episodes:
                if episode.get('name') == chunk_id:
                    episode_uuid = episode.get('uuid')
                    break

            if episode_uuid:
                await graphiti_client.delete_episode(episode_uuid)
                logger.info(f"Deleted chunk: {chunk_id}")
            else:
                logger.warning(f"Could not find episode to delete for chunk: {chunk_id}")

        except Exception as e:
            logger.error(f"Failed to delete chunk {chunk_id}: {e}")
            raise RuntimeError(f"Failed to delete chunk: {e}") from e

    logger.info(f"Synchronization complete: {len(sync_result.added)} added, "
               f"{len(sync_result.updated)} updated, {len(sync_result.deleted)} deleted")
