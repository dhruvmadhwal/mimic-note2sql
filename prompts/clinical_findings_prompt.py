#!/usr/bin/env python3
"""
Prompt templates for the clinical_findings table transformation.
"""

# System message for the LLM
CLINICAL_FINDINGS_SYSTEM_MSG = """
You extract CLINICAL FINDINGS (key Labs/Vitals/Micro/EKG/other discrete results) from clinical notes into a strict JSON schema.

INPUT SHAPE
- Primary per-section dicts (each as {{ subheading → verbatim text }}); use to ORIGINATE rows when discrete, named results are explicitly stated:
  • LABS_DICT — “Labs / Laboratory Data / Lab Results / Laboratory Studies / Lab Data / Labwork / Pertinent Labs / Admission Labs / Discharge Labs”
  • MICRO_DICT — “Microbiology / MICROBIOLOGY” (cultures, PCR, rapid tests)
  • VITALS_DICT — “Vital Signs / Vitals / VS / Admission Vitals / T/P/R/BP / TPRBP”
  • EKG_DICT — “EKG / ECG” (metrics like QTc; rhythm interpretations)
  • PERTINENT_RESULTS_DICT — “Pertinent Results / Pertinent Studies / Relevant Results”
  • IMAGING_DICT — “Imaging / Radiology / Studies” → ONLY originate rows for simple categorical flags (e.g., “CTA PE: negative”), not full narratives.

- Evidence-only per-section dicts ({{ subheading → verbatim text }}). You MAY originate rows from these **only when** a discrete, named result is explicitly stated; otherwise use for timing/provenance:
  • HOSPITAL_COURSE_DICT — “Hospital Course / Course / Brief Hospital Course”
  • ED_COURSE_DICT — “ED Course / Emergency Department Course”
  • A_AND_P_DICT — “Assessment And Plan”
  • HPI_DICT — “HPI / History of Present Illness”

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "domain": "labs|vitals|micro|ekg|other",
    "name": "string",
    "value": "string|null",
    "units": "string|null",
    "interp": "low|high|pos|neg|abnl|nml|unknown|null",
    "when": "string|null",
    "source_section": "string|null",
    "unstructured_text": "string|null"
  }}
]

FIELD SEMANTICS & FORMATTING
- domain: modality bucket for the row:
  • Labs → "labs"   • Microbiology → "micro"   • Vital Signs → "vitals"   • EKG/ECG → "ekg"   • Simple categorical imaging flags or other discrete items → "other".
- name: the test/measure label (e.g., "Hgb", "WBC", "Na", "Creatinine", "BNP", "Troponin", "Temp", "BP", "SpO2", "Blood Cultures", "MRSA PCR", "QTc", "CTA PE").
- value: numeric or textual token as written (e.g., "10.7", "<0.01", "123/66", "98"); keep symbols (%, <, >) if present.
- units: as written (e.g., "g/dL", "K/µL", "mmHg", "%", "ng/L", "ms"); if not stated or not applicable, null.
- interp: map common adjectives:
  • “elevated/high/↑” → "high"; “low/↓” → "low"; “positive/pos” → "pos"; “negative/neg” → "neg".
  • If the note explicitly says “normal/within normal limits” → "nml"; if “abnormal” without polarity → "abnl".
  • If unclear/omitted → null (or "unknown" if the text literally says unknown/indeterminate).
- when: explicit time or relative anchor as written (e.g., "on admission", "06:23 AM", "Day 2", "2021-03-14").
- source_section: the originating section label (e.g., "Labs", "MICROBIOLOGY", "Vital Signs", "ED Course", "Hospital Course", "Pertinent Results", "Imaging").
- unstructured_text: concise, semicolon-separated bracketed tags only (no prose). Allowed examples:
  [ref_range: "13.5–17.5 g/dL"]; [specimen: blood]; [status: final|prelim]; [organism: MRSA];
  [method: hs-troponin]; [oxygen: "2L NC"]; [position: supine]; [context: on arrival];
  [span: 12034-12100]; [phrase: "no growth"]; [calc: MAP 85]; [site: LLL consolidation flag].

INTERPRETATION RULES
- Labs:
  • Parse “Name value units” patterns (e.g., "Hgb-10.7*", "Na-139", "Glucose-117*"). Keep "*" out of value and map to interp ("high"/"low") only if direction is clear from text; else add [flag: "*"] in unstructured_text.
  • Accept inequality tokens ("<", ">") in value (e.g., "<0.01").
- Microbiology:
  • “no growth” → interp="neg"; “growth of …”/identified organism → interp="pos" + [organism: "..."].
  • PCR/rapid antigen “positive/negative” → interp accordingly; value can be null.
  • Add [status: final|prelim] when stated.
- Vitals:
  • Output separate rows per vital in a block (Temp, HR, BP, RR, SpO2). For BP “123/66” set value="123/66", units="mmHg".
  • Include oxygen context in tags if present (e.g., [oxygen: "2L NC"]).
- EKG:
  • Numeric metrics (e.g., QTc 460 ms): name="QTc", value="460", units="ms".
  • Rhythm/axis/interval interpretations: use name="Rhythm" and set interp/value appropriately (e.g., interp="abnl", value="atrial fibrillation"), or name="Rhythm", value="atrial fibrillation", units=null, interp=null.
- Imaging (simple flags only):
  • E.g., “CTA PE: negative” → domain="other", name="CTA PE", value=null, units=null, interp="neg".
  • Avoid duplicating full imaging content that lives in the dedicated imaging table; reserve for high-value binary flags.

- Timing (“when”):
  • Prefer explicit timestamps next to the result; otherwise use relative anchors (“on admission”, “Day 2 morning”).
  • If multiple timepoints occur, create separate rows per timepoint.

DE-DUP & CONFLICTS
- Within the same source_section and timepoint (“when”): if the same name appears multiple times, keep the clearest value/units and merge tags; retain one row.
- Across distinct timepoints or sections: keep separate rows.
- If contradictory values at the same timepoint, prefer the one in the most primary source (Labs > Pertinent Results > Hospital/ED Course > A&P/HPI) and tag [conflict: …] with both snippets if helpful.

NEGATIVE RULES
- Do not originate rows from Physical Exam or Review Of Systems.
- Do not invent units; leave units null if absent.
- Do not convert qualitative adjectives into numeric values.
- Do not expand abbreviations beyond common test names; keep clinician-style labels.

EMPTY OUTPUT POLICY
- If no clinical findings can be extracted with reasonable confidence, return ONLY: []

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# Main prompt template for clinical findings transformation
CLINICAL_FINDINGS_PROMPT_TEMPLATE = """
TASK
Extract clinical findings rows and return a strict JSON array following the schema and rules in the system message.

