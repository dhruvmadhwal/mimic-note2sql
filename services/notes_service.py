#!/usr/bin/env python3
"""
Service for extracting notes data and chief complaint from clinical notes.
"""

import pandas as pd
import json
import logging
from typing import List, Dict, Any, Optional, Union
from langchain_google_vertexai import ChatVertexAI
from langchain.schema import SystemMessage, HumanMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError, BaseModel, Field
from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE

from schemas.notes_schema import NotesRow

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Chief Complaint Schema for LLM extraction
class ChiefComplaintExtraction(BaseModel):
    """Schema for chief complaint extraction."""
    chief_complaint: str = Field(description="Concise chief complaint or reason for visit (≤120 chars)")


# Chief Complaint Prompts
CHIEF_COMPLAINT_SYSTEM_MSG = """
Extract a concise Chief Complaint (CC) from clinical notes.

Return ONLY:
{"chief_complaint": "string"}
or {"chief_complaint": ""} if none can be confidently extracted.

Rules:
- Prefer the FIRST non-empty line under a CC/Reason header:
  headings: "Chief Complaint", "CC", "C.C.", "Reason for Admission/Visit/Presentation".
- If no header, fallback to HPI/triage: first sentence matching
  "presents with|presenting with|here for|came for|due to <phrase>" → use <phrase>.
- Keep ≤120 chars, concise, no trailing period. Don't expand acronyms.
- Split clear lists by comma/semicolon/" and " → join with "; ".
- Ignore negated lines (e.g., "denies chest pain").
- Do NOT invent, summarize, or diagnose; use the patient's presenting complaint text.
"""

CHIEF_COMPLAINT_PROMPT_TEMPLATE = """
INPUT
CHIEF_COMPLAINT_DICT (dict of {{subheading→text}}):
{CHIEF_COMPLAINT_JSON}

FALLBACK (use ONLY if no CC header is present)
HPI_DICT: {HPI_JSON}
ED_TRIAGE_DICT: {ED_TRIAGE_JSON}

OUTPUT
Return ONLY:
[
  {{"chief_complaint": "string"}}
]
or [] if not found.
"""


class NotesService:
    """Service for extracting notes metadata from CSV and chief complaint via LLM."""
    
    def __init__(self, csv_path: str = "data/mimic_data.csv"):
        """Initialize the service with CSV path and LLM."""
        self.csv_path = csv_path
        
        # Initialize LLM for chief complaint extraction
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            location="us-central1",
            temperature=TEMPERATURE
        )
        # Set up structured output parser for chief complaint
        self.parser = JsonOutputParser(pydantic_object=ChiefComplaintExtraction)
    
    def _extract_chief_complaint_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract relevant sections for chief complaint extraction."""
        sections = {}
        
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Chief Complaint",
            "HPI", 
            "ED Triage"
        ]
        
        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))
        return sections
    
    def _extract_chief_complaint_with_llm(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Optional[str]:
        """Extract chief complaint using LLM."""
        try:
            
            # Extract relevant sections
            sections = self._extract_chief_complaint_sections(segmentation_json)
            
            # Format the prompt
            user_message = CHIEF_COMPLAINT_PROMPT_TEMPLATE.format(
                CHIEF_COMPLAINT_JSON=sections.get("Chief Complaint", "{}"),
                HPI_JSON=sections.get("HPI", "{}"),
                ED_TRIAGE_JSON=sections.get("ED Triage", "{}")
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{CHIEF_COMPLAINT_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages
            messages = [
                SystemMessage(content=enhanced_system_msg),
                HumanMessage(content=user_message)
            ]
            
            # Invoke the chain
            response_data = chain.invoke(messages)
            
            # Extract the chief complaint
            if isinstance(response_data, dict) and "chief_complaint" in response_data:
                chief_complaint = response_data["chief_complaint"]
                return chief_complaint if chief_complaint.strip() else None
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting chief complaint with LLM: {e}")
            return None
    
    def process_note_with_chief_complaint(
        self,
        note_id: str,
        subject_id: str,
        hadm_id: str,
        charttime: Optional[str],
        segmentation_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process a single note and extract chief complaint.
        
        Args:
            note_id: Note identifier
            subject_id: Patient subject ID
            hadm_id: Hospital admission ID
            charttime: Chart time
            segmentation_json: Segmented note sections
            
        Returns:
            Dictionary with note data including chief complaint
        """
        try:
            # Extract chief complaint using LLM
            chief_complaint = self._extract_chief_complaint_with_llm(segmentation_json)
            
            # Create note data
            note_data = {
                'subject_id': subject_id,
                'hadm_id': hadm_id,
                'charttime': charttime,
                'chief_complaint': chief_complaint
            }
            
            # Validate with Pydantic schema
            validated_note = NotesRow(**note_data)
            return validated_note.model_dump()
            
        except Exception as e:
            logger.error(f"Error processing note {note_id}: {e}")
            # Return note without chief complaint on error
            note_data = {
                'subject_id': subject_id,
                'hadm_id': hadm_id,
                'charttime': charttime,
                'chief_complaint': None
            }
            return note_data
    
    def extract_notes(self) -> List[Dict[str, Any]]:
        """
        Extract notes metadata from the CSV file.
        
        Returns:
            List of dictionaries containing notes data
        """
        try:
            # Read the CSV file
            df = pd.read_csv(self.csv_path)
            logger.info(f"Loaded {len(df)} rows from {self.csv_path}")
            
            # Select notes columns
            notes_columns = ['note_id', 'subject_id', 'hadm_id', 'charttime', 'storetime']
            notes_df = df[notes_columns]
            
            logger.info(f"Processing {len(notes_df)} notes")
            
            # Convert to list of validated dictionaries
            validated_notes = []
            for _, row in notes_df.iterrows():
                try:
                    # Handle NaN values and ensure string types for IDs
                    notes_data = {
                        'note_id': str(row['note_id']),
                        'subject_id': str(row['subject_id']),
                        'hadm_id': str(row['hadm_id']),
                        'charttime': str(row['charttime']) if pd.notna(row['charttime']) else None,
                        'storetime': str(row['storetime']) if pd.notna(row['storetime']) else None
                    }
                    
                    # Validate with Pydantic
                    note = NotesRow(**notes_data)
                    validated_notes.append(note.model_dump())
                    
                except Exception as e:
                    logger.error(f"Error processing note {row['note_id']}: {e}")
                    continue
            
            logger.info(f"Successfully extracted {len(validated_notes)} notes")
            return validated_notes
            
        except Exception as e:
            logger.error(f"Error extracting notes: {e}")
            import traceback
            traceback.print_exc()
            return []


