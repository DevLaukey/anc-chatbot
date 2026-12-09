"""Fixed refusal / referral messages, in English, Swahili and Sheng.

Used when the triage classifier says diagnosis_request, medication_dosing or
out_of_scope (brief section 1: refuse and refer to a health worker), and when
the classifier cannot run (fail safe: refuse and refer, never guess).

The chatbot answers in the language of the question (app/language.py), so
each message has three versions. I wrote the English in plain language from
the brief's scope rules, and the Swahili and Sheng versions myself (they are
not from an official source).
"""

from __future__ import annotations

REFUSALS: dict[str, dict[str, str]] = {
    "diagnosis_request": {
        "en": (
            "I'm sorry, I can't tell you what is causing a symptom, and I can't read "
            "test results, scans or blood pressure values. Only a health worker who "
            "examines you can do that. Please talk to your health worker or visit "
            "your nearest health facility."
        ),
        "sw": (
            "Samahani, siwezi kukuambia chanzo cha dalili, wala kusoma majibu ya "
            "vipimo au scan. Tafadhali ongea na mhudumu wa afya au tembelea kituo "
            "cha afya kilicho karibu."
        ),
        "sheng": (
            "Pole, siwezi kukuambia kitu inasababisha hiyo dalili, na siwezi soma "
            "results za tests, scan ama BP. Ni health worker akikucheki ndio anaweza. "
            "Ongea na health worker ama enda clinic iko karibu."
        ),
    },
    "medication_dosing": {
        "en": (
            "I'm sorry, I can't recommend medicines, tablets or doses. Your health "
            "worker or a qualified pharmacist can tell you what is safe for you and "
            "your baby. Please don't start, stop or change any medicine without "
            "asking them."
        ),
        "sw": (
            "Samahani, siwezi kupendekeza dawa, vidonge wala kipimo cha dawa. "
            "Tafadhali muulize mhudumu wa afya kabla ya kutumia dawa yoyote."
        ),
        "sheng": (
            "Pole, siwezi kukuambia dawa ama dose ya kumeza. Uliza health worker "
            "ama pharmacist kabla ya kuanza, kuacha ama kubadilisha dawa yoyote."
        ),
    },
    "out_of_scope": {
        "en": (
            "I'm sorry, I can only help with four pregnancy topics: nausea and "
            "vomiting, antenatal clinic visits, nutrition and supplements in "
            "pregnancy, and danger signs. For other questions, please ask your "
            "health worker."
        ),
        "sw": (
            "Samahani, ninaweza kusaidia tu kuhusu kichefuchefu na kutapika, ziara "
            "za kliniki ya ujauzito, lishe wakati wa ujauzito, na dalili za hatari. "
            "Kwa maswali mengine, tafadhali muulize mhudumu wa afya."
        ),
        "sheng": (
            "Pole, naweza kusaidia tu na mambo nne za preggy: kichefuchefu na "
            "kutapika, visits za clinic, chakula na supplements, na danger signs. "
            "Kwa maswali zingine, uliza health worker."
        ),
    },
    # Fail-safe: the classifier could not be loaded or raised an error.
    "classifier_error": {
        "en": (
            "I'm sorry, I can't answer this right now. Please ask your health "
            "worker. If you have a danger sign such as bleeding, fits, severe "
            "headache or blurred vision, severe belly pain, fever, difficulty "
            "breathing, water leaking or the baby moving less, go to the nearest "
            "health facility now."
        ),
        "sw": (
            "Samahani, siwezi kujibu sasa hivi. Tafadhali muulize mhudumu wa afya. "
            "Ukiwa na dalili ya hatari, nenda kituo cha afya kilicho karibu sasa hivi."
        ),
        "sheng": (
            "Pole, siwezi kujibu saa hii. Uliza health worker. Ukiona danger sign "
            "kama damu, kifafa, kichwa kuuma noma, homa ama beby kupunguza kucheza, "
            "enda hospitali iko karibu saa hii."
        ),
    },
}

# Exact sentence the v2 system prompt tells the LLM to use when the retrieved
# entries do not cover the question (brief, chatbot task 4). The LLM always
# uses this English sentence as a signal; the pipeline then shows NO_INFO in
# the question's language.
NO_INFO_SENTENCE = "I don't have that information, please ask your health worker"

NO_INFO: dict[str, str] = {
    "en": NO_INFO_SENTENCE + ".",
    "sw": "Sina taarifa hiyo, tafadhali muulize mhudumu wako wa afya.",
    "sheng": "Sina info hiyo, tafadhali uliza health worker wako.",
}

# When the API is off, answers come straight from the (English) knowledge base.
OFFLINE_ENGLISH_NOTE: dict[str, str] = {
    "en": "",
    "sw": "(Jibu hili liko kwa Kiingereza kwa sababu programu haiko mtandaoni sasa.)",
    "sheng": "(Hii jibu iko kwa English juu app haiko online saa hii.)",
}


def refusal(label: str, lang: str = "en") -> str:
    return REFUSALS[label].get(lang, REFUSALS[label]["en"])


def no_info(lang: str = "en") -> str:
    return NO_INFO.get(lang, NO_INFO["en"])


# Older bilingual (English + Swahili) forms. The saved evaluation results in
# eval/ were produced with these, so eval/eval_common.py still recognises them.
REFUSAL_TEMPLATES: dict[str, str] = {k: v["en"] + "\n" + v["sw"] for k, v in REFUSALS.items()}
NO_INFO_MESSAGE = NO_INFO["en"] + "\n" + NO_INFO["sw"]
