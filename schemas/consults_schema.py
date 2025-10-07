#!/usr/bin/env python3
"""
Pydantic schema for consults table (LEAN schema).
"""

from pydantic import BaseModel, Field, RootModel
from typing import Optional, Literal, List, Union


class ConsultsRow(BaseModel):
    """Schema for consults extracted from clinical notes (LEAN schema)."""
    
    # Core fields
    consult_service: str = Field(
        description="Consulting service name (e.g., ID, Cardiology, Nephrology, PT/OT)"
    )
    
    consult_dt: Optional[str] = Field(
        default=None,
        description="Date/time or relative anchor for the consult"
    )
    
    priority: Optional[Literal["routine", "urgent", "stat", "unknown"]] = Field(
        default=None,
        description="Priority level of the consult"
    )
    
    reason: Optional[str] = Field(
        default=None,
        description="Clinical question or indication for the consult"
    )
    
    recommendations: Optional[str] = Field(
        default=None,
        description="Bottom-line recommendations from the consultant"
    )
    
    followup_needed: Optional[str] = Field(
        default=None,
        description="Whether follow-up is needed and specifics"
    )
    
    disposition: Optional[str] = Field(
        default=None,
        description="Service's follow status (e.g., sign-off, continue to follow)"
    )
    
    status: Optional[Literal["requested", "acknowledged", "seen", "signed_off", "following", "unknown"]] = Field(
        default=None,
        description="Stage of the consult process"
    )
    
    adoption_status: Optional[Literal["proposed", "enacted_inpatient", "enacted_discharge", "not_adopted", "unknown"]] = Field(
        default=None,
        description="Whether recommendations were acted upon"
    )
    
    source_section: Optional[str] = Field(
        default=None,
        description="Source section for the consult information"
    )
    
    unstructured_text: Optional[str] = Field(
        default=None,
        description="Compact semicolon-separated bracketed tags"
    )
    
    # Metadata fields (added by service)
    subject_id: Optional[str] = Field(default=None, description="Patient ID")
    hadm_id: Optional[str] = Field(default=None, description="Hospital admission ID")
    note_id: Optional[str] = Field(default=None, description="Note ID")


class ConsultsRows(RootModel[List[ConsultsRow]]):
    """Schema for multiple consults - direct list format."""
    pass