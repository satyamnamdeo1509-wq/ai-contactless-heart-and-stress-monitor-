# Scientific and risk limitations

## What we actually measured
- The source CSVs have 369,289 training and 41,033 test records, 36 columns and three `condition` labels.
- Features `MEAN_RR`, `SDRR`, `RMSSD` are recorded in **milliseconds** (dataset convention).
- `pNN50` is dataset percentage units, not necessarily a 0–1 fraction; retain original units.
- `datasetId` is an identifier (constant 2), not a usable feature.
- The endpoint's `stress_probability` is an **uncalibrated classifier probability** for an experimental condition label.

## Unanswered research questions
- No individual subject IDs in CSV: impossible to guarantee subject-independent performance.
- Not enough information about acquisition protocol to establish demographics, camera equivalence, or clinical representativeness.
- Test split is record-level unknown provenance; strong holdout scores may overstate generalization to individuals.
- Webcam is an *experimental rPPG HR signal estimator only*. Reliable webcam HRV, respiration, SpO2 and clinical stress prediction are **not implemented**.
- Real rPPG must be compared to reference ECG/PPG across lighting, movement, distance, skin tone, camera and participant variation.
- The POS implementation is simplified and is not full sliding-window overlap-add POS; this matters for motion robustness.

## Evidence plan
1. Collect consented data with reference-grade pulse/ECG, synchronized timestamps, and subject identifiers.
2. Record participant-independent splits and repeated sessions/contexts.
3. Pre-register accuracy and safety thresholds (MAE, RMSE, limits of agreement, failure rate).
4. Report Bland–Altman plots, stratified bias, confidence/coverage, uncertainty, and abstentions.
5. Assess label quality, probability calibration, dataset shift, and fairness.
6. Conduct threat model, privacy impact assessment, auth tests, audit and security review.
7. Do not use for medical diagnosis/treatment/emergency monitoring without further validation and required regulatory work.

## Data governance
- No raw face video is uploaded by the supplied experimental CLI; only HR and quality are sent if the user signs in.
- The research API offers only aggregates after minimum-cell suppression; this is NOT a guarantee of anonymization against all inference attacks.
- Use explicit consent, minimization, retention/deletion workflows, encryption-in-transit and at-rest in any real deployment.
- Do not open the sample database or endpoints to the internet as a clinical system.
