#!/usr/bin/env python3
"""
LLM service for processing clinical findings from clinical notes.
"""

import json
import logging
from typing import Dict, List, Any, Union
from langchain_google_vertexai import ChatVertexAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError
from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE

from prompts.clinical_findings_prompt import (
    CLINICAL_FINDINGS_SYSTEM_MSG,
    CLINICAL_FINDINGS_PROMPT_TEMPLATE
)
from schemas.clinical_findings_schema import ClinicalFindingsRow, ClinicalFindingsRows

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ClinicalFindingsLLMService:
    """Service for extracting clinical findings using LLM."""
    
    def __init__(self):
        """Initialize the service with Vertex AI client."""
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            location="us-central1",
            temperature=TEMPERATURE
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=ClinicalFindingsRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract individual canonical sections from the nested segmentation format."""
        sections = {}
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Labs",
            "Microbiology",
            "Vital Signs",
            "EKG",
            "Pertinent Results",
            "Imaging",
            "HPI",
            "Assessment And Plan",
            "Hospital Course",
            "ED Course",
            "Physical Exam"
        ]
        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))

        return sections

    def process_clinical_findings(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: str,
        hadm_id: str,
        note_id: str
    ) -> List[Dict[str, Any]]:
        """
        Process clinical findings from a clinical note.
        
        Args:
            segmentation_json: Nested segmentation format from extractHeadings
            subject_id: Patient ID
            hadm_id: Hospital admission ID
            note_id: Note ID
            
        Returns:
            List of dictionaries containing clinical findings data
        """
        try:
            # Extract individual sections
            sections = self._extract_individual_sections(segmentation_json)
     
            # Prepare the prompt
            user_message = CLINICAL_FINDINGS_PROMPT_TEMPLATE.format(
                LABS_JSON=sections.get("Labs", "{}"),
                MICROBIOLOGY_JSON=sections.get("Microbiology", "{}"),
                VITAL_SIGNS_JSON=sections.get("Vital Signs", "{}"),
                EKG_JSON=sections.get("EKG", "{}"),
                PERTINENT_RESULTS_JSON=sections.get("Pertinent Results", "{}"),
                IMAGING_JSON=sections.get("Imaging", "{}"),
                HPI_JSON=sections.get("HPI", "{}"),
                ASSESSMENT_AND_PLAN_JSON=sections.get("Assessment And Plan", "{}"),
                HOSPITAL_COURSE_JSON=sections.get("Hospital Course", "{}"),
                ED_COURSE_JSON=sections.get("ED Course", "{}")
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{CLINICAL_FINDINGS_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages
            messages = [
                ("system", enhanced_system_msg),
                ("human", user_message)
            ]
            
            # Call the LLM with structured output
            logger.info(f"Processing clinical findings for patient {subject_id}, admission {hadm_id}")
            response_data = chain.invoke(messages)
            
            # Extract the list from the structured response
            if isinstance(response_data, list):
                clinical_findings_data = response_data
            elif isinstance(response_data, dict) and "clinical_findings" in response_data:
                clinical_findings_data = response_data["clinical_findings"]
            else:
                logger.error(f"Unexpected response format: {response_data}")
                return []
            
            # Validate and convert to proper format
            validated_findings = []
            for finding_data in clinical_findings_data:
                try:
                    # Add metadata
                    finding_data.update({
                        "subject_id": subject_id,
                        "hadm_id": hadm_id,
                        "note_id": note_id
                    })
                    
                    # Validate with Pydantic
                    finding = ClinicalFindingsRow(**finding_data)
                    validated_findings.append(finding.model_dump())
                    
                except ValidationError as e:
                    logger.error(f"Validation error for clinical finding: {e}")
                    logger.error(f"Data: {finding_data}")
                    continue
            
            logger.info(f"Successfully extracted {len(validated_findings)} clinical findings")
            return validated_findings
            
        except Exception as e:
            logger.error(f"Error processing clinical findings: {e}")
            import traceback
            traceback.print_exc()
            return []


