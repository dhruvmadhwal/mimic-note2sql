#!/usr/bin/env python3
"""
Service for extracting patients data directly from CSV (no LLM calls).
"""

import pandas as pd
import logging
from typing import List, Dict, Any
from schemas.patients_schema import PatientsRow

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PatientsService:
    """Service for extracting patients data from CSV."""
    
    def __init__(self, csv_path: str = "data/mimic_data.csv"):
        """Initialize the service with CSV path."""
        self.csv_path = csv_path
    
    def extract_patients(self) -> List[Dict[str, Any]]:
        """
        Extract unique patients from the CSV file.
        
        Returns:
            List of dictionaries containing patient data
        """
        try:
            # Read the CSV file
            df = pd.read_csv(self.csv_path)
            logger.info(f"Loaded {len(df)} rows from {self.csv_path}")
            
            # Select patient columns and deduplicate by subject_id
            patient_columns = ['subject_id', 'gender', 'anchor_age', 'anchor_year', 'anchor_year_group', 'dod']
            patients_df = df[patient_columns].drop_duplicates(subset=['subject_id'])
            
            logger.info(f"Found {len(patients_df)} unique patients")
            
            # Convert to list of validated dictionaries
            validated_patients = []
            for _, row in patients_df.iterrows():
                try:
                    # Handle NaN values
                    patient_data = {
                        'subject_id': str(row['subject_id']),
                        'gender': str(row['gender']) if pd.notna(row['gender']) else None,
                        'anchor_age': int(row['anchor_age']) if pd.notna(row['anchor_age']) else None,
                        'anchor_year': int(row['anchor_year']) if pd.notna(row['anchor_year']) else None,
                        'anchor_year_group': str(row['anchor_year_group']) if pd.notna(row['anchor_year_group']) else None,
                        'dod': str(row['dod']) if pd.notna(row['dod']) else None
                    }
                    
                    # Validate with Pydantic
                    patient = PatientsRow(**patient_data)
                    validated_patients.append(patient.model_dump())
                    
                except Exception as e:
                    logger.error(f"Error processing patient {row['subject_id']}: {e}")
                    continue
            
            logger.info(f"Successfully extracted {len(validated_patients)} patients")
            return validated_patients
            
        except Exception as e:
            logger.error(f"Error extracting patients: {e}")
            import traceback
            traceback.print_exc()
            return []


