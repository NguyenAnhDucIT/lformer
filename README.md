# Lformer: Hydrological Water-Level Forecasting

Lformer is an Autoformer-based model for hourly water-level forecasting at Kim Long station in the Huong River basin. This repository is based on the official [THUML Autoformer](https://github.com/thuml/Autoformer) implementation, retains its time-series forecasting models, and adds a hydrological data pipeline and a threshold-based **Hydrological Gate** for Lformer. The Lformer extension is a research adaptation and is not part of the upstream THUML release.

Autoformer combines series decomposition with an Auto-Correlation mechanism to discover periodic dependencies in long time series. Lformer uses observed Kim Long water levels to adjust the encoder's Auto-Correlation around flood-alert thresholds.

## Autoformer vs. Lformer

Lformer retains Autoformer's decomposition and Auto-Correlation architecture, and introduces a **Hydrological Gate** into the encoder's Auto-Correlation mechanism. The gate uses observed Kim Long water levels to scale the correlation values before time-delay aggregation, incorporating flood-alert thresholds as explicit hydrological knowledge rather than relying only on patterns learned from the series.

| Observed Kim Long water level | Gate multiplier |
| --- | ---: |
| Below 1.0 m | 1 |
| From 1.0 m to below 2.0 m | 2 |
| From 2.0 m to below 3.5 m | 3 |
| 3.5 m or higher | 4 |

<p align="center">
<img src="./pic/Auto-Correlation.png" height="250" alt="Auto-Correlation mechanism" />
<br><br>
<b>Figure 1.</b> Auto-Correlation mechanism extended by Lformer's Hydrological Gate.
</p>

The gate is computed from denormalized water levels in the observed encoder input window; forecast-horizon water levels are never used. The report specifies the alert thresholds but not a multiplier formula. The 1/2/3/4 mapping shown above is the implementation used in this repository.

## Get Started

1. **Install dependencies.** The provided `environment.yml` specifies Python 3.7 and PyTorch 1.9.0. Install the dependencies with:

```bash
pip install -r requirements.txt
```

Install a PyTorch build suitable for your operating system and accelerator if needed.

2. **Prepare the hydrology data.** Place `data.xlsx` in the parent directory of `Autoformer-main`, or update `--root_path` and `--data_path` in the commands below. The workbook or CSV file must contain a `time` column and the following data columns:

| Column | Description |
| --- | --- |
| `thuongnhat_wl`, `thuongnhat_rf` | Thuong Nhat water level and rainfall |
| `kimlong_wl`, `kimlong_rf` | Kim Long water level and rainfall |
| `phuoc_wl`, `phuoc_rf` | Phu Oc water level and rainfall |

The default target is `kimlong_wl`. The data loader sorts observations by timestamp and splits them chronologically: 2020–2022 for training, 2023 for validation, and 2024 onward for testing. Standardization statistics are fitted on training data only. Windows crossing a missing or non-hourly timestamp are excluded; missing timestamps are not interpolated. Training windows are shuffled during optimization, while validation and test windows retain chronological order.

3. **Train and evaluate Lformer.** Run the following command from the `Autoformer-main` directory. It uses all six hydrological variables and forecasts the next 12 hours of Kim Long water levels:

```bash
python run.py --is_training 1 --model_id kimlong --model Lformer --data hydrology --root_path .. --data_path data.xlsx --features MS --target kimlong_wl --freq h --seq_len 96 --label_len 48 --pred_len 12 --enc_in 6 --dec_in 6 --c_out 6 --train_epochs 50 --patience 5 --learning_rate 0.0001 --itr 1 --num_workers 0
```

The best checkpoint is selected using validation loss, then evaluated on the test split. Test data is not used to select checkpoints during training. `--num_workers 0` is used in this example for compatibility with Windows; increase it if appropriate for your environment.

The input scenarios described in the report can be run with these options:

| Scenario | Input variables | Options |
| --- | --- | --- |
| TC1 | Kim Long water level | `--features S --enc_in 1 --dec_in 1 --c_out 1` |
| TC2 | Kim Long water level and rainfall | `--features MS --cols kimlong_rf --enc_in 2 --dec_in 2 --c_out 2` |
| TC3 | All six variables from the three stations | Use the command above without `--cols` |

When using `--cols`, list additional input columns; the target specified by `--target` is automatically appended as the final column. Change `--seq_len` and `--pred_len` to adjust the historical window and forecast horizon. For example, to forecast 48 hours ahead using 72 hours of history:

```bash
python run.py --is_training 1 --model_id kimlong_72_48 --model Lformer --data hydrology --root_path .. --data_path data.xlsx --features MS --target kimlong_wl --freq h --seq_len 72 --label_len 48 --pred_len 48 --enc_in 6 --dec_in 6 --c_out 6 --train_epochs 50 --patience 5 --learning_rate 0.0001 --itr 1 --num_workers 0 --do_predict
```

Add `--do_predict` to generate an additional forecast for the latest input window after testing. This `real_prediction.npy` output is saved in standardized units. Test metrics are inverse-transformed and reported in meters.


## Acknowledgement

This repository is based on the [THUML Autoformer](https://github.com/thuml/Autoformer) project and retains its MIT license. The upstream implementation also acknowledges:

- [Informer2020](https://github.com/zhouhaoyi/Informer2020)
- [ETDataset](https://github.com/zhouhaoyi/ETDataset)
- [Time-Series-Library](https://github.com/thuml/Time-Series-Library)
