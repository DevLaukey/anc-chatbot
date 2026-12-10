# Research notes

I read everything below from files downloaded into `data/raw/` and extracted to `research/extracted/<source_id>.txt` (pypdf). Page references give the PDF page index (as a PDF viewer shows the index, and as the `=== PAGE n ===` markers in the extracted text show the index) and the printed page number on the page itself.

- WHO2016ANC: printed page = PDF page - 18 in the main body (for example PDF 92 = printed 74). Executive-summary pages use roman numerals (PDF 13 = xi, PDF 17 = xv, PDF 18 = xvi).
- KEMOH_OBSPERI: printed page = PDF page (the page number sits at the top of each page).
- WHO_PCPNC: the guide uses its own chart codes (for example "C15"). Cite the chart code plus the PDF page.

Quotes are verbatim from the extracted text (minor whitespace and bullet glyphs normalised), each 40 words or fewer.

Flags:

- [MED] = medicine-related. Keep drug names and doses out of chatbot answers. Use general wording such as "ask your health worker about options".
- [DOSE] = dosing. Not for chatbot answers. Recorded only so the validation step sees the source faithfully.

---

## Topic 1. Nausea and vomiting in early pregnancy

### WHO2016ANC, Recommendation D.1 (Recommended)

- Location: Executive summary Table 1, PDF p.17 (printed xv). Full text Chapter 3, section D.1, PDF p.92 (printed 74).
- Paraphrase: for relief of nausea in early pregnancy, WHO recommends ginger, chamomile, vitamin B6 and/or acupuncture, chosen by the woman's preference and by what is available.
- Quote: "Ginger, chamomile, vitamin B6 and/ or acupuncture are recommended for the relief of nausea in early pregnancy, based on a woman's preferences and available options. (Recommended)"
- Flag: [MED] for vitamin B6 (a supplement, open to reading as a medicine). Ginger and chamomile are non-drug options, but the chatbot frames them as "options to discuss with your health worker", not as instructions. Acupuncture is a procedure, also "discuss with your health worker".

### WHO2016ANC, D.1 Remarks (PDF p.92, printed 74)

- Paraphrase: health workers tell women nausea and vomiting usually go away in the second half of pregnancy. (Safe general information.)
- Quote: "Women should be informed that symptoms of nausea and vomiting usually resolve in the second half of pregnancy."
- Paraphrase: the guideline group judged these non-drug options unlikely to harm mother and baby.
- Quote: "In the absence of stronger evidence, the GDG agreed that these non-pharmacological options are unlikely to have harmful effects on mother and baby."
- [MED], not for the chatbot: the remark names two prescription drugs for distressing symptoms not relieved by non-drug options, "under the supervision of a medical doctor". The chatbot must not name these drugs. The chatbot says instead: if nausea and vomiting are severe or do not get better, see a health worker.
- Quote (for validation only): "Pharmacological treatments for nausea and vomiting, such as doxylamine and metoclopramide, should be reserved for those pregnant women experiencing distressing symptoms that are not relieved by non-pharmacological options, under the supervision of a medical doctor."

### WHO2016ANC, Chapter 3 section D background (PDF p.92, printed 74)

- Paraphrase: about 70% of pregnant women have nausea and vomiting, usually in the first trimester. About 20% still have the symptoms after 20 weeks.
- Quote: "Symptoms of nausea and vomiting are experienced by approximately 70% of pregnant women and usually occur in the first trimester of pregnancy (156); however, approximately 20% of women may experience nausea and vomiting beyond 20 weeks of gestation (157)."

### KEMOH_OBSPERI, section 8.1 "Nausea and vomiting" (PDF p.49-50, printed 49-50)

