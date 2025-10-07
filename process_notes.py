#!/usr/bin/env python3
"""
Main script to process clinical notes through all services.
This script loads MIMIC data, parses each note once, and processes through all 13 services efficiently.
"""
import pandas as pd
import json
import argparse
from pathlib import Path
from typing import Dict, List, Any
import logging
from tqdm import tqdm
import os

# Import the parsing system
from parsing.note_processor import process_note

# Import all services
from services.patients_service import PatientsService
from services.notes_service import NotesService
from services.medications_llm_service import MedicationsLLMService
from services.diagnosis_llm_service import DiagnosisLLMService
from services.physical_exam_llm_service import PhysicalExamLLMService
from services.allergies_llm_service import AllergiesLLMService
from services.social_history_llm_service import SocialHistoryLLMService
from services.medical_history_llm_service import MedicalHistoryLLMService
from services.clinical_findings_llm_service import ClinicalFindingsLLMService
from services.imaging_llm_service import ImagingLLMService
from services.consults_llm_service import ConsultsLLMService
from services.procedures_llm_service import ProceduresLLMService
from services.discharge_plan_llm_service import DischargePlanLLMService

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def setup_file_logging(output_dir: str):
    """Setup file logging in addition to console logging."""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Create file handler
    log_file = output_path / "processing.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    
    # Add handler to logger
    logger.addHandler(file_handler)
    logger.info(f"File logging enabled: {log_file}")
    
    return log_file

