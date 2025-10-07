"""
Canonical section mappings for clinical note parsing.
"""
from typing import Dict, List

# Canonical -> aliases mapping
CANONICAL_MAPPINGS: Dict[str, List[str]] = {
    "HPI": ["HPI", "History of Present Illness", "HISTORY OF PRESENT ILLNESS", "Present Illness", "H.P.I."],
    "Assessment And Plan": ["Assessment & Plan", "Assessment/Plan", "A/P", "Assessment and Plan", "A&P", "A and P", "I/P", "Impression and Plan", "Assessment Plan"],
    "Physical Exam": ["Physical Exam", "Physical Examination", "PE", "P/E", "PE:", "Admission Physical Exam", "Discharge Physical Exam", "Physical Examination:"],
    "Review Of Systems": ["Review of Systems", "ROS", "System Review", "Systems Review", "Review of System", "ROS:"],
    "Medications": ["Medications", "Meds", "Current Medications", "Home Medications", "Discharge Medications", "Rx", "Medication List", "Medication(s)", "Current Meds", "Home Meds", "Pre-Admission Medications", "Preadmission Medications", "Meds on Admission", "Admission Medications", "Discharge Meds", "DC Meds"],
    "Allergies": ["Allergies", "Allergy", "Drug Allergies", "Allergies/ADR", "Adverse Reactions", "No Known Drug Allergies", "NKDA", "NKA"],
    "Past Medical History": ["Past Medical History", "PMH", "Medical History", "PMHx", "Medical Hx", "Past Med Hx"],
    "Past Surgical History": ["Past Surgical History", "PSH", "Surgical History", "PSHx", "Surgical Hx", "Past Surg Hx"],
    "Family History": ["Family History", "FH", "Family Hx", "FHx", "Family HX"],
    "Social History": ["Social History", "SH", "Social Hx", "Social", "SHx", "Soc Hx", "Habits"],
    "Vital Signs": ["Vital Signs", "Vitals", "VS", "Admission Vitals", "Vital Signs at Admission", "T/P/R/BP", "TPRBP"],
    "Labs": ["Labs", "Laboratory Data", "Lab Results", "Laboratory Studies", "Laboratory", "Lab Data", "Labwork", "Pertinent Labs", "Admission Labs", "Discharge Labs", "NOTABLE LABS", "MICROBIOLOGY"],
    "Imaging": ["Imaging", "Radiology", "Imaging Results", "Studies", "Imaging Studies"],
    "Diagnosis / Impression": ["Diagnosis", "Diagnoses", "Impression", "Dx", "Discharge Diagnosis", "Primary Diagnosis", "Principal Diagnosis", "Final Diagnosis", "Discharge Diagnoses", "Dx."],
    "Hospital Course": ["Hospital Course", "Course", "Brief Hospital Course", "Course in Hospital", "Hospitalization Course", "Course:"],
    "ED Course": ["ED Course", "Emergency Department Course", "Emergency Dept Course", "ER Course"],
    "Intake and Output": ["Intake and Output", "I/O", "Intake & Output", "I&O", "Intake/Output"],
    "Problem List": ["Problem List", "Active Problems", "Active Problem List", "Problems"],
    "Procedures": ["Procedures", "Operative Note", "Procedure(s) Performed", "Operative Procedures", "Operations"],
    "Consults": ["Consults", "Consultations", "Consulting Services", "Consulted Services"],
    "Disposition": ["Disposition", "Dispo", "Discharge Disposition", "Discharge Destination", "Discharge To", "Dispo:"],
    "Discharge Instructions": ["Discharge Instructions", "Instructions", "Patient Instructions", "Instructions to Patient", "Discharge Recommendations", "Follow-up", "Follow up", "Follow-up Instructions", "Follow Up Instructions", "Follow-up Plan", "Follow-up With", "Follow-up Appointment"],
    "Chief Complaint": ["CC", "Chief Complaint", "C.C.", "Presenting Complaint", "Reason for Admission", "Reason for Visit", "Reason for Presentation"],
    "ED Triage": ["ED Triage", "Triage", "Emergency Triage", "Triage Note", "Triage Assessment"],
    "Discharge Condition": ["Discharge Condition", "Condition on Discharge", "Condition at Discharge", "Condition @ Discharge", "Status at Discharge", "Condition Upon Discharge"],
    "Pertinent Results": ["Pertinent Results", "Pertinent Studies", "Results", "Diagnostic Results", "Relevant Results", "Pertinent Data"],
    "Code Status": ["Code Status", "Code", "Resuscitation Status", "Resuscitation Preferences", "Goals of Care", "GOC", "Advance Directives", "Advance Directive", "POLST", "DNR/DNI", "DNR / DNI", "HCP", "Health Care Proxy", "Proxy"],
}