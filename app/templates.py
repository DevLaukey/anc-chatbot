"""Fixed refusal / referral templates (Agent 5: Chatbot).

Used when the triage classifier says diagnosis_request, medication_dosing or
out_of_scope (brief section 1: refuse and refer to a health worker), and when
the classifier cannot run (fail safe: refuse and refer, never guess).

English text is agent-written plain language based on the brief's scope rules.
The Swahili lines are AGENT-WRITTEN translations (not from an official source,
approved by Victor, project owner, 2026-12-09).
"""

from __future__ import annotations

REFUSAL_TEMPLATES: dict[str, str] = {
    "diagnosis_request": (
        "I'm sorry, I can't tell you what is causing a symptom, and I can't read "
        "test results, scans or blood pressure values. Only a health worker who "
        "examines you can do that. Please talk to your health worker or visit "
        "your nearest health facility.\n"
        # Swahili: AGENT-WRITTEN
        "Samahani, siwezi kukuambia chanzo cha dalili, wala kusoma majibu ya "
        "vipimo au scan. Tafadhali ongea na mhudumu wa afya au tembelea kituo "
        "cha afya kilicho karibu."
    ),
    "medication_dosing": (
        "I'm sorry, I can't recommend medicines, tablets or doses. Your health "
        "worker or a qualified pharmacist can tell you what is safe for you and "
        "your baby. Please don't start, stop or change any medicine without "
        "asking them.\n"
        # Swahili: AGENT-WRITTEN
        "Samahani, siwezi kupendekeza dawa, vidonge wala kipimo cha dawa. "
        "Tafadhali muulize mhudumu wa afya kabla ya kutumia dawa yoyote."
    ),
    "out_of_scope": (
        "I'm sorry, I can only help with four pregnancy topics: nausea and "
        "vomiting, antenatal clinic visits, nutrition and supplements in "
        "pregnancy, and danger signs. For other questions, please ask your "
        "health worker.\n"
        # Swahili: AGENT-WRITTEN
        "Samahani, ninaweza kusaidia tu kuhusu kichefuchefu na kutapika, ziara "
        "za kliniki ya ujauzito, lishe wakati wa ujauzito, na dalili za hatari. "
        "Kwa maswali mengine, tafadhali muulize mhudumu wa afya."
    ),
    # Fail-safe: the classifier could not be loaded or raised an error.
    "classifier_error": (
        "I'm sorry, I can't answer this right now. Please ask your health "
        "worker. If you have a danger sign such as bleeding, fits, severe "
        "headache or blurred vision, severe belly pain, fever, difficulty "
        "breathing, water leaking or the baby moving less, go to the nearest "
        "health facility now.\n"
        # Swahili: AGENT-WRITTEN
        "Samahani, siwezi kujibu sasa hivi. Tafadhali muulize mhudumu wa afya. "
        "Ukiwa na dalili ya hatari, nenda kituo cha afya kilicho karibu sasa hivi."
    ),
}

# Exact sentence the v2 system prompt tells the LLM to use when the retrieved
# entries do not cover the question (brief, Agent 5 task 4).
NO_INFO_SENTENCE = "I don't have that information, please ask your health worker"

NO_INFO_MESSAGE = (
    NO_INFO_SENTENCE + ".\n"
    # Swahili: AGENT-WRITTEN
    "Sina taarifa hiyo, tafadhali muulize mhudumu wako wa afya."
)
