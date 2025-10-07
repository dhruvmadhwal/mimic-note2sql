"""
LLM service for physical exam extraction (TALL row-per-system schema).
"""

import json
import logging
from typing import Dict, List, Any, Union
from langchain_google_vertexai import ChatVertexAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError
from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE

from prompts.physical_exam_prompts import (
    PHYSICAL_EXAM_SYSTEM_MSG,
    PHYSICAL_EXAM_PROMPT_TEMPLATE
)
from schemas.physical_exam_schema import PhysicalExamRow, PhysicalExamRows

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PhysicalExamLLMService:
    """Service for extracting physical exam using LLM (tall row-per-system schema)."""
    
    def __init__(self):
        """Initialize the service with Vertex AI client."""
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            location="us-central1",
            temperature=TEMPERATURE
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=PhysicalExamRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """
        Extract individual canonical sections from the nested segmentation format.
        
        Args:
            segmentation_json: Nested dict with canonical groups and their content
            
        Returns:
            Dict mapping section names to their JSON content
        """    
        sections = {}    
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Physical Exam",
            "Vital Signs", 
            "Hospital Course",
            "ED Course",
            "Consults",
            "Assessment And Plan"
        ]

        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))

        return sections

    def process_physical_exam(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: str,
        hadm_id: str,
        note_id: str
    ) -> List[Dict[str, Any]]:
        """
        Process physical exam from a clinical note (tall row-per-system schema).
        
        Args:
            segmentation_json: Nested segmentation format from extractHeadings
            subject_id: Patient ID
            hadm_id: Hospital admission ID
            note_id: Note ID
            
        Returns:
            List of dictionaries containing physical exam data (one row per system)
        """
        try:
            # Extract individual sections
            sections = self._extract_individual_sections(segmentation_json)
            
      
            
            # Prepare the prompt
            user_message = PHYSICAL_EXAM_PROMPT_TEMPLATE.format(
                PHYSICAL_EXAM_JSON=sections.get("Physical Exam", '{}'),
                VITALS_JSON=sections.get("Vital Signs", '{}'),
                HOSPITAL_COURSE_JSON=sections.get("Hospital Course", '{}'),
                ED_COURSE_JSON=sections.get("ED Course", '{}'),
                CONSULTS_JSON=sections.get("Consults", '{}'),
                ASSESSMENT_AND_PLAN_JSON=sections.get("Assessment And Plan", '{}')
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{PHYSICAL_EXAM_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages
            messages = [
                ("system", enhanced_system_msg),
                ("human", user_message)
            ]
            
            # Call the LLM with structured output
            logger.info(f"Processing physical exam for patient {subject_id}, admission {hadm_id}")
            response_data = chain.invoke(messages)
            
            # Extract the list from the structured response
            if isinstance(response_data, list):
                physical_exam_data = response_data
            elif isinstance(response_data, dict) and "physical_exam" in response_data:
                physical_exam_data = response_data["physical_exam"]
            else:
                logger.error(f"Unexpected response format: {response_data}")
                return []
            
            # Validate and convert to proper format
            validated_exams = []
            for exam_data in physical_exam_data:
                try:
                    # Add metadata
                    exam_data.update({
                        "subject_id": subject_id,
                        "hadm_id": hadm_id,
                        "note_id": note_id
                    })
                    
                    # Validate with Pydantic
                    exam = PhysicalExamRow(**exam_data)
                    validated_exams.append(exam.model_dump())
                    
                except ValidationError as e:
                    logger.error(f"Validation error for physical exam: {e}")
                    logger.error(f"Data: {exam_data}")
                    continue
            
            logger.info(f"Successfully extracted {len(validated_exams)} physical exam systems")
            return validated_exams
            
        except Exception as e:
            logger.error(f"Error processing physical exam: {e}")
            import traceback
            traceback.print_exc()
            return []