- Paraphrase: 50-80% of pregnant women have nausea and vomiting, and about 1% have severe symptoms. Health workers ask about the symptoms at each visit. Severe nausea and vomiting (hyperemesis gravidarum) brings a risk of dehydration and weight loss, and often needs hospital care.
- Quote: "Fifty to eighty percent of pregnant women experience nausea and vomiting ; about one percent suffer severe symptoms."
- Quote: "Women with severe nausea and vomiting (hyperemesis gravidarum) are at risk for dehydration, electrolyte imbalances, abnormal metabolism and weight loss."
- Practical tips (non-drug, suitable for the knowledge base), PDF p.49-50:
  - "Eat small meals frequently, every two to three hours; do not skip meals; avoid hunger."
  - "Have a snack before bedtime or during the night."
  - "Try eating a piece of bread or a few crackers before getting up in the morning to quell nausea."
  - "Get out of bed slowly; avoid sudden movements."
  - "Drink fluids between rather than with meals to avoid stomach fullness at meal times."
  - Avoid high-fat and fried foods, strong food smells and highly seasoned foods. Rest well. Avoid cigarette smoking (p.49-50).
- [MED] The section mentions "approved anti-nausea medication" and, for hyperemesis, "intravenous fluid replacement therapy, total parenteral nutrition and anti-nausea medication". Not for chatbot answers beyond "your health worker will advise on treatment".

### WHO_PCPNC (supporting), chart G9, PDF p.110

- Context: the quote sits in the chart for problems with ART (HIV medicines), so use the quote with care. The chart says to reassure the woman early-pregnancy nausea disappears after a few weeks, and to refer her to hospital if she is not passing urine.
- Quote: "If in the first 3 months of pregnancy, reassure that the morning nausea and vomiting will disappear after a few weeks."
- The WHO_PCPNC Quick check (PDF p.22) also lists "severe vomiting" among the signs classed as EMERGENCY FOR WOMAN (see Topic 4).

---

## Topic 2. Recommended ANC contact schedule

### WHO2016ANC, Recommendation E.7 (Recommended)

- Location: Table 1 PDF p.18 (printed xvi). Chapter 3, E.7, PDF p.119 (printed 101).
- Paraphrase: WHO recommends ANC models with at least eight contacts, to reduce perinatal deaths and improve women's experience of care.
- Quote: "Antenatal care models with a minimum of eight contacts are recommended to reduce perinatal mortality and improve women's experience of care. (Recommended)"
- E.7 Remarks (PDF p.119): the four-visit focused ANC (FANC) model "is no longer recommended". Quote: "The GDG stresses that the four-visit focused ANC (FANC) model does not offer women adequate contact with health-care practitioners and is no longer recommended."
- WHO prefers "contact" to "visit" (PDF p.119).

### WHO2016ANC, Chapter 4 and Box 5 "Comparing ANC schedules" (PDF p.123, printed 105)

- Paraphrase: the first contact in the first trimester (up to 12 weeks), two in the second trimester (20 and 26 weeks), five in the third trimester (30, 34, 36, 38 and 40 weeks). Return for delivery at 41 weeks if the baby has not come.
- Quote: "with the first contact scheduled to take place in the first trimester (up to 12 weeks of gestation), two contacts scheduled in the second trimester (at 20 and 26 weeks of gestation) and five contacts scheduled in the third trimester (at 30, 34, 36, 38 and 40 weeks)."
- Box 5 quote: "Return for delivery at 41 weeks if not given birth."

### KEMOH_OBSPERI, "FANC: Focused antenatal care", Schedule of Visits (PDF p.61, printed 61)

- Paraphrase: Kenya's 2011 national guideline recommends at least four comprehensive personalised ANC visits: the first before 16 weeks, the second at 16-28 weeks, the third at 28-32 weeks, the fourth at 32-40 weeks. Some women need extra visits.
- Quote: "It is recommended that the pregnant woman should attend a minimum of four comprehensive personalized antenatal visits spread out during the entire pregnancy"
- Quote: "First visit less than 16 weeks / Second visit 16 - 28 weeks / Third visit 28-32 weeks / Fourth visit 32 – 40 weeks" (list items on p.61)
- Quote (sidebar, p.61): "Depending on individual need, some women will require additional visits."
- Also p.66: women carry the ANC card or mother child booklet to all appointments. Quote: "Give the ANC card/ mother child booklet to the patient and advise her to bring it with her to all appointments"

