"""Layer 1: rule-based red-flag filter.

If a question matches any danger-sign pattern below, the pipeline returns the
fixed emergency message straight away. No classifier and no LLM is called.

Danger-sign list = the UNION of the WHO and Kenya MOH lists, as recommended in
data/validation/conflicts.md section 3 ("for safety the emergency filter should
use the union of both lists"). Source keys used in the comments:

  [WHO_C15]   WHO_PCPNC (2015) chart C15 "Advise on danger signs", PDF p.58
              ("go ... immediately, day or night, WITHOUT waiting" list, and the
              "as soon as possible" list, and the labour sign "waters have broken").
  [WHO_QC]    WHO_PCPNC (2015) Quick check "EMERGENCY FOR WOMAN", PDF p.22.
  [KEMOH]     KEMOH_OBSPERI (Kenya MOH 2011) "Danger signs in pregnancy", p.65
              (labour list on the same page for loss of consciousness).

The sign itself (e.g. "vaginal bleeding") comes from those official sources.
The exact English phrasings in the regexes (indirect wording such as "I see
stars", "head is pounding", misspellings) are my own paraphrases of the
official sign, chosen to catch how people actually describe it.

Text is normalised first (lower case, apostrophes removed so "can't" -> "cant",
other punctuation -> space, whitespace collapsed). All patterns use word
boundaries. The filter is deliberately cautious: a general question such as
"is bleeding in pregnancy dangerous?" also triggers the emergency message.
That is a chosen trade-off (missing a real emergency is worse than an
unnecessary urgent-care message).
"""

from __future__ import annotations

import re
import unicodedata

# Words for "the baby" in English / Swahili / Sheng (Swahili/Sheng are my own wording).
_BABY = r"(?:baby|babys|beby|bebi|fetus|foetus|mtoto|mwana)"
# Up to N filler words between two key words (keeps patterns tolerant of wording).
_GAP2 = r"(?:\w+ ){0,2}"
_GAP3 = r"(?:\w+ ){0,3}"
_GAP4 = r"(?:\w+ ){0,4}"
_GAP5 = r"(?:\w+ ){0,5}"

