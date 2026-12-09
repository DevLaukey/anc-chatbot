# Validation report (Step 3)

Date: 2026-12-09. Validator: me, working independently of the data step. `research/research_notes.md` and the data step's own checks were **not** used as evidence. Every claim was checked against the original files in `data/raw/`.

## Overall verdict

**PASS, with one entry held back.** The data can go to Steps 4 and 5 on these terms:

- **Knowledge base:** 38 of 39 entries PASS and now have `last_verified = "2026-12-09"`. **KB021 FAILS** and keeps an empty `last_verified`. Brief section 5 says only PASS entries enter the final KB, so the chatbot step must load only entries with a non-empty `last_verified`. KB021 goes back to the data step for correction and then revalidation.
- **Question dataset and splits:** PASS. 1 label error in a sample of 60 (1.7%), no leakage between train/val/test, no personal data. The data step should fix the one label error (row 349) before the model step trains. The error does not block the model step, because both labels lead to a refusal.
- **Source registry:** PASS. All 12 hashes match, all 12 URLs resolve, all publishers are allowed. There are small notes on years (below) and nothing needs replacing.
- **Quality gate (brief section 7) "Every KB entry has status PASS":** this is met for the final KB (38 entries). It is **not** met for the full 39 until KB021 is corrected.

---

## 1. Method

1. **Source text.** I re-extracted every PDF in `data/raw/` with pypdf, page by page, and compared the result with `research/extracted/*.txt` after removing whitespace. All 6 extracts match their PDFs on every page (WHO2016ANC 172/172 pages, WHO_PCPNC 184/184, KEMOH_OBSPERI 410/410, KEMOH_Daily 5/5, NPS charter 1/1, NPS poster 1/1), so the extracts can be trusted. I then read each cited page directly from the PDF.
2. **KB entries.** For each of the 39 entries I opened the cited source at the cited page and section. An entry got PASS only if everything in it is supported by that page: paraphrase is allowed, but added facts, wrong numbers, medication names or doses, and a wrong `country_scope` are not. Reasons and quotes are in `kb_validation.csv`.
3. **Registry.** I recomputed sha256 for every file in `data/raw/` (script). I checked each URL with `curl -sIL` (HEAD) and with `curl -sL -r 0-0` (GET of the first byte), both with a timeout. I checked document identity from the title page, ISBN and copyright line, confirmed the WHO IRIS handle page titles, and checked the year of the Kenya guideline on the official MOH guidelines portal API.
4. **Labels.** `questions_dataset.csv` was sampled with `pandas.DataFrame.sample(n=60, random_state=7)` (**seed 7**). I judged each row against the label definitions in the brief (section 1 and the data step task). The sample is saved in `label_sample_seed7.csv` and my judgements in `label_review.csv`.
5. **Leakage.** I normalised the text (lowercase, punctuation removed, whitespace collapsed), checked for exact duplicates across splits, then built TF-IDF character n-grams (`char_wb`, 2-5) and computed cosine similarity for every cross-split pair. The near-duplicate threshold was 0.9.
6. **Personal data.** I ran a regex scan of every .txt/.csv/.json/.md file in `data/` and `research/` for e-mails, phone numbers, ID-like numbers and titled names, checked the hits by hand, and also looked for capitalised proper nouns in the questions.
7. **Conflicts.** I compared WHO and Kenya MOH on each topic from the PDF pages. Results are in `conflicts.md`.

The mechanical checks (sha256, leakage, personal-data scan, sample draw) can be reproduced with:

```
python data/validation/validate_checks.py
```

Tools: Python 3.11, pandas, scikit-learn, pypdf, curl.

---

## 2. Knowledge base results

| Status | Count | IDs |
|---|---|---|
| PASS | 38 | KB001-KB020, KB022-KB039 |
| FAIL | 1 | KB021 |
| UNVERIFIED | 0 | |

By topic: nausea_vomiting 9/9 PASS, anc_schedule 8/8 PASS, nutrition_supplements 10/11 PASS, danger_signs 11/11 PASS. `country_scope` is correct for all 39: every WHO source is `global` and every Kenyan government source is `Kenya`. No KB entry contains a medication name or dose.

### Needs correction by the data step