### Newer Kenyan schedule: UNVERIFIED

A web search snippet (not an allowed source) said Kenya launched updated obstetric and perinatal guidelines in 2022 with the WHO 8-contact model. I did not find the document on health.go.ke or on the MOH guidelines portal (guidelines.health.go.ke). The portal's newest obstetric guideline is the 2011 edition above. UNVERIFIED. Do not use until I obtain the official document.

---

## Topic 3. Basic nutrition and supplements

### WHO2016ANC

| Rec | Type | PDF p. (printed) | Paraphrase | Quote | Flag |
|---|---|---|---|---|---|
| A.1.1 | Recommended | 13 (xi), 33 (15) | Counselling on healthy eating and staying physically active, to stay healthy and avoid excessive weight gain | "Counselling about healthy eating and keeping physically active during pregnancy is recommended for pregnant women to stay healthy and to prevent excessive weight gain during pregnancy." | safe |
| A.1.1 remark | | 33 (15) | A healthy diet comes from a variety of foods | "A healthy diet contains adequate energy, protein, vitamins and minerals, obtained through the consumption of a variety of foods, including green and orange vegetables, meat, fish, beans, nuts, whole grains and fruit" | safe |
| A.1.2 | Context-specific | 13 (xi) | In undernourished populations, nutrition education on increasing energy and protein intake | "In undernourished populations, nutrition education on increasing daily energy and protein intake is recommended for pregnant women to reduce the risk of low-birth-weight neonates." | safe |
| A.2.1 | Recommended | 13 (xi), 41 (23) | Daily oral iron and folic acid to prevent maternal anaemia, puerperal sepsis, low birth weight and preterm birth | "Daily oral iron and folic acid supplementation with 30 mg to 60 mg of elemental iron and 400 µg (0.4 mg) folic acid is recommended for pregnant women" | [DOSE]. The chatbot says WHO recommends daily iron and folic acid in pregnancy, and refers her to her health worker for the right supplement. |
| A.2.1 footnote c | | 13 (xi) | Start folic acid as early as possible, ideally before conception | "Folic acid should be commenced as early as possible (ideally before conception) to prevent neural tube defects." | safe |
| A.2.2 | Context-specific | 13 (xi), 43 (25) | Weekly intermittent iron and folic acid if daily iron is unacceptable due to side effects, and where anaemia prevalence is under 20% | "Intermittent oral iron and folic acid supplementation with 120 mg of elemental iron and 2800 µg (2.8 mg) of folic acid once weekly is recommended" | [DOSE] |
| A.3 | Context-specific | 13 (xi), 45 (27) | In populations with low dietary calcium, daily calcium supplements to reduce the risk of pre-eclampsia | "In populations with low dietary calcium intake, daily calcium supplementation (1.5–2.0 g oral elemental calcium) is recommended for pregnant women to reduce the risk of pre-eclampsia." | [DOSE] |
| A.3 remark | | 45 (27) | Promote calcium-rich local foods | "Dietary counselling of pregnant women should promote adequate calcium intake through locally available, calcium-rich foods." | safe |
| A.4 | Context-specific | 13 (xi) | Vitamin A only where deficiency is a severe public health problem | "Vitamin A supplementation is only recommended for pregnant women in areas where vitamin A deficiency is a severe public health problem" | [MED] |
| A.5 | Context-specific (research) | 14 (xii) | Zinc only in rigorous research | "Zinc supplementation for pregnant women is only recommended in the context of rigorous research." | [MED] |
| A.6 / A.7 / A.8 / A.9 | Not recommended | 14 (xii) | Multiple micronutrient, vitamin B6, vitamins E and C, vitamin D supplements not recommended to improve maternal and perinatal outcomes | "Multiple micronutrient supplementation is not recommended for pregnant women to improve maternal and perinatal outcomes." | [MED] |
| A.10 | Context-specific | 14 (xii), 56 (38) | Women with a high caffeine intake (over 300 mg a day) lower their intake | "For pregnant women with high daily caffeine intake (more than 300 mg per day), lowering daily caffeine intake during pregnancy is recommended to reduce the risk of pregnancy loss and low-birth-weight neonates." | Safe as general advice ("cut down on coffee or strong tea"). The 300 mg figure is a threshold, not a dose. |

