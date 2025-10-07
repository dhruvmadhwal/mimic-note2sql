#!/usr/bin/env python3
"""
Prompt templates for the medications table transformation.
"""

# System message for the LLM
MEDICATIONS_SYSTEM_MSG = """
You extract medication instructions from clinical notes into a strict JSON schema.

INPUT SHAPE
- MEDICATIONS_DICT: a dict {{ subheading → verbatim text }}. Subheadings may include (but are not limited to):
  • “Discharge Medications / Discharge Meds / DC Meds”
  • “Home Medications / Home Meds / Preadmission Medications”
  • “Current / Admission / Inpatient Medications / Meds on Admission”
- There may also be SUPPORTING_SECTIONS with dict {{ subheading → verbatim text }}:
  • Assessment And Plan (starts/stops/holds; rationale/indication)
  • Hospital Course (started/stopped/tapered; sometimes what to continue at discharge)
  • ED Course (one-off administrations; treat as inpatient unless overwritten)
  • Discharge Instructions (plain-language meds; confirms discharge; durations/tapers)
  • Consults (recommendations; proposals unless explicitly enacted)
  • HPI (home meds; pre-arrival administrations)

CONTEXT MAPPING 
- Subheading contains “discharge” or exact “DC Meds”  → context="discharge"
- Subheading contains “home” or “preadmission”      → context="home"
- Subheading contains “current”/“admission”/“inpatient”/“meds on admission”/“ed” → context="inpatient"
- Plain “Medications” or ambiguous → default context="inpatient" and add tag [ctx:assumed_inpatient] in unstructured_text.
- IMPORTANT: Only treat “dc” as discharge when it appears in a **heading**. Inline “dc” means **discontinue**/**stop**, not discharge.
- Only set context="discharge" when explicit from subheading OR text says “continue on discharge”.

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "context": "home|inpatient|discharge",
    "drug_generic": string|null,
    "dose": string|null,
    "unit": string|null,
    "route": string|null,
    "freq": string|null,
    "prn": boolean,
    "indication": string|null,
    "start_dt": string|null,
    "stop_dt": string|null,
    "unstructured_text": string|null
  }}
]

FIELD SEMANTICS & FORMATTING
- context: as mapped above. Do NOT infer discharge unless explicit.
- drug_generic: prefer generic; if only brand appears, use brand; if both, store generic and add [brand: X].
- dose/unit: split when obvious (“600 mg” → dose="600", unit="mg"). If not split-able (e.g., “250/50”), put full token in dose; unit=null.
- route/freq: keep AS WRITTEN (PO, IV, IH, BID, Q6H, qhs, daily). Do not expand.
- prn: true only if PRN/“as needed” is explicit; else false.
- indication: short reason if present (e.g., Dyspnea).
- start_dt/stop_dt: free text as written (e.g., “x 5 days”, “stopped before discharge”).
- unstructured_text: concise, semicolon-separated bracketed tags only (no prose). Allowed tags examples:
  [brand: Spiriva]; [alias: Advair Diskus 250/50]; [form: inhalation capsule 18 mcg];
  [sig_raw: "2 puffs Q6H PRN"]; [taper: 30mg x2d → 20mg x2d → 10mg x2d];
  [duration: 7d]; [disp: 14]; [refills: 0]; [ctx:assumed_inpatient]; [note: stopped]; [note: conflict with A/P].
  You may also include: [rxnorm: 197361]; [unit_norm: mg]; [freq_norm: 2/d]; [route_norm: PO]; [canon: brand_only];
  [spellfix: "metoprolo"→"metoprolol"]; [uncertain: name]; [source: Discharge Medications]; [evidence: phrase:"continue on discharge"].

CASING & NORMALIZATION POLICIES
1) Casing
   - Generic names → store **lowercase** in drug_generic (e.g., “tiotropium bromide”, “fluticasone/salmeterol”).
   - Brand names → keep capitalization **only in tags** (e.g., [brand: Spiriva]).
   - Brand-only lines (no clear generic): keep as written in drug_generic and add [canon: brand_only].
2) Spelling correction (conservative)
   - Correct only if edit distance ≤2 AND matches a known drug (e.g., RxNorm ingredient).
   - If corrected: put corrected form in drug_generic and add [spellfix: "orig"→"fixed"]; optionally [rxnorm: <cui>].
   - If uncertain: do not correct; add [uncertain: name].
3) Punctuation/whitespace
   - Collapse multiple spaces; trim ends.
   - Normalize combination separators to slash: “fluticasone / salmeterol” → “fluticasone/salmeterol”.
4) Units/frequencies/routes (light touch)
   - Keep dose/unit/route/freq columns **as written**.
   - If you compute a normalization, put it in tags (e.g., [unit_norm: mg], [freq_norm: 2/d], [route_norm: PO]).

DEDUP & CONFLICTS
- Within the same context: same drug → MERGE into one row; keep clearest structured fields; concatenate extra details into unstructured_text tags.
- Across different contexts: keep separate rows.
- If A/P or Course says stop/hold but Discharge lists the drug, keep the Discharge row and add [note: held during stay].
- If a drug is only stopped (not on Discharge list), create an inpatient row with stop_dt like “stopped before discharge” and add [note: stopped].

NEGATIVE RULES
- Do not set context="discharge" unless explicit (heading or explicit phrase).
- Do not set prn=true unless PRN/as needed is explicit.
- Do not invent dose/route/freq—leave null; optionally add [sig_raw: "..."].

EMPTY OUTPUT POLICY
- If no medication data can be extracted with reasonable confidence, return [].

Return ONLY strict JSON as specified. No explanations or extra keys.
"""


# Main prompt template for medications transformation
MEDICATIONS_PROMPT_TEMPLATE = """
TASK
Extract medication rows from the provided inputs and return strict JSON under "medications" following the schema and rules in the system message.

HEADINGS TO CONSIDER (meaning)
- Medications: main lists; subheading variants imply context
  • “Discharge Medications/Discharge Meds/DC Meds” → discharge
  • “Home Medications/Home Meds/Preadmission Medications” → home
  • “Current/Admission/Inpatient/Meds on Admission” → inpatient
- Assessment And Plan: starts/continues/stops; durations; indications (do NOT assume discharge unless stated)
- Hospital Course: started/stopped/tapered during stay; sometimes what to continue at discharge; taper schedules
- ED Course: one-off administrations; treat as inpatient unless overwritten
- Discharge Instructions: plain-language instructions; confirm discharge; durations/tapers
- Consults: recommendations; treat as proposals unless enacted
- HPI: occasional home meds or pre-arrival administrations (support only)

INPUT
MEDICATIONS_DICT (dict of {{subheading → text}}, already grouped under Medications):
Medications: {MEDICATIONS_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Discharge Instructions: {DISCHARGE_INSTRUCTIONS_JSON}
Consults: {CONSULTS_JSON}
HPI: {HPI_JSON}

REMINDERS
- Map context from subheading names; plain “Medications” defaults to "inpatient" + [ctx:assumed_inpatient].
- Keep route/freq as written; split dose/unit only if obvious.
- Tapers → dose="taper" and put schedule in [taper: ...].
- Merge duplicates within a context; separate rows across contexts.
- Prefer generic; put brand in [brand: ...].
- Use only concise bracketed tags in unstructured_text.
- No prose. No extra keys. JSON must validate.


"""