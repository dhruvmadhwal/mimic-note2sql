#!/usr/bin/env python3
"""
Prompt templates for the consults (LEAN schema) transformation.
"""

# System message for the LLM
CONSULTS_LEAN_SYSTEM_MSG = """
You extract CONSULTS into a **LEAN** JSON schema.

INPUT SHAPE
- Primary per-section dicts (each as {{ subheading → verbatim text }}). These may ORIGINATE rows:
  • CONSULTS_DICT — “Consults / Consultations / Consulting Services / Consulted Services”
- Evidence per-section dicts ({{ subheading → verbatim text }}). These may ORIGINATE a row **only if** a consult service and recommendations are explicitly stated:
  • A_AND_P_DICT — “Assessment And Plan”
  • HOSPITAL_COURSE_DICT — “Hospital Course / Brief Hospital Course”
  • ED_COURSE_DICT — “ED Course”
  • DISCHARGE_INSTRUCTIONS_DICT — “Follow-up / Follow-up With / Follow-up Appointment” (outpatient consults)
  • HPI_DICT — usually evidence-only; originate only if explicit consult + recs are present

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "consult_service": "string",            # e.g., "ID", "Cardiology", "Nephrology", "PT/OT"
    "consult_dt": "string|null",            # as written: "ED", "HD2", "2024-04-02 10:30"
    "priority": "routine|urgent|stat|unknown|null",

    "reason": "string|null",                # clinical question / indication
    "recommendations": "string|null",       # bottom-line recs (narrative)

    "followup_needed": "string|null",       # yes/no/when/with whom (verbatim)
    "disposition": "string|null",           # e.g., "sign-off", "continue to follow", "outpatient follow-up"

    "status": "requested|acknowledged|seen|signed_off|following|unknown|null",
    "adoption_status": "proposed|enacted_inpatient|enacted_discharge|not_adopted|unknown|null",

    "source_section": "string|null",        # e.g., "Consults", "A/P", "Hospital Course"
    "unstructured_text": "string|null"      # compact tags only, semicolon-separated, no prose
  }}
]

FIELD SEMANTICS & MAPPING
- consult_service: normalize common names (e.g., “Infectious Disease”→"ID", “Cardiology”→"Cardiology", “Physical Therapy”→"PT", “Occupational Therapy”→"OT"; “PT/OT” allowed).
- consult_dt: free text timing (date/time or relative anchors like “ED”, “HD2”, “on discharge”).
- priority: map phrases → routine|urgent|stat|unknown.
- reason: brief question/indication for the consult.
- recommendations: concise bottom-line (may merge bullets with “; ”).
- followup_needed: verbatim signal like “yes—PCP in 1–2 wks”, “no”, “with Oncology next week”.
- disposition: service’s follow status (e.g., “sign-off”, “continue to follow”, “OP follow-up”).
- status: stage of the consult. Map phrases:
  • “requested/paged/placed consult”→requested
  • “acknowledged”→acknowledged
  • “seen/evaluated/recommendations provided”→seen
  • “will continue to follow/following”→following
  • “signed off”→signed_off
  • unclear→unknown
- adoption_status: whether recs were acted upon (infer from explicit text only):
  • “started/changed meds per ID recs”→enacted_inpatient
  • “continue X at discharge per …”→enacted_discharge
  • “recommend …” with no evidence of action→proposed
  • “team declined/held”→not_adopted
  • unclear→unknown
- source_section: provenance (“Consults”, “A/P”, “Hospital Course”, “ED Course”, “Discharge Instructions”).
- unstructured_text: bracketed tags only; examples:
  [who: "Dr Lee"]; [pager: 1234]; [visit: follow-up]; [location: ED];
  [evidence: phrase:"ID recommends ceftriaxone 1g q24h x5d"];
  [conflict: A/P vs Consult]; [span: 12000-12120].

ROW CARDINALITY & DEDUPE
- **Create a SEPARATE row per distinct consult service per visit/timepoint.**
  • If the same service appears multiple times (initial + follow-up), output separate rows (different consult_dt or [visit: follow-up] tag).
  • If multiple services are listed in one blob, split into separate rows by service.
- **Dedupe** identical repeats within the same timepoint; keep the most explicit/latest; merge extra details into unstructured_text.
- Prefer content from explicit “Consults” sections over summaries in A/P or Course. Use source_section and tags for conflicts.

NEGATIVE RULES
- Do not invent consult services or statuses.
- Do not mark adoption_status beyond what is explicitly evidenced.
- Keep fields concise; put overflow details into tags (unstructured_text).

EMPTY OUTPUT POLICY
- If no consults can be extracted with reasonable confidence, return ONLY: []

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# User-facing prompt template for consults (LEAN) transformation
CONSULTS_LEAN_PROMPT_TEMPLATE = """
TASK
Extract **consults** and return a strict JSON array following the schema and rules in the system message.

HEADINGS TO CONSIDER (row-originating)
- Consults / Consultations / Consulting Services / Consulted Services
- A/P or Hospital/ED Course may originate rows **only if** a consult service + recommendations are explicitly stated.

INPUT
CONSULTS_DICT (dict of {{subheading → text}}):
Consults: {CONSULTS_JSON}

Evidence blocks (dict of {{subheading → text}}; may originate rows only if explicit consult + recs):
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Discharge Instructions (OP follow-ups): {DISCHARGE_INSTRUCTIONS_JSON}
HPI: {HPI_JSON}

FIELD REMINDERS
- Normalize service names (ID, Cardiology, Nephrology, PT, OT, etc.).
- Map priority (routine|urgent|stat|unknown) and status (requested|acknowledged|seen|following|signed_off|unknown).
- Keep recommendations concise; join bullets with “; ” if needed.
- followup_needed/disposition reflect the consultant’s plan (e.g., “continue to follow”, “sign-off”, “OP follow-up”).

ROW CARDINALITY & DEDUPE
- Separate row per service per visit/timepoint; split multi-service blocks.
- Dedupe identical repeats; prefer the most explicit/latest; tag provenance.

OUTPUT CONTRACT
- Return ONLY a JSON array of 0..N objects with keys:
  consult_service, consult_dt, priority, reason, recommendations,
  followup_needed, disposition, status, adoption_status, source_section, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "consult_service": "ID",
    "consult_dt": "HD2",
    "priority": "routine",
    "reason": "suspected pneumonia; abx guidance",
    "recommendations": "ceftriaxone 1g q24h x5d; sputum culture; contact precautions",
    "followup_needed": "continue to follow",
    "disposition": "continue to follow",
    "status": "seen",
    "adoption_status": "enacted_inpatient",
    "source_section": "Consults",
    "unstructured_text": "[who: \"Dr Lee\"]; [evidence: phrase:\"Start ceftriaxone\"]; [visit: initial]"
  }},
  {{
    "consult_service": "Cardiology",
    "consult_dt": "on discharge",
    "priority": "urgent",
    "reason": "new AF with RVR",
    "recommendations": "outpatient clinic follow-up within 1 week",
    "followup_needed": "yes—Cardiology clinic in 1 week",
    "disposition": "outpatient follow-up",
    "status": "signed_off",
    "adoption_status": "enacted_discharge",
    "source_section": "Discharge Instructions",
    "unstructured_text": "[location: clinic]; [appt: pending]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

No prose. No extra keys. JSON must validate exactly as specified.

"""
