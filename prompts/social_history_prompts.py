#!/usr/bin/env python3
"""
Prompt templates for the social_history table transformation.
"""

# System message for the LLM
SOCIAL_HISTORY_SYSTEM_MSG = """
You extract SOCIAL HISTORY from clinical notes into a strict JSON schema.

INPUT SHAPE
- SOCIAL_HISTORY_DICT: a dict {{ subheading → verbatim text }} grouped under the “Social History / SH / Social Hx / Habits” bucket.
- There may also be per-section evidence blocks (dict {{ subheading → verbatim text }}). These are evidence-only; use them to corroborate or time-anchor social details but do not originate rows from them unless explicitly asserted as social history:
  • HPI — baseline habits (smoking/alcohol/drugs); living context
  • Assessment And Plan — counseling/cessation plans; safety concerns
  • Hospital Course — updates (e.g., quit during stay)
  • ED Course — triage substance use statements
  • Discharge Instructions — counseling, transportation/safety planning
  • Consults — social work, psych, addiction medicine notes
  • Review Of Systems — patient-reported substance use (supporting evidence only)

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "tobacco_use": "current|former|never|unknown|null",
    "pack_years": number|null,
    "alcohol_use": "none|social|moderate|heavy|unknown|null",
    "drug_use": "string|null",
    "living_situation": "alone|with_family|assisted|homeless|other|null",
    "support_system": "string|null",
    "occupation": "string|null",
    "language": "string|null",
    "transportation": "yes|no|unknown|string|null",
    "food_security": "secure|insecure|unknown|null",
    "unstructured_text": "string|null"
  }}
]

FIELD SEMANTICS & FORMATTING
- tobacco_use:
  • "current" if explicitly smoking/vaping/chewing now (e.g., “smokes ½ ppd”).
  • "former" if quit is stated (e.g., “quit 2015”, “ex-smoker”).
  • "never" if “never smoker” / “denies tobacco ever”.
  • "unknown" if unclear/contradictory.
- pack_years:
  • If “X pack-years” present → set number X.
  • If components present (e.g., “½ ppd x 20 years”) → compute (cigs_per_day/20) * years. Use 0.5 for “½”, 0.25 for “¼”. Round to 1 decimal. Add tag [pack_years_calc: "<expr>"].
  • If a range (“20–30 PY”) → use midpoint; add [range: "20-30"].
- alcohol_use:
  • Map phrases: “denies alcohol”→none; “social/occasional”→social; “2–3 drinks daily”→moderate; “≥4 drinks/day or binges”→heavy. If unclear → unknown.
- drug_use:
  • Semicolon-separated list of substances if present (e.g., “marijuana; cocaine; opioids”). If explicitly denies → "none". If unknown/unclear → null. Include route/frequency in tags rather than this field.
- living_situation:
  • Map to enum when possible: “lives alone”→alone; “with spouse/family”→with_family; “assisted living/SNF”→assisted; “homeless/unstably housed”→homeless; else other/null.
- support_system:
  • Brief text (e.g., “daughter nearby”, “home aide M/W/F”).
- occupation:
  • Brief text (e.g., “retired teacher”, “construction worker”).
- language:
  • Primary language as written (e.g., “Spanish”); interpreter needs go to tags.
- transportation:
  • “yes” if reliable transport available; “no” if lacks transport; “unknown” if unclear; otherwise short text (e.g., “public transit”).
- food_security:
  • “secure” vs “insecure” vs “unknown” based on explicit SDoH language. If screening tool mentioned but unclear → unknown; put details in tags.
- unstructured_text:
  • Concise, semicolon-separated bracketed tags only (no prose). Allowed examples:
    [source: Social History]; [from_subheading: "SHx"]; [tobacco_detail: "½ ppd x 20y; quit 2015"];
    [alcohol_detail: "3 beers nightly"]; [drug_detail: "daily marijuana"]; [route: inhaled];
    [counseling: cessation offered]; [language_detail: "interpreter required"]; [transport: medical van];
    [food_insecure: yes]; [homeless: episodic]; [employment_status: retired];
    [denies: tobacco|alcohol|drugs]; [conflict: current vs former]; [pack_years_calc: "0.5*20=10"].

INTERPRETATION RULES (NORMALIZATION)
- Tobacco mapping:
  • “never smoker”, “denies tobacco ever” → tobacco_use="never"
  • “quit” / “former” / “ex-smoker” → tobacco_use="former"
  • “smokes … now”, “current smoker”, vaping/chew now → tobacco_use="current"
  • Conflicts within the note → prefer the latest/most explicit statement; if irreconcilable → "unknown" and add [conflict: …]
- Alcohol mapping:
  • “denies alcohol” → none
  • “social/occasional” → social
  • “1–2/day” → moderate
  • “≥4/day”, binges, “alcohol use disorder” → heavy (and add [aud: suspected|diagnosed] if stated)
- Drugs:
  • If explicitly denies illicit drugs → drug_use="none"
  • Otherwise list substances by name; do not include routes/frequency in the field—use tags.
- Calculations:
  • Only compute pack_years when inputs are clear; otherwise leave null and include raw detail in tags.

DE-DUP & CONFLICTS
- Merge multiple mentions within the same note into a single snapshot (one output object total).
- Prefer the clearest/most recent info; keep earlier details in tags (e.g., [history: "quit 2015"]).
- If truly conflicting and timing cannot be determined, set field to "unknown"/null and tag [conflict: …].

EVIDENCE-ONLY SOURCES
- HPI, A/P, ED Course, Discharge Instructions, Consults, ROS may refine values; add provenance tags but do not output a row solely from these unless the content clearly asserts social history.

EMPTY OUTPUT POLICY
- If no social history can be extracted with reasonable confidence, return ONLY: []
- Do not return {{}} or null. No explanations or extra keys.

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# Main prompt template for social history transformation
SOCIAL_HISTORY_PROMPT_TEMPLATE = """
TASK
Extract a single social history snapshot for this note and return a strict JSON array (0 or 1 object) following the schema and rules in the system message.

