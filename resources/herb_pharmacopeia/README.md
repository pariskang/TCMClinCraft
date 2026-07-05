# herb_pharmacopeia/

中药 性味归经 / 功效 / 用量 / 炮制 / 禁忌. The authoritative source is 《中华人民共和国药典》2020 (中药), which
is **copyrighted/paywalled** — not shipped. Open references for scale-up: TCMSP (ODbL), TCMBank (CC-BY),
SymMap (CC-BY-NC-ND), ETCM, TCMID (see `../../DATASETS.md §5`).

Drop a machine-readable table here as `herbs.json`
(`{name, 性, 味, 归经, 功效, 用量, 禁忌, 毒性}`) to enrich 性味归经一致 scoring. Safety-critical rules
(毒性/配伍/妊娠) are already encoded in `jinji_rules/`.
