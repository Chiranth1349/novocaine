# Novocaine production model setup

## Production YOLO model

Novocaine v3.2 loads its production UAV detector from this exact local path:

```text
Backend/experimental_training/runs/detect/runs/drone_nano-2/weights/best.pt
```

`Backend/app.py` requires that file to start the current YOLO inference pipeline. The model is a trained binary artifact and is intentionally excluded from ordinary Git commits by the repository's `*.pt` and generated-run ignore rules. Excluding it from Git does not delete or move the local file.

## Fresh checkout limitation

This repository does not currently define a verified external download location for `best.pt`. A fresh Git checkout therefore cannot restore the production model automatically.

To restore a working checkout, copy the original `best.pt` from a trusted local backup of this project into the exact path above. Do not substitute an unrelated base YOLO weight: the application expects the trained UAV detector.

If no trusted copy exists, the model must be retrained from the locally preserved UAV dataset using:

```text
Backend/experimental_training/train_3x.py
Backend/experimental_training/dataset/data.yaml
```

Retraining may produce different weights and must be validated before being treated as the production model.

## Files preserved for reproducibility

Git tracks the training script, dataset configuration, and Roboflow provenance/licensing documentation. The large image/label dataset, generated run outputs, caches, and `.pt` files remain local and are not included in ordinary commits.
