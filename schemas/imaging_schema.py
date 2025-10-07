#!/usr/bin/env python3
"""
Pydantic schema for imaging table.
"""

from pydantic import BaseModel, Field, RootModel
from typing import Optional, Literal, Union, List


class ImagingRow(BaseModel):
    """Schema for imaging studies extracted from clinical notes."""
    
    # Core fields
    modality: Optional[Literal["xray", "ct", "mri", "us", "pet", "echo", "ekg", "other"]] = Field(
        default=None,
        description="Imaging modality type"
    )
    
    body_part: Optional[str] = Field(
        default=None,
        description="Concise anatomic region being imaged"
    )
    
    study_dt: Optional[str] = Field(
        default=None,
        description="Date/time/relative anchor for the study"
    )
    
    impression: Optional[str] = Field(
        default=None,
        description="Brief clinician-style bottom line conclusion"
    )
    
    findings: Optional[str] = Field(
        default=None,
        description="Optional supporting details if present"
    )
    
    result_flag: Optional[Literal["normal", "abnormal", "unclear", "not_stated"]] = Field(
        default=None,
        description="Overall result interpretation"
    )
    
    unstructured_text: Optional[str] = Field(
        default=None,
        description="Concise semicolon-separated bracketed tags"
    )
    
    # Metadata fields (added by service)
    subject_id: Optional[str] = Field(default=None, description="Patient ID")
    hadm_id: Optional[str] = Field(default=None, description="Hospital admission ID")
    note_id: Optional[str] = Field(default=None, description="Note ID")


class ImagingRows(RootModel[List[ImagingRow]]):
    """Schema for multiple imaging studies - direct list format."""
    pass