A.7 says vitamin B6 is not recommended as a supplement for improving maternal and perinatal outcomes, while D.1 lists vitamin B6 among the options for nausea relief. Different purposes, no contradiction, but the data step avoids a knowledge-base entry mixing the two.

### KEMOH_OBSPERI (Kenya)

- Iron and folic acid, p.44 (printed 44), "Some general nutrition recommendations for pregnant women". Quote: "Iron and folic acid supplementation: 60mg of iron and 400 µg folic acid every day" [DOSE].
- Same list, p.44: weight gain 12-16 kg, an extra 300 kcal a day, a varied diet from local foods, daily iodized salt, malaria prevention, deworming in the 2nd trimester [MED: deworming drug named], enough rest. Quotes: "Diversified diet, to ensure variety in the food choices using the locally available foods" and "Daily consumption of iodized salt".
- Essential Nutrition Actions table, p.49: no deficiency, 60 mg iron + 400 µg folic acid daily for 180 days with citrus juice, restrict tea, coffee and cocoa. If anaemic, 120 mg iron + at least 400 µg folic acid for 3 months [DOSE]. Safe parts: "Eat three meals and one snack every day.", "Rest more during pregnancy.", "Increase daily consumption of fruits and vegetables, animal products, and fortified foods.", "Restrict consumption of tea, coffee, and cocoa."
- Iron counselling, p.41: iron tablets from the first month or the first contact. Quote: "Taking iron tablets from first month or first contact". The counselling covers side effects "such as nausea and vomiting" (p.41).
- Iron-rich foods with Kenyan names, p.40. Quote: "dark green leafy vegetables such as black night shade (managu), amaranth (Terere), spinach, stinging nettle (Thabai) and kales (sukuma wiki)". Tea also reduces iron absorption ("Reduce intake of beverages that contain phenolic compounds and tannin such as tea leaves", p.40).
- Calcium, p.44 (section 4.2.5): dietary sources. Quote: "Milk, yogurt and cheese and sardines (small fish eaten with bones)." Section 4.2.5 gives an RDA of 1200 mg a day (a dietary requirement, not a supplement dose). p.48 lists "sardines (Omena)". Kenya 2011 contains no recommendation for calcium supplements. A text search of the whole extract for "calcium supplement", "calcium tablet" and "supplement ... calcium" found nothing, and the nutrition chapter gives only dietary guidance. The validation step has the option to check the pre-eclampsia chapter by eye. See the differences below.
- Folic acid, p.44 (section 4.2.6): "Women of childbearing age should consume a diet rich in folic acid daily." Food sources: "green leafy vegetables, liver, fruits and pulses".

---

## Topic 4. Danger signs and when to seek urgent care

### Compiled list with citations

| No. | Danger sign (plain English) | WHO_PCPNC C15 (PDF p.58): "go ... immediately, day or night, WITHOUT waiting" | WHO_PCPNC Quick check (PDF p.22): EMERGENCY FOR WOMAN | KEMOH_OBSPERI p.65 "Danger signs in pregnancy" |
|---|---|---|---|---|
| 1 | Vaginal bleeding | "vaginal bleeding." | "bleeding" | "Bleeding per vagina" |
| 2 | Convulsions, fits | "convulsions." | "convulsing" | "Convulsions" |
| 3 | Severe headache (with blurred vision) | "severe headaches with blurred vision." | "headache and visual disturbance" | "Severe headaches" |
| 4 | Severe abdominal pain | "severe abdominal pain." | "severe abdominal pain or looks very ill" | "Severe abdominal pains" |
| 5 | Fast or difficult breathing | "fast or difficult breathing." | "severe difficulty breathing" | |
| 6 | Fever and too weak to get out of bed | "fever and too weak to get out of bed." | "fever" | |
| 7 | Unconscious, does not answer | | "unconscious (does not answer)" | (labour list: "Loss of consciousness") |
| 8 | Severe vomiting | | "severe vomiting." | |
| 9 | Fluid leaking from the vagina (waters breaking) | (labour sign, C15: "waters have broken.", go to the facility) | | "Drainage of liquor" |
| 10 | Swelling of the whole body | (C15 "as soon as possible": "swelling of fingers, face, legs.") | | "Generalized body swelling" |
| 11 | Baby moving less (reduced fetal movements) | | | "Reduced foetal movements" |

