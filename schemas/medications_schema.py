#!/usr/bin/env python3
"""
Pydantic schemas for the medications table (LLM output → rows).
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, RootModel


class MedicationsRow(BaseModel):
    """Schema for a single row in the medications table."""
    context: Literal["home", "inpatient", "discharge"] = Field(
        ...,
        description='Medication context derived from heading/subheading.'
    )
    drug_generic: Optional[str] = Field(
        None, description="Prefer generic; use brand only if generic absent."
    )
    dose: Optional[str] = Field(
        None, description='Numeric/token dose as written (e.g., "600", "250/50", "taper").'
    )
    unit: Optional[str] = Field(
        None, description='Dose unit when separable (e.g., "mg", "mcg", "cap").'
    )
    route: Optional[str] = Field(
        None, description="Route as written (e.g., PO, IV, SC, IH)."
    )
    freq: Optional[str] = Field(
        None, description="Frequency as written (e.g., BID, Q6H, daily, qhs)."
    )
    prn: bool = Field(
        False, description="True if PRN/as needed is explicitly stated."
    )
    indication: Optional[str] = Field(
        None, description="Short reason if present (e.g., Dyspnea, Anxiety)."
    )
    start_dt: Optional[str] = Field(
        None, description="Start date/direction as written (free text)."
    )
    stop_dt: Optional[str] = Field(
        None, description="Stop date/duration as written (free text)."
    )
    unstructured_text: Optional[str] = Field(
        None,
        description="Concise bracketed tags; e.g., '[brand: Spiriva]; [taper: 30mg x2d → 20mg x2d]'."
    )


class MedicationsResponse(BaseModel):
    """Schema for the LLM response containing medications array."""
    medications: List[MedicationsRow] = Field(
        ...,
        description="Array of medication rows"
    )


class MedicationsRows(RootModel[List[MedicationsRow]]):
    """Schema for multiple medication rows - direct list format."""
    pass
