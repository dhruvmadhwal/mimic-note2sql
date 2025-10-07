"""
Regex pattern builder for clinical note section headers.
"""
import re
from typing import Dict, List, Tuple


def alias_to_pattern(alias: str) -> str:
    """Convert an alias to a regex pattern."""
    alias_clean = alias.strip()
    token = alias_clean.rstrip(":")
    
    # Check if it's a single word/token
    is_single_token = not re.search(r"[ \-–—_/]", token)
    
    # Ambiguous single words that need colons
    ambiguous_words = {
        # Very common words
        "diagnosis", "diagnoses", "impression", "imaging", "results", 
        "studies", "code", "vitals", "labs", "course", "problems",
        "social", "allergy", "allergies", "habits", "instructions", 
        "operations",
        # Medical terms that appear in text
        "meds", "medications", "procedures", "consults", 
        "consultations", "disposition", "dispo", 
        "laboratory", "radiology", "labwork"
    }
    
    # Short abbreviations need colons
    is_short_abbrev = len(token) <= 3
    
    # Require colon if: single token AND (short OR ambiguous)
    needs_colon = is_single_token and (
        is_short_abbrev or 
        token.lower() in ambiguous_words
    )
    
    parts = re.split(r"[ \-–—_/]+", token)
    mid = r"\s*[-–—_/]?\s*".join(map(re.escape, parts)) if len(parts) > 1 else re.escape(parts[0])
    
    if needs_colon:
        return rf"^\s*(?:{mid})\s*:\s*$"  # REQUIRE colon
    else:
        return rf"^\s*(?:{mid})\s*[:\-–—]?\s*$"  # colon optional


def build_header_regex(canonical_aliases: Dict[str, List[str]]) -> Tuple[re.Pattern, Dict[str, Tuple[str, str]]]:
    """Build regex with groups that capture both canonical name and matched alias."""
    patterns = []
    alias_to_canonical = {}
    counter = 0
    
    for canonical, aliases in canonical_aliases.items():
        for alias in aliases:
            if not alias.strip():
                continue
            pattern = alias_to_pattern(alias)
            
            # Create unique group name with counter
            base_name = re.sub(r'\W+', '_', canonical).strip('_')
            group_name = f"g{counter}_{base_name}"
            counter += 1
            
            patterns.append(f"(?P<{group_name}>{pattern})")
            alias_to_canonical[group_name] = (canonical, alias)
    
    if not patterns:
        return re.compile(r"$^"), {}
    
    union = re.compile("|".join(patterns), flags=re.IGNORECASE | re.MULTILINE)
    return union, alias_to_canonical