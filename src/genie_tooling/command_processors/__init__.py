# src/genie_tooling/command_processors/__init__.py
"""Agent-specific command processors."""
from .impl.deep_research_processor import DeepResearchProcessorPlugin

__all__ = ["DeepResearchProcessorPlugin"]