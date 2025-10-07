#!/usr/bin/env python3
"""
LLM service for processing imaging studies from clinical notes.
"""

import json
import logging
from typing import Dict, List, Any, Union
from langchain_google_vertexai import ChatVertexAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError
from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE

from prompts.imaging_prompts import (
    IMAGING_SYSTEM_MSG,
    IMAGING_PROMPT_TEMPLATE
)
from schemas.imaging_schema import ImagingRow, ImagingRows

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImagingLLMService:
    """Service for extracting imaging studies using LLM."""
    
    def __init__(self):
        """Initialize the service with Vertex AI client."""
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            location="us-central1",
            temperature=TEMPERATURE
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=ImagingRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract individual canonical sections from the nested segmentation format."""
        sections = {}
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Imaging",
            "Echo",
            "EKG",
            "Pertinent Results",
            "Hospital Course",
            "ED Course",
            "Assessment And Plan"
        ]
        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))
        return sections

    def process_imaging(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: str,
        hadm_id: str,
        note_id: str
    ) -> List[Dict[str, Any]]:
        """
        Extract imaging data from segmented notes
        
        Args:
            segmentation_json: Segmented note data
            subject_id: Subject ID
            hadm_id: Hospital admission ID
            note_id: Note ID
            
        Returns:
            List of dictionaries containing imaging data
        """
        try:
    
            # Extract individual sections
            sections = self._extract_individual_sections(segmentation_json)
            
            
            # Prepare the prompt
            user_message = IMAGING_PROMPT_TEMPLATE.format(
                IMAGING_JSON=sections.get("Imaging", "{}"),
                ECHO_JSON=sections.get("Echo", "{}"),
                EKG_JSON=sections.get("EKG", "{}"),
                PERTINENT_RESULTS_JSON=sections.get("Pertinent Results", "{}"),
                HOSPITAL_COURSE_JSON=sections.get("Hospital Course", "{}"),
                ED_COURSE_JSON=sections.get("ED Course", "{}"),
                ASSESSMENT_AND_PLAN_JSON=sections.get("Assessment And Plan", "{}")
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{IMAGING_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages
            messages = [
                ("system", enhanced_system_msg),
                ("human", user_message)
            ]
            
            # Call the LLM with structured output
            logger.info(f"Processing imaging for patient {subject_id}, admission {hadm_id}")
            response_data = chain.invoke(messages)
            
            # Extract the list from the structured response
            if isinstance(response_data, list):
                imaging_data = response_data
            elif isinstance(response_data, dict) and "imaging" in response_data:
                imaging_data = response_data["imaging"]
            else:
                logger.error(f"Unexpected response format: {response_data}")
                return []
            
            # Validate and convert to proper format
            validated_imaging = []
            for study_data in imaging_data:
                try:
                    # Add metadata
                    study_data.update({
                        "subject_id": subject_id,
                        "hadm_id": hadm_id,
                        "note_id": note_id
                    })
                    
                    # Validate with Pydantic
                    study = ImagingRow(**study_data)
                    validated_imaging.append(study.model_dump())
                    
                except ValidationError as e:
                    logger.error(f"Validation error for imaging study: {e}")
                    logger.error(f"Data: {study_data}")
                    continue
            
            return validated_imaging
            
        except Exception as e:
            logger.error(f"Error processing imaging for admission {hadm_id}: {e}")
            return []