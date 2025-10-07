#!/usr/bin/env python3
"""
LLM service for processing discharge plan from clinical notes.
"""

import json
import logging
from typing import Dict, List, Any, Union
from langchain_google_vertexai import ChatVertexAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError
from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE

from prompts.discharge_plan_prompts import (
    DISCHARGE_PLAN_MIN_SYSTEM_MSG,
    DISCHARGE_PLAN_MIN_PROMPT_TEMPLATE
)
from schemas.discharge_plan_schema import DischargePlanRow, DischargePlanRows

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DischargePlanLLMService:
    """Service for extracting discharge plan using LLM."""
    
    def __init__(self):
        """Initialize the service with Vertex AI client."""
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            location="us-central1",
            temperature=TEMPERATURE
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=DischargePlanRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract individual canonical sections from the nested segmentation format."""        
        sections = {}
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Discharge Instructions",
            "Disposition",
            "Code Status",
            "Discharge Condition",
            "Assessment And Plan",
            "Hospital Course",
            "Consults",
            "HPI",
            "ED Course"
        ]
        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))
        return sections

    def process_discharge_plan(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: str,
        hadm_id: str,
        note_id: str
    ) -> List[Dict[str, Any]]:
        """
        Process discharge plan from a clinical note.
        
        Args:
            segmentation_json: Nested segmentation format from extractHeadings
            subject_id: Patient ID
            hadm_id: Hospital admission ID
            note_id: Note ID
            
        Returns:
            List of dictionaries containing discharge plan data (0 or 1 item)
        """
        try:

            # Extract individual sections
            sections = self._extract_individual_sections(segmentation_json)
        
            # Prepare the prompt
            prompt_text = DISCHARGE_PLAN_MIN_PROMPT_TEMPLATE.format(
                DISCHARGE_INSTRUCTIONS_JSON=sections.get("Discharge Instructions", "{}"),
                DISPOSITION_JSON=sections.get("Disposition", "{}"),
                CODE_STATUS_JSON=sections.get("Code Status", "{}"),
                DISCHARGE_CONDITION_JSON=sections.get("Discharge Condition", "{}"),
                ASSESSMENT_AND_PLAN_JSON=sections.get("Assessment And Plan", "{}"),
                HOSPITAL_COURSE_JSON=sections.get("Hospital Course", "{}"),
                CONSULTS_JSON=sections.get("Consults", "{}"),
                HPI_JSON=sections.get("HPI", "{}"),
                ED_COURSE_JSON=sections.get("ED Course", "{}")
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{DISCHARGE_PLAN_MIN_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages
            messages = [
                ("system", enhanced_system_msg),
                ("human", prompt_text)
            ]
            
            # Call the LLM with structured output
            logger.info(f"Processing discharge plan for patient {subject_id}, admission {hadm_id}")
            response_data = chain.invoke(messages)
            
            # Extract the list from the structured response
            if isinstance(response_data, list):
                discharge_plan_data = response_data
            elif isinstance(response_data, dict) and "discharge_plans" in response_data:
                discharge_plan_data = response_data["discharge_plans"]
            else:
                logger.error(f"Unexpected response format: {response_data}")
                return []
            
            # Validate and convert to proper format
            validated_plans = []
            for plan_data in discharge_plan_data:
                try:
                    # Add metadata
                    plan_data.update({
                        "subject_id": subject_id,
                        "hadm_id": hadm_id,
                        "note_id": note_id
                    })
                    
                    # Validate with Pydantic
                    plan = DischargePlanRow(**plan_data)
                    validated_plans.append(plan.model_dump())
                    
                except ValidationError as e:
                    logger.error(f"Validation error for discharge plan: {e}")
                    logger.error(f"Data: {plan_data}")
                    continue
            
            logger.info(f"Successfully extracted {len(validated_plans)} discharge plan(s)")
            return validated_plans
            
        except Exception as e:
            logger.error(f"Error processing discharge plan: {e}")
            import traceback
            traceback.print_exc()
            return []