WHO_PCPNC C15 also lists signs for going to the health centre as soon as possible (less urgent than "without waiting"): "fever.", "abdominal pain.", "feels ill.", "swelling of fingers, face, legs." (PDF p.58).

Key quotes:

- WHO_PCPNC C15, PDF p.58: "Advise to go to the hospital/health centre immediately, day or night, WITHOUT waiting if any of the following signs:"
- WHO_PCPNC Quick check, PDF p.22 (health-worker triage chart): the chart classes the signs as "EMERGENCY FOR WOMAN".
- KEMOH_OBSPERI p.65: "Counsel on possible complications during pregnancy, labour and postpartum period", followed by "Danger signs in pregnancy" (the list above).
- KEMOH_OBSPERI p.66: "Give advice on whom to call or where to go in case of any of the above complications / emergencies"
- KEMOH_OBSPERI p.173: "Any bleeding during pregnancy or labour is a danger sign."
- KEMOH_OBSPERI p.64-65: each woman makes an Individual Birth Plan, with emergency funds and transport ("Has means of transport been identified?", p.65).

Kenya p.65 also lists danger signs in labour and after birth (for example "Labour pains for more than 12 hours (sun rise to sunset)", "Ruptured membranes without labour for more than 12 hours", "Cord, arm or leg prolapse", and after birth "Excessive bleeding", "Fever", "Foul smelling discharge"). These fall outside the chatbot's four topics, except as emergency triggers.

### Swahili

No downloaded source held official Swahili danger-sign wording. The Kenya 2011 guideline is in English. Its only local-language words are food names (managu, terere, thabai, sukuma wiki, omena, p.40 and p.48). I did not obtain the MCH Handbook from an official site (search snippets describe the Handbook as bilingual English and Kiswahili, see Gaps). Any Swahili or Sheng keyword list for the red-flag filter is therefore my own wording. Label the list as such, and ideally have a Kiswahili-speaking health worker review the list.

---

## Kenyan emergency numbers and referral language

### 999 / 112 / 911: CONFIRMED (official source: National Police Service)

- Source KE_NPS_CHARTER: https://nationalpolice.go.ke/sites/default/files/2025-01/NPS%20Customer%20Service%20Charter.pdf (PDF p.1). Header: "Hotline: 999/112/911". Quote: "If you phone 999/112/911, we will try to answer your call immediately. We will let you know when we expect to arrive at the scene of the emergency."
- KE_NPS_CHARTER_POSTER (2025-07 poster, PDF p.1, same sentence) confirms the numbers.
- Caveat: these are the police emergency hotlines. The document does not say these numbers send ambulances. The emergency message gives "call 999, 112 or 911" as national emergency numbers, but never calls them ambulance lines.

### 719 (MOH): CONFIRMED (official source: Ministry of Health)

- Source KEMOH_DAILY_20260402: https://health.go.ke/sites/default/files/2026-04/MoH%20Daily_%202%20April%202026.pdf, PDF p.2 ("MOH DAILY NEWS BRIEF Page 2", Easter safety guidelines article).
- Quote: "We urge Kenyans to seek prompt medical care when unwell and to utilise available emergency helplines—719, 0729 471 414 and 0732 353 535— whenever urgent assistance is needed."
- Caveat: the source is a news brief (2 April 2026), not a standing directory page. The brief is the most recent official MOH statement I opened. The chatbot step uses "719" with this citation. The two mobile numbers are MOH-cited too, but longer and easier to mistype. Including them is the chatbot step's choice.

