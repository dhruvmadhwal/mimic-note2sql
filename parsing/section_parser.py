"""
Section parser for clinical notes with header detection and content extraction.
"""
import re
from collections import OrderedDict
from typing import Dict, List, Union, Tuple

from .canonical_mappings import CANONICAL_MAPPINGS
from .regex_builder import build_header_regex


class SectionParser:
    """Parser for extracting sections from clinical notes."""
    
    def __init__(self):
        """Initialize parser with regex patterns."""
        self.header_regex, self.alias_map = build_header_regex(CANONICAL_MAPPINGS)
    
    def parse_sections(self, text: str) -> Dict[str, Dict[str, Union[str, List[str]]]]:
        """
        Parse note into sections grouped by canonical names.
        
        Args:
            text: Clinical note text to parse
            
        Returns:
            Dictionary with structure: {canonical_name: {matched_alias: content}}
        """
        matches = []
        for match in self.header_regex.finditer(text):
            canonical, alias = self.alias_map[match.lastgroup]
            matches.append((
                match.start(), 
                match.end(), 
                canonical, 
                alias, 
                match.group(0).strip()
            ))
        
        if not matches:
            return {}
        
        matches.sort(key=lambda t: t[0])
        
        result = OrderedDict()
        
        for i, (start, end, canonical, alias, matched_text) in enumerate(matches):
            # Find content between this header and the next
            if i + 1 < len(matches):
                content_end = matches[i + 1][0]
            else:
                content_end = len(text)
            
            content = text[end:content_end].strip()
            
            # Initialize canonical group if not exists
            if canonical not in result:
                result[canonical] = {}
            
            # Add content under the specific alias that was found
            if alias not in result[canonical]:
                result[canonical][alias] = content
            else:
                # If same alias appears multiple times, convert to list
                if isinstance(result[canonical][alias], str):
                    result[canonical][alias] = [result[canonical][alias], content]
                else:
                    result[canonical][alias].append(content)
        
        return result


# Create a global parser instance for backward compatibility
_parser = SectionParser()


def split_sections(text: str) -> Dict[str, Dict[str, Union[str, List[str]]]]:
    """
    Parse note into sections (backward compatibility function).
    
    Args:
        text: Clinical note text to parse
        
    Returns:
        Dictionary with structure: {canonical_name: {matched_alias: content}}
    """
    return _parser.parse_sections(text)