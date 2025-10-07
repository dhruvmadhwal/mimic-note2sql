#!/usr/bin/env python3
"""
Pydantic schema for procedures table (ORIGINAL schema).
"""

from pydantic import BaseModel, Field, RootModel
from typing import Optional, Literal, List, Union


class ProceduresRow(BaseModel):
    """Schema for procedures performed during the encounter."""
    
    # Core fields
    procedure: str = Field(
        description="Short clinician-style procedure name as written"
    )
    
    proc_dt: Optional[str] = Field(
        default=None,
        description="Date/time or relative anchor for the procedure"
    )
    
    service: Optional[str] = Field(
        default=None,
        description="Supervising/performing service"
    )
    
    approach: Optional[Literal["open", "laparoscopic", "endovascular", "percutaneous", "endoscopic", "other"]] = Field(
        default=None,
        description="Procedural approach methodology"
    )
    
    side: Optional[Literal["left", "right", "bilateral", "midline", "n/a", "unknown"]] = Field(
        default=None,
        description="Laterality or anatomical side"
    )
    
    device_implanted: Optional[str] = Field(
        default=None,
        description="Concise description of devices placed during procedure"
    )
    
    anesthesia: Optional[str] = Field(
        default=None,
        description="Type of anesthesia used"
    )
    
    complications: Optional[str] = Field(
        default=None,
        description="Complications that occurred during procedure"
    )
    
    comments: Optional[str] = Field(
        default=None,
        description="Brief free-text remarks that don't fit elsewhere"
    )
    
    unstructured_text: Optional[str] = Field(
        default=None,
        description="Compact semicolon-separated bracketed tags"
    )
    
    # Metadata fields (added by service)
    subject_id: Optional[str] = Field(default=None, description="Patient ID")
    hadm_id: Optional[str] = Field(default=None, description="Hospital admission ID")
    note_id: Optional[str] = Field(default=None, description="Note ID")


class ProceduresRows(RootModel[List[ProceduresRow]]):
    """Schema for multiple procedures - direct list format."""
    pass