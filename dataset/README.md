# HRV datasets for optional retraining

The app runs with the trained model already in the repository. The two CSVs are only needed to reproduce training.

The row counts and feature schema match the published description of the [SWELL HRV feature split on Kaggle](https://www.kaggle.com/datasets/qiriro/swell-heart-rate-variability-hrv). The exact files have not been matched byte-for-byte to that release, and the [original SWELL-KW archive at DANS](https://ssh.datastations.nl/dataset.xhtml?persistentId=doi:10.17026/dans-x55-69zp) lists CC BY-NC-SA 4.0. This repository links to the sources rather than mirroring the data; follow the terms applicable to your copy.

1. Obtain the feature CSVs from the source under its applicable terms. Put them at `dataset/train.csv` and `dataset/test.csv`.
2. On macOS, run `shasum -a 256 dataset/train.csv dataset/test.csv`. Compare the outputs against `train_sha256` and `test_sha256` in [model_metrics.json](../artifacts/model_metrics.json). These hashes identify the exact split used for the bundled model.
3. From the repository root after setup, run:

```bash
python -m heart_platform.ml.train --train dataset/train.csv --test dataset/test.csv
```

The original study is by Koldijk et al. (2014), *The SWELL Knowledge Work Dataset for Stress and User Modeling Research*. These are HRV feature tables, not raw ECG recordings. The model is for research only and has not been clinically validated.
