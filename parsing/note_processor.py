"""
Main note processor for clinical note parsing.
Provides simple interface for extracting sections from clinical notes.
"""
from typing import Dict, List, Union

from .section_parser import SectionParser


class NoteProcessor:
    """High-level interface for processing clinical notes."""
    
    def __init__(self):
        """Initialize note processor."""
        self.parser = SectionParser()
    
    def extract_sections(self, note_text: str) -> Dict[str, Dict[str, Union[str, List[str]]]]:
        """
        Extract sections from a clinical note.
        
        Args:
            note_text: Raw clinical note text
            
        Returns:
            Dictionary with structure: {canonical_name: {matched_alias: content}}
        """
        if not note_text or not note_text.strip():
            return {}
        
        return self.parser.parse_sections(note_text)
    
    def get_section_content(self, sections: Dict[str, Dict[str, Union[str, List[str]]]], 
                           canonical_name: str) -> Union[str, List[str], None]:
        """
        Get content for a specific canonical section.
        
        Args:
            sections: Parsed sections from extract_sections()
            canonical_name: The canonical section name to retrieve
            
        Returns:
            Section content as string or list of strings, or None if not found
        """
        if canonical_name not in sections:
            return None
        
        # Combine all aliases for this canonical section
        section_dict = sections[canonical_name]
        if not section_dict:
            return None
        
        # If only one alias, return its content directly
        if len(section_dict) == 1:
            return list(section_dict.values())[0]
        
        # Multiple aliases - combine content
        combined_content = []
        for alias, content in section_dict.items():
            if isinstance(content, list):
                combined_content.extend(content)
            else:
                combined_content.append(content)
        
        return combined_content if len(combined_content) > 1 else combined_content[0]
    
    def list_available_sections(self, sections: Dict[str, Dict[str, Union[str, List[str]]]]) -> List[str]:
        """
        List all canonical section names found in the parsed sections.
        
        Args:
            sections: Parsed sections from extract_sections()
            
        Returns:
            List of canonical section names
        """
        return list(sections.keys())


# Create a global processor instance for simple usage
_processor = NoteProcessor()


def process_note(note_text: str) -> Dict[str, Dict[str, Union[str, List[str]]]]:
    """
    Simple function to process a clinical note (backward compatibility).
    
    Args:
        note_text: Raw clinical note text
        
    Returns:
        Dictionary with structure: {canonical_name: {matched_alias: content}}
    """
    return _processor.extract_sections(note_text)