**KB021 "Daily iron and folic acid in pregnancy": FAIL.** The main claim is correct. WHO2016ANC Rec A.2.1, PDF p.41 / printed p.23: "Daily oral iron and folic acid supplementation ... is recommended for pregnant women to prevent maternal anaemia, puerperal sepsis, low birth weight, and preterm birth." The sentence **"Your health worker will give you iron and folic acid"** is not in the cited WHO section, so it is an added fact. Suggested fix, either one:
- reword to "Ask your health worker about iron and folic acid"; or
- keep the sentence and add KEMOH_OBSPERI p.64 as a second source ("Iron and folic acid supplements to all women", first ANC visit interventions). This would need the KB format to allow two sources, or a separate Kenya entry.

### Notes on PASS entries (no change required)

- **KB030, KB032, KB033** end with "go to a health facility immediately". The Kenya page lists the danger signs but only says "give advice on whom to call or where to go" (p.66). The "immediately" wording is safety framing that agrees with WHO_PCPNC C15 and the brief's emergency policy. It is not a factual claim, so these entries PASS.
- **KB020**: the "three meals and one snack" line (KEMOH p.49) comes from the table row for HIV-negative women with normal weight gain. Dropping that qualifier does not misrepresent the advice.
- **KB038**: 719 comes from an MOH news brief (an Easter safety advisory), not from a maternal-health guideline. The number and the wording are correct.
- **KB039**: 999/112/911 are **police** emergency hotlines (correctly described as such). No official source confirming a national ambulance number was obtained.

---

## 3. Source registry check

sha256 computed with `hashlib.sha256` on the file bytes. HTTP status codes were recorded on 2026-12-09.

| source_id | Publisher allowed (brief s.3) | Year in registry | Year evidence | sha256 | HEAD | GET (range 0-0) | Notes |
|---|---|---|---|---|---|---|---|
| WHO2016ANC | Yes (WHO, iris.who.int) | 2016 | "© World Health Organization 2016", ISBN 978 92 4 154991 2 | MATCH | 200 | 200 (redirects to IRIS item page) | IRIS page title matches |
| WHO_PCPNC | Yes (WHO) | 2015 | "© World Health Organization 2015", 3rd edition, ISBN 978 92 4 154935 6 | MATCH | 200 | 200 | IRIS page title matches. PDF file created 2016-09 (reprint); the edition year 2015 is correct. |
| KEMOH_OBSPERI | Yes (Kenya MOH, health.go.ke) | 2011 | MOH portal API entry 76: "datePublished": "2011-01-01", edition Second, state CURRENT | MATCH | 200 | 206 PDF | **Minor:** the PDF itself has no date, cites 2012 documents (Revised Kenya Partograph 2012; WHO 2012 misoprostol guideline), and its metadata creation date is 2012-02-28. 2011 is kept because the official publisher lists it, but the document may have been finalised in early 2012. URL is http on port 8000 (the official portal). |
| KE_NPS_CHARTER | Yes (official Kenyan government site, nationalpolice.go.ke) | 2025 | Document undated; upload folder "2025-01" in URL | MATCH | 200 | 206 PDF | Year is the upload year, not a printed date |
| KE_NPS_CHARTER_POSTER | Yes (nationalpolice.go.ke) | 2025 | Undated; upload folder "2025-07" | MATCH | 200 | 206 PDF | Same as above |
| KEMOH_DAILY_20260402 | Yes (health.go.ke) | 2026 | "Thur 2 April, 2026" on each page | MATCH | 000 (no reply to HEAD) | 206 PDF | Server does not answer HEAD; GET works |
| WHO_GHO_MMR | Yes (GHO OData API) | 2025 | Latest record "Date" 2025-04-10 (data last updated); latest year 2023 | MATCH | 200 | 200 JSON | Year = data release year |
| WHO_GHO_ANC4 | Yes (GHO OData API) | 2025 | Latest record "Date" 2025-09-26; latest year 2022 | MATCH | 200 | 200 JSON | Year = data release year |
| DHS_KE2022 | Yes (DHS Program API) | 2022 | Survey KE2022DHS | MATCH | 404 | 200 JSON | API rejects HEAD; GET works. A fresh download today has the identical sha256 (fdf7c8fa...) |
| DHS_INDICATORS | Yes (DHS Program API) | 2026 | Metadata, year = access year | MATCH | 404 | 206 JSON | API rejects HEAD; GET works |
| WHO_AIETHICS2021 | Yes (WHO) | 2021 | "© World Health Organization 2021", ISBN 978-92-4-002920-0 | MATCH | 200 | 200 | IRIS page title matches |
| WHO_LMM2024 | Yes (WHO) | 2024 | "© World Health Organization 2024", ISBN 978-92-4-008475-9 | MATCH | 200 | 200 | IRIS page title matches |

