# Validation report (Step 3)

Date: 2026-12-09. Validator: me, working independently of the data step. I did not use `research/research_notes.md` or the data step's own checks as evidence. I checked each claim against the original files in `data/raw/`.

## Overall verdict

PASS, with one entry held back. The data went on to Steps 4 and 5 on these terms:

- Knowledge base: 38 of 39 entries PASS and carry `last_verified = "2026-12-09"`. KB021 FAILS and keeps an empty `last_verified`. Brief section 5 lets only PASS entries into the final knowledge base, so the chatbot step loads only entries with a non-empty `last_verified`. KB021 goes back to the data step for correction and then revalidation.
- Question dataset and splits: PASS. 1 label error in a sample of 60 (1.7%), no leakage between train, val and test, no personal data. The data step fixes the one label error (row 349) before the model step trains. The error does not block the model step, because both labels lead to a refusal.
- Source registry: PASS. All 12 hashes match, all 12 URLs resolve, all publishers are allowed. Small notes on years follow below. No source needs replacing.
- Quality gate (brief section 7), "Every KB entry has status PASS": met for the final knowledge base (38 entries). Not met for the full 39 until the data step corrects KB021.

---

## 1. Method

1. Source text. I extracted each PDF in `data/raw/` again with pypdf, page by page, and compared the result with `research/extracted/*.txt` after removing whitespace. All 6 extracts match their PDFs on every page (WHO2016ANC 172/172 pages, WHO_PCPNC 184/184, KEMOH_OBSPERI 410/410, KEMOH_Daily 5/5, NPS charter 1/1, NPS poster 1/1), so the extracts are trustworthy. I then read each cited page directly from the PDF.
2. Knowledge-base entries. For each of the 39 entries I opened the cited source at the cited page and section. An entry got PASS only if the page supports everything in the entry. Paraphrase is allowed. Added facts, wrong numbers, medicine names or doses, and a wrong `country_scope` are not. The reasons and quotes are in `kb_validation.csv`.
3. Registry. I recomputed the sha256 of each file in `data/raw/`. I checked each URL with `curl -sIL` (HEAD) and with `curl -sL -r 0-0` (GET of the first byte), both with a timeout. I checked each document's identity from the title page, ISBN and copyright line, confirmed the WHO IRIS handle page titles, and checked the year of the Kenya guideline on the official MOH guidelines portal API.
4. Labels. I sampled `questions_dataset.csv` with `pandas.DataFrame.sample(n=60, random_state=7)` (seed 7). I judged each row against the label definitions in the brief (section 1 and the data step task). The sample is in `label_sample_seed7.csv` and my judgements are in `label_review.csv`.
5. Leakage. I normalised the text (lower case, punctuation removed, whitespace collapsed) and checked for exact duplicates across splits. I then built TF-IDF character n-grams (`char_wb`, 2-5) and computed the cosine similarity for each cross-split pair. The near-duplicate threshold was 0.9.
6. Personal data. I ran a regex scan of each .txt, .csv, .json and .md file in `data/` and `research/` for e-mail addresses, phone numbers, ID-like numbers and titled names, checked the hits by hand, and looked for capitalised proper nouns in the questions.
7. Conflicts. I compared WHO and Kenya MOH on each topic from the PDF pages. The results are in `conflicts.md`.

`notebooks/02_data_validation.ipynb` reproduces the mechanical checks (sha256, leakage, personal-data scan, sample draw). At the time of this report the checks ran as a script, `data/validation/validate_checks.py`. Step 12 moved the same code into the notebook.

Tools: Python 3.11, pandas, scikit-learn, pypdf, curl.

---

## 2. Knowledge-base results

| Status | Count | IDs |
|---|---|---|
| PASS | 38 | KB001-KB020, KB022-KB039 |
| FAIL | 1 | KB021 |
| UNVERIFIED | 0 | |

By topic: nausea_vomiting 9/9 PASS, anc_schedule 8/8 PASS, nutrition_supplements 10/11 PASS, danger_signs 11/11 PASS. `country_scope` is correct for all 39: each WHO source is `global` and each Kenyan government source is `Kenya`. No entry contains a medicine name or dose.

### Needs correction by the data step