HEADINGS TO CONSIDER (meaning)
- Social History / SH / Social Hx / Habits — primary content
- Tobacco / Smoking — smoking status details (may be inside Social History)
- Alcohol — alcohol use details (may be inside Social History)
- Drugs / Substance Use — illicit or non-prescribed substances
- Living Situation / Home — who the patient lives with; housing stability
- Support — caregivers/family availability
- Employment / Occupation — job/retired/unemployed
- Language — primary language; interpreter needs
- Transportation / SDoH — access to transport; food security

INPUT
SOCIAL_HISTORY_DICT (dict of {{subheading → text}}, already grouped under Social History):
Social History: {SOCIAL_HISTORY_JSON}

Evidence blocks (dict of {{subheading → text}}; evidence only — do not originate rows from these alone; add provenance tags if used)
HPI: {HPI_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Discharge Instructions: {DISCHARGE_INSTRUCTIONS_JSON}
Consults: {CONSULTS_JSON}
Review Of Systems: {REVIEW_OF_SYSTEMS_JSON}

FIELD REMINDERS
- Normalize tobacco_use/alcohol_use to enums when possible; else leave null and include details in unstructured_text tags.
- Compute pack_years only when components are explicit; round to 1 decimal and include a [pack_years_calc: "..."] tag.

OUTPUT CONTRACT
- Return ONLY a JSON array with 0 or 1 object containing:
  tobacco_use, pack_years, alcohol_use, drug_use, living_situation, support_system, occupation, language, transportation, food_security, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "tobacco_use": "former",
    "pack_years": 10.0,
    "alcohol_use": "social",
    "drug_use": "marijuana",
    "living_situation": "with_family",
    "support_system": "daughter visits daily",
    "occupation": "retired electrician",
    "language": "Spanish",
    "transportation": "no",
    "food_security": "insecure",
    "unstructured_text": "[source: Social History]; [tobacco_detail: \"½ ppd x 20y; quit 2015\"]; [pack_years_calc: \"0.5*20=10\"]; [language_detail: \"interpreter required\"]; [food_insecure: yes]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

REMINDERS
- Merge multiple mentions into a single snapshot; prefer the most explicit/most recent info.
- Use concise bracketed tags in unstructured_text for provenance and nuances.
- No prose. No extra keys. JSON must validate exactly as specified.

"""
