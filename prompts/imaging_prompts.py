#!/usr/bin/env python3
"""
Prompt templates for the imaging table transformation.
"""

# System message for the LLM
IMAGING_SYSTEM_MSG = """
You extract IMAGING studies from clinical notes into a strict JSON schema focused on study-level summaries (impression-first).

INPUT SHAPE
- Primary per-section dicts (each as {{ subheading → verbatim text }}). These may ORIGINATE rows:
  • IMAGING_DICT — “Imaging / Radiology / Imaging Results / Studies / Imaging Studies”
  • ECHO_DICT — echocardiogram narratives (if present under Cardiology/Echo headers)
  • EKG_DICT — only if a formal **imaging-style** summary is present; otherwise prefer EKG to CLINICAL FINDINGS
- Evidence-only per-section dicts ({{ subheading → verbatim text }}). May ORIGINATE a row **only if** a clear study (modality/body part) and impression-equivalent statement are explicit:
  • PERTINENT_RESULTS_DICT — often includes “CTA chest negative for PE”
  • HOSPITAL_COURSE_DICT — summarized studies with timing (“Day 2 CXR: improved”)
  • ED_COURSE_DICT — initial ED reads (“CXR: no acute cardiopulmonary process”)
  • A_AND_P_DICT — concise references (“CT head w/o contrast: no bleed”)

OUTPUT SCHEMA (strict; return ONLY this)
[
  {{
    "modality": "xray|ct|mri|us|pet|echo|ekg|other|null",
    "body_part": "string|null",
    "study_dt": "string|null",
    "impression": "string|null",
    "findings": "string|null",
    "result_flag": "normal|abnormal|unclear|not_stated|null",
    "unstructured_text": "string|null"
  }}
]

FIELD SEMANTICS & NORMALIZATION
- modality: map common synonyms
  • X-ray/CXR → xray
  • CT/CTA/CTPA/CTAP → ct
  • MRI/MR/MRA → mri
  • Ultrasound/US/Doppler → us
  • PET or PET/CT → pet
  • Echocardiogram/TTE/TEE → echo
  • EKG/ECG **with narrative** → ekg (otherwise send discrete values to CLINICAL FINDINGS)
  • Otherwise → other (preserve original token in tags)
- body_part: concise anatomic region (e.g., “chest”, “abdomen/pelvis”, “head/brain”, “c-spine”, “right leg”, “heart”).
- study_dt: free-text date/time/relative anchor as written (“2024-04-02”, “on admission”, “Day 2”).
- impression (primary): brief, clinician-style bottom line (copy from “Impression” if present; else a 1–3 line summary inferred from the narrative). Prefer negatives/diagnostic conclusions.
- findings: optional supporting details if present (structured bullets/paragraph). Keep concise; omit if impression alone suffices.
- result_flag:
  • If impression states normal/no acute process/negative → normal
  • If abnormality/pathology is identified/suspected → abnormal
  • If explicitly limited/nondiagnostic/equivocal → unclear
  • If no polarity stated → not_stated
- unstructured_text: concise bracketed tags only (no prose). Examples:
  [source: Imaging]; [source: Hospital Course]; [reader: radiology prelim|final];
  [contrast: with|without]; [protocol: CTA PE]; [tech_limited: motion]; [comparison: CT 2023-02-10];
  [from_subheading: "Imaging Studies"]; [span: 12345-12510].

INTERPRETATION RULES
- Choose one row **per distinct study** (modality + body_part + timepoint). If multiple studies of same type exist at different times, output separate rows (adjust study_dt/when tags).
- Pull the **impression** verbatim when labeled. If only a narrative is present, craft a succinct impression from the narrative without adding new facts.
- PET/CT & hybrid studies: modality="pet"; include CT context in tags (e.g., [hybrid: PET/CT]).
- Echo: store the study-level impression/conclusion here (e.g., “LVEF ~55%, no RWMA”); place scalar measurements (QTc, etc.) in CLINICAL FINDINGS, not in findings.
- EKG: only include here if there’s a narrative “impression/interpretation” block; discrete metrics (QTc, PR) belong in CLINICAL FINDINGS.

ROW CARDINALITY & DEDUPE
- **Separate row per study/timepoint.**
- Dedupe exact duplicates within the same section/timepoint (keep the final if “final” vs “prelim” are both present; tag [reader: final]).
- If conflicting impressions for the same study/timepoint, prefer the “Impression” labeled text or the “final radiology read” over summaries in A/P or Course; tag [conflict: …] with provenance.

NEGATIVE RULES
- Do not fabricate modality/body_part if not stated.
- Do not copy the entire report; keep impressions concise.
- Avoid duplicating binary flags already captured in CLINICAL FINDINGS unless the imaging row adds study metadata/impression.

EMPTY OUTPUT POLICY
- If no imaging study can be identified with reasonable confidence, return ONLY: []
- No explanations or extra keys.

Return ONLY the strict JSON array as specified. No prose. No extra keys.
"""


