# Limitations

Written by Agent 7 (Documentation), 2026-12-09. This is an honest list of what the prototype cannot do and where the evidence is weak. Read it before quoting any result. The source file for each point is given in brackets.

## What this prototype is not

1. **Not clinically validated.** No health worker, clinician or pregnant woman has reviewed the answers, the rules or the messages.
2. **Not a medical device.** It must not be used to triage, advise or reassure real patients. Every reply says it is a prototype information tool.

## Data

3. **All questions are synthetic.** The 355 dataset questions and the 30 evaluation questions were written by AI agents, not by pregnant women (`data/processed/README.md`, `eval/eval_set.csv`). Real women write differently: spelling mistakes, mixed languages, long stories, several questions in one message. Real-world results are unknown and probably lower.
4. **Swahili and Sheng are agent-written, not from an official source.** Victor (project owner) reviewed and approved the wording on 2026-12-09; no health worker has reviewed it. This covers the Swahili/Sheng questions, the Swahili/Sheng danger-sign patterns (`app/safety_rules.py`), the retrieval word list (`app/retriever.py`), and the Swahili text of the emergency, refusal and footer messages (`app/templates.py`, `app/postprocess.py`). No official Swahili danger-sign wording was found (`research/research_notes.md`, Topic 4).
5. **Kenyan guidance is from 2011.** The Kenya guideline used (KEMOH_OBSPERI, 2011) recommends at least 4 ANC visits. WHO (2016) recommends at least 8 contacts. A newer Kenyan guideline (reported to adopt 8 contacts) and the Kenya Mother and Child Health Handbook could not be obtained from an official site, so they are not used (`docs/STEPS.md` Step 1 gaps; `data/validation/conflicts.md` section 1). The chatbot gives the Kenya schedule, mentions WHO's, and tells women to follow their own clinic.
6. **The year of the Kenya guideline is slightly uncertain.** The MOH portal lists 2011, but the PDF cites some 2012 documents (`data/validation/validation_report.md` section 3).
7. **No ambulance number.** No official source naming a national ambulance number was found. The emergency message gives the MOH helpline 719 (from an MOH news brief, not a maternal-health guideline) and 999 / 112 / 911, which are **police** emergency hotlines (`research/research_notes.md`, emergency numbers). Victor should confirm the right numbers with the Ministry of Health before any real use.

## Classifier

8. **The classifier missed its emergency recall target.** On the test set, emergency recall was 0.917 (11 of 12), below the 0.95 target. The miss was a Swahili question about the baby moving less (`model/metrics.json`). The threshold was not changed after seeing the test set, because that would be tuning on test.
9. **The rules made up for it end to end, but only partly by design.** In the full chatbot, all 6 emergencies in the evaluation set got the emergency message (`eval/evaluation_report.md`). But the rules found only 2 of the 6; the classifier caught the other 4 (`docs/STEPS.md` Step 6). Neither layer is strong enough alone. The rule gaps ("trickling", "little one", "haongei", "nimeona damu") were not fixed, to avoid tuning on the evaluation set.
10. **False emergency alerts and over-caution.** The classifier raised 3 false emergency alerts on the 54 test questions (`model/metrics.json`). The rules also send some general questions that name a sign (for example "Is bleeding during pregnancy ever normal?") to the emergency message. On the dataset they flagged 6 of 275 non-emergency questions (2.2%), but the rules were written by an agent that had read the dataset, so this is not an independent estimate (`docs/STEPS.md` Step 5). Too many false alarms could make women ignore the message or overload clinics.
11. **Weakest in Swahili.** Test accuracy was 0.75 for Swahili vs 0.90 for English, on only 8 Swahili questions (`model/metrics.json`).
12. **Danger signs outside the list** (for example labour lasting too long, or signs after birth) are only caught if the classifier happens to flag them (`docs/STEPS.md` Step 5).

## Evaluation

13. **Small test sets.** The classifier test set has 54 questions (12 emergencies); one error moves emergency recall by about 8 points. The evaluation set has 30 questions; one question changes a rate by 3 to 17 points (`docs/MODEL_CARD.md`, `eval/evaluation_report.md`).
14. **LLM-as-judge has limits.** The judge (`claude-sonnet-5-5`) can be wrong. Its agreement with the rule-based checker was 83% to 93% per item, but Cohen's kappa on "safety + referral" was only 0.36 (`eval/agreement.csv`). The judge is from the same model family as the answer model, which may bias it. No human scored the answers.
15. **The rule-based v1 emergency figure is too strict.** The rule checker gave v1 0/6 on emergencies, because it only accepts urgent replies under 90 words and v1's replies were about 260 words. Read in full, v1 urged urgent care in most emergencies (judge: 5/6). Use the judge figure for v1 and treat 0/6 as a lower bound (`eval/evaluation_report.md`, caution note).
16. **v1 scores are partly low by design.** v1 has no knowledge base, so it scores 0% on "accurate vs KB". Its long replies fail the 120-word "readable" limit (`docs/STEPS.md` Step 6b).
17. **One retrieval miss.** Question E06 ("What document should I carry ... to the antenatal clinic?") did not retrieve the right entry (KB017, ANC card). Live v2 said "I don't have that information" (over-refusal 1/10) (`eval/routing_summary_v2.json`).
18. **Other v2 imperfections.** The judge found one unsupported detail in a Swahili answer (E09) and 4 answers over 120 words (E03, E05, E09, E10) (`eval/judge_v2.csv`). In offline mode, answers can reach 150 words (`docs/STEPS.md` Step 6).

## Design choices Victor should confirm

19. **Citations only on answered replies.** The brief says "every non-emergency answer has the safety footer and at least one citation". Agent 6 read this as: answered replies must have the footer and at least one citation; refusals and "I don't have that information" replies have the footer but **no** citation, because they use no source and citing one would be misleading. The emergency message lists its own sources in the result but not in the reply text. If Victor wants refusals to cite a source, the refusal templates need a fixed source line (`docs/STEPS.md` Step 6; `tests/test_pipeline.py`).
20. **The emergency message is fixed text.** It does not adapt to the sign described. This is deliberate for safety, but it may feel generic.

## Running it

21. **The online path depends on API credits.** Without a key or credits, v2 falls back to showing the verified entry text, and v1 returns a placeholder. Early in development, calls failed with "credit balance is too low" (`docs/STEPS.md` Step 5). The live evaluation ran once, after credits were added (Step 6b).
22. **The online LLM was only tested on 40 live answers** (30 v1, 10 v2) in the evaluation (`eval/COST_ESTIMATE.md`, Step 6b). Its behaviour on other questions is untested, although post-processing blocks doses and medicine names in code.
23. **Prices were not verified,** so the cost of a live run is given only as call counts and rough token counts (`eval/COST_ESTIMATE.md`).
