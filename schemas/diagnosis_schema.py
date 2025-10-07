"""
Pydantic schemas for diagnosis impression table extraction from MIMIC clinical notes.
"""

from pydantic import BaseModel, Field, RootModel
from typing import List, Optional, Literal


class DiagnosisImpressionRow(BaseModel):
    """Schema for a single diagnosis impression table row."""
    
    diagnosis_type: Literal[
        "discharge_primary", "discharge_secondary", "admission", 
        "hospital_problem", "ruled_out", "other"
    ] = Field(
        ...,
        description="Type of diagnosis based on section and context"
    )
    dx_text: str = Field(
        ...,
        description="The human-readable diagnosis (verbatim, minimal normalization)"
    )
    icd10_candidate: Optional[str] = Field(
        None,
        description="ICD-10-CM candidate code if explicitly present or highly confident; else null"
    )
    primary: bool = Field(
        ...,
        description="True if explicitly marked as primary/final/discharge primary diagnosis"
    )
    ruled_out: bool = Field(
        ...,
        description="True if text clearly indicates exclusion (rule out, R/O, no evidence of, unlikely)"
    )
    unstructured_text: Optional[str] = Field(
        None,
        description="Concise bracketed tags only (no prose)"
    )
    
    # Metadata fields (added by processor)
    subject_id: Optional[str] = Field(None, description="Patient subject ID")
    hadm_id: Optional[str] = Field(None, description="Hospital admission ID")
    note_id: Optional[str] = Field(None, description="Note identifier")


class DiagnosisImpressionRows(RootModel[List[DiagnosisImpressionRow]]):
    """Schema for multiple diagnosis impression table rows - direct list format."""
    pass