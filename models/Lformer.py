import torch

from models.Autoformer import Model as AutoformerModel


class Model(AutoformerModel):
    def __init__(self, configs):
        super(Model, self).__init__(configs, hydrological_gate=True)
        self.register_buffer("hydrological_mean", torch.zeros(1))
        self.register_buffer("hydrological_scale", torch.ones(1))

    def set_hydrological_scaler(self, mean, scale):
        self.hydrological_mean.fill_(float(mean))
        self.hydrological_scale.fill_(float(scale))

    def forward(self, x_enc, x_mark_enc, x_dec, x_mark_dec,
                enc_self_mask=None, dec_self_mask=None, dec_enc_mask=None):
        observed_water_levels = (
            x_enc[:, :, -1] * self.hydrological_scale + self.hydrological_mean
        )
        return super(Model, self).forward(
            x_enc,
            x_mark_enc,
            x_dec,
            x_mark_dec,
            enc_self_mask=enc_self_mask,
            dec_self_mask=dec_self_mask,
            dec_enc_mask=dec_enc_mask,
            hydrological_signal=observed_water_levels,
        )
