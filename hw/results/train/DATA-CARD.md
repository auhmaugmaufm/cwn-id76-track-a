# BCCD v2 data card

Public Roboflow dataset `roboflow-100/bccd-ouzjz`, version 2, YOLO format.
Training split: 255 images. Validation split: 73 images. The test split (36 images) is excluded from all training, checkpoint selection, and threshold selection.
Boxes per class (count of labelled boxes):
- train: Platelets=249, RBC=2938, WBC=263
- val: Platelets=76, RBC=819, WBC=72

Image IDs and SHA-256 digests are recorded in `split.json`; `data.yaml` in this folder lists only the train and val splits (absolute paths).
License: CC BY 4.0. Download requires `ROBOFLOW_API_KEY` in the environment.