### 1195: not a health line

Search snippets describe 1195 as the national GBV helpline (Ministry of Gender). I did not open an official page confirming this, so the number is UNVERIFIED and stays out of the ANC emergency message.

### Referral language (Kenya MOH)

- "Give advice on whom to call or where to go in case of any of the above complications / emergencies" (KEMOH_OBSPERI p.66).
- WHO wording for the fixed emergency message: go to the hospital or health centre "immediately, day or night, WITHOUT waiting" (WHO_PCPNC C15, PDF p.58).
- Women bring their ANC card or mother-child booklet to all visits (KEMOH_OBSPERI p.66), and WHO_PCPNC C15 says to bring the home-based maternal record "even for an emergency visit" (PDF p.58).

---

## Context statistics (memo only, see research/context_statistics.csv)

- Maternal mortality ratio, Kenya, 2023: 379 per 100 000 live births (uncertainty 267-547). WHO GHO MDG_0000000026 (WHO_GHO_MMR).
- ANC 4+ visits, Kenya, 2022: 66.0% (WHO GHO WHS4_154, WHO_GHO_ANC4). The same value as the KDHS 2022 preferred estimate.
- KDHS 2022 ANC 4+ (RH_ANCN_W_N4P): 66.0% (two years before the survey, preferred), 67.3% (three years before the survey). (DHS_KE2022)
- KDHS 2022 ANC from a skilled provider (RH_ANCP_W_SKP): 97.9%. (DHS_KE2022)
- KEMOH_OBSPERI quotes older statistics (for example MMR 488 from KDHS 2008/09, p.5). These are out of date. Do not use them.

`notebooks/00_context_statistics.ipynb` checks these four figures against the raw WHO and DHS files.

---

## WHO and Kenya MOH differences (for data/validation/conflicts.md)

1. ANC schedule. WHO2016ANC E.7 (PDF p.119): at least 8 contacts (12, 20, 26, 30, 34, 36, 38, 40 weeks, Box 5 PDF p.123), and the 4-visit FANC model "is no longer recommended". KEMOH_OBSPERI (2011, p.61): at least 4 visits (FANC: under 16, 16-28, 28-32, 32-40 weeks). The Kenya document predates WHO 2016. A newer Kenyan guideline possibly adopted 8 contacts, but this is UNVERIFIED (not obtained). Suggested chatbot handling: state the WHO 8-contact schedule, say Kenya's 2011 national guideline set at least 4 visits, and tell users to follow the schedule their clinic gives them. The validation step and I decide under the brief rule "default to Kenya MOH for local context".
2. Timing of the first visit. WHO: first contact up to 12 weeks. Kenya 2011: first visit before 16 weeks.
3. Iron and folic acid. WHO A.2.1: 30-60 mg iron + 400 µg folic acid daily. Kenya 2011 p.44 and p.49: 60 mg iron + 400 µg folic acid daily (for 180 days, p.49). Consistent (Kenya picks the upper end of the WHO range). Dosing stays out of the chatbot in any case.
4. Calcium. WHO A.3: calcium supplements in populations with a low calcium intake (context-specific). Kenya 2011: only dietary calcium advice (RDA 1200 mg a day, food sources), no calcium supplement recommendation found. A difference of scope, not a direct contradiction.
5. Nausea. WHO D.1 recommends ginger, chamomile, vitamin B6 and/or acupuncture. Kenya 2011 section 8.1 gives dietary and lifestyle tips (small frequent meals, dry bread or crackers in the morning, avoid fatty foods and strong smells) and mentions "approved anti-nausea medication" if needed. The Kenya text does not mention ginger, chamomile or acupuncture. Complementary, not conflicting.
6. Nausea prevalence. WHO: about 70%. Kenya: 50-80%. Different figures, compatible ranges. Not for chatbot answers.
7. Danger signs. The lists overlap (bleeding, convulsions, severe headache, severe abdominal pain). WHO adds fast or difficult breathing, fever with weakness, severe vomiting (triage). Kenya adds drainage of liquor, generalized body swelling, reduced fetal movements. Recommendation: use the union of both lists.

