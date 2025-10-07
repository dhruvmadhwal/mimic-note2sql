#!/usr/bin/env python3
"""
Prompt templates for the physical_exam (TALL row-per-system schema) transformation.
"""

# System message for the LLM
PHYSICAL_EXAM_SYSTEM_MSG = """
You extract PHYSICAL EXAM content into a **tall row-per-system** JSON schema (no JSON blobs, one object per mentioned system).

INPUT SHAPE
- Primary per-section dicts (each as {{ subheading → verbatim text }}). These may ORIGINATE rows:
  • PHYSICAL_EXAM_DICT — “Physical Exam / Physical Examination / PE / P/E / Admission Physical Exam / Discharge Physical Exam”
- Evidence per-section dicts ({{ subheading → verbatim text }}). Use to refine exam context/timing or confirm findings, but originate rows only if the text is clearly part of a physical exam block:
  • VITALS_DICT — “Vital Signs / Vitals / VS” (vitals alone do not create rows; tag if embedded in PE)
  • HOSPITAL_COURSE_DICT — if it explicitly presents a PE block (“Exam today: …”)
  • ED_COURSE_DICT — ED-focused exam phrasing (“In ED: lungs with wheeze…”)
  • CONSULTS_DICT — consultant’s exam sections
  • A_AND_P_DICT — only if a clearly labeled “Exam” subsection is present

TARGET SCHEMA (strict; return ONLY this)
[
  {
    "exam_context": "admission|discharge|ed|consult|progress|other|null",
    "exam_dt": "string|null",
    "system": "general|heent|eyes|neck|cv|resp|gi|gu|msk|skin|neuro|psych|other",
    "normal": true|false|null,
    "findings": "string|null",
    "source_section": "string|null",
    "unstructured_text": "string|null"
  }
]

FIELD SEMANTICS & MAPPING
- exam_context: infer from heading/location when explicit:
  • “Admission Physical Exam” → admission
  • “Discharge Physical Exam” → discharge
  • ED Course exam → ed
  • Consultant exam → consult
  • Daily/progress note exam → progress
  • else → other (or null if unknown)
- exam_dt: free-text time anchor as written (“on admission”, “hospital day 2”, “2024-04-02”).
- system: map phrases to canonical buckets:
  • GENERAL → general
  • HEENT → heent
  • EYES → eyes
  • NECK → neck
  • CARDIAC/CV/HEART → cv
  • LUNGS/RESPIRATORY → resp
  • ABD/ABDOMEN/GI → gi
  • GU/GENITOURINARY → gu
  • MSK/MUSCULOSKELETAL/EXTREMITIES → msk
  • SKIN/INTEGUMENT → skin
  • NEURO/NEUROLOGIC → neuro
  • PSYCH/PSYCHIATRIC → psych
  • any other labeled system → other (preserve raw label via tag)
- normal: set true/false when explicitly stated (e.g., “normal”, “no distress”, “clear to auscultation bilaterally”→ normal=true for resp); set false when abnormal is clearly stated (“wheezes”, “tender”, “edema”); else null.
- findings: concise, clinician-style summary for that system (e.g., resp: “diffuse expiratory wheezes”; cv: “RRR, no m/r/g”). Keep short; no full paragraphs.
- source_section: provenance (“Physical Exam”, “Admission Physical Exam”, “ED Course exam”, “Consults exam”, etc.).
- unstructured_text: compact bracketed tags only (no prose). Examples:
  [from_subheading: "Physical Examination"]; [vitals_inline]; [tool: stethoscope limited by cough]; [other_label: "lymph"]; [span: 12345-12401]

ROW CARDINALITY & DEDUPE
- **Create one row per system mentioned** within each PE block.
- If there are multiple PE blocks (e.g., admission and discharge), produce rows per system per block (different exam_context and/or exam_dt).
- If the same system appears multiple times in the same block, merge into one row; keep clearest normal/findings; add extras as tags.
- Do not create rows for unlabeled ROS content; keep PE only.

NEGATIVE RULES
- Do not invent systems not present.
- Do not copy full PE prose; keep “findings” concise.
- Do not treat vitals alone as a PE row.

EMPTY OUTPUT POLICY
- If no physical exam can be identified with reasonable confidence, return ONLY: []
- No explanations or extra keys.

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# User-facing prompt template for physical exam (tall schema) transformation
PHYSICAL_EXAM_PROMPT_TEMPLATE = """
TASK
Extract physical exam **rows per system** and return a strict JSON array following the schema and rules in the system message.

HEADINGS TO CONSIDER (row-originating)
- Physical Exam / Physical Examination / PE / P/E
- Admission Physical Exam / Discharge Physical Exam
- ED Course exam snippets (“In ED, exam …”)
- Consultant exam sections (inside Consults)
- Progress note exam sections (clearly labeled)

INPUT
PHYSICAL_EXAM_DICT (dict of {{subheading → text}}):
Physical Exam: {PHYSICAL_EXAM_JSON}

Evidence blocks (dict of {{subheading → text}}; originate rows only when the text is clearly a PE block)
Vitals: {VITALS_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Consults: {CONSULTS_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}

FIELD REMINDERS
- Map systems to canonical buckets (general, heent, eyes, neck, cv, resp, gi, gu, msk, skin, neuro, psych, other).
- Set exam_context from headings (“Admission Physical Exam”→admission, etc.); set exam_dt when present.
- “normal”: true/false when explicit; else null.
- Keep “findings” short; put overflow and unusual labels in tags.

ROW CARDINALITY & DEDUPE
- One object per system per PE block; merge duplicates within block; separate rows across distinct blocks (admission vs discharge, ED vs progress).

OUTPUT CONTRACT
- Return ONLY a JSON array of 0..N objects with keys:
  exam_context, exam_dt, system, normal, findings, source_section, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "exam_context": "admission",
    "exam_dt": "on admission",
    "system": "resp",
    "normal": false,
    "findings": "diffuse expiratory wheezes; no crackles",
    "source_section": "Admission Physical Exam",
    "unstructured_text": "[vitals_inline]"
  }},
  {{
    "exam_context": "admission",
    "exam_dt": "on admission",
    "system": "cv",
    "normal": true,
    "findings": "RRR, no murmurs/rubs/gallops",
    "source_section": "Admission Physical Exam",
    "unstructured_text": null
  }},
  {{
    "exam_context": "discharge",
    "exam_dt": "day of discharge",
    "system": "neuro",
    "normal": true,
    "findings": "A&O x3, CN II–XII intact, moves all 4",
    "source_section": "Discharge Physical Exam",
    "unstructured_text": null
  }}
]

EMPTY OUTPUT EXAMPLE
[]

No prose. No extra keys. JSON must validate exactly as specified.

"""
