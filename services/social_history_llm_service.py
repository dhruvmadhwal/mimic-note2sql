#!/usr/bin/env python3
"""
LLM service for processing MIMIC social history using LangChain and Vertex AI.
"""

import json
from typing import Optional, Dict, Any, List, Union

from langchain_google_vertexai import ChatVertexAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.output_parsers import JsonOutputParser

from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE
from schemas.social_history_schema import SocialHistoryRow, SocialHistoryRows
from prompts.social_history_prompts import SOCIAL_HISTORY_SYSTEM_MSG, SOCIAL_HISTORY_PROMPT_TEMPLATE


class SocialHistoryLLMService:
    """Service class for processing social history using LLM."""
    
    def __init__(self):
        """Initialize the LLM service with configuration."""
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            temperature=TEMPERATURE,
            location="us-central1"
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=SocialHistoryRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract individual canonical sections from the nested segmentation format."""
        sections = {}
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Social History",
            "HPI",
            "Assessment And Plan", 
            "Hospital Course",
            "ED Course",
            "Discharge Instructions",
            "Consults",
            "Review Of Systems"
        ]

        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))

        return sections
    
    def process_social_history(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: Optional[str] = None,
        hadm_id: Optional[str] = None,
        raw_text: Optional[str] = None,
        note_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Process social history information from segmented clinical note.
        
        Args:
            segmentation_json: Parsed sections from the clinical note (new nested format)
            subject_id: Patient subject ID
            hadm_id: Hospital admission ID  
            raw_text: Original raw text (unused but kept for consistency)
            note_id: Note ID (optional)
            
        Returns:
            List of social history table rows as dictionaries (typically 0 or 1 row)
        """
        try:
            # Extract individual sections  
            sections = self._extract_individual_sections(segmentation_json)
            
            
            # Sections are already JSON strings from _extract_individual_sections
            social_history_dict_json = sections.get('Social History', '{}')
            hpi_json = sections.get('HPI', '{}')
            assessment_and_plan_json = sections.get('Assessment And Plan', '{}')
            hospital_course_json = sections.get('Hospital Course', '{}')
            ed_course_json = sections.get('ED Course', '{}')
            discharge_instructions_json = sections.get('Discharge Instructions', '{}')
            consults_json = sections.get('Consults', '{}')
            review_of_systems_json = sections.get('Review Of Systems', '{}')

            # Format the prompt template with all individual section variables
            user_message = SOCIAL_HISTORY_PROMPT_TEMPLATE.format(
                SOCIAL_HISTORY_JSON=social_history_dict_json,
                HPI_JSON=hpi_json,
                ASSESSMENT_AND_PLAN_JSON=assessment_and_plan_json,
                HOSPITAL_COURSE_JSON=hospital_course_json,
                ED_COURSE_JSON=ed_course_json,
                DISCHARGE_INSTRUCTIONS_JSON=discharge_instructions_json,
                CONSULTS_JSON=consults_json,
                REVIEW_OF_SYSTEMS_JSON=review_of_systems_json
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{SOCIAL_HISTORY_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages with format instructions
            messages = [
                SystemMessage(content=enhanced_system_msg),
                HumanMessage(content=user_message)
            ]
            
            # Invoke the chain
            response_data = chain.invoke(messages)
            
            # Extract the list from the structured response
            if isinstance(response_data, list):
                social_history_list = response_data
            elif isinstance(response_data, dict) and "social_history" in response_data:
                social_history_list = response_data["social_history"]
            else:
                print(f"Unexpected response format: {response_data}")
                return []
            
            # Validate each row using Pydantic schema
            result_rows = []
            for row_data in social_history_list:
                try:
                    validated_row = SocialHistoryRow.model_validate(row_data)
                    row_dict = validated_row.model_dump()
                    
                    # Add metadata
                    if subject_id is not None:
                        row_dict['subject_id'] = subject_id
                    if hadm_id is not None:
                        row_dict['hadm_id'] = hadm_id
                    if note_id is not None:
                        row_dict['note_id'] = note_id
                    
                    result_rows.append(row_dict)
                except Exception as row_error:
                    print(f"Row validation error: {row_error}")
                    print(f"Row data: {row_data}")
                    continue
            
            return result_rows
            
        except Exception as e:
            print(f"Error processing social history: {e}")
            return []