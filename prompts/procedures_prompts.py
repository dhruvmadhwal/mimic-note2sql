#!/usr/bin/env python3
"""
Prompt templates for the procedures table transformation (ORIGINAL schema).
"""

# System message for the LLM
PROCEDURES_SYSTEM_MSG = """
You extract PROCEDURES performed during the encounter from clinical notes into a strict JSON schema.

INPUT SHAPE
- Primary per-section dicts (each as {{ subheading → verbatim text }}). These may ORIGINATE rows:
  • PROCEDURES_DICT — “Procedures / Procedure(s) Performed / Operative Procedures / Operations”
  • OPERATIVE_NOTE_DICT — “Operative Note / Operative Report”
  • PROCEDURE_NOTE_DICT — “Procedure Note” (bedside procedures: lines, LP, paracentesis, thoracentesis, intubation, chest tube, etc.)

- Evidence per-section dicts (each as {{ subheading → verbatim text }}). These may ORIGINATE rows **only if** a procedure is explicitly stated as PERFORMED (not just planned):
  • ED_COURSE_DICT — “ED Course”
  • HOSPITAL_COURSE_DICT — “Hospital Course”
  • A_AND_P_DICT — “Assessment And Plan” (only if action already occurred: “placed”, “performed”, “s/p” today)
  • CONSULTS_DICT — only if the consult documents that their service actually performed the procedure (e.g., “IR placed tunneled catheter today”)

- Do **NOT** originate new rows from: HPI (unless explicitly states performed this encounter), Imaging, Labs, ROS, Physical Exam, Disposition, Discharge Instructions.

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "procedure": "string",                # required
    "proc_dt": "string|null",             # as written: "ED", "HD2", "2024-04-02 10:30", "on admission"
    "service": "string|null",             # e.g., "Surgery", "GI", "Cardiology", "IR", "Pulmonology"
    "approach": "open|laparoscopic|endovascular|percutaneous|endoscopic|other|null",
    "side": "left|right|bilateral|midline|n/a|unknown|null",
    "device_implanted": "string|null",
    "anesthesia": "string|null",          # e.g., "general", "MAC", "local", "spinal"
    "complications": "string|null",       # verbatim; "none" is allowed
    "comments": "string|null",
    "unstructured_text": "string|null"    # compact bracketed tags only; no prose
  }}
]

FIELD SEMANTICS & NORMALIZATION
- procedure: short clinician-style name as written (e.g., "central venous catheter placement", "laparoscopic cholecystectomy", "thoracentesis").
  • If multiple discrete procedures appear, **output separate rows** (see Row Cardinality).
- proc_dt: free-text time anchor (date/time or relative: “ED”, “HD2”, “on admission”, “POD0”).
- service: supervising/performing service (e.g., Surgery, GI, IR, Cardiology, Pulmonology, Anesthesia, ED).
- approach: map phrases:
  • “laparoscopic”/“lap” → laparoscopic
  • “open”/“converted to open” → open (put conversion detail in tags)
  • “endovascular”/“intravascular”/“catheter-based” → endovascular
  • “percutaneous”/“bedside percutaneous” → percutaneous
  • “endoscopic”/“bronchoscopic”/“EGD/colonoscopy” → endoscopic
  • else → other (preserve original phrase in tags if helpful)
- side: map laterality:
  • left/right/bilateral/midline; if “N/A” (central lines, EGD) → n/a; if unknown → unknown.
- device_implanted: concise device(s) placed (e.g., “Port-a-Cath”, “R main bronchus stent”, “3-lumen CVC”, “JP drain x1”).
- anesthesia: as written (“general”, “MAC”, “local 1% lidocaine”, “spinal”).
- complications: as written (“none”, “transient hypotension”, “arterial puncture”, “bleeding <50 mL”).
- comments: brief free-text remarks that don’t fit elsewhere (e.g., “successful on 2nd attempt”).
- unstructured_text: **compact bracketed tags only**, semicolon-separated; no prose. Examples:
  [source: Operative Note]; [source: ED Course]; [operator: "Dr Smith"]; [location: ICU bedside];
  [guidance: US|fluoro|endoscopic]; [ebl: ~50 mL]; [specimen: pleural fluid];
  [conversion: lap→open]; [closure: staples]; [drain: JP x1]; [span: 12034-12210].

ROW CARDINALITY & DEDUPE
- **Create a SEPARATE row per distinct procedure event** (unique procedure ± timepoint). Split multi-procedure blocks (“EGD and colonoscopy performed…”) into two rows.
- If the **same procedure** was repeated at different times (e.g., line replaced), create separate rows (different proc_dt or add tags like [repeat: 2nd placement]).
- **Dedupe** exact duplicates within the same timepoint; keep the most explicit/latest description and merge extra details into `unstructured_text`.

INCLUSION vs PLAN
- Only record procedures **performed** this encounter. Phrases like “plan for”, “recommend”, “consider”, “scheduled” → **do not create a row**.
- Accept performed-at-OSH-before-transfer if explicitly stated as already done on this admission path (e.g., “intubated at OSH prior to transfer”); otherwise treat as historical (goes to PSH/history, not here).

NEGATIVE RULES
- Do not fabricate approach/side/service if not stated; leave null and add tags if needed.
- Do not copy long operative narratives; keep fields concise and use tags for extra details.
- Do not pull imaging/lab findings into this table.

EMPTY OUTPUT POLICY
- If no procedures can be extracted with reasonable confidence, return ONLY: []
- Do not return {{}} or null. No explanations or extra keys.

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# User-facing prompt template for procedures transformation
PROCEDURES_PROMPT_TEMPLATE = """
TASK
Extract **procedures** performed during this encounter and return a strict JSON array following the schema and rules in the system message.

