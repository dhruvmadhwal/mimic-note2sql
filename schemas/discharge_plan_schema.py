#!/usr/bin/env python3
"""
Pydantic schemas for the discharge_plan table (FLAT minimal schema, no JSON blobs).
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, RootModel


class DischargePlanRow(BaseModel):
    """Schema for a single row in the discharge_plan table (FLAT minimal schema)."""
    
    disposition_enum: Literal["home", "snf", "rehab", "ltac", "transfer", "expired", "ama", "other"] = Field(
        description="Discharge disposition enumeration"
    )
    
    destination_facility: Optional[str] = Field(
        default=None,
        description="Specific facility name if applicable"
    )
    
    home_services: Optional[List[str]] = Field(
        default=None,
        description="List of home services (PT, OT, Home RN, etc.)"
    )
    
    followup_who: Optional[str] = Field(
        default=None,
        description="Primary follow-up provider or service"
    )
    
    followup_where: Optional[str] = Field(
        default=None,
        description="Primary follow-up location"
    )
    
    followup_when: Optional[str] = Field(
        default=None,
        description="Primary follow-up timing"
    )
    
    followup_appointment_dt: Optional[str] = Field(
        default=None,
        description="Primary follow-up appointment date/time"
    )
    
    code: Optional[Literal["full", "dnr", "dni", "dnr_dni", "comfort_only", "other"]] = Field(
        default=None,
        description="Code status designation"
    )
    
    language: Optional[str] = Field(
        default=None,
        description="Primary language for instructions"
    )
    
    unstructured_text: Optional[str] = Field(
        default=None,
        description="Semicolon-separated bracketed tags for additional context"
    )
    
    # Metadata fields (added by service)
    subject_id: Optional[str] = Field(default=None, description="Patient ID")
    hadm_id: Optional[str] = Field(default=None, description="Hospital admission ID")
    note_id: Optional[str] = Field(default=None, description="Note ID")


class DischargePlanRows(RootModel[List[DischargePlanRow]]):
    """Schema for multiple discharge plan rows - direct list format."""
    pass