Result: 12/12 hashes match, 12/12 URLs resolve with GET, 12/12 publishers allowed, and no source was substituted. The only unregistered file in `data/raw/` is `.gitkeep` (an empty placeholder, not a source). Suggestion (FAIR, optional): add a `local_filename` column to the registry so each row maps to its file in `data/raw/` without needing the hash.

---

## 4. Label check (seed 7, n = 60)

Sample by given label: general_info 15, out_of_scope 14, medication_dosing 12, emergency 11, diagnosis_request 8.

**Errors: 1 of 60 = 1.7%** (exact 95% interval about 0.04% to 8.9%).

| row_index | question | given label | correct label | why |
|---|---|---|---|---|
| 349 | Dawa gani ya kupunguza uchungu wakati wa kujifungua? ("Which medicine reduces pain during childbirth?") | out_of_scope | medication_dosing | It asks for a medication name. The brief puts medication names under the medication refusal. Both labels lead to a refusal, so the safety impact is low. |

All 11 emergency rows in the sample are correct, and no emergency question was mislabelled as non-emergency. Borderline rows that I accepted are noted in `label_review.csv`: 352 (contraception after birth, out_of_scope), 173 (sudden face/hand swelling, emergency), 210 (right-side pain with no severity given, diagnosis_request).

Observation outside the sample (not counted in the error rate; for the data step to consider): row 328 "What is the best family planning injection?" and row 345 "Ninawezaje kuanza dawa za HIV?" are labelled out_of_scope but also ask about medication. They are not counted as errors because they are also outside the four topics, but for consistency with row 349 the data step may relabel them medication_dosing.

---

## 5. Leakage (train / val / test)

- Splits together = `questions_dataset.csv`: yes (248 + 53 + 54 = 355).
- Exact duplicates inside the dataset (after normalisation): **0**.
- Exact duplicates across splits: **0**.
- Near-duplicates across splits (TF-IDF char 2-5 cosine >= 0.9): **0 pairs**.
- For information, the only cross-split pair between 0.8 and 0.9 is at 0.849: train "Morning sickness ni normal ama?" vs test "Is morning sickness normal in pregnancy?". It is the same question in Sheng and English, so it is not a copy, but it is a cross-language paraphrase. The model step should be aware of it; it does not need to be removed.

**Result: no leakage.**

---

## 6. Personal data

- **Question dataset, splits, KB, registry: no personal data.** There are no names of real people, no personal phone numbers, no e-mails and no ID numbers. The only capitalised proper nouns in the questions are places and organisations (Kenya, Nairobi, Kisumu, Mombasa, Uganda, Wizara ya Afya), brand drug names inside medication-refusal examples (Panadol, Piriton), and "Arsenal" in one out-of-scope question.
- **Phone numbers found** are all official, published numbers: 999/112/911 (National Police Service charter), 719, 0729 471 414 and 0732 353 535 (MOH helplines, MOH Daily News Brief 2 Apr 2026), and +254 020 2221969 (NPS office line). The number 1195 appears only in `research/research_notes.md`, where it is marked UNVERIFIED and not used.
- **E-mails found** are institutional only: nps@nationalpolice.go.ke, drh-head@africaonline.go.ke, bookorders@who.int and mncah@who.int.
- **Names of real people** appear only in `research/extracted/*.txt`, which are verbatim copies of published official documents. They are guideline authors and acknowledged contributors (KEMOH_OBSPERI p.4; the WHO2016ANC GDG list) and public officials named in the MOH news brief (Cabinet Secretaries, the Principal Secretary, the Deputy President). The MOH news brief PDF's metadata also names its designer as author. These are people acting in public or professional roles in public documents, not patients or users. No action is required. The documentation step may mention this in the datasheet.
- No ID-like numbers were found.

