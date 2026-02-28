"""
Abstract base class for ingestion strategies.

Each strategy encapsulates a complete pipeline that takes scanned files
and a configuration dict, and yields IngestProgress events.

To add a new ingestion method:
  1. Create a module in this package (e.g. chroma.py)
  2. Subclass IngestStrategy and implement `run`
  3. Register the class in __init__.py STRATEGIES dict
"""

from abc import ABC, abstractmethod
from typing import AsyncGenerator

from models.ingest_models import IngestProgress, ScannedFile


class IngestStrategy(ABC):
    """Base class for all ingestion strategies."""

    @abstractmethod
    async def run(
        self,
        files: list[ScannedFile],
        config: dict,
    ) -> AsyncGenerator[IngestProgress, None]:
        """
        Execute the ingestion pipeline.

        Args:
            files:  List of scanned files to process.
            config: Strategy-specific configuration dict built by the endpoint
                    from the IngestRunRequest fields.

        Yields:
            IngestProgress events describing pipeline progress.
        """
        ...
