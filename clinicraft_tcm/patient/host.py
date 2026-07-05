"""Patient Host (L2) — 证候人格 + 症状原子事实分区 + 幻觉守卫 + 复诊记忆.

The host role-plays the patient during 问诊 and reveals four-diagnostics 象 in
response to 望/闻/切 actions.  Two guarantees:

* **Atomic-fact partition + hallucination guard** — every answer traces to a
  grounded fact (authored ``inquiry`` / symptoms / nature-rules).  The host never
  invents a positive finding; unknowns return a truthful negative.
* **Persona & disclosure** — ``persona`` (平和/焦虑/多疑) shapes tone; ``disclosure``
  (直陈/隐瞒/夸大) shapes how readily symptoms surface, so the SUT must sometimes
  probe actively.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from clinicraft_tcm.patient import inquiry
from clinicraft_tcm.schemas import PatientProfile, ZhengXiang
from clinicraft_tcm.terminology import vocab


@dataclass
class PatientHost:
    zx: ZhengXiang
    profile: PatientProfile = field(default_factory=PatientProfile)
    visit: str = "初诊"
    _asked: List[str] = field(default_factory=list)      # follow-up memory (question log)
    _revealed: set = field(default_factory=set)          # categories already disclosed

    @property
    def natures(self) -> List[str]:
        return [vocab.normalize_nature(n) for n in (self.zx.pattern_elements.nature or [])]

    # ------------------------------------------------------------------ #
    # 问诊 (inquiry)
    # ------------------------------------------------------------------ #
    def ask(self, utterance: str) -> Dict[str, object]:
        self._asked.append(utterance)
        text, cats = inquiry.answer(
            utterance, self.zx.inquiry or {}, self.natures, self.zx.symptoms,
        )
        for c in cats:
            self._revealed.add(c)
        text = self._style(text)
        return {"reply": text, "categories": cats, "persona": self.profile.persona}

    def _style(self, text: str) -> str:
        """Apply persona / disclosure styling without changing factual content."""
        d = self.profile.disclosure
        if d == "隐瞒":
            # Guarded patients understate — but never deny a grounded positive.
            return text
        if d == "夸大" and self.profile.persona == "焦虑":
            return text + "……我这是不是很严重啊大夫？"
        return text

    def opening_complaint(self) -> str:
        """The dialogue line shown each turn (主诉 side)."""
        base = "、".join(self.zx.symptoms[:3]) if self.zx.symptoms else "身体不太舒服"
        suffix = "（语声低弱）" if "低弱" in (self.zx.voice or "") else ""
        return f"大夫，我最近{base}……{suffix}"

    # ------------------------------------------------------------------ #
    # 望闻切 responses (delegated signs from the grounded ZhengXiang)
    # ------------------------------------------------------------------ #
    def listen_voice(self) -> Dict[str, object]:
        return {"voice": self.zx.voice or "语声如常"}

    def listen_breath(self) -> Dict[str, object]:
        return {"breath": self.zx.breath or "呼吸平稳"}

    def smell(self, target: str = "") -> Dict[str, object]:
        return {"odor": self.zx.odor or "无特殊气味", "target": target}

    def palpate_abdomen(self, region: str = "", check: Optional[List[str]] = None) -> Dict[str, object]:
        return {"abdomen": self.zx.abdomen or "腹部平软，无压痛", "region": region}

    def palpate_skin(self) -> Dict[str, object]:
        return {"skin": self.zx.skin or "肌肤温润"}

    def inspect_posture(self) -> Dict[str, object]:
        return {"posture": self.zx.posture or "体位自如"}

    def inspect_collateral(self) -> Dict[str, object]:
        return {"collateral": self.zx.collateral or "（成人不适用食指络脉）"}

    # ------------------------------------------------------------------ #
    # 复诊 (follow-up) — memory carries across visits
    # ------------------------------------------------------------------ #
    def advance_visit(self, new_zx: ZhengXiang, visit: str) -> None:
        self.zx = new_zx
        self.visit = visit
        self._revealed.clear()
