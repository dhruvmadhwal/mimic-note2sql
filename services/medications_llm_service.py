#!/usr/bin/env python3
"""
LLM service for processing MIMIC medications using LangChain and Vertex AI.
"""

import json
from typing import Optional, Dict, Any, List, Union

from langchain_google_vertexai import ChatVertexAI
from langchain.schema import SystemMessage, HumanMessage
from langchain_core.output_parsers import JsonOutputParser

from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE
from schemas.medications_schema import MedicationsRow, MedicationsRows
from prompts.medications_prompts import MEDICATIONS_SYSTEM_MSG, MEDICATIONS_PROMPT_TEMPLATE


class MedicationsLLMService:
    """Service class for processing medications using LLM."""
    
    def __init__(self):
        """Initialize the LLM service with configuration."""

        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            temperature=TEMPERATURE,
            location="us-central1"
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=MedicationsRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract individual canonical sections from the nested segmentation format."""        
        # Exact canonical group names from CANONICAL_MAPPINGS
        sections = {}
        canonical_sections = [
            "Medications",
            "Assessment And Plan", 
            "Hospital Course",
            "ED Course",
            "Discharge Instructions",
            "Consults",
            "HPI"
        ]
        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))

        return sections

    def process_medications(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: Optional[str] = None,
        hadm_id: Optional[str] = None,
        raw_text: Optional[str] = None,
        note_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Process clinical notes and extract medication information.
        
        Args:
            segmentation_json: Parsed sections from the clinical note (new nested format)
            subject_id: Patient subject ID (optional)
            hadm_id: Hospital admission ID (optional) 
            raw_text: Raw text of the note (optional)
            note_id: Note ID (optional)
            
        Returns:
            List of dictionaries representing medication table rows
        """
        try:
            # Extract individual sections  
            sections = self._extract_individual_sections(segmentation_json)
            

            
            # Format the prompt template with all individual section variables
            user_message = MEDICATIONS_PROMPT_TEMPLATE.format(
                MEDICATIONS_JSON=sections.get("Medications", '{}'),
                ASSESSMENT_AND_PLAN_JSON=sections.get("Assessment And Plan", '{}'),
                HOSPITAL_COURSE_JSON=sections.get("Hospital Course", '{}'),
                ED_COURSE_JSON=sections.get("ED Course", '{}'),
                DISCHARGE_INSTRUCTIONS_JSON=sections.get("Discharge Instructions", '{}'),
                CONSULTS_JSON=sections.get("Consults", '{}'),
                HPI_JSON=sections.get("HPI", '{}')
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{MEDICATIONS_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages with format instructions
            messages = [
                SystemMessage(content=enhanced_system_msg),
                HumanMessage(content=user_message)
            ]
            
            # Invoke the chain
            response_data = chain.invoke(messages)
            
            # Extract the medications list from the structured response
            if isinstance(response_data, dict) and "medications" in response_data:
                medications_list = response_data["medications"]
            elif isinstance(response_data, list):
                medications_list = response_data
            else:
                print(f"Unexpected response format: {response_data}")
                return []
            
            # Validate each row using Pydantic schema
            result_rows = []
            for row_data in medications_list:
                try:
                    validated_row = MedicationsRow.model_validate(row_data)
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
            print(f"Error processing medications: {e}")
            return []