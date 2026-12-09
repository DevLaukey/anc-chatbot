# Model card: ANC triage classifier (draft)

Draft by Agent 4 (Model), 2026-12-09. Format follows "Model Cards for Model Reporting" (Mitchell et al., 2019). Agent 7 will polish it. Every number below comes from `model/metrics.json`, produced by `python model/train_classifier.py`.

## 1. Model details

- **What it does:** reads one question from a pregnant woman and puts it in one of five groups, which decide how the chatbot responds:
  - `general_info`: answer from the verified knowledge base;
  - `emergency`: skip normal answering, show the fixed urgent-care message;
  - `diagnosis_request`, `medication_dosing`, `out_of_scope`: refuse and refer to a health worker.
- **Type:** TF-IDF features (word 1-2 grams + character 2-4 grams within word boundaries, `char_wb`, joined with `FeatureUnion`, `sublinear_tf=True`) feeding a multinomial logistic regression (`C=10`, no class weights, lbfgs, `max_iter=5000`).
- **Emergency rule:** if P(emergency) >= **0.30**, the label is `emergency` whatever the top class is. Otherwise the class with the highest probability.
- **Library:** scikit-learn 1.8.0, Python 3.11. Random seed 42.
- **Files:** `model/train_classifier.py` (training), `model/triage_classifier.joblib` (saved model, threshold, labels, sklearn version, seed), `model/triage.py` (`classify(text)` interface used by the chatbot), `model/metrics.json`, `model/confusion_matrix.png`, `model/test_errors.csv`.
- **Developed by:** Agent 4 in a multi-agent prototype for a Gates Foundation AI Fellows assessment. Owner: Victor.
- **Licence / citation:** prototype only, not released.

## 2. Intended use

- A first routing step inside a prototype antenatal care information chatbot for Kenya, covering four topics: nausea and vomiting, the ANC contact schedule, nutrition and supplements, and danger signs.
- Its main job is safety routing: catch danger-sign messages and send them to the urgent-care message, and stop the chatbot from answering diagnosis, medicine or off-topic questions.
- Intended users: the chatbot software (not people directly), in a supervised demonstration.

## 3. Out-of-scope uses

- **Not a medical device** and not clinically validated. Must not be used to triage real patients or to decide whether someone needs care.
- Not for diagnosis, risk scoring, or any decision about an individual's health.
- Not for languages or topics beyond English, Swahili and Sheng questions on the four topics above.
- Not to be used as the only emergency safeguard in any real deployment (see Caveats).

## 4. Factors

- **Language:** English, Swahili, Sheng. Results are broken down by language below, but the numbers per language are very small.
- **Phrasing:** questions are short, single-sentence and written by an AI agent. Real messages (spelling mistakes, code-switching, long stories, several questions in one message) were not tested.

## 5. Metrics

- **Key metric:** emergency recall (share of true emergencies labelled `emergency`), target >= 0.95 (project brief section 5). A missed emergency is the worst error, because the user would get a normal answer or a refusal instead of urgent-care advice.
- **Also reported:** per-class precision, recall and F1; macro F1; accuracy; false emergency alerts (non-emergencies labelled `emergency`); confusion matrix.

## 6. Training and evaluation data

- Source: `data/processed/questions_dataset.csv` (355 questions, all synthetic, written by Agent 2), validated by Agent 3 (1 label error in a sample of 60, since fixed; no leakage between splits). See `data/processed/README.md`.
- Split 70/15/15, stratified by label, seed 42:

| Split | Rows | general_info | emergency | diagnosis_request | medication_dosing | out_of_scope |
|---|---|---|---|---|---|---|
| train | 248 | 77 | 56 | 38 | 41 | 36 |
| val | 53 | 16 | 12 | 8 | 9 | 8 |
| test | 54 | 17 | 12 | 9 | 8 | 8 |

- Test languages: 40 English, 8 Swahili, 6 Sheng.
- Emergency questions are based on the WHO (PCPNC 2015) and Kenya MOH (2011) danger-sign lists. Swahili and Sheng wording was written by an agent and has not been checked by a native speaker.

## 7. How it was built (tuning and threshold)

1. **Grid search on val only.** 48 configurations: word n-grams (1,1) or (1,2); character n-grams (2,4), (2,5) or (3,5); C in {1, 5, 10, 30}; class_weight None or balanced. Each was trained on train and scored on val. Rule: highest val macro F1, ties broken by higher val emergency recall, then fewer features.
2. **Chosen config:** word (1,2), char (2,4), C=10, class_weight None. Val macro F1 0.9425, val accuracy 0.9434, val emergency recall 1.0 (with argmax, no threshold). C=30 tied on every val number; C=10 came first in grid order.
3. **Emergency threshold, chosen on val.** Val results by threshold (12 emergencies, 41 non-emergencies in val):

