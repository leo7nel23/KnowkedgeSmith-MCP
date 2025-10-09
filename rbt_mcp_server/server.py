"""
MCP Server for Graphiti Memory and Document Chunking.

@REQ: REQ-graphiti-chunk-mcp
@BP: BP-graphiti-chunk-mcp

Provides MCP tool functions for graph-based memory operations.
Editor tools have been archived (see tag v-with-editor for restoration).
"""

from typing import Optional, Dict, Any, List
from mcp.server.fastmcp import FastMCP

from . import graphiti_tools


# Initialize MCP server
mcp = FastMCP("graphiti-memory-server")


# ========== Graphiti Memory Tools ==========

@mcp.tool()
async def search_memory_nodes(
    query: str,
    group_ids: Optional[List[str]] = None,
    max_nodes: int = 10,
    center_node_uuid: Optional[str] = None,
    entity: str = "",
) -> List[Dict[str, Any]]:
    """
    Search the graph memory for relevant node summaries.

    These contain a summary of all of a node's relationships with other nodes.

    Note: entity is a single entity type to filter results (permitted: "Preference", "Procedure").

    Args:
        query: The search query
        group_ids: Optional list of group IDs to filter results
        max_nodes: Maximum number of nodes to return (default: 10)
        center_node_uuid: Optional UUID of a node to center the search around
        entity: Optional single entity type to filter results (permitted: "Preference", "Procedure")

    Returns:
        List of node dictionaries containing search results

    Example:
        search_memory_nodes(
            query="project architecture decisions",
            group_ids=["knowledge-smith"],
            max_nodes=5
        )

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-007-MCPTools
    """
    return await graphiti_tools.search_nodes_impl(
        query=query,
        group_ids=group_ids,
        max_nodes=max_nodes,
        center_node_uuid=center_node_uuid,
        entity=entity,
    )


@mcp.tool()
async def search_memory_facts(
    query: str,
    group_ids: Optional[List[str]] = None,
    max_facts: int = 10,
    center_node_uuid: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Search the graph memory for relevant facts.

    Args:
        query: The search query
        group_ids: Optional list of group IDs to filter results
        max_facts: Maximum number of facts to return (default: 10)
        center_node_uuid: Optional UUID of a node to center the search around

    Returns:
        List of fact dictionaries containing search results

    Example:
        search_memory_facts(
            query="implementation dependencies",
            group_ids=["knowledge-smith"],
            max_facts=10
        )

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-007-MCPTools
    """
    return await graphiti_tools.search_facts_impl(
        query=query,
        group_ids=group_ids,
        max_facts=max_facts,
        center_node_uuid=center_node_uuid,
    )


@mcp.tool()
async def get_episodes(
    group_id: Optional[str] = None,
    last_n: int = 10,
) -> List[Dict[str, Any]]:
    """
    Get the most recent memory episodes for a specific group.

    Args:
        group_id: ID of the group to retrieve episodes from. If not provided, uses the default group_id.
        last_n: Number of most recent episodes to retrieve (default: 10)

    Returns:
        List of episode dictionaries

    Example:
        get_episodes(group_id="knowledge-smith", last_n=5)

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-007-MCPTools
    """
    return await graphiti_tools.get_episodes_impl(
        group_id=group_id,
        last_n=last_n,
    )


@mcp.tool()
async def delete_episode(uuid: str) -> Dict[str, str]:
    """
    Delete an episode from the graph memory.

    Args:
        uuid: UUID of the episode to delete

    Returns:
        Success message dictionary

    Example:
        delete_episode(uuid="episode-uuid-123")

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-007-MCPTools
    """
    return await graphiti_tools.delete_episode_impl(uuid=uuid)


@mcp.tool()
async def delete_entity_edge(uuid: str) -> Dict[str, str]:
    """
    Delete an entity edge from the graph memory.

    Args:
        uuid: UUID of the entity edge to delete

    Returns:
        Success message dictionary

    Example:
        delete_entity_edge(uuid="edge-uuid-123")

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-007-MCPTools
    """
    return await graphiti_tools.delete_entity_edge_impl(uuid=uuid)


# ========== Main Entry Point ==========

def main():
    """
    Main entry point for MCP server.

    Runs server with stdio transport (default for FastMCP).

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    """
    mcp.run()


if __name__ == "__main__":
    main()
