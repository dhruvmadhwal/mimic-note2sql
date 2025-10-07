#!/usr/bin/env python3
"""
Pydantic schemas for the medical history table (PMH/PSH/Family unified).
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, RootModel


class MedicalHistoryRow(BaseModel):
    """Schema for a single row in the medical history table."""
    
    history_type: Literal["pmh", "psh", "family"] = Field(
        ...,
        description="Type of history: pmh (Past Medical History), psh (Past Surgical History), or family (Family History)"
    )
    condition_or_procedure: str = Field(
        ...,
        description="Disease/condition for PMH, procedure name for PSH, or family condition for family history"
    )
    status: Optional[Literal["active", "resolved", "unknown"]] = Field(
        None,
        description="Status of condition: active, resolved, unknown, or null"
    )
    year: Optional[int] = Field(
        None,
        description="4-digit year if explicitly stated, else null"
    )
    relative: Optional[Literal["mother", "father", "sibling", "child", "grandparent", "other"]] = Field(
        None,
        description="Family relationship (for family history only), else null"
    )
    age_at_onset: Optional[int] = Field(
        None,
        description="Age at onset for family history, else null"
    )
    side: Optional[Literal["left", "right", "bilateral", "unknown"]] = Field(
        None,
        description="Laterality for surgical procedures (PSH only), else null"
    )
    comments: Optional[str] = Field(
        None,
        description="Brief free text for essential extra context"
    )
    unstructured_text: Optional[str] = Field(
        None,
        description="Concise, semicolon-separated bracketed tags only (no prose)"
    )
    
    # Metadata fields (added by processor)
    subject_id: Optional[str] = Field(None, description="Patient subject ID")
    hadm_id: Optional[str] = Field(None, description="Hospital admission ID")
    note_id: Optional[str] = Field(None, description="Note identifier")


class MedicalHistoryRows(RootModel[List[MedicalHistoryRow]]):
    """Schema for multiple medical history rows - direct list format."""
    pass