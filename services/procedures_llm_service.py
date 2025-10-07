#!/usr/bin/env python3
"""
LLM service for processing procedures from clinical notes.
"""

import json
import logging
from typing import Dict, List, Any, Union
from langchain_google_vertexai import ChatVertexAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError
from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE

from prompts.procedures_prompts import (
    PROCEDURES_SYSTEM_MSG,
    PROCEDURES_PROMPT_TEMPLATE
)
from schemas.procedures_schema import ProceduresRow, ProceduresRows

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ProceduresLLMService:
    """Service for extracting procedures using LLM."""
    
    def __init__(self):
        """Initialize the service with Vertex AI client."""
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            location="us-central1",
            temperature=TEMPERATURE
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=ProceduresRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract individual canonical sections from the nested segmentation format."""
        sections = {}
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Procedures",
            "Operative Note",
            "Procedure Note",
            "ED Course",
            "Hospital Course",
            "Assessment And Plan",
            "Consults"
        ]
        
        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))

        return sections
    
    def process_procedures(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: str,
        hadm_id: str,
        note_id: str
    ) -> List[Dict[str, Any]]:
        """
        Process procedures from a clinical note.
        
        Args:
            segmentation_json: Nested segmentation format from extractHeadings
            subject_id: Patient ID
            hadm_id: Hospital admission ID
            note_id: Note ID
            
        Returns:
            List of dictionaries containing procedures data
        """
        try:
            # Check if any required sections are present
            required_sections = ["Procedures", "Operative Note", "Procedure Note", "Hospital Course", "Assessment And Plan"]
            if not any(section in segmentation_json for section in required_sections):
                print(f"No required procedures sections found for hadm_id {hadm_id}, note_id {note_id}")
                return []
            
            # Extract individual sections
            sections = self._extract_individual_sections(segmentation_json)
            
    
            
            # Prepare the prompt
            user_message = PROCEDURES_PROMPT_TEMPLATE.format(
                PROCEDURES_JSON=sections.get("procedures", '{}'),
                OPERATIVE_NOTE_JSON=sections.get("operative_note", '{}'),
                PROCEDURE_NOTE_JSON=sections.get("procedure_note", '{}'),
                ED_COURSE_JSON=sections.get("ed_course", '{}'),
                HOSPITAL_COURSE_JSON=sections.get("hospital_course", '{}'),
                ASSESSMENT_AND_PLAN_JSON=sections.get("assessment_and_plan", '{}'),
                CONSULTS_JSON=sections.get("consults", '{}')
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{PROCEDURES_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages
            messages = [
                ("system", enhanced_system_msg),
                ("human", user_message)
            ]
            
            # Call the LLM with structured output
            logger.info(f"Processing procedures for patient {subject_id}, admission {hadm_id}")
            response_data = chain.invoke(messages)
            
            # Extract the list from the structured response
            if isinstance(response_data, list):
                procedures_data = response_data
            elif isinstance(response_data, dict) and "procedures" in response_data:
                procedures_data = response_data["procedures"]
            else:
                logger.error(f"Unexpected response format: {response_data}")
                return []
            
            # Validate and convert to proper format
            validated_procedures = []
            for procedure_data in procedures_data:
                try:
                    # Add metadata
                    procedure_data.update({
                        "subject_id": subject_id,
                        "hadm_id": hadm_id,
                        "note_id": note_id
                    })
                    
                    # Validate with Pydantic
                    procedure = ProceduresRow(**procedure_data)
                    validated_procedures.append(procedure.model_dump())
                    
                except ValidationError as e:
                    logger.error(f"Validation error for procedure: {e}")
                    logger.error(f"Data: {procedure_data}")
                    continue
            
            logger.info(f"Successfully extracted {len(validated_procedures)} procedures")
            return validated_procedures
            
        except Exception as e:
            logger.error(f"Error processing procedures: {e}")
            import traceback
            traceback.print_exc()
            return []


