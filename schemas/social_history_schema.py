#!/usr/bin/env python3
"""
Pydantic schemas for the social_history table.
"""

from typing import Optional, List, Literal, Union
from pydantic import BaseModel, Field, RootModel


class SocialHistoryRow(BaseModel):
    """Schema for a single row in the social_history table."""
    
    tobacco_use: Optional[Literal["current", "former", "never", "unknown"]] = Field(
        None,
        description="Tobacco use status"
    )
    pack_years: Optional[float] = Field(
        None,
        description="Numeric total pack-years if explicitly stated; else null"
    )
    alcohol_use: Optional[Literal["none", "social", "moderate", "heavy", "unknown"]] = Field(
        None,
        description="Alcohol use classification"
    )
    drug_use: Optional[str] = Field(
        None,
        description="Semicolon-separated list of substances if present (e.g., 'marijuana; cocaine; opioids'). 'none' if explicitly denies, null if unknown/unclear"
    )
    living_situation: Optional[Literal["alone", "with_family", "assisted", "homeless", "other"]] = Field(
        None,
        description="Living arrangement classification"
    )
    support_system: Optional[str] = Field(
        None,
        description="Brief text describing support system (e.g., 'daughter nearby', 'home aide M/W/F')"
    )
    occupation: Optional[str] = Field(
        None,
        description="Brief text describing occupation (e.g., 'retired teacher', 'construction worker')"
    )
    language: Optional[str] = Field(
        None,
        description="Primary language as written (e.g., 'Spanish'); interpreter needs go to tags"
    )
    transportation: Optional[Union[Literal["yes", "no", "unknown"], str]] = Field(
        None,
        description="Transportation availability: 'yes' if reliable, 'no' if lacks transport, 'unknown' if unclear, otherwise short text"
    )
    food_security: Optional[Literal["secure", "insecure", "unknown"]] = Field(
        None,
        description="Food security status based on explicit SDoH language"
    )
    unstructured_text: Optional[str] = Field(
        None,
        description="Concise, semicolon-separated bracketed tags only (no prose)"
    )
    
    # Metadata fields (added by processor)
    subject_id: Optional[str] = Field(None, description="Patient subject ID")
    hadm_id: Optional[str] = Field(None, description="Hospital admission ID")
    note_id: Optional[str] = Field(None, description="Note identifier")


class SocialHistoryRows(RootModel[List[SocialHistoryRow]]):
    """Schema for multiple social history rows - direct list format."""
    pass