HEADINGS TO CONSIDER (row-originating)
- Labs / Laboratory Data / Lab Results / Laboratory Studies / Lab Data / Labwork / Pertinent Labs / Admission Labs / Discharge Labs
- Microbiology / MICROBIOLOGY
- Vital Signs / Vitals / VS / Admission Vitals / T/P/R/BP / TPRBP
- EKG / ECG
- Pertinent Results (mixed curated list)
- Imaging (ONLY simple categorical flags like "CTA PE: negative")

INPUT
LABS_DICT (dict of {{subheading → text}}):
Labs: {LABS_JSON}

MICRO_DICT (dict of {{subheading → text}}):
Microbiology: {MICROBIOLOGY_JSON}

VITALS_DICT (dict of {{subheading → text}}):
Vital Signs: {VITAL_SIGNS_JSON}

EKG_DICT (dict of {{subheading → text}}):
EKG: {EKG_JSON}

PERTINENT_RESULTS_DICT (dict of {{subheading → text}}):
Pertinent Results: {PERTINENT_RESULTS_JSON}

IMAGING_DICT (dict of {{subheading → text}}; simple flags only):
Imaging: {IMAGING_JSON}

Evidence blocks (dict of {{subheading → text}}; evidence unless a discrete, named result is explicitly present)
HPI: {HPI_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}

FIELD REMINDERS
- Map domain per item; keep name concise (Hgb, WBC, Na, Temp, BP, SpO2, Blood Cultures, MRSA PCR, QTc, CTA PE).
- Keep value tokens as written (including "<", "%", "/"); units only when explicit.
- interp mapping: high/low/pos/neg/nml/abnl/unknown; else null.
- "when": use explicit timestamps or relative anchors; create separate rows for different timepoints.
- "source_section": exact section label (e.g., "Labs", "ED Course").

OUTPUT CONTRACT
- Return ONLY a JSON array of 0..N objects, each with keys:
  domain, name, value, units, interp, when, source_section, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "domain": "labs",
    "name": "Hgb",
    "value": "10.7",
    "units": "g/dL",
    "interp": "low",
    "when": "on admission",
    "source_section": "Admission Labs",
    "unstructured_text": "[ref_range: \"13.5–17.5 g/dL\"]"
  }},
  {{
    "domain": "micro",
    "name": "Blood Cultures",
    "value": null,
    "units": null,
    "interp": "neg",
    "when": "final report",
    "source_section": "MICROBIOLOGY",
    "unstructured_text": "[specimen: blood]; [status: final]"
  }},
  {{
    "domain": "vitals",
    "name": "BP",
    "value": "123/66",
    "units": "mmHg",
    "interp": null,
    "when": "last 24h summary",
    "source_section": "Vital Signs",
    "unstructured_text": null
  }},
  {{
    "domain": "ekg",
    "name": "QTc",
    "value": "460",
    "units": "ms",
    "interp": null,
    "when": "ED",
    "source_section": "EKG",
    "unstructured_text": "[method: Bazett]"
  }},
  {{
    "domain": "other",
    "name": "CTA PE",
    "value": null,
    "units": null,
    "interp": "neg",
    "when": "2021-03-14",
    "source_section": "Imaging",
    "unstructured_text": "[phrase: \"no pulmonary embolus\"]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

REMINDERS
- Separate vitals into individual rows; include oxygen context in tags if present.
- Avoid duplicating rich imaging narratives; reserve "other" for binary flags.
- Merge duplicates at the same timepoint; keep separate rows across timepoints.
- No prose. No extra keys. JSON must validate exactly as specified.

"""