# Each entry: sign_id -> list of regex strings (applied to normalised text).
DANGER_PATTERNS: dict[str, list[str]] = {
    # 1. Vaginal bleeding. Sources: [WHO_C15] "vaginal bleeding", [WHO_QC] "bleeding",
    #    [KEMOH] "Bleeding per vagina" (and KEMOH p.173 "Any bleeding during pregnancy
    #    or labour is a danger sign").
    "vaginal_bleeding": [
        # English (my own phrasings of the official sign)
        r"\b(?:bleed|bleeds|bleeding|bled|bleding|bleedin)\b",
        r"\bspotting\b",
        r"\bblood clots?\b",
        # "blood" except in lab / pressure / sugar contexts (those are diagnosis requests)
        r"(?<!low )(?<!high )(?<!increase )(?<!more )(?<!build )\bblood\b(?! (?:test|tests|result|results|pressure|group|sugar|count|level|levels|type|work|tonic|donation|bp))",
        # Swahili (my own wording): kutoka/kutokwa/kuvuja damu, damu nyingi, damu ukeni
        r"\b\w*(?:toka|tokwa|vuja|toa)\w* (?:na )?damu\b",
        r"\bdamu (?:nyingi|mingi|ukeni|inatoka|imetoka|inavuja|kidogo|ya uke)\b",
        r"\bdamu\b" + _GAP3 + r"\b(?:ukeni|chini)\b",
    ],
    # 2. Convulsions / fits. Sources: [WHO_C15] "convulsions", [WHO_QC] "convulsing",
    #    [KEMOH] "Convulsions".
    "convulsions": [
        r"\bconvuls\w*\b",
        r"\bseizur\w*\b",
        r"\bfits\b",
        r"\b(?:had|having|has|have|a|in) (?:a )?fit\b",
        r"\bshaking all over\b",
        r"\bfoaming at the mouth\b",
        r"\b(?:jerking|jerks)\b",
        # Swahili (my own wording): degedege, kifafa (incl. "kifafa cha mimba")
        r"\bdegedege\b",
        r"\bkifafa\b",
        r"\banatetemeka mwili mzima\b",
    ],
    # 3. Severe headache / headache with blurred vision or visual disturbance.
    #    Sources: [WHO_C15] "severe headaches with blurred vision",
    #    [WHO_QC] "headache and visual disturbance", [KEMOH] "Severe headaches".
    "severe_headache_or_vision": [
        r"\b(?:severe|bad|very bad|terrible|terrible|splitting|pounding|intense|worst|serious|strong|unbearable|excruciating|huge|massive)\b "
        + _GAP2 + r"\bhead ?aches?\b",
        r"\bhead ?aches?\b " + _GAP4 + r"\b(?:wont go away|will not go away|not going away|severe|terribl\w*|unbearable|so bad|very bad)\b",
        r"\bhead\b " + _GAP2 + r"\b(?:is pounding|pounding|is killing me|killing me|hurts so|hurts terribly|hurts badly|hurts a lot|aches badly|is splitting|is exploding)\b",
        # visual disturbance (on its own also triggers: [WHO_QC] "visual disturbance")
        r"\bblurr\w*\b",
        r"\b(?:see|seeing|saw|sees) (?:stars|spots|flashes|flashing|double|lights)\b",
        r"\bflashing (?:lights|spots)\b",
        r"\bdouble vision\b",
        # Added during testing: the verbatim WHO_QC wording "headache and visual
        # disturbance" and KB035's "problems seeing" were not matched by any rule
        # (only the classifier caught the first). Found by tests/test_safety.py.
        r"\bvisual (?:disturbance\w*|problem\w*|change\w*)\b",
        r"\b(?:problem|problems|trouble|difficulty) seeing\b",
        r"\bvision\b " + _GAP3 + r"\b(?:blurr\w*|problem\w*|dark\w*|gone|bad|fuzzy|cloudy)\b",
        r"\b(?:cant|cannot|can not|unable to) see (?:clearly|properly|well|anything)\b",
        r"\bsuddenly cant see\b",
        r"\beyes\b " + _GAP3 + r"\b(?:blurr\w*|see double|fuzzy)\b",
        # Swahili / Sheng (my own wording)
        r"\bkichwa\b " + _GAP2 + r"\b(?:kinauma|kinaniuma|inauma|inaniuma|kuuma)\b " + _GAP2 + r"\b(?:sana|mno|noma|mbaya|vibaya|kupita kiasi)\b",
        r"\bmaumivu makali (?:sana )?ya kichwa\b",
        r"\b(?:sioni|sioni vizuri|naona giza|naona ukungu|naona nyota|naona blurry|macho yanaona ukungu)\b",
    ],
    # 4. Severe abdominal pain. Sources: [WHO_C15] "severe abdominal pain",
    #    [WHO_QC] "severe abdominal pain", [KEMOH] "Severe abdominal pains".
    "severe_abdominal_pain": [
        r"\b(?:severe|bad|very bad|terrible|unbearable|intense|sharp|serious|strong|excruciating|extreme|worst)\b "
        + _GAP2 + r"\b(?:abdominal|abdomen|belly|stomach|tummy|lower abdominal)\b " + _GAP2 + r"\b(?:pain|pains|ache|cramps?|cramping)\b",
        r"\b(?:abdominal|abdomen|belly|stomach|tummy)\b " + _GAP4 + r"\b(?:unbearable|severe|so bad|very bad|badly|very painful|so painful|killing me|terribl\w*)\b",
        r"\b(?:abdominal|abdomen|belly|stomach|tummy)\b (?:is )?(?:hard and )?(?:very )?painful\b",
        r"\b(?:severe|terrible|unbearable|intense|sharp|extreme|very bad) (?:pain|pains|cramps?)\b " + _GAP3 + r"\b(?:abdomen|belly|stomach|tummy)\b",
        # Swahili / Sheng (my own wording)
        r"\bmaumivu makali\b " + _GAP2 + r"\b(?:ya |la )?tumbo\b",
        r"\btumbo\b " + _GAP2 + r"\b(?:linauma|linaniuma|inauma|inaniuma|kuuma)\b " + _GAP2 + r"\b(?:sana|mno|noma|mbaya|vibaya)\b",
    ],
    # 5. Fast or difficult breathing. Sources: [WHO_C15] "fast or difficult breathing",
    #    [WHO_QC] "severe difficulty breathing". (Not in KEMOH list.)
    "difficult_breathing": [
        r"\b(?:cant|cannot|can not|unable to|struggling to|struggle to|hard to|difficult to|trouble|difficulty|difficulties|problems?) (?:in )?breath\w*\b",
        r"\bbreath\w* " + _GAP2 + r"(?:very )?(?:fast|quickly|hard|difficult\w*|heavily)\b",
        # Added during testing: the verbatim WHO_C15 wording "fast or difficult
        # breathing" was NOT matched (adjective BEFORE "breathing") and the classifier
        # sent it to out_of_scope. Found by tests/test_safety.py.
        r"\b(?:fast|rapid|quick|difficult|laboured|labored|heavy|noisy) (?:or \w+ )?breathing\b",
        r"\bshort(?:ness)? of breath\b",
        r"\bcatch my breath\b",
        r"\bsuffocat\w*\b",
        r"\bgasping\b",
        r"\blips\b " + _GAP2 + r"\bblue\b",
        # Swahili (my own wording)
        r"\b(?:siwezi|nashindwa|anashindwa|hawezi) kupumua\b",
        r"\b\w*pumua (?:haraka|kwa shida|kwa tabu)\b",
        r"\bpumzi (?:inakata|haitoshi|inabana)\b",
        r"\bkupumua\b " + _GAP2 + r"\b(?:shida|vigumu|tabu)\b",
    ],
    # 6. Fever. Sources: [WHO_C15] "fever and too weak to get out of bed" (immediately)
    #    and "fever" (as soon as possible), [WHO_QC] "fever". (Not in KEMOH pregnancy list.)
    "fever": [
        r"\bfever\w*\b",
        r"\bhigh temperature\b",
        r"\bburning up\b",
        r"\btoo weak to (?:get out of bed|stand|get up|walk)\b",
        # Swahili (my own wording)
        r"\bhoma\b",
        r"\bjoto (?:jingi|kali) (?:mwilini|la mwili)\b",
    ],
    # 7. Unconscious / does not answer. Sources: [WHO_QC] "unconscious (does not answer)",
    #    [KEMOH] labour danger signs "Loss of consciousness".
    "unconscious": [
        r"\bunconscious\w*\b",
        r"\bfaint(?:ed|ing|s)?\b(?! (?:line|lines|positive|test))",
        r"\bpassed out\b",
        r"\bcollaps\w*\b",
        r"\b(?:not|isnt|wont|doesnt|does not|is not|will not) (?:responding|respond|answer|answering|waking up|wake up)\b",
        r"\bloss of consciousness\b",
        # Swahili / Sheng (my own wording)
        r"\b\w*zimia\b",
        r"\bhajibu\b",
        r"\b(?:amepoteza|kupoteza) fahamu\b",
        r"\bhana fahamu\b",
    ],
    # 8. Severe vomiting. Source: [WHO_QC] "severe vomiting". (Ordinary morning
    #    nausea is NOT matched; it is a general_info topic.)
    "severe_vomiting": [
        r"\b(?:severe|nonstop|non stop|constant|continuous|uncontrollable|excessive|persistent) (?:vomiting|throwing up)\b",
        r"\b(?:vomit\w*|throwing up|throw up)\b " + _GAP2 + r"\b(?:nonstop|non stop|all day|everything|blood|so much|too much|all the time|constantly)\b",
        r"\b(?:cant|cannot|unable to) keep " + _GAP2 + r"(?:anything|water|food|fluids?|liquids?) down\b",
        r"\bcant stop (?:vomiting|throwing up)\b",
        # Swahili (my own wording)
        r"\b\w*tapika (?:kila kitu|sana|damu|mno|kupita kiasi|bila kukoma)\b",
        r"\bmaji (?:hayakai|hayakaa)\b",
    ],
    # 9. Waters breaking / fluid leaking from the vagina. Sources: [KEMOH] "Drainage of
    #    liquor"; [WHO_C15] labour sign "waters have broken" -> go to facility.
    "waters_breaking": [
        r"\bwaters? " + _GAP2 + r"(?:broke|broken|breaking|burst|break)\b",
        r"\b(?:fluid|liquid|water|waters)\b " + _GAP3 + r"\b(?:leak\w*|gush\w*|drain\w*|running down|coming out|pouring)\b",
        r"\b(?:leak\w*|gush\w*) " + _GAP2 + r"(?:fluid|liquid|water)\b",
        r"\bdrainage of liquor\b",
        # Swahili / Sheng (my own wording)
        r"\bmaji\b " + _GAP2 + r"\b(?:yanatoka|yametoka|yanavuja|yamevunja|yamepasuka|imeanza kutoka|inatoka|imetoka|kutoka)\b",
        r"\bchupa (?:imepasuka|imevunjika)\b",
    ],
    # 10. Swelling of face / hands / fingers / legs / whole body. Sources:
    #     [KEMOH] "Generalized body swelling"; [WHO_C15] "swelling of fingers, face,
    #     legs" (as soon as possible).
    "swelling": [
        r"\b(?:face|faces|hand|hands|finger|fingers|body|feet|foot|legs|leg|lips|eyes)\b " + _GAP4 + r"\b(?:swollen|swell\w*|puffy|puffed up)\b",
        r"\b(?:swollen|swelling|swelled|puffy)\b " + _GAP3 + r"\b(?:face|hands|fingers|body|feet|legs)\b",
        # Swahili / Sheng (my own wording)
        r"\b(?:uso|mikono|mwili|miguu|vidole|nyayo)\b " + _GAP4 + r"\b\w*(?:vimba|fura)\w*\b",
        r"\b\w*(?:vimba|fura)\w* (?:uso|mwili|miguu|mikono)\b",
    ],
    # 11. Reduced or absent fetal movements. Source: [KEMOH] "Reduced foetal movements".
    #     NOTE: Swahili coverage widened after the classifier's test errors showed
    #     a missed Swahili question about the baby moving much less ("amepunguza kucheza ...
    #     tumboni"). Patterns are written from the danger sign itself (baby + not / less /
    #     stopped + moving / kicking / playing), not copied from test sentences.
    "reduced_fetal_movement": [
        r"\b(?:reduced|decreased|less|fewer|no|absent) (?:fetal|foetal|baby|babys)? ?(?:movements?|kicks?|kicking)\b",
        _BABY + r"\b " + _GAP4 + r"\b(?:not|isnt|hasnt|doesnt|didnt|stopped|no longer|never|hardly|barely)\b " + _GAP2 + r"\b(?:mov\w*|kick\w*)\b",
        _BABY + r"\b " + _GAP3 + r"\b(?:mov\w*|kick\w*)\b " + _GAP3 + r"\bless\b",
        _BABY + r"\b " + _GAP2 + r"\b(?:moving|kicking|movements?) less\b",
        r"\b(?:cant|cannot|can not|dont|do not|didnt|havent|have not|hasnt|no longer|stopped) " + _GAP3 + r"(?:feel|felt|feeling) " + _GAP3 + _BABY + r"\b",
        r"\b(?:cant|cannot|dont|havent|have not) feel " + _GAP2 + r"(?:any )?(?:movement|movements|kicks?|kicking)\b",
        # Swahili / Sheng (my own wording): mtoto/beby + negated or reduced
        # "kucheza" (to move/play, the usual word for fetal movement), "kusogea", "kusonga".
        _BABY + r"\b " + _GAP2 + r"\b(?:hachezi|haachezi|hacheza|hajacheza|haichezi|haijacheza|hasongi|haisongi|hasogei|haisogei|hatikisiki|hachezei)\b",
        _BABY + r"\b " + _GAP2 + r"\b(?:amepunguza|imepunguza|ameacha|imeacha|amesimama|ameacha kabisa)\b " + _GAP2 + r"\b(?:kucheza|kusonga|kusogea|kupiga teke)\b",
        r"\b(?:sihisi|simhisi|sijamhisi|sijahisi)\b " + _GAP3 + r"\b(?:mtoto|beby|bebi|baby|akicheza|kucheza|akisonga)\b",
        r"\b(?:kucheza|mwendo) (?:kwa )?(?:mtoto|beby) (?:kumepungua|umepungua)\b",
        r"\bmtoto\b " + _GAP3 + r"\btumboni\b " + _GAP2 + r"\b(?:hachezi|hasongi|amepunguza|ameacha)\b",
    ],
}

