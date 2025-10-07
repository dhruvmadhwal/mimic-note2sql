#!/usr/bin/env python3
"""
Prompt templates for the discharge_plan (FLAT *minimal* schema, no JSON blobs) transformation.
"""

# ===========================
# System message for the LLM
# ===========================
DISCHARGE_PLAN_MIN_SYSTEM_MSG = """
You extract DISCHARGE PLAN information into a **FLAT minimal** JSON schema (no JSON blobs).

INPUT SHAPE
- Primary per-section dicts (each as {{ subheading → verbatim text }}). These may ORIGINATE fields when explicit:
  • DISCHARGE_INSTRUCTIONS_DICT — “Discharge Instructions / Patient Instructions / Follow-up / Follow up / Follow-up Instructions / Follow-up Plan / Follow-up With / Follow-up Appointment”
  • DISPOSITION_DICT — “Disposition / Discharge Disposition / Discharge Destination / Discharge To / Dispo”
  • CODE_STATUS_DICT — “Code Status / Resuscitation Status / Goals of Care / Advance Directives / POLST / DNR/DNI / HCP / Proxy”
  • DISCHARGE_CONDITION_DICT — “Discharge Condition / Condition at Discharge / Status at Discharge” (context only)

- Evidence-only per-section dicts ({{ subheading → verbatim text }}). Use to corroborate or time-anchor; only originate discharge fields if text **explicitly** states the discharge plan:
  • A_AND_P_DICT — “Assessment And Plan”
  • HOSPITAL_COURSE_DICT — “Hospital Course”
  • CONSULTS_DICT — consultant recommendations **adopted at discharge**
  • HPI_DICT / ED_COURSE_DICT — usually not discharge; evidence only unless explicitly marked as discharge plan

OUTPUT SCHEMA (strict; return ONLY this)
[
  {
    "disposition_enum": "home|snf|rehab|ltac|transfer|expired|ama|other",
    "destination_facility": "string|null",
    "home_services": ["string", ...]|null,
    "followup_who": "string|null",
    "followup_where": "string|null",
    "followup_when": "string|null",
    "followup_appointment_dt": "string|null",
    "code": "full|dnr|dni|dnr_dni|comfort_only|other|null",
    "language": "string|null",
    "unstructured_text": "string|null"
  }
]

FIELD SEMANTICS & MAPPING
- disposition_enum:
  • Map phrases:
    – home/home with services → "home"
    – SNF / skilled nursing facility → "snf"
    – inpatient rehab / ARU → "rehab"
    – LTAC / long-term acute care → "ltac"
    – transfer to outside hospital/service → "transfer"
    – expired / death → "expired"
    – AMA / against medical advice → "ama"
    – otherwise → "other" (preserve phrase in tags)
- destination_facility: placement/facility name (“Rose SNF”), if any.
- home_services: list of short tokens (e.g., ["PT","OT","Home RN","HHA","Home O2"]). Normalize common variants (Visiting nurse→Home RN).
- followup_* (primary follow-up only): populate **one** most-important follow-up if multiple are listed (prefer scheduled > specific time window > vague). Put additional follow-ups in `unstructured_text` tags (see below).
- code: map code terms to enum:
  • Full Code→full; DNR→dnr; DNI→dni; DNR/DNI→dnr_dni; CMO/comfort measures only→comfort_only; else other.
- language: primary language if specified (“Spanish”); if only “interpreter required” and language unknown → language=null + tag.
- unstructured_text: concise bracketed tags only (semicolon-separated; no prose). Examples:
  [source: Discharge Instructions]; [source: Disposition];
  [fu2: Oncology|Cancer Center|in 2w|2025-03-12 09:00];
  [services_detail: "VNA 3x/wk"]; [equipment: "home O2 2L NC"]; [activity: "as tolerated"]; [diet: "cardiac"];
  [code_evidence: phrase:"DNR/DNI"]; [proxy: HCP on file]; [interpreter: required]; [conflict: A/P vs Discharge].

ROW CARDINALITY & DEDUPE
- Produce **at most ONE** consolidated discharge plan object per note (0 or 1).
- Merge content across sections; prefer explicit discharge sections over A/P or Course.
- **Follow-ups:** output only the **primary** follow-up in the flat columns; encode all additional follow-ups as `[fuN: who|where|when|appointment_dt]` tags. **Dedupe** identical repeats; prefer the most explicit/latest if conflicts.
- **Services:** union unique service tokens in `home_services`; avoid duplicates (“PT” only once).
- **Code status:** prefer the latest/most explicit from discharge sections; add `[conflict: code_status]` if inconsistent elsewhere.

NEGATIVE RULES
- Do not infer discharge intent from inpatient plans lacking explicit discharge language.
- Do not invent dates/times; keep as written or leave null.
- Keep phrases concise; use tags for overflow details.

EMPTY OUTPUT POLICY
- If no discharge plan can be extracted with reasonable confidence, return ONLY: []
- Do not return {} or null. No explanations or extra keys.

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# =========================================
# User-facing prompt template (minimal flat)
# =========================================
DISCHARGE_PLAN_MIN_PROMPT_TEMPLATE = """
TASK
Extract a single **minimal flat discharge plan** snapshot for this note and return a strict JSON array (0 or 1 object) following the schema and rules in the system message.

