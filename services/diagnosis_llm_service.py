"""
LLM service for diagnosis impression extraction from MIMIC clinical notes.
"""

import json
from typing import List, Dict, Any, Optional, Union
from langchain_google_vertexai import ChatVertexAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.output_parsers import JsonOutputParser

from config.llm_config import BASE_URL, API_KEY, MODEL_NAME, TEMPERATURE
from schemas.diagnosis_schema import DiagnosisImpressionRows, DiagnosisImpressionRow
from prompts.diagnosis_prompts import DIAGNOSES_SYSTEM_MSG, DIAGNOSES_USER_MSG


class DiagnosisLLMService:
    """Service for processing diagnosis impression information from clinical notes using LLM."""
    
    def __init__(self):
        """Initialize the diagnosis impression LLM service."""
        self.llm = ChatVertexAI(
            model_name=MODEL_NAME,
            temperature=TEMPERATURE,
            location="us-central1"
        )
        # Set up structured output parser
        self.parser = JsonOutputParser(pydantic_object=DiagnosisImpressionRows)
    
    def _extract_individual_sections(self, segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]]) -> Dict[str, str]:
        """Extract individual canonical sections from the nested segmentation format."""
        sections = {}
        
        # Exact canonical group names from CANONICAL_MAPPINGS
        canonical_sections = [
            "Diagnosis / Impression",
            "Assessment And Plan", 
            "Hospital Course",
            "ED Course",
            "Imaging",
            "Labs", 
            "Pertinent Results",
            "Discharge Condition"
        ]
        
        for section in canonical_sections:
            sections[section] = json.dumps(segmentation_json.get(section, {}))  
        return sections
    
    def process_diagnosis(
        self,
        segmentation_json: Dict[str, Dict[str, Union[str, List[str]]]],
        subject_id: Optional[str] = None,
        hadm_id: Optional[str] = None,
        raw_text: Optional[str] = None,
        note_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Process diagnosis impression information from segmented clinical note.
        
        Args:
            segmentation_json: Parsed sections from the clinical note (new nested format)
            subject_id: Patient subject ID
            hadm_id: Hospital admission ID  
            raw_text: Original raw text (unused but kept for consistency)
            note_id: Note ID (optional)
            
        Returns:
            List of diagnosis impression table rows as dictionaries
        """
        try:
            # Extract individual sections  
            sections = self._extract_individual_sections(segmentation_json)
            
            
            # Format the prompt template with all individual section variables
            user_message = DIAGNOSES_USER_MSG.format(
                DIAGNOSES_JSON=sections.get("Diagnosis / Impression", "{}"),
                ASSESSMENT_AND_PLAN_JSON=sections.get("Assessment And Plan", "{}"),
                HOSPITAL_COURSE_JSON=sections.get("Hospital Course", "{}"),
                ED_COURSE_JSON=sections.get("ED Course", "{}"),
                IMAGING_JSON=sections.get("Imaging", "{}"),
                LABS_JSON=sections.get("Labs", "{}"),
                PERTINENT_RESULTS_JSON=sections.get("Pertinent Results", "{}"),
                DISCHARGE_CONDITION_JSON=sections.get("Discharge Condition", "{}")
            )
            
            # Create the chain with structured output
            chain = self.llm | self.parser
            
            # Add format instructions to the system message
            format_instructions = self.parser.get_format_instructions()
            enhanced_system_msg = f"{DIAGNOSES_SYSTEM_MSG}\n\n{format_instructions}"
            
            # Create messages with format instructions
            messages = [
                SystemMessage(content=enhanced_system_msg),
                HumanMessage(content=user_message)
            ]
            
            # Invoke the chain
            response_data = chain.invoke(messages)
            
            # Extract the diagnoses list from the structured response
            if isinstance(response_data, dict) and "diagnoses" in response_data:
                diagnoses_list = response_data["diagnoses"]
            elif isinstance(response_data, list):
                diagnoses_list = response_data
            else:
                print(f"Unexpected response format: {response_data}")
                return []
            
            # Validate each row using Pydantic schema
            result_rows = []
            for row_data in diagnoses_list:
                try:
                    validated_row = DiagnosisImpressionRow.model_validate(row_data)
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
            print(f"Error processing diagnosis impression: {e}")
            return []