HEADINGS TO CONSIDER (row-originating)
- Procedures / Procedure(s) Performed / Operative Procedures / Operations
- Operative Note / Operative Report
- Procedure Note (bedside procedures: lines, intubation, paracentesis, thoracentesis, chest tube, LP)

ALSO ORIGINATE if explicitly performed
- ED Course (e.g., "intubated in ED", "central line placed")
- Hospital Course (e.g., "HD2 thoracentesis performed")
- Assessment And Plan (only when action already occurred)
- Consults (only when the consultant’s service documents they performed the procedure)

INPUT
PROCEDURES_DICT (dict of {{subheading → text}}):
Procedures: {PROCEDURES_JSON}

OPERATIVE_NOTE_DICT (dict of {{subheading → text}}):
Operative Note: {OPERATIVE_NOTE_JSON}

PROCEDURE_NOTE_DICT (dict of {{subheading → text}}):
Procedure Note: {PROCEDURE_NOTE_JSON}

Evidence blocks (dict of {{subheading → text}}; may originate rows only if action is explicit)
ED Course: {ED_COURSE_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Consults: {CONSULTS_JSON}

FIELD REMINDERS
- Map approach (open/laparoscopic/endovascular/percutaneous/endoscopic/other) and side (left/right/bilateral/midline/n/a/unknown) when explicit; else null.
- Keep procedure names concise; one row per distinct procedure; split combined procedure lines into separate rows.
- Use `unstructured_text` for compact tags: operator, location, guidance, ebl, specimens, drains, conversions, source, etc.

ROW CARDINALITY & DEDUPE
- Separate row per procedure event/timepoint; split multi-procedure statements.
- Dedupe identical repeats within the same timepoint; keep the most explicit/latest; merge extras into tags.

OUTPUT CONTRACT
- Return ONLY a JSON array of 0..N objects with keys:
  procedure, proc_dt, service, approach, side, device_implanted, anesthesia, complications, comments, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "procedure": "central venous catheter placement",
    "proc_dt": "ED",
    "service": "Emergency Medicine",
    "approach": "percutaneous",
    "side": "n/a",
    "device_implanted": "triple-lumen CVC",
    "anesthesia": "local 1% lidocaine",
    "complications": "none",
    "comments": "successful on 2nd attempt",
    "unstructured_text": "[source: ED Course]; [guidance: US]; [location: ED bedside]"
  }},
  {{
    "procedure": "laparoscopic cholecystectomy",
    "proc_dt": "2024-03-14",
    "service": "Surgery",
    "approach": "laparoscopic",
    "side": "n/a",
    "device_implanted": null,
    "anesthesia": "general",
    "complications": "none",
    "comments": null,
    "unstructured_text": "[source: Operative Note]; [specimen: gallbladder]; [ebl: <50 mL]"
  }},
  {{
    "procedure": "thoracentesis",
    "proc_dt": "HD2",
    "service": "Pulmonology",
    "approach": "percutaneous",
    "side": "right",
    "device_implanted": null,
    "anesthesia": "local",
    "complications": "transient hypotension",
    "comments": null,
    "unstructured_text": "[source: Hospital Course]; [guidance: US]; [drain: none]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

No prose. No extra keys. JSON must validate exactly as specified.

"""