HEADINGS TO CONSIDER (row-originating)
- Discharge Instructions / Patient Instructions / Follow-up / Follow up / Follow-up Instructions / Follow-up Plan / Follow-up With / Follow-up Appointment
- Disposition / Discharge Disposition / Discharge Destination / Discharge To / Dispo
- Code Status / Resuscitation Status / Goals of Care / Advance Directives / POLST / DNR/DNI / HCP / Proxy
- Discharge Condition (contextual; may refine warnings/activity to tags)

INPUT
DISCHARGE_INSTRUCTIONS_DICT (dict of {{subheading → text}}):
Discharge Instructions: {DISCHARGE_INSTRUCTIONS_JSON}

DISPOSITION_DICT (dict of {{subheading → text}}):
Disposition: {DISPOSITION_JSON}

CODE_STATUS_DICT (dict of {{subheading → text}}):
Code Status: {CODE_STATUS_JSON}

DISCHARGE_CONDITION_DICT (dict of {{subheading → text}}):
Discharge Condition: {DISCHARGE_CONDITION_JSON}

Evidence blocks (dict of {{subheading → text}}; evidence only — do not originate rows from these alone; add provenance tags if used)
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
Consults: {CONSULTS_JSON}
HPI: {HPI_JSON}
ED Course: {ED_COURSE_JSON}

FIELD REMINDERS
- Map disposition to enum; keep facility names verbatim.
- Parse `home_services` into a unique token list (PT, OT, Home RN, HHA, ST, Home O2).
- Choose **one** primary follow-up for flat columns (prefer scheduled > specific window > vague); put additional follow-ups as `[fu2: who|where|when|dt]` tags in `unstructured_text`.
- Map code to enum (full|dnr|dni|dnr_dni|comfort_only|other); add evidence tags if helpful.
- Keep `unstructured_text` to compact tags only (no prose): include instructions/equipment/warnings as tags when present.

OUTPUT CONTRACT
- Return ONLY a JSON array with 0 or 1 object containing:
  disposition_enum, destination_facility, home_services, followup_who, followup_where, followup_when, followup_appointment_dt, code, language, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "disposition_enum": "home",
    "destination_facility": null,
    "home_services": ["PT","Home RN"],
    "followup_who": "PCP",
    "followup_where": "Outpatient Medicine Clinic",
    "followup_when": "in 1 week",
    "followup_appointment_dt": "2025-04-02 10:30 AM",
    "code": "dnr_dni",
    "language": "Spanish",
    "unstructured_text": "[source: Discharge Instructions]; [fu2: Oncology|Cancer Center|in 2 weeks|null]; [equipment: \"home O2 2L NC\"]; [activity: \"as tolerated\"]; [diet: \"cardiac\"]; [interpreter: required]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

CARDINALITY & DEDUPE REMINDERS
- **One** consolidated row per note (0 or 1).
- `home_services`: unique tokens only; merge across sections.
- Prefer explicit discharge sections; tag conflicts.

No prose. No extra keys. JSON must validate exactly as specified.

"""
