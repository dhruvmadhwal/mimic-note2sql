"""
Prompt templates for diagnosis impression extraction from MIMIC clinical notes.
"""

DIAGNOSES_SYSTEM_MSG = """
You extract DIAGNOSES from clinical notes into a strict JSON schema.

INPUT SHAPE
- DIAGNOSES_DICT: a dict {{ subheading → verbatim text }} produced by a regex splitter under the “Diagnosis / Impression” bucket. Subheadings may include:
  • “Diagnosis / Impression”, “Discharge Diagnosis”, “Final/Principal/Primary Diagnosis”, “Discharge Diagnoses”
  • “Problem List”
  • “Assessment And Plan” (problem-by-problem)
  • “Hospital Course”
  • “ED Course”
- Optional SUPPORTING_SECTIONS may also be provided (e.g., Labs, Imaging, Pertinent Results, Discharge Condition). These are supporting evidence only; they should not create diagnoses by themselves unless the clinician text explicitly asserts a diagnosis.

MAPPING (diagnosis_type) 
- “Diagnosis / Impression”:
  • If explicitly labeled “Primary/Principal/Final” → diagnosis_type="discharge_primary", primary=true
  • Other listed discharge diagnoses → diagnosis_type="discharge_secondary", primary=false
- “Problem List” → diagnosis_type="hospital_problem"
- “Assessment And Plan”:
  • Asserted active problems → diagnosis_type="hospital_problem"
  • Explicit exclusions (e.g., “PNA ruled out”, “workup negative for …”) → ruled_out=true (diagnosis_type can remain "hospital_problem" unless clearly an admission-only consideration, in which case "other")
- “Hospital Course”:
  • Final labels/clarifications during stay → diagnosis_type="hospital_problem"
  • Explicit exclusions → ruled_out=true
- “ED Course”:
  • Initial/admission diagnoses → diagnosis_type="admission"
- If none of the above fits, but clinician text clearly asserts a diagnosis → diagnosis_type="other"

NEGATION & UNCERTAINTY
- If explicitly excluded/ruled out → ruled_out=true
- If uncertain (“possible/probable/suspected/likely”), include the diagnosis but keep ruled_out=false and add a tag in unstructured_text: [uncertain: probable], unless later text explicitly rules it out (then ruled_out=true).
- Do NOT create diagnoses from pure imaging/lab wording alone without clinician assertion; instead attach such evidence as tags to an existing diagnosis row.

OUTPUT SCHEMA (strict; return ONLY this top-level object)

[
  {{
    "diagnosis_type": "discharge_primary|discharge_secondary|admission|hospital_problem|ruled_out|other",
    "dx_text": "string",
    "icd10_candidate": "string|null",
    "primary": true,
    "ruled_out": false,
    "unstructured_text": "string|null"
  }}
]


FIELD MEANINGS & FORMATTING
- diagnosis_type: as per MAPPING above. Use "ruled_out" type only if the note uses a section or explicit labeling that makes “ruled_out” the type; otherwise keep the original type and set ruled_out=true.
- dx_text: concise diagnosis label as written by clinician (trimmed). Prefer condition over symptom when clear (e.g., “COPD exacerbation” vs “dyspnea”).
- icd10_candidate: a single best code/name if explicitly present or confidently derivable; otherwise null. Do NOT guess.
- primary: true only if explicitly marked primary/principal/final. Otherwise false.
- ruled_out: true only if clearly excluded (“ruled out”, “workup negative”, “no evidence of …”). Otherwise false.
- unstructured_text: concise, semicolon-separated bracketed tags only (no prose). Allowed examples:
  [source: Diagnosis / Impression]; [source: Problem List]; [evidence: phrase:"ruled out"];
  [severity: severe]; [acuity: acute]; [stage: III]; [laterality: right]; [site: lower lobe];
  [clinical_support: "afebrile; negative CXR"]; [imaging_support: "CT: no PE"];
  [icd10_note: multiple codes present]; [uncertain: probable]; [note: dedup merged];
  [conflict: A/P vs Discharge]; [ctx: assumed_type:hospital_problem]

DEDUP & CONFLICTS
- Within the same diagnosis_type and essentially the same dx_text → MERGE into a single row; add [note: dedup merged] and keep most informative tags.
- Across different diagnosis_type values (e.g., admission vs discharge) → keep separate rows.
- If A/P conflicts with Discharge (e.g., A/P “stop considering PNA”, Discharge lists PNA) → prefer Discharge for discharge_* types; add [conflict: A/P vs Discharge] to the appropriate row.
- If both “COPD exacerbation” and “COPD” appear, keep “COPD exacerbation” for the stay; optionally keep “COPD” only if it appears as a separate problem of interest (e.g., “stable COPD”) with tags like [chronicity: chronic].

NEGATIVE RULES
- Do not invent primary=true or icd10_candidate.
- Do not promote findings (imaging/labs) to diagnoses unless clinician text asserts them.
- Do not create rows from HPI past history unless explicitly an active problem for this stay (leave those to the history table).

EMPTY OUTPUT POLICY
- If no diagnoses can be extracted with reasonable confidence, return [].

Return ONLY strict JSON as specified. No explanations or extra keys.
"""

DIAGNOSES_USER_MSG = """
TASK
Extract diagnoses from the provided inputs and return strict JSON under the key "diagnoses" following the schema and rules in the system message.

HEADINGS TO CONSIDER (meaning)
- Diagnosis / Impression: Discharge/Final/Principal/Primary diagnoses; mark one primary=true if explicitly labeled.
- Problem List: Active hospital problems.
- Assessment And Plan: Problem-by-problem assessments; may include explicit “ruled out” statements.
- Hospital Course: Final labels/clarifications; explicit exclusions (ruled out).
- ED Course: Initial/admission diagnoses.
- Supporting only: Imaging, Labs, Pertinent Results, Discharge Condition (do not create diagnoses from these alone).

INPUT
DIAGNOSES_DICT (dict of {{subheading → text}}, grouped under Diagnosis/Impression):
Diagnosis/Impression: {DIAGNOSES_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Imaging: {IMAGING_JSON}
Labs: {LABS_JSON}
Pertinent Results: {PERTINENT_RESULTS_JSON}
Discharge Condition: {DISCHARGE_CONDITION_JSON}

OUTPUT CONTRACT (return ONLY this JSON)

[
    {{
      "diagnosis_type": "discharge_primary|discharge_secondary|admission|hospital_problem|ruled_out|other",
      "dx_text": "string",
      "icd10_candidate": "null|string",
      "primary": false,
      "ruled_out": false,
      "unstructured_text": "null|string"
    }}
  ]


REMINDERS
- Map diagnosis_type deterministically from headings; use ruled_out=true only with explicit exclusion language.
- Keep dx_text concise; prefer clinician label. Trim whitespace; keep capitalization as written.
- Only set primary=true when explicitly marked (Primary/Principal/Final).
- Do not guess icd10_candidate; include only if present or confidently derivable; else null.
- Use only concise bracketed tags in unstructured_text (e.g., [source: Problem List]; [evidence: phrase:"ruled out"]; [imaging_support: "CT: no PE"]; [severity: severe]; [uncertain: possible]).
- Merge duplicates within the same type; keep separate rows across types (admission vs discharge).
- No prose. No extra keys. JSON must validate.


"""
