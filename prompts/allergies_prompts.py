#!/usr/bin/env python3
"""
Prompt templates for the allergies table transformation.
"""

# System message for the LLM
ALLERGIES_SYSTEM_MSG = """
You extract ALLERGIES from clinical notes into a strict JSON schema.

INPUT SHAPE
- ALLERGIES_DICT: a dict {{ subheading → verbatim text }} grouped under the “Allergies / Allergy / Allergies/ADR / NKDA / NKA / Adverse Reactions” bucket.
- There may also be per-section evidence blocks (dict {{ subheading → verbatim text }}). These are evidence-only; use them to corroborate or time-anchor allergy statements but do not originate rows from them unless explicitly asserted as allergies/allergy related information:
  • Assessment And Plan — may restate allergies, NKDA, or avoidance plans
  • Hospital Course — allergy clarifications discovered during stay
  • ED Course — triage allergy lists
  • Discharge Instructions — allergy reminders or reconciled lists
  • HPI — prior allergy history mentions (support)
  • Medications — may include “allergy to X” notes or intolerance; treat carefully
  • Consults — consultant-confirmed allergies

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "status": "nkda|has_allergy|unknown",
    "allergen": "string|null",
    "reaction": "string|null",
    "severity": "mild|moderate|severe|unknown",
    "onset": "string|null",
    "unstructured_text": "string|null"
  }}
]

FIELD SEMANTICS & FORMATTING
- status:
  • "nkda"  → explicit “NKDA”, “No Known Drug Allergies”, “NKA” (for all allergies) **and no conflicting listed allergen**.
  • "has_allergy" → any explicit allergen with an allergic reaction history (e.g., rash, hives, anaphylaxis).
  • "unknown" → allergy section present but unclear (e.g., “Allergies: none reported?”), or conflicting statements that cannot be resolved.
- allergen: drug/agent name or class as written (e.g., “penicillin”, “amiodarone”, “latex”, “peanuts”). If only a class (e.g., “statins”), store class as written. Fix spelling only if obvious. Store in lowercase.
- reaction: concise reaction(s) **as written**; if multiple in text, join with “; ” (e.g., “rash; hives”). If only “anaphylaxis” is stated, record exactly “anaphylaxis”.
- severity:
  • Use **as written** (mild|moderate|severe). 
  • If explicit life-threatening terms (“anaphylaxis”, “angioedema”, “airway compromise”, “respiratory distress”, “hypotension”) are present, you MAY set severity="severe".
  • Otherwise, if no explicit severity, set "unknown".
- onset: free text timing if present (e.g., “childhood”, “2018”, “immediate”, “delayed”).
- unstructured_text: concise, semicolon-separated bracketed tags only (no prose). Allowed examples:
  [source: Allergies]; [source: ED Triage]; [reconciled: discharge]; [allergen_type: drug|food|latex|environmental];
  [evidence: phrase:"No Known Drug Allergies"]; [intolerance: nausea]; [uncertain: patient unsure];
  [class: beta-lactam]; [rxnorm_ingredient: 7980]; [note: conflict NKDA vs listed allergen];
  [from_subheading: "Allergies/ADR"].

INTERPRETATION RULES
- Classify **NKDA/NKA**:
  • If a heading or line explicitly states NKDA/NKA/“No Known Drug Allergies” and **no allergens** are listed anywhere in ALLERGIES_DICT, return one row with status="nkda" and all other fields null (add [source: …]).
  • If NKDA appears **and** allergens are listed, prefer the specific allergens → create has_allergy rows and add a separate status="unknown" row **only if** the conflict cannot be reconciled; tag with [note: conflict NKDA vs listed allergen].
- Distinguish **allergy vs intolerance**:
  • If the text says “intolerance”, “GI upset”, “nausea only”, “non-immune side effect”, do **not** convert to allergy. You may either skip a row or create a has_allergy row **only if** the note still labels it “allergy”. In all cases, add [intolerance: …] to unstructured_text if relevant.
- Multi-allergen lines:
  • Split per allergen into separate rows (e.g., “amiodarone / atorvastatin” → two rows).
- Missing reaction/severity:
  • It’s valid to return reaction=null and severity="unknown" if not stated.
- Non-drug allergies:
  • Capture food/latex/environmental allergens exactly as written; use [allergen_type: …].
- De-duplication:
  • Same allergen across subheadings → merge into one row; keep the clearest reaction or concatenate with “; ”; keep the most severe severity if multiple are explicit; union provenance tags.

EVIDENCE-ONLY SOURCES
- Do not originate allergy rows from Medications, Imaging, Labs, ROS, or generic narrative alone unless the clinician text **explicitly** asserts an allergy (e.g., “allergic to penicillin”).
- Use evidence blocks for provenance tags and clarifications (e.g., severity escalation documented later).

EMPTY OUTPUT POLICY
- If no allergy data can be extracted with reasonable confidence, return ONLY: []

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# Main prompt template for allergies transformation
ALLERGIES_PROMPT_TEMPLATE = """
TASK
Extract allergy row(s) and return strict JSON under "allergies" following the schema and rules in the system message.

HEADINGS TO CONSIDER (meaning)
- Allergies / Allergy / Allergies/ADR / Adverse Reactions — primary list
- NKDA / NKA / No Known Drug Allergies — explicit negation
- Drug Allergies — drug-specific list (may include classes and ingredients)

INPUT
ALLERGIES_DICT (dict of {{subheading → text}}, already grouped under Allergies):
Allergies: {ALLERGIES_DICT_JSON}

Evidence blocks (dict of {{subheading → text}}; evidence only — do not originate rows from these alone; add provenance tags if used)
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Discharge Instructions: {DISCHARGE_INSTRUCTIONS_JSON}
HPI: {HPI_JSON}
Medications: {MEDICATIONS_JSON}
Consults: {CONSULTS_JSON}

FIELD REMINDERS
- status ∈ {{nkda, has_allergy, unknown}}; severity ∈ {{mild, moderate, severe, unknown}}
- reaction: join multiple reactions with “; ”
- separate one row per allergen; keep concise clinician wording; attach evidence/provenance in unstructured_text as tags

OUTPUT CONTRACT
- Return ONLY a JSON array of 0..N objects, each with keys:
  status, allergen, reaction, severity, onset, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "status": "has_allergy",
    "allergen": "amiodarone",
    "reaction": "rash",
    "severity": "unknown",
    "onset": null,
    "unstructured_text": "[source: Allergies]"
  }},
  {{
    "status": "nkda",
    "allergen": null,
    "reaction": null,
    "severity": "unknown",
    "onset": null,
    "unstructured_text": "[source: Allergies]; [evidence: phrase:\"No Known Drug Allergies\"]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

REMINDERS
- Prefer explicit allergy statements; treat intolerance/side-effect cautiously and tag as [intolerance: …] when present.
- Merge duplicates; keep the most informative reaction/severity.
- Non-drug allergens are in scope (tag [allergen_type: …]).
- No prose. No extra keys. JSON must validate exactly as specified.

"""
