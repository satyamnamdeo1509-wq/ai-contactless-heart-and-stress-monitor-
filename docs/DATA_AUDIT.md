# Data audit — uploaded split (`train.csv`, `test.csv`)

| Property | Train | Test |
|---|---:|---:|
| Rows | 369,289 | 41,033 |
| Columns | 36 | 36 |
| Missing values | 0 | 0 |
| Exact duplicated rows | 0 | 0 |
| No stress | 200,082 | 22,158 |
| Interruption | 105,150 | 11,782 |
| Time pressure | 64,057 | 7,093 |

All rows contain `datasetId = 2`. That constant field is **not evidence by itself** of a proper subject-level test split. The separate source-supplied train/test CSVs are retained intact and the train script fits on training data only.

Feature schema: 34 numeric physiological/HRV columns, 1 constant numeric identifier `datasetId`, 1 label `condition`.

Live five-feature research model: `MEAN_RR`, `SDRR`, `RMSSD`, `HR`, `pNN50`. Use **milliseconds** for RR features and **dataset percentage units** for pNN50; do not divide by 100 unless you have independently validated source units. Highly related mathematical features (e.g. SD1/SDSD, TP/(VLF+LF+HF)) can make feature importance misleading in 34-feature experiments.

The split has no exact overlap of entire feature rows, nor the five selected feature vectors. This does **not** rule out correlated segments of a single person's session in train and test. No patient/group IDs were supplied, so subject-independent generalization remains unverified.

A random 85/15 training/validation subdivision of `train.csv` was used, and the provided `test.csv` was used for final benchmark only. High CSV performance does not establish that a new user's webcam features will behave like features from these experiments.
