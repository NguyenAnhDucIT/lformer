import os
import tempfile
import unittest
from types import SimpleNamespace

import numpy as np
import pandas as pd
import torch

from data_provider.data_loader import Dataset_Hydrology
from layers.AutoCorrelation import apply_hydrological_gate
from models.Autoformer import Model as AutoformerModel
from models.Lformer import Model


class LformerTests(unittest.TestCase):
    def test_gate_applies_report_thresholds(self):
        levels = torch.tensor([[0.99, 1.0, 1.99, 2.0, 3.49, 3.5]])
        corr = torch.ones(1, 1, 1, 6)

        gated = apply_hydrological_gate(corr, levels)

        torch.testing.assert_close(
            gated, torch.tensor([[[[1.0, 2.0, 2.0, 3.0, 3.0, 4.0]]]])
        )

    def test_hydrology_dataset_uses_year_splits_and_training_scaler(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            dates = pd.DatetimeIndex(
                list(pd.date_range('2022-12-30', periods=24, freq='h'))
                + list(pd.date_range('2023-12-30', periods=12, freq='h'))
                + list(pd.date_range('2023-12-30 13:00', periods=12, freq='h'))
                + list(pd.date_range('2024-12-30', periods=24, freq='h'))
            )
            target = np.concatenate([
                np.full(24, 0.0),
                np.full(24, 10.0),
                np.full(24, 20.0),
            ])
            pd.DataFrame({
                'time': dates,
                'rain': np.zeros(72),
                'kimlong_wl': target,
            }).to_csv(os.path.join(temp_dir, 'levels.csv'), index=False)

            train = Dataset_Hydrology(
                temp_dir, 'train', [4, 2, 2], 'MS', 'levels.csv', 'kimlong_wl'
            )
            validation = Dataset_Hydrology(
                temp_dir, 'val', [4, 2, 2], 'MS', 'levels.csv', 'kimlong_wl'
            )
            test = Dataset_Hydrology(
                temp_dir, 'test', [4, 2, 2], 'MS', 'levels.csv', 'kimlong_wl'
            )
            rain_only_input = Dataset_Hydrology(
                temp_dir, 'train', [4, 2, 2], 'MS', 'levels.csv', 'kimlong_wl',
                cols=['rain']
            )

            self.assertAlmostEqual(train.hydrological_mean, 0.0)
            self.assertAlmostEqual(validation.hydrological_mean, 0.0)
            self.assertAlmostEqual(test.hydrological_mean, 0.0)
            self.assertEqual(len(train), 19)
            self.assertEqual(len(validation), 14)
            self.assertEqual(len(test), 19)
            self.assertEqual(rain_only_input[0][0].shape[-1], 2)

    def test_lformer_forward_uses_observed_context(self):
        config = SimpleNamespace(
            seq_len=12, label_len=6, pred_len=3, output_attention=False,
            moving_avg=3, enc_in=2, dec_in=2, c_out=2, d_model=8,
            embed='timeF', freq='h', dropout=0.0, factor=1, n_heads=2,
            d_ff=16, activation='gelu', e_layers=1, d_layers=1,
        )
        model = Model(config)
        model.set_hydrological_scaler(0.5, 0.25)
        x_enc = torch.randn(2, 12, 2)
        x_mark_enc = torch.randn(2, 12, 4)
        x_dec = torch.randn(2, 9, 2)
        x_mark_dec = torch.randn(2, 9, 4)

        prediction = model(x_enc, x_mark_enc, x_dec, x_mark_dec)

        self.assertEqual(tuple(prediction.shape), (2, 3, 2))
        self.assertTrue(torch.isfinite(prediction).all())

    def test_autoformer_forward_remains_compatible(self):
        config = SimpleNamespace(
            seq_len=12, label_len=6, pred_len=3, output_attention=False,
            moving_avg=3, enc_in=2, dec_in=2, c_out=2, d_model=8,
            embed='timeF', freq='h', dropout=0.0, factor=1, n_heads=2,
            d_ff=16, activation='gelu', e_layers=1, d_layers=1,
        )
        model = AutoformerModel(config)
        prediction = model(
            torch.randn(2, 12, 2),
            torch.randn(2, 12, 4),
            torch.randn(2, 9, 2),
            torch.randn(2, 9, 4),
        )

        self.assertEqual(tuple(prediction.shape), (2, 3, 2))
        self.assertTrue(torch.isfinite(prediction).all())


if __name__ == '__main__':
    unittest.main()
