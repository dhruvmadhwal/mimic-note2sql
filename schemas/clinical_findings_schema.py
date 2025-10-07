#!/usr/bin/env python3
"""
Pydantic schema for clinical findings table.
"""

from pydantic import BaseModel, Field, RootModel
from typing import Optional, Literal, Union, List


class ClinicalFindingsRow(BaseModel):
    """Schema for clinical findings extracted from clinical notes."""
    
    # Core fields
    domain: Literal["labs", "vitals", "micro", "ekg", "other"] = Field(
        description="Modality bucket for the clinical finding"
    )
    
    name: str = Field(
        description="Test/measure label (e.g., Hgb, WBC, Na, Temp, BP, Blood Cultures)"
    )
    
    value: Optional[str] = Field(
        default=None,
        description="Numeric or textual token as written, preserving symbols"
    )
    
    units: Optional[str] = Field(
        default=None,
        description="Units as written (e.g., g/dL, mmHg, %) or null if not applicable"
    )
    
    interp: Optional[Literal["high", "low", "pos", "neg", "nml", "abnl", "unknown"]] = Field(
        default=None,
        description="Interpretation mapping for common adjectives"
    )
    
    when: Optional[str] = Field(
        default=None,
        description="Explicit time or relative anchor as written"
    )
    
    source_section: Optional[str] = Field(
        default=None,
        description="Originating section label"
    )
    
    unstructured_text: Optional[str] = Field(
        default=None,
        description="Concise semicolon-separated bracketed tags"
    )
    
    # Metadata fields (added by service)
    subject_id: Optional[str] = Field(default=None, description="Patient ID")
    hadm_id: Optional[str] = Field(default=None, description="Hospital admission ID")
    note_id: Optional[str] = Field(default=None, description="Note ID")


class ClinicalFindingsRows(RootModel[List[ClinicalFindingsRow]]):
    """Schema for multiple clinical findings - direct list format."""
    pass