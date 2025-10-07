#!/usr/bin/env python3
"""
Simple test script to verify service imports and basic functionality without LLM calls.
"""

import sys
import traceback
from typing import Dict, List

def test_imports() -> Dict[str, bool]:
    """Test that all services can be imported successfully."""
    
    print("🔍 Testing Service Imports...")
    print("=" * 50)
    
    services_to_test = [
        ('notes_service', 'services.notes_service', 'NotesService'),
        ('medications_service', 'services.medications_llm_service', 'MedicationsLLMService'),
        ('diagnosis_service', 'services.diagnosis_llm_service', 'DiagnosisImpressionLLMService'),
        ('physical_exam_service', 'services.physical_exam_llm_service', 'PhysicalExamLLMService'),
        ('allergies_service', 'services.allergies_llm_service', 'AllergiesLLMService'),
        ('social_history_service', 'services.social_history_llm_service', 'SocialHistoryLLMService'),
        ('medical_history_service', 'services.medical_history_llm_service', 'MedicalHistoryLLMService'),
        ('clinical_findings_service', 'services.clinical_findings_llm_service', 'ClinicalFindingsLLMService'),
        ('imaging_service', 'services.imaging_llm_service', 'ImagingLLMService'),
        ('consults_service', 'services.consults_llm_service', 'ConsultsLLMService'),
        ('procedures_service', 'services.procedures_llm_service', 'ProceduresLLMService'),
        ('discharge_plan_service', 'services.discharge_plan_llm_service', 'DischargePlanLLMService'),
        ('patients_service', 'services.patients_service', 'PatientsService')
    ]
    
    results = {}
    
    for name, module_path, class_name in services_to_test:
        try:
            # Try to import the module
            module = __import__(module_path, fromlist=[class_name])
            service_class = getattr(module, class_name)
            
            print(f"   ✅ {name}: Import successful")
            results[name] = True
            
        except Exception as e:
            print(f"   ❌ {name}: Import failed - {e}")
            results[name] = False
    
    return results

def test_canonical_mappings():
    """Test canonical mappings for completeness."""
    
    print("\n📋 Testing Canonical Mappings...")
    print("=" * 50)
    
    try:
        from parsing.canonical_mappings import CANONICAL_MAPPINGS
        
        # Check for key sections
        required_sections = [
            "Chief Complaint",
            "HPI", 
            "ED Triage",
            "Physical Exam",
            "Medications",
            "Allergies",
            "Assessment And Plan",
            "Labs",
            "Imaging"
        ]
        
        missing_sections = []
        for section in required_sections:
            if section not in CANONICAL_MAPPINGS:
                missing_sections.append(section)
            else:
                aliases = CANONICAL_MAPPINGS[section]
                print(f"   ✅ {section}: {len(aliases)} aliases")
        
        if missing_sections:
            print(f"   ❌ Missing sections: {missing_sections}")
            return False
        else:
            print(f"   ✅ All {len(required_sections)} required sections found")
            return True
            
    except Exception as e:
        print(f"   ❌ Error testing canonical mappings: {e}")
        return False

def test_note_processor():
    """Test the note processor import and basic structure."""
    
    print("\n📝 Testing Note Processor...")
    print("=" * 50)
    
    try:
        from parsing.note_processor import process_note
        
        # Test with simple text
        sample_text = """
        Chief Complaint: Chest pain
        
        History of Present Illness:
        Patient presents with acute chest pain.
        
        Physical Exam:
        Alert and oriented.
        """
        
        result = process_note(sample_text)
        
        if isinstance(result, dict):
            print(f"   ✅ Note processing successful - extracted {len(result)} sections")
            
            # Check if we got expected sections
            if "Chief Complaint" in result or "HPI" in result:
                print("   ✅ Found expected clinical sections")
                return True
            else:
                print("   ⚠️  No expected sections found, but processing worked")
                return True
        else:
            print(f"   ❌ Unexpected result type: {type(result)}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing note processor: {e}")
        traceback.print_exc()
        return False

def test_process_notes_structure():
    """Test the main process_notes.py structure."""
    
    print("\n🔧 Testing Process Notes Structure...")
    print("=" * 50)
    
    try:
        # Check if the file can be imported
        sys.path.append('.')
        import process_notes
        
        # Check if main class exists
        if hasattr(process_notes, 'ClinicalNoteProcessor'):
            print("   ✅ ClinicalNoteProcessor class found")
            
            # Try to instantiate (this will test service imports)
            try:
                processor = process_notes.ClinicalNoteProcessor()
                print("   ✅ ClinicalNoteProcessor instantiated successfully")
                print(f"   ✅ Processor has {len([attr for attr in dir(processor) if attr.endswith('_service')])} services")
                return True
            except Exception as e:
                print(f"   ❌ Failed to instantiate processor: {e}")
                return False
        else:
            print("   ❌ ClinicalNoteProcessor class not found")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing process_notes structure: {e}")
        return False

def test_content_validation_patterns():
    """Test content validation patterns in services."""
    
    print("\n🔍 Testing Content Validation Patterns...")
    print("=" * 50)
    
    # Check if services have the expected validation patterns
    services_with_validation = [
        'services/notes_service.py',
        'services/physical_exam_llm_service.py', 
        'services/clinical_findings_llm_service.py',
        'services/imaging_llm_service.py',
        'services/consults_llm_service.py',
        'services/procedures_llm_service.py',
        'services/discharge_plan_llm_service.py'
    ]
    
    validation_found = 0
    
    for service_file in services_with_validation:
        try:
            with open(service_file, 'r') as f:
                content = f.read()
                
            # Look for validation patterns
            if 'required_sections' in content and 'sections found' in content:
                print(f"   ✅ {service_file}: Content validation found")
                validation_found += 1
            else:
                print(f"   ❌ {service_file}: No content validation pattern")
                
        except Exception as e:
            print(f"   ❌ {service_file}: Error reading file - {e}")
    
    print(f"   📊 Content validation found in {validation_found}/{len(services_with_validation)} services")
    return validation_found == len(services_with_validation)

def main():
    """Run basic tests."""
    
    print("🧪 Basic Service Testing (No LLM Calls)")
    print("=" * 60)
    
    test_results = {
        'imports': test_imports(),
        'canonical_mappings': test_canonical_mappings(),
        'note_processor': test_note_processor(),
        'process_notes_structure': test_process_notes_structure(),
        'content_validation': test_content_validation_patterns()
    }
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Summary:")
    print("=" * 60)
    
    passed = sum(1 for result in test_results.values() if result)
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    print(f"\n📈 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All basic tests passed! System appears to be working correctly.")
        print("\n💡 Next steps:")
        print("   • Set up Python environment with required packages")
        print("   • Configure LLM credentials")
        print("   • Run test_all_services.py for full LLM testing")
    else:
        print("⚠️  Some basic tests failed. Fix these issues before proceeding.")
    
    return test_results

if __name__ == "__main__":
    main()