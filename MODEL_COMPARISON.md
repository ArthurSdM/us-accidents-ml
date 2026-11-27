# Controlled accident-severity model comparison

Run `python3 compare_accident_models.py` from this folder. The script reads
`US_Accidents_March23.csv` in chunks and retains a seeded reservoir of up to
30,000 rows per severity class, so it does not load the 3 GB file into memory.
The class cap and seed are constants at the top of the script.

All models use the same stratified 70/15/15 train/validation/test indices and
the same numeric, categorical, and road-condition features. `Severity` is the
target. Identifiers, descriptions, end times, and other post-onset fields are
excluded. Feature preprocessing is fitted inside each model pipeline using
training data only. Logistic regression, random forest, and LightGBM each get
12 predefined parameter combinations. Validation macro-F1 selects the single
winner; balanced accuracy and accuracy are also reported. The selected
configuration is frozen, refit on train plus validation, and evaluated on the
test partition once.

Outputs go into `model_comparison_results/`:

- `validation_results.csv`: parameters, validation metrics, fit/prediction time,
  and process peak memory observed at that point for every candidate.
- `frozen_selection.json`: the validation-based choice.
- `final_test_once.json`: final metrics for that frozen choice.

The memory field is the process high-water mark, so it includes the data,
preprocessing, and earlier candidates; it is a run-level resource indicator,
not an isolated per-model allocation measurement. Install dependencies with
`python3 -m pip install pandas numpy scikit-learn lightgbm` before running.