class ClinicalNoteProcessor:
    """Main processor that coordinates all services for clinical note extraction."""
    
    def __init__(self):
        """Initialize all services."""
        # Non-LLM services (for reference data)
        self.patients_service = PatientsService()
        self.notes_service = NotesService()
        
        # LLM services (for clinical data extraction)
        self.medications_service = MedicationsLLMService()
        self.diagnosis_service = DiagnosisLLMService()
        self.physical_exam_service = PhysicalExamLLMService()
        self.allergies_service = AllergiesLLMService()
        self.social_history_service = SocialHistoryLLMService()
        self.medical_history_service = MedicalHistoryLLMService()
        self.clinical_findings_service = ClinicalFindingsLLMService()
        self.imaging_service = ImagingLLMService()
        self.consults_service = ConsultsLLMService()
        self.procedures_service = ProceduresLLMService()
        self.discharge_plan_service = DischargePlanLLMService()
        
        logger.info("Initialized all 13 services")
        self.error_log = []  # Track errors for saving
    
    def _setup_error_logging(self, output_path: Path):
        """Setup error logging infrastructure."""
        # Create error log file path
        self.error_log_path = output_path / "errors.json"
        
        # Load existing errors if file exists
        if self.error_log_path.exists():
            try:
                with open(self.error_log_path, 'r') as f:
                    self.error_log = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                self.error_log = []
        else:
            self.error_log = []
        
        logger.info(f"Error logging setup complete. Found {len(self.error_log)} existing errors.")
    
    def _log_error(self, service_name: str, error: str, context: Dict[str, Any] = None):
        """Log error both to logger and internal error tracking."""
        error_entry = {
            'timestamp': pd.Timestamp.now().isoformat(),
            'service': service_name,
            'error_message': error,
            'context': context or {}
        }
        self.error_log.append(error_entry)
        logger.error(f"Error in {service_name}: {error}")
        if context:
            logger.error(f"Context: {context}")
    
    def _save_error_log(self, output_path: Path):
        """Save error log to JSON file."""
        if self.error_log:
            error_file = output_path / "errors.json"
            with open(error_file, 'w') as f:
                json.dump(self.error_log, f, indent=2, default=str)
            logger.info(f"Saved {len(self.error_log)} errors to {error_file}")
        else:
            logger.info("No errors occurred during processing")
    
    def _get_processed_note_ids(self, output_path: Path) -> set:
        """Get set of already processed note IDs from existing output files."""
        processed_note_ids = set()
        
        # Check notes.json for processed notes
        notes_file = output_path / "notes.json"
        if notes_file.exists():
            try:
                with open(notes_file, 'r') as f:
                    notes_data = json.load(f)
                for note in notes_data:
                    if isinstance(note, dict) and 'subject_id' in note and 'hadm_id' in note:
                        # Create note_id in same format as process_single_note
                        # We need to find the original ROW_ID, but since it's not in the output,
                        # we'll use a combination of subject_id and hadm_id for now
                        subject_id = note['subject_id']
                        hadm_id = note['hadm_id']
                        # This is a simplified approach - in production you might want to store note_id
                        note_key = f"{subject_id}_{hadm_id}"
                        processed_note_ids.add(note_key)
            except (json.JSONDecodeError, FileNotFoundError):
                pass
        
        logger.info(f"Found {len(processed_note_ids)} already processed notes")
        return processed_note_ids
    
    def _is_note_processed(self, note_row: pd.Series, processed_note_ids: set) -> bool:
        """Check if a note has already been processed."""
        subject_id = str(note_row['SUBJECT_ID'])
        hadm_id = str(note_row['HADM_ID']) if pd.notna(note_row['HADM_ID']) else None
        # Use the same key format as _get_processed_note_ids
        note_key = f"{subject_id}_{hadm_id}"
        
        return note_key in processed_note_ids
    
    def _append_to_json_file(self, file_path: Path, new_data: List[Dict[str, Any]]):
        """Append new data to a JSON file, creating it if it doesn't exist."""
        if not new_data:  # Skip if no data to append
            return
            
        # Read existing data if file exists
        existing_data = []
        if file_path.exists():
            try:
                with open(file_path, 'r') as f:
                    existing_data = json.load(f)
                if not isinstance(existing_data, list):
                    existing_data = []
            except (json.JSONDecodeError, FileNotFoundError):
                existing_data = []
        
        # Append new data
        existing_data.extend(new_data)
        
        # Write back to file
        with open(file_path, 'w') as f:
            json.dump(existing_data, f, indent=2, default=str)
    
    def _save_note_results(self, note_results: Dict[str, Any], output_path: Path):
        """Save results from a single note to appropriate JSON files."""
        # Handle notes record
        if 'notes_record' in note_results and note_results['notes_record']:
            notes_file = output_path / "notes.json"
            self._append_to_json_file(notes_file, [note_results['notes_record']])
        
        # Handle LLM service results
        service_names = [
            'medications', 'diagnosis', 'physical_exam', 'allergies', 
            'social_history', 'medical_history', 'clinical_findings', 
            'imaging', 'consults', 'procedures', 'discharge_plan'
        ]
        
        for service_name in service_names:
            if service_name in note_results and note_results[service_name]:
                service_file = output_path / f"{service_name}.json"
                results = note_results[service_name]
                if isinstance(results, list):
                    self._append_to_json_file(service_file, results)
                else:
                    logger.warning(f"Expected list for {service_name}, got {type(results)}")
    
    def load_data(self, notes_file: str) -> pd.DataFrame:
        """Load MIMIC clinical notes data."""
        logger.info(f"Loading data from {notes_file}")
        df = pd.read_csv(notes_file)
        logger.info(f"Loaded {len(df)} notes")
        return df
    
    def process_single_note(self, note_row: pd.Series) -> Dict[str, Any]:
        """Process a single note through all LLM services and generate notes record."""
        try:
            # Extract metadata
            subject_id = str(note_row['SUBJECT_ID'])
            hadm_id = str(note_row['HADM_ID']) if pd.notna(note_row['HADM_ID']) else None
            note_id = f"{subject_id}_{note_row['ROW_ID']}"
            charttime = str(note_row['CHARTTIME']) if pd.notna(note_row['CHARTTIME']) else None
            raw_text = str(note_row['TEXT'])
            
            # Parse note into sections (single parse per note)
            segmentation_json = process_note(raw_text)
            
            # Generate notes record with chief complaint
            try:
                notes_record = self.notes_service.process_note_with_chief_complaint(
                    note_id=note_id,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    charttime=charttime,
                    segmentation_json=segmentation_json
                )
            except Exception as e:
                self._log_error("notes_service", str(e), {'note_id': note_id})
                notes_record = None
            
            # Process through all LLM services
            llm_results = {}
            
            # Medications
            try:
                llm_results['medications'] = self.medications_service.process_medications(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("medications", str(e), {'note_id': note_id})
                llm_results['medications'] = []
            
            # Diagnosis
            try:
                llm_results['diagnosis'] = self.diagnosis_service.process_diagnosis(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("diagnosis", str(e), {'note_id': note_id})
                llm_results['diagnosis'] = []
            
            # Physical Exam
            try:
                llm_results['physical_exam'] = self.physical_exam_service.process_physical_exam(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("physical_exam", str(e), {'note_id': note_id})
                llm_results['physical_exam'] = []
            
            # Allergies
            try:
                llm_results['allergies'] = self.allergies_service.process_allergies(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("allergies", str(e), {'note_id': note_id})
                llm_results['allergies'] = []
            
            # Social History
            try:
                llm_results['social_history'] = self.social_history_service.process_social_history(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("social_history", str(e), {'note_id': note_id})
                llm_results['social_history'] = []
            
            # Medical History
            try:
                llm_results['medical_history'] = self.medical_history_service.process_medical_history(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("medical_history", str(e), {'note_id': note_id})
                llm_results['medical_history'] = []
            
            # Clinical Findings - COMMENTED OUT FOR NOW
            # try:
            #     llm_results['clinical_findings'] = self.clinical_findings_service.process_clinical_findings(
            #         segmentation_json=segmentation_json,
            #         subject_id=subject_id,
            #         hadm_id=hadm_id,
            #         note_id=note_id
            #     )
            # except Exception as e:
            #     self._log_error("clinical_findings", str(e), {'note_id': note_id})
            #     llm_results['clinical_findings'] = []
            llm_results['clinical_findings'] = []  # Empty for now
            
            # Imaging
            try:
                llm_results['imaging'] = self.imaging_service.process_imaging(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("imaging", str(e), {'note_id': note_id})
                llm_results['imaging'] = []
            
            # Consults
            try:
                llm_results['consults'] = self.consults_service.process_consults(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("consults", str(e), {'note_id': note_id})
                llm_results['consults'] = []
            
            # Procedures
            try:
                llm_results['procedures'] = self.procedures_service.process_procedures(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("procedures", str(e), {'note_id': note_id})
                llm_results['procedures'] = []
            
            # Discharge Plan
            try:
                llm_results['discharge_plan'] = self.discharge_plan_service.process_discharge_plan(
                    segmentation_json=segmentation_json,
                    subject_id=subject_id,
                    hadm_id=hadm_id,
                    note_id=note_id
                )
            except Exception as e:
                self._log_error("discharge_plan", str(e), {'note_id': note_id})
                llm_results['discharge_plan'] = []
            
            # Combine results with notes record
            result = {
                'notes_record': notes_record,
                **llm_results
            }
            
            return result
            
        except Exception as e:
            self._log_error("overall_processing", str(e), {'note_id': note_id})
            return {}
    
    def process_all_notes(self, csv_path: str, output_dir: str, limit: int = None):
        """Process all notes in the CSV file."""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
            
            # Set up error logging
            self._setup_error_logging(output_path)
            
            logger.info(f"Starting to process notes from {csv_path}")
            logger.info(f"Output directory: {output_dir}")
            
            # Load notes CSV
            notes_df = pd.read_csv(csv_path)
            
            if limit:
                notes_df = notes_df.head(limit)
                logger.info(f"Processing limited to first {limit} notes")
            
            logger.info(f"Total notes to process: {len(notes_df)}")
            
            # Get already processed note IDs
            processed_note_ids = self._get_processed_note_ids(output_path)
            
            # Track processing statistics
            processed_count = 0
            skipped_count = 0
            error_count = 0
            
            for index, note_row in notes_df.iterrows():
                # Check if note is already processed
                if self._is_note_processed(note_row, processed_note_ids):
                    skipped_count += 1
                    if skipped_count <= 10:  # Log first 10 skips to avoid spam
                        logger.info(f"Skipping already processed note: SUBJECT_ID={note_row['SUBJECT_ID']}, HADM_ID={note_row.get('HADM_ID', 'N/A')}")
                    elif skipped_count % 100 == 0:  # Log every 100th skip
                        logger.info(f"Skipped {skipped_count} already processed notes...")
                    continue
                
                logger.info(f"\nProcessing note {index + 1}/{len(notes_df)}")
                logger.info(f"Subject ID: {note_row['SUBJECT_ID']}, Admission ID: {note_row.get('HADM_ID', 'N/A')}")
                
                try:
                    note_data = self.process_single_note(note_row, output_path)
                    if note_data:
                        processed_count += 1
                        
                        # Add to processed set to avoid reprocessing in this session
                        subject_id = str(note_row['SUBJECT_ID'])
                        hadm_id = str(note_row['HADM_ID']) if pd.notna(note_row['HADM_ID']) else None
                        note_key = f"{subject_id}_{hadm_id}"
                        processed_note_ids.add(note_key)
                        
                        logger.info(f"Successfully processed note {index + 1}")
                    else:
                        logger.warning(f"Note {index + 1} returned no data")
                        
                except Exception as e:
                    error_count += 1
                    error_msg = f"Failed to process note {index + 1}: {str(e)}"
                    logger.error(error_msg)
                    self._log_error('process_all_notes', str(e), {
                        'note_index': index + 1,
                        'subject_id': note_row.get('SUBJECT_ID'),
                        'hadm_id': note_row.get('HADM_ID')
                    })
                    continue
            
            # Final summary
            total_in_csv = len(notes_df)
            logger.info(f"\n=== Processing Complete ===")
            logger.info(f"Total notes in CSV: {total_in_csv}")
            logger.info(f"Already processed (skipped): {skipped_count}")
            logger.info(f"Newly processed: {processed_count}")
            logger.info(f"Errors encountered: {error_count}")
            logger.info(f"Processing success rate: {(processed_count / (total_in_csv - skipped_count) * 100):.1f}%" if total_in_csv > skipped_count else "N/A")
            
            # Save final error log
            self._save_error_log(output_path)
            
        except Exception as e:
            logger.error(f"Critical error in process_all_notes: {str(e)}")
            self._log_error('process_all_notes_critical', str(e))
            raise

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Process clinical notes through all extraction services')
    parser.add_argument('--notes', type=str, default='data/mimic_data.csv',
                      help='Path to the clinical notes CSV file')
    parser.add_argument('--output', type=str, default='output',
                      help='Output directory for JSON files')
    parser.add_argument('--limit', type=int, default=None,
                      help='Limit processing to first N notes (for testing)')
    parser.add_argument('--verbose', action='store_true',
                      help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize processor
    processor = ClinicalNoteProcessor()
    
    # Process all notes
    processor.process_all_notes(
        csv_path=args.notes,
        output_dir=args.output,
        limit=args.limit
    )

if __name__ == "__main__":
    main()