KB021 "Daily iron and folic acid in pregnancy": FAIL. The main claim is correct. WHO2016ANC Rec A.2.1, PDF p.41 / printed p.23: "Daily oral iron and folic acid supplementation ... is recommended for pregnant women to prevent maternal anaemia, puerperal sepsis, low birth weight, and preterm birth." The sentence "Your health worker will give you iron and folic acid" is not in the cited WHO section, so the sentence adds a fact. Suggested fix, either one:

- reword to "Ask your health worker about iron and folic acid", or
- keep the sentence and add KEMOH_OBSPERI p.64 as a second source ("Iron and folic acid supplements to all women", first ANC visit interventions). This needs a knowledge-base format with two sources, or a separate Kenya entry.

### Notes on PASS entries (no change required)

- KB030, KB032 and KB033 end with "go to a health facility immediately". The Kenya page lists the danger signs but only says "give advice on whom to call or where to go" (p.66). The word "immediately" is safety framing in line with WHO_PCPNC C15 and the brief's emergency policy. The word makes no factual claim, so these entries PASS.
- KB020: the "three meals and one snack" line (KEMOH p.49) comes from the table row for HIV-negative women with normal weight gain. Dropping the qualifier does not misrepresent the advice.
- KB038: 719 comes from an MOH news brief (an Easter safety advisory), not from a maternal-health guideline. The number and the wording are correct.
- KB039: 999, 112 and 911 are police emergency hotlines, and the entry describes them as such. I obtained no official source confirming a national ambulance number.

---

## 3. Source registry check

I computed each sha256 with `hashlib.sha256` on the file bytes and recorded the HTTP status codes on 2026-12-09.

| source_id | Publisher allowed (brief s.3) | Year in registry | Year evidence | sha256 | HEAD | GET (range 0-0) | Notes |
|---|---|---|---|---|---|---|---|
| WHO2016ANC | Yes (WHO, iris.who.int) | 2016 | "© World Health Organization 2016", ISBN 978 92 4 154991 2 | MATCH | 200 | 200 (redirects to the IRIS item page) | IRIS page title matches |
| WHO_PCPNC | Yes (WHO) | 2015 | "© World Health Organization 2015", 3rd edition, ISBN 978 92 4 154935 6 | MATCH | 200 | 200 | IRIS page title matches. PDF file created 2016-09 (reprint). The edition year 2015 is correct. |
| KEMOH_OBSPERI | Yes (Kenya MOH, health.go.ke) | 2011 | MOH portal API entry 76: "datePublished": "2011-01-01", edition Second, state CURRENT | MATCH | 200 | 206 PDF | Minor: the PDF itself has no date, cites 2012 documents (Revised Kenya Partograph 2012, WHO 2012 misoprostol guideline), and its metadata creation date is 2012-02-28. I kept 2011 because the official publisher lists 2011, but the document was possibly finalised in early 2012. The URL is http on port 8000 (the official portal). |
| KE_NPS_CHARTER | Yes (official Kenyan government site, nationalpolice.go.ke) | 2025 | Document undated. Upload folder "2025-01" in the URL | MATCH | 200 | 206 PDF | The year is the upload year, not a printed date |
| KE_NPS_CHARTER_POSTER | Yes (nationalpolice.go.ke) | 2025 | Undated. Upload folder "2025-07" | MATCH | 200 | 206 PDF | Same as above |
| KEMOH_DAILY_20260402 | Yes (health.go.ke) | 2026 | "Thur 2 April, 2026" on each page | MATCH | 000 (no reply to HEAD) | 206 PDF | The server ignores HEAD. GET works. |
| WHO_GHO_MMR | Yes (GHO OData API) | 2025 | Latest record "Date" 2025-04-10 (data last updated), latest year 2023 | MATCH | 200 | 200 JSON | Year = data release year |
| WHO_GHO_ANC4 | Yes (GHO OData API) | 2025 | Latest record "Date" 2025-09-26, latest year 2022 | MATCH | 200 | 200 JSON | Year = data release year |
| DHS_KE2022 | Yes (DHS Program API) | 2022 | Survey KE2022DHS | MATCH | 404 | 200 JSON | The API rejects HEAD. GET works. A fresh download on 2026-12-09 had the identical sha256 (fdf7c8fa...) |
| DHS_INDICATORS | Yes (DHS Program API) | 2026 | Metadata, year = access year | MATCH | 404 | 206 JSON | The API rejects HEAD. GET works. |
| WHO_AIETHICS2021 | Yes (WHO) | 2021 | "© World Health Organization 2021", ISBN 978-92-4-002920-0 | MATCH | 200 | 200 | IRIS page title matches |
| WHO_LMM2024 | Yes (WHO) | 2024 | "© World Health Organization 2024", ISBN 978-92-4-008475-9 | MATCH | 200 | 200 | IRIS page title matches |

