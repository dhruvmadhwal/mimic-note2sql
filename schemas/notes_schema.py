#!/usr/bin/env python3
"""
Pydantic schemas for the notes table.
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class NotesRow(BaseModel):
    """Schema for a single row in the notes table."""
    
    subject_id: Optional[str] = Field(None, description="Patient subject ID")
    hadm_id: Optional[str] = Field(None, description="Hospital admission ID")
    charttime: Optional[str] = Field(None, description="Chart time (ISO 8601 or null)")
    chief_complaint: Optional[str] = Field(None, description="Chief complaint or reason for visit")


class NotesRows(BaseModel):
    """Schema for multiple notes."""
    notes: List[NotesRow] = Field(default_factory=list, description="List of notes")