---

## Gaps and UNVERIFIED items

1. Kenya MCH Handbook (Mother & Child Health Handbook, 2020 revision): NOT OBTAINED from an official site. Not on health.go.ke, the MOH guidelines portal (guidelines.health.go.ke API listing, 463 documents checked by title), or any .go.ke site found by web search. Copies exist only on non-government hosts (technet-21.org, kenyapaediatric.org), which are not allowed sources, so I did not download them. To add Kenyan danger-sign wording and Swahili terms, I need to download the official MCH Handbook PDF by hand into `data/raw/` (for example from the MOH Division of Reproductive and Maternal Health, or a scan of a printed copy).
2. Current Kenyan ANC or obstetric guideline (a reported 2022 update with 8 contacts): NOT OBTAINED, UNVERIFIED. The MOH guidelines portal holds only the 2011 edition. A manual download is needed if the MOH provides the update.
3. "Draft ANC Guidelines 2018 – Final Copy" on afro.who.int: the search engine labelled the document as Kenyan, but its foreword comes from the Government of the Republic of Zambia (Zambia Minister of Health). I deleted the file from `data/raw/` and do not use the file.
4. extranet.who.int/cpcd (WHO repository of national guidelines) returned HTTP 503. Not needed, since the Kenya 2011 guideline came directly from the MOH portal.
5. www.health.go.ke/faqs: opened (HTTP 200). The page lists no emergency or helpline numbers. Not registered.
6. 1195 helpline: UNVERIFIED (not opened on an official site). Not a health line according to search snippets. Do not use.
7. A national ambulance number: no official .go.ke source names a national ambulance number. 999, 112 and 911 are confirmed only as NPS police emergency hotlines. 719 is confirmed as an MOH emergency helpline.
8. WHO_PCPNC PDF page mapping: pypdf puts layered text from many charts onto PDF page 44. The citations above use PDF p.58 (C15) and p.22 (Quick check). The validation step confirms these by eye.
9. Printed page offset for WHO2016ANC (PDF - 18): checked on PDF pages 92, 119, 123 and 124 only.

## Download log (URLs fetched)

- WHO2016ANC: https://iris.who.int/server/api/core/bitstreams/9dccde13-3593-4a22-9237-61abe5a3c6b7/content (found through the DSpace API for handle 10665/250796. The classic `/bitstream/handle/.../9789241549912-eng.pdf` URL now returns an HTML app shell, not the PDF).
- WHO_PCPNC: https://iris.who.int/server/api/core/bitstreams/e9f751fd-6eab-42cb-9e0c-0eb86a0365bb/content
- WHO_AIETHICS2021: https://iris.who.int/server/api/core/bitstreams/f780d926-4ae3-42ce-a6d6-e898a5562621/content
- WHO_LMM2024: https://iris.who.int/server/api/core/bitstreams/e9e62c65-6045-481e-bd04-20e206bc5039/content
- KEMOH_OBSPERI: http://guidelines.health.go.ke:8000/media/Kenya_National_Guidelines_for_Quality_Obstetrics_and_Perinatal_Care.pdf (found through the portal API `http://guidelines.health.go.ke:8000/api/portal/guidelines/`, entry id 76, "National Guidelines for Quality Obstetrics and Perinatal Care 2011". Entry id 91 is a 2010 listing of a file with a similar name. Not downloaded.)
- Others: URLs as in `data/sources/source_registry.csv`.

Scripts: `research/scripts/iris_fetch.py` (WHO IRIS DSpace API download), `research/scripts/extract_pdf.py` (pypdf text extraction with page markers). I ran Python with `-E -P` (ignore environment variables, keep the script and current directory off the import path). Plain `-I` was unusable, because `-I` also hides the user site-packages holding `requests`.
