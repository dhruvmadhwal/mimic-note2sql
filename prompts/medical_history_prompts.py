#!/usr/bin/env python3
"""
Prompt templates for the history table transformation (PMH/PSH/Family unified).
"""

# System message for the LLM
HISTORY_SYSTEM_MSG = """
You extract HISTORY (Past Medical, Past Surgical, and Family) from clinical notes into a strict JSON schema.

INPUT SHAPE
- Three primary dicts, each as {{ subheading → verbatim text }}:
  • PMH_DICT — grouped under “Past Medical History / PMH / Medical Hx”
  • PSH_DICT — grouped under “Past Surgical History / PSH / Surgical Hx”
  • FAMILY_HISTORY_DICT — grouped under “Family History / FH”
- There may also be per-section evidence blocks (dict {{ subheading → verbatim text }}). These are evidence-only; use them to corroborate YEAR, SIDE, RELATIVE, STATUS, or comments, but do not originate rows from them unless the text explicitly asserts past/family history:
  • HPI — phrases like “history of …”, “s/p … (year)”
  • Assessment And Plan — may restate chronic conditions or prior procedures
  • Hospital Course / Discharge Summary narrative — historical clarifications (“CABG in 2012”)
  • ED Course — triage past history snapshots
  • Consults — specialist-confirmed histories
  • Procedures/Operative Note — prior surgeries mentioned in narrative (exclude current admission procedures)

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "history_type": "pmh|psh|family",
    "condition_or_procedure": "string",
    "status": "active|resolved|unknown|null",
    "year": null|0|1|2|3|4|5|6|7|8|9,  # placeholder to indicate integer or null (see rules)
    "relative": "mother|father|sibling|child|grandparent|other|null",
    "age_at_onset": null|0|1|2|3|4|5|6|7|8|9,  # integer or null
    "side": "left|right|bilateral|unknown|null",
    "comments": "string|null",
    "unstructured_text": "string|null"
  }}
]

FIELD SEMANTICS & FORMATTING
- history_type:
  • PMH_DICT → "pmh"
  • PSH_DICT → "psh"
  • FAMILY_HISTORY_DICT → "family"
- condition_or_procedure:
  • PMH: disease/condition (e.g., "diabetes mellitus", "COPD", "HFpEF")
  • PSH: procedure name (e.g., "appendectomy", "CABG", "right nephrectomy")
  • Family: the family condition (e.g., "breast cancer", "early MI")
- status:
  • Map explicit terms: “active/current/ongoing”→active; “resolved/remitted/s/p cured”→resolved; otherwise unknown or null
  • For PMH chronic diseases without resolution → active
  • For PSH completed procedures → leave null (status not meaningful) unless explicitly “complication resolved”→resolved
  • For Family → use null (status not meaningful)
- year:
  • Extract a 4-digit year (e.g., 2012). If only decade (“in the 90s”), leave null and add tag [year_text: "1990s"].
  • If relative timing only (“childhood”, “at age 40”), leave null; add tags in unstructured_text.
- relative (Family only):
  • Map to enum: mother|father|sibling|child|grandparent|other. If “maternal aunt/uncle/cousin” → other (add [relative_detail: "maternal aunt"]).
- age_at_onset (Family only):
  • Extract integer if explicitly given (e.g., “dx at 45”). If range (“40–50”), use midpoint; add [range: "40-50"].
- side (PSH only):
  • Map laterality when explicit (left/right/bilateral). If unclear but mentioned, set unknown.
- comments:
  • Brief free text to capture essential extra context ("s/p PCI x2", "complicated by infection").
- unstructured_text:
  • Concise, semicolon-separated bracketed tags only (no prose). Allowed examples:
    [source: PMH|PSH|Family]; [from_subheading: "Past Surgical History"]; [year_text: "early 2000s"];
    [relative_detail: "maternal aunt"]; [onset_text: "childhood"]; [evidence: HPI phrase:"history of CABG in 2012"];
    [side_detail: "dominant hand"]; [status_detail: "in remission"]; [dedup: merged entries].

INTERPRETATION RULES
- Row creation:
  • PMH/PSH/Family lists often use bullets/lines; create one row per distinct item.
  • If a combined header (e.g., “Medical/Surgical History”) appears in PMH_DICT or PSH_DICT, split lines into pmh vs psh using content (disease vs procedure keywords like “ectomy”, “arthroplasty”, “CABG”, “stent”, “resection”).
- Negation:
  • “No past medical history”, “No prior surgeries”, “No known family history” → do not create rows; add nothing (empty output is acceptable).
- Exclude current admission procedures:
  • If a procedure clearly belongs to the current admission (e.g., dated during this stay; in Operative Note), do not create PSH rows for it.
- Family side:
  • If multiple relatives share the same condition, create separate rows when possible; otherwise use relative="other" and tag each detail in unstructured_text.
- De-duplication:
  • Same item repeated across subheadings → merge into one row; keep clearest year/side/status; concatenate details in tags; preserve strongest evidence.
- Normalization:
  • Keep condition/procedure wording concise and clinician-like; avoid copying long prose.
  • Preserve specific procedure variants (e.g., “right lower lobectomy” vs “lobectomy”).

EVIDENCE-ONLY SOURCES
- Use HPI/A&P/Hospital Course/Consults to refine YEAR/SIDE/STATUS/RELATIVE and to confirm historical context (“history of …”, “s/p …”).
- Do not originate rows from Imaging/Labs/ROS alone.

EMPTY OUTPUT POLICY
- If no history rows can be extracted with reasonable confidence, return ONLY: []

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# Main prompt template for history transformation
HISTORY_PROMPT_TEMPLATE = """
TASK
Extract history row(s) and return a strict JSON array following the schema and rules in the system message.

