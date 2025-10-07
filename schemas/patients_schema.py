#!/usr/bin/env python3
"""
Pydantic schema for patients table.
"""

from pydantic import BaseModel, Field
from typing import Optional


class PatientsRow(BaseModel):
    """Schema for patients table extracted from dataset."""
    
    subject_id: str = Field(
        description="Patient subject ID"
    )
    
    gender: Optional[str] = Field(
        default=None,
        description="Patient gender"
    )
    
    anchor_age: Optional[int] = Field(
        default=None,
        description="Patient anchor age"
    )
    
    anchor_year: Optional[int] = Field(
        default=None,
        description="Patient anchor year"
    )
    
    anchor_year_group: Optional[str] = Field(
        default=None,
        description="Patient anchor year group"
    )
    
    dod: Optional[str] = Field(
        default=None,
        description="Date of death (if applicable)"
    )