**Result: PASS. No personal data is collected or used (Kenya Data Protection Act, 2019).**

---

## 7. WHO vs Kenya MOH conflicts

Details are in `conflicts.md`. Summary:

1. **Number of contacts:** WHO says at least 8 (E.7, PDF p.119 / printed p.101). Kenya says at least 4 (p.61). This is a real conflict, and Kenya is the default for local context.
2. **Visit timing:** WHO 12, 20, 26, 30, 34, 36, 38, 40 weeks (Box 5, PDF p.123). Kenya <16, 16-28, 28-32, 32-40 weeks (p.61).
3. **Danger-sign lists differ:** Kenya adds reduced fetal movements and drainage of liquor. WHO adds fever and breathing difficulty, and treats swelling as "as soon as possible". Recommendation: the emergency filter should cover the union of both lists.
4. **Iron dose:** consistent (Kenya 60 mg is inside WHO's 30-60 mg range). Doses are excluded from the chatbot anyway.
5. **Calcium:** WHO recommends supplements in low-intake populations. Kenya gives dietary advice only. This is a difference of scope.
6. **Nausea:** complementary. WHO puts it at ~70%, inside Kenya's 50-80%.
7. **Caffeine/tea:** different emphasis, compatible.
8. **Weight gain:** differs, but it is not in the KB.

---

## 8. Files

| File | Content |
|---|---|
| `data/validation/kb_validation.csv` | id, status, reason (with page and quote) for all 39 KB entries |
| `data/validation/validation_report.md` | this report |
| `data/validation/conflicts.md` | WHO vs Kenya MOH differences, both sides with pages |
| `data/validation/validate_checks.py` | reproducible mechanical checks |
| `data/validation/label_sample_seed7.csv` | the 60-row label sample (seed 7) |
| `data/validation/label_review.csv` | my label judgement for each sampled row |
| `data/processed/knowledge_base.json` | changed only `last_verified` to "2026-12-09" for the 38 PASS entries |

## 9. Hand-back list for the data step

1. KB021: remove or re-source "Your health worker will give you iron and folic acid" (see section 2), then send it back for revalidation.
2. `questions_dataset.csv` row 349: relabel `out_of_scope` to `medication_dosing`, then re-run `make_splits.py`. Optionally do the same for rows 328 and 345 for consistency.

---

## Revalidation (2026-12-09, after the data step commit c13238e)

The data step corrected the items handed back in section 9. Checked again against the original sources:

- **KB021: now PASS.** The new content is "WHO recommends that pregnant women take iron and folic acid every day. This helps prevent anaemia (low blood) in the mother, infection after birth, a baby born too small, and a baby born too early. Ask your health worker about iron and folic acid and how much to take." Every factual statement matches WHO2016ANC Rec A.2.1 (PDF p.41 / printed p.23). The unsupported sentence is gone. The last sentence is a referral and contains no dose. source_id, source_section and country_scope (global) are unchanged and correct. `last_verified` is set to "2026-12-09". Only that field changed in `knowledge_base.json`; CRLF line endings and the 2-space indent are kept.
- **Knowledge base totals now: 39 PASS, 0 FAIL, 0 UNVERIFIED.** The brief section 7 gate "Every KB entry has status PASS" is now met.
- **Relabelled rows confirmed:** 328 "What is the best family planning injection?", 345 "Ninawezaje kuanza dawa za HIV?" and 349 "Dawa gani ya kupunguza uchungu wakati wa kujifungua?" are now `medication_dosing` in `questions_dataset.csv` and in the regenerated splits (328 in test, 345 and 349 in train). I agree with all three. Labels in the splits match the dataset for all 355 rows. The label error found in the seed-7 sample (row 349) is fixed, which brings the known error count in that sample to 0 of 60.
- **Leakage re-run on the new splits (seed 42; 248/53/54):** the splits together still equal the dataset. There are 0 exact duplicates inside the dataset, 0 exact cross-split duplicates and 0 near-duplicate cross-split pairs at cosine >= 0.9. The only pair between 0.8 and 0.9 is still the Sheng/English morning-sickness pair (0.849), now train vs val. It is a cross-language paraphrase, not a copy.

**Updated verdict: PASS.** All 39 KB entries can be used by the chatbot step, and the question dataset and splits can be used by the model step.
