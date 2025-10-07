#!/usr/bin/env python3
"""
Pydantic schemas for the allergies table.
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, RootModel


class AllergiesRow(BaseModel):
    """Schema for a single row in the allergies table."""
    
    status: Literal["nkda", "has_allergy", "unknown"] = Field(
        ..., 
        description='One of: "nkda", "has_allergy", or "unknown"'
    )
    allergen: Optional[str] = Field(
        None,
        description="Drug/agent name or class as written (lowercase)"
    )
    reaction: Optional[str] = Field(
        None, 
        description="Concise reaction(s) as written; if multiple, join with '; '"
    )
    severity: Literal["mild", "moderate", "severe", "unknown"] = Field(
        "unknown",
        description='One of: "mild", "moderate", "severe", or "unknown"'
    )
    onset: Optional[str] = Field(
        None, 
        description="Free text timing if present (e.g., 'childhood', '2018', 'immediate', 'delayed')"
    )
    unstructured_text: Optional[str] = Field(
        None,
        description="Concise, semicolon-separated bracketed tags only (no prose)"
    )
    
    # Metadata fields (added by processor)
    subject_id: Optional[str] = Field(None, description="Patient subject ID")
    hadm_id: Optional[str] = Field(None, description="Hospital admission ID")
    note_id: Optional[str] = Field(None, description="Note ID from the source data")


class AllergiesRows(RootModel[List[AllergiesRow]]):
    """Schema for multiple allergy rows - direct list format."""
    pass