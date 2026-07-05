# pulse_waveforms/

No open *cun-guan-chi* 28-pulse corpus is redistributable (all located sets are gated/unlicensed — see
`../../DATASETS.md §2`). The `PulseAPI` therefore **synthesizes** a 寸关尺×左右 reading + optional pressure
waveform from the canonical 证→28脉 rules (`clinicraft_tcm/zheng_xiang/pulse_rules.py`).

To use a real 脉象仪 corpus, replace `PulseAPI._synth` behind the same interface; drop reference waveforms
here as `<pulse>.json` (`{"fs": 100, "signal": [...]}`).