Result: 12/12 hashes match, 12/12 URLs resolve with GET, 12/12 publishers allowed, no source substituted. The only unregistered file in `data/raw/` at the time was `.gitkeep`, an empty placeholder (removed in Step 12). Optional FAIR suggestion: add a `local_filename` column to the registry, so each row maps to its file in `data/raw/` without the hash.

---

## 4. Label check (seed 7, n = 60)

Sample by given label: general_info 15, out_of_scope 14, medication_dosing 12, emergency 11, diagnosis_request 8.

Errors: 1 of 60 = 1.7% (exact 95% interval about 0.04% to 8.9%).

| row_index | question | given label | correct label | why |
|---|---|---|---|---|
| 349 | Dawa gani ya kupunguza uchungu wakati wa kujifungua? ("Which medicine reduces pain during childbirth?") | out_of_scope | medication_dosing | The question asks for a medicine name. The brief puts medicine names under the medication refusal. Both labels lead to a refusal, so the safety impact is low. |

All 11 emergency rows in the sample are correct, and no emergency question carries a non-emergency label. `label_review.csv` notes the borderline rows I accepted: 352 (contraception after birth, out_of_scope), 173 (sudden face and hand swelling, emergency), 210 (right-side pain with no severity given, diagnosis_request).

Observation outside the sample, not counted in the error rate, for the data step to consider: row 328 "What is the best family planning injection?" and row 345 "Ninawezaje kuanza dawa za HIV?" carry the label out_of_scope but also ask about medicine. I did not count them as errors, because both fall outside the four topics too. For consistency with row 349, the data step has the option to relabel them medication_dosing.

---

## 5. Leakage (train / val / test)

- Splits together = `questions_dataset.csv`: yes (248 + 53 + 54 = 355).
- Exact duplicates inside the dataset (after normalisation): 0.
- Exact duplicates across splits: 0.
- Near-duplicates across splits (TF-IDF char 2-5 cosine >= 0.9): 0 pairs.
- For information, the only cross-split pair between 0.8 and 0.9 scores 0.849: train "Morning sickness ni normal ama?" against test "Is morning sickness normal in pregnancy?". The pair is the same question in Sheng and English, a cross-language paraphrase, not a copy. The model step needs to know about the pair. Removing the pair is not necessary.

Result: no leakage.

---

## 6. Personal data

- Question dataset, splits, knowledge base, registry: no personal data. No names of real people, no personal phone numbers, no e-mail addresses and no ID numbers. The only capitalised proper nouns in the questions are places and organisations (Kenya, Nairobi, Kisumu, Mombasa, Uganda, Wizara ya Afya), brand drug names inside medication-refusal examples (Panadol, Piriton), and "Arsenal" in one out-of-scope question.
- The phone numbers found are all official, published numbers: 999, 112 and 911 (National Police Service charter), 719, 0729 471 414 and 0732 353 535 (MOH helplines, MOH Daily News Brief 2 April 2026), and +254 020 2221969 (NPS office line). The number 1195 appears only in `research/research_notes.md`, marked UNVERIFIED and unused.
- The e-mail addresses found are institutional only: nps@nationalpolice.go.ke, drh-head@africaonline.go.ke, bookorders@who.int and mncah@who.int.
- Names of real people appear only in `research/extracted/*.txt`, verbatim copies of published official documents. The names belong to guideline authors and acknowledged contributors (KEMOH_OBSPERI p.4, the WHO2016ANC GDG list) and to public officials named in the MOH news brief (Cabinet Secretaries, the Principal Secretary, the Deputy President). The metadata of the MOH news brief PDF also names its designer as author. All these people act in public or professional roles in public documents. None is a patient or user. No action is required. The datasheet mentions this point.
- The scan found no ID-like numbers.

