"""脉诊 API (§3, L3) — the切脉 sensing surface.

``take_pulse`` returns the grounded 寸关尺 × 左右 (× 浮中沉) reading for the current
visit.  An optional synthetic pressure waveform is produced per position for the
``frame_stream`` perception mode (so a multimodal SUT can "read" the pulse), and
falls back gracefully when numpy is absent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from clinicraft_tcm.schemas import PulseSign
from clinicraft_tcm.terminology.pulse import CUN_GUAN_CHI, DEPTHS, POSITION_ORGAN, SIDES

try:  # optional numeric waveform synthesis
    import numpy as _np
    _HAS_NUMPY = True
except Exception:  # pragma: no cover
    _np = None
    _HAS_NUMPY = False


# Waveform shaping parameters per pulse quality (rate in bpm, amplitude, width).
_PULSE_WAVE_PARAMS: Dict[str, Dict[str, float]] = {
    "浮": {"depth_bias": 0.2, "amp": 1.0}, "沉": {"depth_bias": 0.8, "amp": 0.9},
    "迟": {"rate": 52}, "数": {"rate": 96}, "疾": {"rate": 130},
    "洪": {"amp": 1.6, "rate": 88}, "细": {"amp": 0.5, "width": 0.5},
    "微": {"amp": 0.3, "width": 0.6}, "虚": {"amp": 0.6},
    "实": {"amp": 1.3}, "滑": {"width": 0.6, "skew": -0.3},
    "涩": {"width": 1.4, "jitter": 0.25}, "弦": {"width": 0.4, "tension": 0.8},
    "紧": {"width": 0.45, "tension": 0.9, "rate": 78}, "缓": {"rate": 64},
    "濡": {"amp": 0.5, "depth_bias": 0.3}, "弱": {"amp": 0.45, "depth_bias": 0.7},
}


@dataclass
class PulseReading:
    positions: Dict[str, Dict[str, str]] = field(default_factory=dict)
    overall: str = ""
    organ_map: Dict[str, Dict[str, str]] = field(default_factory=dict)
    waveforms: Optional[Dict[str, List[float]]] = None

    def to_result(self) -> Dict[str, object]:
        out: Dict[str, object] = {"pulse": {"overall": self.overall, **self.positions},
                                  "organ_map": self.organ_map}
        if self.waveforms is not None:
            out["waveforms"] = self.waveforms
        return out


class PulseAPI:
    def __init__(self, render_waveform: bool = False, sample_rate: int = 100,
                 seconds: float = 4.0) -> None:
        self.render_waveform = render_waveform
        self.sample_rate = sample_rate
        self.seconds = seconds

    def take_pulse(self, pulse: PulseSign,
                   positions: Optional[List[str]] = None,
                   depths: Optional[List[str]] = None) -> PulseReading:
        positions = positions or list(CUN_GUAN_CHI)
        pos_out: Dict[str, Dict[str, str]] = {}
        organ_out: Dict[str, Dict[str, str]] = {}
        for pos in positions:
            pos_out[pos] = {}
            organ_out[pos] = {}
            for side in SIDES:
                reading = (pulse.positions.get(pos, {}) or {}).get(side) or pulse.overall
                pos_out[pos][side] = reading
                organ_out[pos][side] = POSITION_ORGAN.get(pos, {}).get(side, "")
        waveforms = None
        if self.render_waveform:
            waveforms = {f"{pos}-{side}": self._synth(pos_out[pos][side])
                         for pos in positions for side in SIDES}
        return PulseReading(positions=pos_out, overall=pulse.overall,
                            organ_map=organ_out, waveforms=waveforms)

    def _synth(self, pulse_str: str) -> List[float]:
        """Synthesize a normalized pressure waveform for a pulse descriptor."""
        rate, amp, width, depth_bias = 72.0, 1.0, 1.0, 0.5
        for ch in pulse_str:
            p = _PULSE_WAVE_PARAMS.get(ch)
            if not p:
                continue
            rate = p.get("rate", rate)
            amp = p.get("amp", amp)
            width = p.get("width", width)
            depth_bias = p.get("depth_bias", depth_bias)
        n = int(self.sample_rate * self.seconds)
        period = self.sample_rate * 60.0 / rate
        if _HAS_NUMPY:
            t = _np.arange(n)
            phase = (t % period) / period
            # A skewed Gaussian systolic pulse per beat.
            wave = amp * _np.exp(-((phase - 0.25) ** 2) / (2 * (0.06 * width) ** 2))
            wave += 0.3 * amp * _np.exp(-((phase - 0.55) ** 2) / (2 * (0.08 * width) ** 2))
            wave = wave * (1.0 - 0.3 * depth_bias)
            return [round(float(x), 4) for x in wave]
        # Pure-python fallback: a coarse triangular beat train.
        out: List[float] = []
        for i in range(n):
            phase = (i % period) / period
            v = amp * max(0.0, 1.0 - abs(phase - 0.25) / (0.12 * width)) * (1.0 - 0.3 * depth_bias)
            out.append(round(v, 4))
        return out
