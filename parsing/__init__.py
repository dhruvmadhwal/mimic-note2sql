"""
Parsing module for clinical note section extraction.

This module provides a modular approach to parsing clinical notes and extracting
structured sections based on header patterns and canonical mappings.

Main components:
- canonical_mappings: Section name mappings and aliases
- regex_builder: Pattern building for header detection
- section_parser: Core parsing logic
- note_processor: High-level interface

Usage:
    from parsing import split_sections, process_note
    
    # Legacy function (backward compatibility)
    sections = split_sections(note_text)
    
    # New interface
    sections = process_note(note_text)
"""

# Import key functions for easy access
from .section_parser import split_sections
from .note_processor import process_note, NoteProcessor
from .canonical_mappings import CANONICAL_MAPPINGS

__all__ = [
    'split_sections',
    'process_note', 
    'NoteProcessor',
    'CANONICAL_MAPPINGS'
]