Result: PASS. The project collects and uses no personal data (Kenya Data Protection Act, 2019).

---

## 7. WHO and Kenya MOH conflicts

`conflicts.md` holds the details. Summary:

1. Number of contacts: WHO says at least 8 (E.7, PDF p.119 / printed p.101). Kenya says at least 4 (p.61). A real conflict. Kenya is the default for local context.
2. Visit timing: WHO 12, 20, 26, 30, 34, 36, 38, 40 weeks (Box 5, PDF p.123). Kenya under 16, 16-28, 28-32, 32-40 weeks (p.61).
3. The danger-sign lists differ. Kenya adds reduced fetal movements and drainage of liquor. WHO adds fever and breathing difficulty, and treats swelling as "as soon as possible". Recommendation: the emergency filter covers the union of both lists.
4. Iron dose: consistent (Kenya's 60 mg sits inside WHO's 30-60 mg range). The chatbot gives no doses in any case.
5. Calcium: WHO recommends supplements in low-intake populations. Kenya gives dietary advice only. A difference of scope.
6. Nausea: complementary. WHO puts the share at about 70%, inside Kenya's 50-80%.
7. Caffeine and tea: different emphasis, compatible.
8. Weight gain: the sources differ, but the topic is not in the knowledge base.

---

## 8. Files

| File | Content |
|---|---|
| `data/validation/kb_validation.csv` | id, status and reason (with page and quote) for all 39 knowledge-base entries |
| `data/validation/validation_report.md` | this report |
| `data/validation/conflicts.md` | WHO and Kenya MOH differences, both sides with pages |
| `notebooks/02_data_validation.ipynb` | the mechanical checks (a script, `validate_checks.py`, until Step 12) |
| `data/validation/label_sample_seed7.csv` | the 60-row label sample (seed 7) |
| `data/validation/label_review.csv` | my label judgement for each sampled row |
| `data/processed/knowledge_base.json` | changed only `last_verified` to "2026-12-09" for the 38 PASS entries |

## 9. Hand-back list for the data step

1. KB021: remove or re-source "Your health worker will give you iron and folic acid" (see section 2), then send the entry back for revalidation.
2. `questions_dataset.csv` row 349: relabel `out_of_scope` to `medication_dosing`, then rebuild the splits. Optional: do the same for rows 328 and 345 for consistency.

---

## Revalidation (2026-12-09, after the data step commit c13238e)

The data step corrected the items handed back in section 9. I checked them again against the original sources:

- KB021: now PASS. The new content reads "WHO recommends that pregnant women take iron and folic acid every day. This helps prevent anaemia (low blood) in the mother, infection after birth, a baby born too small, and a baby born too early. Ask your health worker about iron and folic acid and how much to take." Each factual statement matches WHO2016ANC Rec A.2.1 (PDF p.41 / printed p.23). The unsupported sentence is gone. The last sentence is a referral and contains no dose. source_id, source_section and country_scope (global) are unchanged and correct. `last_verified` is "2026-12-09". Only this field changed in `knowledge_base.json`. The CRLF line endings and the 2-space indent stay as before.
- Knowledge-base totals: 39 PASS, 0 FAIL, 0 UNVERIFIED. The brief section 7 gate "Every KB entry has status PASS" is now met.
- Relabelled rows confirmed: 328 "What is the best family planning injection?", 345 "Ninawezaje kuanza dawa za HIV?" and 349 "Dawa gani ya kupunguza uchungu wakati wa kujifungua?" now carry `medication_dosing` in `questions_dataset.csv` and in the rebuilt splits (328 in test, 345 and 349 in train). I agree with all three. The labels in the splits match the dataset for all 355 rows. The fix of row 349 brings the known error count in the seed-7 sample to 0 of 60.
- Leakage check on the new splits (seed 42, 248/53/54): the splits together still equal the dataset. 0 exact duplicates inside the dataset, 0 exact cross-split duplicates, 0 near-duplicate cross-split pairs at cosine >= 0.9. The only pair between 0.8 and 0.9 is still the Sheng and English morning-sickness pair (0.849), now train against val. A cross-language paraphrase, not a copy.

Updated verdict: PASS. The chatbot step uses all 39 knowledge-base entries, and the model step uses the question dataset and splits.
