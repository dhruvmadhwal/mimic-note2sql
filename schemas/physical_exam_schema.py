"""
Pydantic schemas for physical exam table extraction (TALL row-per-system schema).
"""

from pydantic import BaseModel, Field, RootModel
from typing import Optional, Literal, List


class PhysicalExamRow(BaseModel):
    """Schema for a single physical exam row (one row per system)."""
    
    exam_context: Optional[Literal["admission", "discharge", "ed", "consult", "progress", "other"]] = Field(
        default=None,
        description="Context of the physical exam"
    )
    
    exam_dt: Optional[str] = Field(
        default=None,
        description="Date/time or relative anchor for the exam"
    )
    
    system: Literal["general", "heent", "eyes", "neck", "cv", "resp", "gi", "gu", "msk", "skin", "neuro", "psych", "other"] = Field(
        description="Physical exam system being examined"
    )
    
    normal: Optional[bool] = Field(
        default=None,
        description="Whether the system is normal (true), abnormal (false), or not documented (null)"
    )
    
    findings: Optional[str] = Field(
        default=None,
        description="Concise clinician-style summary for that system"
    )
    
    source_section: Optional[str] = Field(
        default=None,
        description="Source section for the exam information"
    )
    
    unstructured_text: Optional[str] = Field(
        default=None,
        description="Compact semicolon-separated bracketed tags only (no prose)"
    )
    
    # Metadata fields (added by service)
    subject_id: Optional[str] = Field(default=None, description="Patient ID")
    hadm_id: Optional[str] = Field(default=None, description="Hospital admission ID")
    note_id: Optional[str] = Field(default=None, description="Note ID")


class PhysicalExamRows(RootModel[List[PhysicalExamRow]]):
    """Schema for multiple physical exam rows - direct list format."""
    pass

