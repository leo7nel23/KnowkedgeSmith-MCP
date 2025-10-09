"""
Markdown chunker that splits documents by h3 headings.

@REQ: REQ-graphiti-chunk-mcp
@BP: BP-graphiti-chunk-mcp
@TASK: TASK-003-MarkdownChunker
"""

import re
from typing import List, Optional
from .models import ChunkMetadata


class MarkdownChunker:
    """
    Chunks Markdown documents by h3 (###) headings.

    @REQ: REQ-graphiti-chunk-mcp
    @BP: BP-graphiti-chunk-mcp
    @TASK: TASK-003-MarkdownChunker

    This chunker identifies ### headings as chunk boundaries and generates
    stable chunk IDs based on heading slugs.
    """

    # Regex pattern to match h3 headings (### heading)
    H3_PATTERN = re.compile(r'^###\s+(.+)$', re.MULTILINE)

    def __init__(self):
        """Initialize the MarkdownChunker."""
        pass

    def chunk(
        self,
        document_content: str,
        project_id: str,
        feature_id: Optional[str],
        doc_type: str,
        file_path: str
    ) -> List[ChunkMetadata]:
        """
        Chunk a Markdown document by h3 headings.

        @REQ: REQ-graphiti-chunk-mcp
        @BP: BP-graphiti-chunk-mcp
        @TASK: TASK-003-MarkdownChunker

        Args:
            document_content: The full Markdown document content
            project_id: Project identifier
            feature_id: Feature identifier (None for general documents)
            doc_type: Document type (REQ/BP/TASK or custom)
            file_path: File path of the document

        Returns:
            List of ChunkMetadata objects, one per h3 section (or one for entire doc if no h3)

        Examples:
            >>> chunker = MarkdownChunker()
            >>> chunks = chunker.chunk(
            ...     "### Introduction\\nSome text\\n### Implementation\\nMore text",
            ...     "knowledge-smith",
            ...     "my-feature",
            ...     "REQ",
            ...     "docs/requirements.md"
            ... )
            >>> len(chunks)
            2
            >>> chunks[0].section_title
            'Introduction'
        """
        chunks: List[ChunkMetadata] = []

        # Find all h3 headings and their positions
        h3_matches = list(self.H3_PATTERN.finditer(document_content))

        if not h3_matches:
            # No h3 headings found - return entire document as one chunk
            chunk_id = self._generate_chunk_id(project_id, feature_id, "document")
            parent_document_id = self._generate_parent_id(project_id, feature_id, doc_type)

            chunks.append(ChunkMetadata(
                metadata={
                    "chunk_id": chunk_id,
                    "parent_document_id": parent_document_id,
                    "project_id": project_id,
                    "feature_id": feature_id,
                    "doc_type": doc_type,
                    "section_id": None,
                    "section_title": None,
                    "section_summary": None,
                    "document_metadata": {"file_path": file_path},
                    "document_info": {"has_h3": False}
                },
                content=document_content
            ))
            return chunks

        # Process each h3 section
        for i, match in enumerate(h3_matches):
            heading_text = match.group(1).strip()
            heading_slug = self._generate_slug(heading_text)

            # Determine content boundaries
            start_pos = match.start()
            end_pos = h3_matches[i + 1].start() if i + 1 < len(h3_matches) else len(document_content)

            # Extract section content
            section_content = document_content[start_pos:end_pos].strip()

            # Generate IDs
            chunk_id = self._generate_chunk_id(project_id, feature_id, heading_slug)
            parent_document_id = self._generate_parent_id(project_id, feature_id, doc_type)

            chunks.append(ChunkMetadata(
                metadata={
                    "chunk_id": chunk_id,
                    "parent_document_id": parent_document_id,
                    "project_id": project_id,
                    "feature_id": feature_id,
                    "doc_type": doc_type,
                    "section_id": heading_slug,
                    "section_title": heading_text,
                    "section_summary": None,
                    "document_metadata": {
                        "file_path": file_path,
                        "section_index": i
                    },
                    "document_info": {"has_h3": True}
                },
                content=section_content
            ))

        return chunks

    def _generate_slug(self, heading_text: str) -> str:
        """
        Generate a URL-friendly slug from heading text.

        @REQ: REQ-graphiti-chunk-mcp
        @BP: BP-graphiti-chunk-mcp
        @TASK: TASK-003-MarkdownChunker

        Args:
            heading_text: The heading text to slugify

        Returns:
            Lowercase slug with special characters removed and spaces replaced with hyphens

        Examples:
            >>> chunker = MarkdownChunker()
            >>> chunker._generate_slug("Hello World!")
            'hello-world'
            >>> chunker._generate_slug("Implementation & Testing")
            'implementation-testing'
            >>> chunker._generate_slug("1. 任務目標與前置")
            '1-任務目標與前置'
        """
        # Convert to lowercase
        slug = heading_text.lower()

        # Replace spaces and underscores with hyphens
        slug = re.sub(r'[\s_]+', '-', slug)

        # Remove special characters except hyphens, alphanumerics, and unicode letters
        slug = re.sub(r'[^\w\-]', '', slug, flags=re.UNICODE)

        # Remove multiple consecutive hyphens
        slug = re.sub(r'-+', '-', slug)

        # Strip leading/trailing hyphens
        slug = slug.strip('-')

        return slug

    def _generate_chunk_id(
        self,
        project_id: str,
        feature_id: Optional[str],
        heading_slug: str
    ) -> str:
        """
        Generate a stable chunk ID.

        @REQ: REQ-graphiti-chunk-mcp
        @BP: BP-graphiti-chunk-mcp
        @TASK: TASK-003-MarkdownChunker

        Args:
            project_id: Project identifier
            feature_id: Feature identifier (None for general documents)
            heading_slug: Slugified heading text

        Returns:
            Chunk ID in format: {project_id}+{feature_id or 'general'}+{heading_slug}

        Examples:
            >>> chunker = MarkdownChunker()
            >>> chunker._generate_chunk_id("knowledge-smith", "my-feature", "introduction")
            'knowledge-smith+my-feature+introduction'
            >>> chunker._generate_chunk_id("knowledge-smith", None, "overview")
            'knowledge-smith+general+overview'
        """
        feature_part = feature_id if feature_id else "general"
        return f"{project_id}+{feature_part}+{heading_slug}"

    def _generate_parent_id(
        self,
        project_id: str,
        feature_id: Optional[str],
        doc_type: str
    ) -> str:
        """
        Generate parent document ID.

        @REQ: REQ-graphiti-chunk-mcp
        @BP: BP-graphiti-chunk-mcp
        @TASK: TASK-003-MarkdownChunker

        Args:
            project_id: Project identifier
            feature_id: Feature identifier (None for general documents)
            doc_type: Document type

        Returns:
            Parent ID in format: {project_id}+{feature_id or 'general'}+{doc_type}

        Examples:
            >>> chunker = MarkdownChunker()
            >>> chunker._generate_parent_id("knowledge-smith", "my-feature", "REQ")
            'knowledge-smith+my-feature+REQ'
            >>> chunker._generate_parent_id("knowledge-smith", None, "Guide")
            'knowledge-smith+general+Guide'
        """
        feature_part = feature_id if feature_id else "general"
        return f"{project_id}+{feature_part}+{doc_type}"
