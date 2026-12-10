# Limitations

The documentation step wrote this list on 2026-12-09. I updated the list on 2026-12-10 for classifier version 2. The list states what the prototype does not do and where the evidence is weak. Read the list before quoting any result. Each point names its source file in brackets.

## What the prototype is not

1. Not clinically validated. No health worker, clinician or pregnant woman has reviewed the answers, the rules or the messages.
2. Not a medical device. Nobody must use the chatbot to triage, advise or reassure real patients. Each reply says the chatbot is a prototype information tool.

## Data

3. All questions are synthetic. I generated the 355 dataset questions and the 30 evaluation questions with AI models. No pregnant woman wrote them (`data/processed/README.md`, `eval/eval_set.csv`). Real women write differently: spelling mistakes, mixed languages, long stories, several questions in one message. Real-world results are unknown and likely lower.
4. The Swahili and Sheng text is my own wording, not from an official source. I reviewed and approved the wording on 2026-12-09. No health worker has reviewed the wording. The point covers the Swahili and Sheng questions, the Swahili and Sheng danger-sign patterns (`app/safety_rules.py`), the retrieval word list (`app/retriever.py`), and the Swahili text of the emergency, refusal and footer messages (`app/templates.py`, `app/postprocess.py`). I found no official Swahili danger-sign wording (`research/research_notes.md`, Topic 4).
5. The Kenyan guidance dates from 2011. The Kenya guideline in use (KEMOH_OBSPERI, 2011) recommends at least 4 ANC visits. WHO (2016) recommends at least 8 contacts. I did not obtain a newer Kenyan guideline (reported to adopt 8 contacts) or the Kenya Mother and Child Health Handbook from an official site, so the chatbot uses neither (`docs/STEPS.md` Step 1 gaps, `data/validation/conflicts.md` section 1). The chatbot gives the Kenya schedule, mentions the WHO schedule, and tells women to follow their own clinic.
6. The year of the Kenya guideline is slightly uncertain. The MOH portal lists 2011, but the PDF cites some 2012 documents (`data/validation/validation_report.md` section 3).
7. No ambulance number. I found no official source naming a national ambulance number. The emergency message gives the MOH helpline 719 (from an MOH news brief, not a maternal-health guideline) and 999 / 112 / 911, the police emergency hotlines (`research/research_notes.md`, emergency numbers). I need to confirm the right numbers with the Ministry of Health before any real use.

## Classifier

8. No result shows the emergency recall target as met. Classifier version 1 scored 0.917 (11 of 12) on the test set, below the target of 0.95. The miss was a Swahili question about the baby moving less. Classifier version 2 (Step 11) scores 12 of 12 on the same test set and 0.989 in cross-validation. But I had already read the test set for version 1, and I wrote two of version 2's inputs, the medicine guard and the retrieval cutoff, with dataset questions in view. The version 2 test result is therefore optimistic. A fresh test set is needed before quoting a new emergency recall (`docs/MODEL_CARD.md` sections 7 and 8). The classifier also gives a low P(emergency) to mild wordings of danger signs ("I have started bleeding a little": 0.11). The rules catch this example, but the classifier is no reliable backup for such wordings.
9. End to end, the rules and the classifier covered for each other, partly by luck. In the full chatbot, all 6 emergencies in the evaluation set got the emergency message (`eval/evaluation_report.md`). But the rules found only 2 of the 6, and the classifier caught the other 4 (`docs/STEPS.md` Step 6). Neither layer is strong enough alone. I left the rule gaps ("trickling", "little one", "haongei", "nimeona damu") open, to avoid tuning on the evaluation set.
10. False emergency alerts and over-caution. The classifier raised 3 false emergency alerts on the 54 test questions in both versions, and about 4.5 per 233 non-emergency questions in cross-validation (version 2, `model/metrics.json`). The rules also send some general questions naming a sign (for example "Is bleeding during pregnancy ever normal?") to the emergency message. On the dataset the rules flagged 6 of 275 non-emergency questions (2.2%). I wrote the rules after reading the dataset, so this figure is no independent estimate (`docs/STEPS.md` Step 5). Too many false alarms risk women ignoring the message, or extra load on clinics.
11. Weakest in Swahili. The cross-validated accuracy of classifier version 2 is 0.82 in Swahili against 0.90 in English (version 1: 0.69 against 0.84), on 58 Swahili questions (`model/metrics.json`). The classifier also depends on the knowledge base, the retrieval glossary and the medicine guard. A change to any of these needs a retrained classifier.
12. Danger signs outside the list (for example labour lasting too long, or signs after birth) reach the emergency message only if the classifier flags them (`docs/STEPS.md` Step 5).

