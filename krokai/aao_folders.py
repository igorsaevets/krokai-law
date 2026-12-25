# -*- coding: utf-8 -*-
"""The petition categories (`petitions/`) and the uscis.gov folder of their AAO decisions - data only, importing
nothing. The shipped index (`aao_index`) holds B2 and B5 only (K270 §5: no EB-1B = B3, no O-1 = D8).

K439u (2026-12-25): moved down from `aao_index` (the commands layer). The salary lines (`salary`, the judgement layer)
offer `krokai aao find <category> <criterion>` only where the index holds the category; their import of `aao_index`
pointed up a layer and closed an import cycle (selftest k194: salary -> aao_index -> criteria -> run -> salary).
`aao_index` imports both names from here, so each has one home."""

CATEGORY_FOLDER = {"eb1a": "B2", "eb2-niw": "B5", "eb1b": "B3", "o1a": "D8", "o1b-arts": "D8", "o1b-mptv": "D8"}
FOLDER_CATEGORY = {"B2": "eb1a", "B5": "eb2-niw"}