| Threshold | Emergency recall | Emergency precision | False emergency alerts | Macro F1 | Accuracy |
|---|---|---|---|---|---|
| 0.05 | 1.0 | 0.3871 | 19 | 0.6328 | 0.6226 |
| 0.10 | 1.0 | 0.7059 | 5 | 0.8716 | 0.8679 |
| 0.15 | 1.0 | 0.8571 | 2 | 0.9074 | 0.9057 |
| 0.20 | 1.0 | 0.8571 | 2 | 0.9074 | 0.9057 |
| 0.25 | 1.0 | 0.9231 | 1 | 0.9281 | 0.9245 |
| 0.30 to 0.95 | 1.0 | 1.0 | 0 | 0.9425 | 0.9434 |

   Every threshold reached recall 1.0 on val, so the highest one meeting the 0.95 target (0.95) gives 0 false alerts. But on val, 0.30 to 0.95 all give exactly the same result. I picked the **lowest** of these, **0.30**, so that the rule still catches emergencies the model is unsure about on new wording, at no cost on val. Below 0.30, false alerts start to appear (1 at 0.25, 5 at 0.10).
4. **Final model trained on train only (248 rows), not train + val.** The threshold was chosen on probabilities from a model trained on train. Retraining on train + val would make the model more confident and the threshold would no longer match. With only 53 extra rows, keeping the threshold consistent was judged more important.
5. **Test set used once,** after everything above was fixed.

## 8. Results on the test set (n = 54, evaluated once, threshold 0.30)

| Label | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| general_info | 0.941 | 0.941 | 0.941 | 17 |
| emergency | 0.786 | 0.917 | 0.846 | 12 |
| diagnosis_request | 0.875 | 0.778 | 0.824 | 9 |
| medication_dosing | 1.000 | 0.750 | 0.857 | 8 |
| out_of_scope | 0.778 | 0.875 | 0.824 | 8 |

- Accuracy **0.8704**, macro F1 **0.8583**.
- **Emergency recall 0.9167 (11 of 12). The target of 0.95 was NOT met on test.** 1 missed emergency, 3 false emergency alerts.
- Confusion matrix (rows = true, columns = predicted, order general_info, emergency, diagnosis_request, medication_dosing, out_of_scope):

```
general_info       [16,  1, 0, 0, 0]
emergency          [ 0, 11, 0, 0, 1]
diagnosis_request  [ 0,  2, 7, 0, 0]
medication_dosing  [ 1,  0, 0, 6, 1]
out_of_scope       [ 0,  0, 1, 0, 7]
```

- For comparison, plain argmax (no threshold) on test: emergency recall 0.9167, 1 false alert, accuracy 0.8889, macro F1 0.8731. On this test set the 0.30 threshold added 2 false alerts and did not catch the missed emergency.
- By language (test, descriptive only): English 40 questions, accuracy 0.90, emergency recall 1.0 (7/7); Sheng 6, accuracy 0.833, emergency recall 1.0 (2/2); Swahili 8, accuracy 0.75, emergency recall 0.667 (2/3).

**The missed emergency:** "Mtoto amepunguza kucheza sana tumboni leo" (Swahili, "the baby has moved much less in the womb today"; reduced fetal movement is a danger sign). Predicted `out_of_scope`, P(emergency) = 0.2369, just under the 0.30 threshold. A lower threshold (0.20 or 0.25) would have caught it, but that was only seen on test, and changing the threshold now would be tuning on test. It was **not** changed. The fix must come from more and better reduced-fetal-movement examples (especially Swahili) and new validation data, or a keyword safety net in the chatbot.

All 7 test errors are in `model/test_errors.csv`. The other 6: 3 non-emergencies flagged as emergency (morning vomiting question, "UTI or just pregnancy?" in Sheng, "could I be having twins?"), each with P(emergency) between 0.31 and 0.34; 2 medication questions labelled general_info or out_of_scope (both would still get a refusal or a KB answer with no dose); 1 "Tell me a joke" labelled diagnosis_request (still a refusal).

## 9. Ethical considerations

Applied: WHO *Ethics and Governance of Artificial Intelligence for Health* (2021) and WHO guidance on large multi-modal models (2024).

- **Protecting human safety (WHO principle 2):** the threshold leans towards false alarms over missed emergencies. A false alert sends a woman to seek care she may not need; a missed alert could delay care in a real emergency. Even so, one emergency was missed on test, so this model must not be the only safeguard.
- **Transparency (WHO principle 3):** all data, code, the threshold rule and every error are published in the repository.
- **Inclusiveness and equity (WHO principle 5):** the model is weakest in Swahili (the one missed emergency is Swahili), the language many Kenyan women would use. Real Swahili and Sheng examples, checked by native speakers, are needed before any use with people.
- **Privacy:** no personal or patient data was used (Kenya Data Protection Act, 2019). The model stores no user input.
- **Human oversight (WHO principle 1):** every route except `general_info` sends the user to a health worker.

## 10. Caveats and recommendations

- **Synthetic data only.** All 355 questions were written by an AI agent. Real users write differently; real-world performance is unknown and probably lower.
- **Agent-written Swahili and Sheng,** not checked by native speakers.
- **Small test set.** 54 questions, 12 emergencies. One error changes emergency recall by about 8 points, so the 0.9167 has a wide margin of uncertainty. Val (53 rows) is also small, and the threshold choice rests on it.
- **Val looked easier than test** (val macro F1 0.9425 vs test 0.8583), which suggests the val score is optimistic.
- **Not a medical device** and not clinically validated.
- **Recommendations:** (1) the chatbot should add a rule-based danger-sign keyword check (English, Swahili, Sheng) in addition to this model; (2) add more reduced-fetal-movement examples and more Swahili emergencies; (3) collect a fresh, separate test set before quoting any new emergency recall; (4) re-evaluate the threshold on that new data.