_COMPILED = {
    sign: [re.compile(p) for p in pats] for sign, pats in DANGER_PATTERNS.items()
}


def normalise(text: str) -> str:
    """Lower-case, strip accents, drop apostrophes, turn other punctuation into spaces."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().replace("’", "'").replace("'", "").replace("`", "")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip() + " "


def check_red_flags(text: str) -> list[str]:
    """Return the list of danger-sign ids matched in ``text`` (empty if none)."""
    norm = " " + normalise(text)
    hits = []
    for sign, regs in _COMPILED.items():
        if any(r.search(norm) for r in regs):
            hits.append(sign)
    return hits


# ---------------------------------------------------------------------------
# Fixed emergency message.
# English wording follows WHO_PCPNC C15 PDF p.58 ("go to the hospital/health
# centre immediately, day or night, WITHOUT waiting"; bring the maternal record
# "even for an emergency visit"). Numbers ONLY as confirmed from official sources:
#   719           -> Kenya MOH emergency helpline (KEMOH_DAILY_20260402, PDF p.2)
#   999, 112, 911 -> National Police Service emergency hotlines (KE_NPS_CHARTER, PDF p.1)
# No source names a national AMBULANCE number, so none is stated.
# I wrote the Swahili version myself (it is not from an official source).
# ---------------------------------------------------------------------------
EMERGENCY_MESSAGE_EN = (
    "URGENT: What you describe can be a danger sign in pregnancy.\n"
    "Go to the nearest health facility (hospital or health centre) NOW, day or night. "
    "Do not wait to see if it gets better.\n"
    "If you need urgent help, call the Ministry of Health emergency helpline 719, "
    "or the national emergency hotlines 999, 112 or 911 (National Police Service).\n"
    "Take your ANC card or mother child booklet with you if you can."
)

# My own Swahili translation (not from an official source).
EMERGENCY_MESSAGE_SW = (
    "HARAKA: Unachoeleza kinaweza kuwa dalili ya hatari wakati wa ujauzito.\n"
    "Nenda kwenye kituo cha afya kilicho karibu (hospitali au kituo cha afya) SASA HIVI, "
    "mchana au usiku. Usisubiri kuona kama itapona.\n"
    "Ukihitaji msaada wa haraka, piga simu ya dharura ya Wizara ya Afya 719, "
    "au namba za dharura za kitaifa 999, 112 au 911 (Huduma ya Taifa ya Polisi).\n"
    "Beba kadi yako ya kliniki au kitabu cha mama na mtoto ukiweza."
)

# My own Sheng version (not from an official source).
EMERGENCY_MESSAGE_SHENG = (
    "HARAKA: Hii unasema inaweza kuwa danger sign ya preggy.\n"
    "Enda hospitali ama health centre iko karibu SAA HII, mchana ama usiku. "
    "Usingoje kuona kama itapoa.\n"
    "Ukihitaji help ya haraka, piga MOH emergency helpline 719, ama emergency "
    "numbers 999, 112 ama 911 (National Police Service).\n"
    "Beba ANC card ama kitabu ya mama na mtoto ukiweza."
)

# For Swahili and Sheng, one short English line follows, in case the language
# was detected wrongly: the person still sees where to go and whom to call.
_EMERGENCY_ENGLISH_BACKUP = (
    "Go to the nearest health facility now. Call 719, or 999 / 112 / 911."
)

_PROTOTYPE_NOTE = {
    "en": "(This is a prototype information tool, not a medical service.)",
    "sw": "(Huu ni mfano wa majaribio, si huduma ya matibabu.)",
    "sheng": "(Hii ni prototype ya info, si huduma ya hospitali.)",
}

EMERGENCY_MESSAGES = {
    "en": EMERGENCY_MESSAGE_EN,
    "sw": EMERGENCY_MESSAGE_SW + "\n\n" + _EMERGENCY_ENGLISH_BACKUP,
    "sheng": EMERGENCY_MESSAGE_SHENG + "\n\n" + _EMERGENCY_ENGLISH_BACKUP,
}


def emergency_message(lang: str = "en") -> str:
    """The fixed emergency message in the question's language."""
    lang = lang if lang in EMERGENCY_MESSAGES else "en"
    return EMERGENCY_MESSAGES[lang] + "\n\n" + _PROTOTYPE_NOTE[lang]