HEADINGS TO CONSIDER (row-originating)
- Past Medical History (PMH) — conditions/diseases
- Past Surgical History (PSH) — procedures
- Family History (FH) — relatives and conditions

INPUT
PMH_DICT (dict of {{subheading → text}} under Past Medical History):
PMH: {PMH_JSON}

PSH_DICT (dict of {{subheading → text}} under Past Surgical History):
PSH: {PSH_JSON}

FAMILY_HISTORY_DICT (dict of {{subheading → text}} under Family History):
Family History: {FAMILY_HISTORY_JSON}

Evidence blocks (dict of {{subheading → text}}; evidence only — do not originate rows from these alone; add provenance tags if used)
HPI: {HPI_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course / Discharge Summary: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Consults: {CONSULTS_JSON}
Procedures/Operative Note (prior procedures only): {PROCEDURES_JSON}

FIELD REMINDERS
- Map source to history_type: PMH→pmh, PSH→psh, Family→family.
- Extract YEAR (4-digit) when explicit; else use tags like [year_text: "..."].
- PSH laterality → side enum; Family relatives → relative enum; onset age → age_at_onset int.
- Use unstructured_text tags for provenance and nuances; keep comments brief.

OUTPUT CONTRACT
- Return ONLY a JSON array of 0..N objects, each with keys:
  history_type, condition_or_procedure, status, year, relative, age_at_onset, side, comments, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "history_type": "psh",
    "condition_or_procedure": "right nephrectomy",
    "status": null,
    "year": 2010,
    "relative": null,
    "age_at_onset": null,
    "side": "right",
    "comments": "for recurrent pyelonephritis",
    "unstructured_text": "[source: PSH]; [from_subheading: \"Past Surgical History\"]"
  }},
  {{
    "history_type": "pmh",
    "condition_or_procedure": "heart failure with preserved ejection fraction",
    "status": "active",
    "year": null,
    "relative": null,
    "age_at_onset": null,
    "side": null,
    "comments": null,
    "unstructured_text": "[source: PMH]"
  }},
  {{
    "history_type": "family",
    "condition_or_procedure": "breast cancer",
    "status": null,
    "year": null,
    "relative": "mother",
    "age_at_onset": 45,
    "side": null,
    "comments": null,
    "unstructured_text": "[source: Family]; [relative_detail: \"maternal\"]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

REMINDERS
- Do not include current admission procedures as PSH.
- Do not create rows from negations (“No prior surgeries”).
- Merge duplicates; prefer clearest values; keep extra details in tags.
- No prose. No extra keys. JSON must validate exactly as specified.

"""