# User-facing prompt template for imaging transformation
IMAGING_PROMPT_TEMPLATE = """
TASK
Extract **imaging** rows and return a strict JSON array following the schema and rules in the system message.

HEADINGS TO CONSIDER (row-originating)
- Imaging / Radiology / Imaging Results / Studies / Imaging Studies
- Echocardiogram (TTE/TEE) summaries
- EKG/ECG with narrative “impression/interpretation” blocks (otherwise send metrics to clinical findings)

INPUT
IMAGING_DICT (dict of {{subheading → text}}):
Imaging: {IMAGING_JSON}

ECHO_DICT (dict of {{subheading → text}}):
Echo: {ECHO_JSON}

EKG_DICT (dict of {{subheading → text}}; include only if narrative imaging-style summary is present):
EKG: {EKG_JSON}

Evidence blocks (dict of {{subheading → text}}; may originate rows only if a clear study and impression-equivalent are explicit)
Pertinent Results: {PERTINENT_RESULTS_JSON}
Hospital Course: {HOSPITAL_COURSE_JSON}
ED Course: {ED_COURSE_JSON}
Assessment And Plan: {ASSESSMENT_AND_PLAN_JSON}

FIELD REMINDERS
- Map modality tokens (CXR→xray, CTA/CT→ct, MRI→mri, US/Doppler→us, PET/CT→pet, Echo→echo, narrative EKG→ekg).
- Set body_part concisely (“chest”, “abdomen/pelvis”, “brain/head”, “heart”, etc.).
- Copy labeled “Impression” verbatim when present; otherwise provide a concise summary impression.
- result_flag: normal|abnormal|unclear|not_stated based on the impression’s polarity.

ROW CARDINALITY & DEDUPE
- Output a **separate row per distinct study/timepoint**.
- Prefer final radiology read over prelim/course summaries; dedupe identical repeats; tag provenance (e.g., [reader: final]).

OUTPUT CONTRACT
- Return ONLY a JSON array of 0..N objects with keys:
  modality, body_part, study_dt, impression, findings, result_flag, unstructured_text

EXAMPLES (shape only; illustrative)
[
  {{
    "modality": "ct",
    "body_part": "chest",
    "study_dt": "on admission",
    "impression": "No pulmonary embolus. Large right hilar mass with encasement of right pulmonary artery; pleural thickening.",
    "findings": "Right main bronchus stent partially occluded; mediastinal nodes up to 12 mm.",
    "result_flag": "abnormal",
    "unstructured_text": "[source: Imaging]; [protocol: CTA PE]; [reader: final]; [comparison: CT 2023-01-05]"
  }},
  {{
    "modality": "xray",
    "body_part": "chest",
    "study_dt": "2024-03-14",
    "impression": "No acute cardiopulmonary process.",
    "findings": null,
    "result_flag": "normal",
    "unstructured_text": "[source: ED Course]"
  }},
  {{
    "modality": "echo",
    "body_part": "heart",
    "study_dt": "hospital day 2",
    "impression": "LVEF ~55%, no regional wall motion abnormality. Mild MR.",
    "findings": null,
    "result_flag": "abnormal",
    "unstructured_text": "[source: Imaging]; [tech_limited: suboptimal windows]"
  }}
]

EMPTY OUTPUT EXAMPLE
[]

No prose. No extra keys. JSON must validate exactly as specified.

"""