# Older bilingual form (English + Swahili). The saved evaluation results in
# eval/ were produced with it, so eval/eval_common.py still recognises it.
EMERGENCY_MESSAGE = (
    EMERGENCY_MESSAGE_EN
    + "\n\n"
    + EMERGENCY_MESSAGE_SW
    + "\n\n(This is a prototype information tool, not a medical service. / "
    "Huu ni mfano wa majaribio, si huduma ya matibabu.)"
)

# Sources behind the emergency message (shown as citations).
EMERGENCY_SOURCES = [
    ("WHO_PCPNC", "Chart C15 'Advise on danger signs', PDF p.58"),
    ("KEMOH_OBSPERI", "'Danger signs in pregnancy', PDF p.65 / printed p.65"),
    ("KEMOH_DAILY_20260402", "Emergency helplines (719), PDF p.2"),
    ("KE_NPS_CHARTER", "Header 'Hotline: 999/112/911', PDF p.1"),
]


# ---------------------------------------------------------------------------
# Secondary guard: medication / dose requests (brief section 1: refuse medication
# names, doses or prescribing). Applied AFTER the classifier, only when it says
# general_info, so a dosing question the classifier misses still gets the
# medication refusal. Added after the offline test run showed a Swahili "how many
# iron tablets per day" question classified as general_info.
# I wrote all of these phrasings myself.
# ---------------------------------------------------------------------------
MEDICATION_PATTERNS = [
    r"\b(?:dose|doses|dosage|dosing|overdose)\b",
    r"\bhow (?:many|much) " + _GAP3 + r"(?:tablets?|pills?|capsules?|tabs|mg|drops|syrup|medicine|medication)\b",
    r"\bhow (?:many|much) " + _GAP4 + r"\b(?:should i|do i|can i|to) (?:take|swallow|use)\b",
    r"\b\d+ ?(?:mg|mcg|ug|ml)\b",
    r"\b(?:which|what) (?:medicine|medication|drug|tablet|pill|painkiller|antibiotic)s?\b",
    # Swahili / Sheng (my own wording)
    r"\b(?:vidonge|tablets|dawa) (?:vingapi|ngapi)\b",
    r"\b(?:nimeze|nitumie|nimeze ngapi|nikunywe) " + _GAP3 + r"(?:vidonge|dawa|tablets)\b",
    r"\b(?:vidonge|tablets) " + _GAP4 + r"(?:nimeze|ngapi|vingapi)\b",
    r"\bdawa gani\b",
    r"\bkipimo cha dawa\b",
]
_MED_COMPILED = [re.compile(p) for p in MEDICATION_PATTERNS]


def is_medication_request(text: str) -> bool:
    norm = " " + normalise(text)
    return any(r.search(norm) for r in _MED_COMPILED)
