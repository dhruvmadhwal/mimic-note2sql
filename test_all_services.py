#!/usr/bin/env python3
"""
Comprehensive test script for all clinical note processing services.
Tests each service individually with sample data to verify functionality.
"""

import json
import logging
from typing import Dict, Any
import traceback
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ServiceTester:
    """Test runner for all clinical note processing services."""
    
    def __init__(self):
        """Initialize test data and services."""
        self.test_results = {}
        self.sample_data = self._create_sample_data()
        
    def _create_sample_data(self) -> Dict[str, Any]:
        """Create comprehensive sample clinical note data for testing."""
        return {
            "segmentation_json": {
                "Chief Complaint": {
                    "CC": ["65-year-old male presents with acute chest pain and shortness of breath."]
                },
                "HPI": {
                    "History of Present Illness": [
                        "Patient is a 65-year-old male with a history of hypertension and diabetes who presents with acute onset chest pain that started this morning around 8 AM.",
                        "The pain is described as crushing, substernal, radiating to the left arm, associated with diaphoresis and nausea.",
                        "Patient denies any recent trauma or exertion. Pain is 8/10 in severity."
                    ]
                },
                "Physical Exam": {
                    "Vital Signs": ["T: 98.6°F, HR: 95 bpm, BP: 145/90 mmHg, RR: 18, O2 sat: 96% on RA"],
                    "General": ["Alert, oriented x3, appears uncomfortable due to pain"],
                    "Cardiovascular": ["Regular rate and rhythm, no murmurs, rubs, or gallops"],
                    "Pulmonary": ["Clear to auscultation bilaterally, no wheezes or crackles"],
                    "Abdomen": ["Soft, non-tender, non-distended, normal bowel sounds"]
                },
                "Medications": {
                    "Home Medications": [
                        "Lisinopril 10mg daily",
                        "Metformin 500mg twice daily",
                        "Aspirin 81mg daily"
                    ],
                    "Admission Medications": [
                        "Atorvastatin 40mg daily",
                        "Clopidogrel 75mg daily"
                    ]
                },
                "Allergies": {
                    "Drug Allergies": ["Penicillin - rash", "Sulfa - GI upset"]
                },
                "Past Medical History": {
                    "PMH": [
                        "Hypertension - diagnosed 2015",
                        "Type 2 Diabetes Mellitus - diagnosed 2018",
                        "Hyperlipidemia - diagnosed 2020"
                    ]
                },
                "Past Surgical History": {
                    "PSH": ["Appendectomy - 1995", "Cholecystectomy - 2010"]
                },
                "Family History": {
                    "FH": ["Father - MI at age 58", "Mother - stroke at age 72", "No family history of cancer"]
                },
                "Social History": {
                    "SH": [
                        "Tobacco: Former smoker, quit 5 years ago, 20 pack-year history",
                        "Alcohol: Social drinker, 2-3 drinks per week",
                        "Occupation: Retired teacher",
                        "Lives with spouse, independent ADLs"
                    ]
                },
                "Labs": {
                    "Laboratory Data": [
                        "Troponin I: 2.5 ng/mL (elevated)",
                        "CK-MB: 45 ng/mL (elevated)",
                        "BNP: 150 pg/mL",
                        "Glucose: 180 mg/dL",
                        "Creatinine: 1.2 mg/dL"
                    ]
                },
                "Imaging": {
                    "Chest X-ray": ["No acute cardiopulmonary process"],
                    "ECG": ["ST-elevation in leads II, III, aVF consistent with inferior STEMI"]
                },
                "Assessment And Plan": {
                    "Assessment & Plan": [
                        "1. ST-elevation myocardial infarction (STEMI) - inferior wall",
                        "   - Emergent cardiac catheterization",
                        "   - Dual antiplatelet therapy",
                        "   - Statin therapy",
                        "2. Type 2 Diabetes Mellitus",
                        "   - Continue home medications",
                        "   - Monitor blood glucose closely"
                    ]
                },
                "Hospital Course": {
                    "Brief Hospital Course": [
                        "Patient underwent emergent cardiac catheterization which revealed 100% occlusion of RCA.",
                        "Successful PCI with drug-eluting stent placement.",
                        "Patient recovered well post-procedure with resolution of chest pain."
                    ]
                },
                "Consults": {
                    "Consultations": ["Cardiology - for STEMI management", "Endocrinology - for diabetes management"]
                },
                "Procedures": {
                    "Procedures Performed": [
                        "Cardiac catheterization with PCI and stent placement to RCA",
                        "Echocardiogram - EF 45%, mild LV dysfunction"
                    ]
                },
                "Discharge Instructions": {
                    "Instructions": [
                        "Take all medications as prescribed",
                        "Follow up with cardiology in 1 week",
                        "Return to ED if chest pain recurs"
                    ]
                },
                "Disposition": {
                    "Discharge Disposition": ["Home with spouse"]
                }
            },
            "metadata": {
                "subject_id": "10001",
                "hadm_id": "20001", 
                "note_id": "test_note_001",
                "charttime": "2024-01-15 10:30:00",
                "category": "Discharge summary",
                "raw_text": "Sample clinical note text..."
            }
        }
    
    def test_notes_service(self) -> bool:
        """Test the notes service with chief complaint extraction."""
        try:
            print("\n🧪 Testing Notes Service...")
            from services.notes_service import NotesService
            
            service = NotesService()
            result = service.process_note_with_chief_complaint(
                note_id=self.sample_data["metadata"]["note_id"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                charttime=self.sample_data["metadata"]["charttime"],
                segmentation_json=self.sample_data["segmentation_json"]
            )
            
            if result and 'chief_complaint' in result:
                print(f"   ✅ Chief complaint extracted: {result['chief_complaint']}")
                self.test_results['notes_service'] = True
                return True
            else:
                print("   ❌ No chief complaint found in result")
                self.test_results['notes_service'] = False
                return False
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['notes_service'] = False
            return False
    
    def test_medications_service(self) -> bool:
        """Test medications extraction service."""
        try:
            print("\n💊 Testing Medications Service...")
            from services.medications_llm_service import MedicationsLLMService
            
            service = MedicationsLLMService()
            result = service.process_medications(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} medication records")
            self.test_results['medications_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['medications_service'] = False
            return False
    
    def test_physical_exam_service(self) -> bool:
        """Test physical exam extraction service."""
        try:
            print("\n🩺 Testing Physical Exam Service...")
            from services.physical_exam_llm_service import PhysicalExamLLMService
            
            service = PhysicalExamLLMService()
            result = service.process_physical_exam(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} physical exam records")
            self.test_results['physical_exam_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['physical_exam_service'] = False
            return False
    
    def test_clinical_findings_service(self) -> bool:
        """Test clinical findings extraction service."""
        try:
            print("\n🔬 Testing Clinical Findings Service...")
            from services.clinical_findings_llm_service import ClinicalFindingsLLMService
            
            service = ClinicalFindingsLLMService()
            result = service.process_clinical_findings(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} clinical findings records")
            self.test_results['clinical_findings_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['clinical_findings_service'] = False
            return False
    
    def test_imaging_service(self) -> bool:
        """Test imaging extraction service."""
        try:
            print("\n📷 Testing Imaging Service...")
            from services.imaging_llm_service import ImagingLLMService
            
            service = ImagingLLMService()
            result = service.process_imaging(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} imaging records")
            self.test_results['imaging_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['imaging_service'] = False
            return False
    
    def test_diagnosis_service(self) -> bool:
        """Test diagnosis extraction service."""
        try:
            print("\n🩺 Testing Diagnosis Service...")
            from services.diagnosis_llm_service import DiagnosisImpressionLLMService
            
            service = DiagnosisImpressionLLMService()
            result = service.process_diagnosis_impression(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} diagnosis records")
            self.test_results['diagnosis_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['diagnosis_service'] = False
            return False
    
    def test_allergies_service(self) -> bool:
        """Test allergies extraction service."""
        try:
            print("\n🚫 Testing Allergies Service...")
            from services.allergies_llm_service import AllergiesLLMService
            
            service = AllergiesLLMService()
            result = service.process_allergies(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} allergy records")
            self.test_results['allergies_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['allergies_service'] = False
            return False
    
    def test_social_history_service(self) -> bool:
        """Test social history extraction service."""
        try:
            print("\n👥 Testing Social History Service...")
            from services.social_history_llm_service import SocialHistoryLLMService
            
            service = SocialHistoryLLMService()
            result = service.process_social_history(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} social history records")
            self.test_results['social_history_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['social_history_service'] = False
            return False
    
    def test_medical_history_service(self) -> bool:
        """Test medical history extraction service."""
        try:
            print("\n📋 Testing Medical History Service...")
            from services.medical_history_llm_service import MedicalHistoryLLMService
            
            service = MedicalHistoryLLMService()
            result = service.process_medical_history(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} medical history records")
            self.test_results['medical_history_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['medical_history_service'] = False
            return False
    
    def test_consults_service(self) -> bool:
        """Test consults extraction service."""
        try:
            print("\n👩‍⚕️ Testing Consults Service...")
            from services.consults_llm_service import ConsultsLLMService
            
            service = ConsultsLLMService()
            result = service.process_consults(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} consults records")
            self.test_results['consults_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['consults_service'] = False
            return False
    
    def test_procedures_service(self) -> bool:
        """Test procedures extraction service."""
        try:
            print("\n🔧 Testing Procedures Service...")
            from services.procedures_llm_service import ProceduresLLMService
            
            service = ProceduresLLMService()
            result = service.process_procedures(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} procedure records")
            self.test_results['procedures_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['procedures_service'] = False
            return False
    
    def test_discharge_plan_service(self) -> bool:
        """Test discharge plan extraction service."""
        try:
            print("\n🏠 Testing Discharge Plan Service...")
            from services.discharge_plan_llm_service import DischargePlanLLMService
            
            service = DischargePlanLLMService()
            result = service.process_discharge_plan(
                segmentation_json=self.sample_data["segmentation_json"],
                subject_id=self.sample_data["metadata"]["subject_id"],
                hadm_id=self.sample_data["metadata"]["hadm_id"],
                note_id=self.sample_data["metadata"]["note_id"]
            )
            
            print(f"   📊 Extracted {len(result)} discharge plan records")
            self.test_results['discharge_plan_service'] = True
            return True
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['discharge_plan_service'] = False
            return False
    
    def test_content_validation(self) -> bool:
        """Test content validation logic with empty data."""
        try:
            print("\n🔍 Testing Content Validation...")
            from services.notes_service import NotesService
            
            # Test with empty segmentation
            service = NotesService()
            result = service.process_note_with_chief_complaint(
                note_id="empty_test",
                subject_id="test_subject",
                hadm_id="test_hadm",
                charttime="2024-01-01 00:00:00",
                segmentation_json={}  # Empty
            )
            
            if result and result.get('chief_complaint') is None:
                print("   ✅ Content validation working - no chief complaint extracted from empty data")
                self.test_results['content_validation'] = True
                return True
            else:
                print("   ❌ Content validation failed - should not extract from empty data")
                self.test_results['content_validation'] = False
                return False
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
            self.test_results['content_validation'] = False
            return False
    
    def run_all_tests(self) -> Dict[str, bool]:
        """Run all service tests."""
        print("🧪 Starting Comprehensive Service Testing")
        print("=" * 60)
        
        # List of all test methods
        test_methods = [
            self.test_notes_service,
            self.test_content_validation,
            self.test_medications_service,
            self.test_physical_exam_service,
            self.test_clinical_findings_service,
            self.test_imaging_service,
            self.test_diagnosis_service,
            self.test_allergies_service,
            self.test_social_history_service,
            self.test_medical_history_service,
            self.test_consults_service,
            self.test_procedures_service,
            self.test_discharge_plan_service
        ]
        
        # Run each test
        for test_method in test_methods:
            try:
                test_method()
            except Exception as e:
                print(f"   ❌ Unexpected error in {test_method.__name__}: {e}")
                traceback.print_exc()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 Test Results Summary:")
        print("=" * 60)
        
        passed = 0
        failed = 0
        
        for service, result in self.test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"   {service}: {status}")
            if result:
                passed += 1
            else:
                failed += 1
        
        print(f"\n📈 Overall Results: {passed} passed, {failed} failed")
        
        if failed == 0:
            print("🎉 All tests passed! Services are working correctly.")
        else:
            print("⚠️  Some tests failed. Check the errors above.")
        
        return self.test_results

def main():
    """Main test runner."""
    tester = ServiceTester()
    results = tester.run_all_tests()
    
    # Save results to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"test_results_{timestamp}.json"
    
    with open(results_file, 'w') as f:
        json.dump({
            'timestamp': timestamp,
            'results': results,
            'summary': {
                'total_tests': len(results),
                'passed': sum(results.values()),
                'failed': len(results) - sum(results.values())
            }
        }, f, indent=2)
    
    print(f"\n📄 Test results saved to: {results_file}")

if __name__ == "__main__":
    main()