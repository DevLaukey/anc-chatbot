"""Detect whether a question is in English, Swahili or Sheng.

The chatbot replies in the language of the question, so every fixed message
(emergency, refusal, "no information", safety footer) exists in all three.

This is a small word-list detector, not a model. I chose word lists because
they are easy to read and correct, and they need no extra data. Sheng is
Swahili mixed with English and slang, so a question counts as Sheng when it
has Swahili words plus a Sheng marker or plain English words. Telling Swahili
and Sheng apart is the least important call: both readers understand both.

Check it with:  python -m app.language   (prints accuracy on the labelled questions)
"""

from __future__ import annotations

import re

EN, SW, SHENG = "en", "sw", "sheng"
LANGUAGES = (EN, SW, SHENG)

# Swahili function words and common words in pregnancy questions. My own list.
_SW = set("""
ni na ya wa za la cha vya kwa je nini gani ngapi lini vipi wapi kwanini nani mbona
nina niko ninapaswa naweza nawezaje ninawezaje nikiwa nikihisi nifanye nitumie nimeze nianze
mimi wewe yeye yangu wangu wako yako changu kwangu
mtoto mama mjamzito ujauzito mimba kliniki ziara kichefuchefu kutapika natapika
damu tumbo kichwa kinauma inauma maumivu homa uso mikono mwili maji ukeni
dawa vidonge kipimo chakula vyakula milo madini chuma salama vizuri nzuri kawaida
sana sasa hivi kama hii hizi hiyo hizo kila hata bado tangu jana leo kesho asubuhi usiku
siku wiki mwezi miezi saba minane tafadhali msaada dalili hatari dharura haraka
ameanguka hajibu hachezi haachezi kucheza tumboni kupumua siwezi sioni nahisi
inasaidia huisha lazima kubeba kadi namba simu wizara afya mhudumu kituo
kunywa kula kupika kupata kazi bei unga mpira mechi hali hewa uzazi kujifungua
kuanza kwenda kuenda nisaidie ana ako iko inaniuma imevimba imefura ghafla mbaya
asante habari jambo hujambo shikamoo karibu
""".split())

# Sheng markers: slang or Sheng spellings that plain Swahili would not use. My own list.
_SHENG = set("""
preggy poa ama aki bana noma ati beby msosi fiti msee manze buda mathe maze
nipea nipe niaje mambo sasa-sasa kuenda mabeshte doh ganji form fala sare mse
""".split())

# Plain English words. Medical loanwords that Swahili speakers also use
# (scan, ultrasound, calcium, folic, panadol, uti, hiv, hb, bp) are left out,
# so they do not turn a Swahili question into Sheng.
_EN = set("""
the a an is are am was be been do does did can could should would will my me i you your
what how when which who why where much many it this that to of in on for with and or not
pregnant pregnancy baby normal food foods visit visits clinic danger signs sign morning
sickness iron fever blurry results tablets safe chemist family planning after before job
tips joke itching over eat drink vomiting nausea first week weeks month months help
""".split())

_TOKEN = re.compile(r"[a-z]+(?:-[a-z]+)?")


def detect_language(text: str) -> str:
    """Return 'en', 'sw' or 'sheng'. Defaults to English when unsure."""
    words = _TOKEN.findall((text or "").lower())
    if not words:
        return EN
    sw = sum(w in _SW for w in words)
    sheng = sum(w in _SHENG or w.startswith("ma-") for w in words)
    en = sum(w in _EN for w in words)
    if sw == 0 and sheng == 0:
        return EN
    if sheng == 0 and en > sw:   # mostly English with a Swahili word or two
        return EN
    if sheng > 0 or en > 0:      # Swahili mixed with slang or English words
        return SHENG
    return SW


if __name__ == "__main__":  # accuracy on the labelled questions
    import csv
    from collections import Counter
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    for path in [root / "data/processed/questions_dataset.csv", root / "eval/eval_set.csv"]:
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        errors = [(r["question"], r["language"], detect_language(r["question"])) for r in rows
                  if detect_language(r["question"]) != r["language"]]
        pairs = Counter((t, p) for _, t, p in errors)
        print(f"{path.name}: {len(rows) - len(errors)}/{len(rows)} correct; errors by (true, predicted): {dict(pairs)}")
        for q, t, p in errors:
            print(f"   {t:>5} -> {p:<5} {q}")