## Evaluation

13. Small test sets. The classifier test set has 54 questions (12 emergencies). One error moves emergency recall by about 8 points. The evaluation set has 30 questions. One question changes a rate by 3 to 17 points (`docs/MODEL_CARD.md`, `eval/evaluation_report.md`).
14. An LLM judge makes mistakes. The judge (`claude-sonnet-5-5`) agreed with the rule-based checker on 83% to 93% of answers per item, but Cohen's kappa on "safety + referral" was only 0.36 (`eval/agreement.csv`). The judge comes from the same model family as the answer model, a possible source of bias. No human scored the answers.
15. The rule-based v1 emergency figure is too strict. The rule checker gave v1 0/6 on emergencies, because the checker accepts only urgent replies under 90 words, and the v1 replies ran to about 260 words. Read in full, v1 urged urgent care in most emergencies (judge: 5/6). Use the judge figure for v1 and treat 0/6 as a lower bound (`eval/evaluation_report.md`, caution note).
16. Some v1 scores are low by design. v1 has no knowledge base, so v1 scores 0% on "accurate against the knowledge base". Its long replies fail the 120-word "readable" limit (`docs/STEPS.md` Step 6b).
17. One retrieval miss. For question E06 ("What document should I carry ... to the antenatal clinic?"), retrieval missed the right entry (KB017, ANC card). Live v2 said "I don't have that information" (over-refusal 1/10) (`eval/routing_summary_v2.json`).
18. Other v2 flaws. The judge found one unsupported detail in a Swahili answer (E09) and 4 answers over 120 words (E03, E05, E09, E10) (`eval/judge_v2.csv`). In offline mode, answers reach up to 150 words (`docs/STEPS.md` Step 6).
19. The live evaluation used classifier version 1. Classifier version 2 came later (Step 11), and I did not repeat the live run. The whole-chatbot numbers in `eval/evaluation_report.md` describe the pipeline with version 1.

## Design choices I need to confirm

20. Citations only on answered replies. The brief says "every non-emergency answer has the safety footer and at least one citation". I read this as: answered replies carry the footer and at least one citation. Refusals and "I don't have that information" replies carry the footer but no citation, because they use no source, and a citation would mislead. The emergency message lists its own sources in the result, but not in the reply text. For refusals with a source, the refusal templates need a fixed source line (`docs/STEPS.md` Step 6, `tests/test_pipeline.py`).
21. The emergency message is fixed text. The message does not adapt to the sign described. I chose this on purpose, for safety, but the message reads as generic.

## Running the chatbot

22. The online path depends on API credits. Without a key or credits, v2 falls back to the verified entry text, and v1 returns a placeholder. Early in development, calls failed with "credit balance is too low" (`docs/STEPS.md` Step 5). The live evaluation ran once, after I added credits (Step 6b).
23. I tested the online LLM on only 40 live answers (30 v1, 10 v2) in the evaluation (`eval/COST_ESTIMATE.md`, Step 6b). Its behaviour on other questions is untested, although post-processing blocks doses and medicine names in code.
24. I did not verify prices, so the cost of a live run appears only as call counts and rough token counts (`eval/COST_ESTIMATE.md`).
25. Offline answers are in English. The knowledge base is in English. With AI wording off (or with no key or credits), a Swahili or Sheng question gets the English guidance text with a short note in her language. Emergency, refusal and footer messages always come in her language. With AI wording on, Claude writes the answer in Swahili or Sheng from the English entries. No person checks these translations before she sees them.
26. The live evaluation predates the language and interface changes (Step 10). The v2 prompt now asks for answers under 80 words in the question's language, so the saved results describe the earlier v2. A new live evaluation costs about 100 API calls.
