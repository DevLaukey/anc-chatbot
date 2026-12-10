# WHO and Kenya MOH: differences and conflicts

The validation step wrote this file on 2026-12-09. The step checked each quote below by extracting the page again from the PDF in `data/raw/` with pypdf. Page numbers are PDF page indices. Printed page numbers appear where they differ.

Rule from my project brief (section 2): when WHO and Kenya MOH differ, record both sides and default to Kenya MOH for local context.

Sources:

- WHO2016ANC: WHO recommendations on antenatal care for a positive pregnancy experience, 2016.
- WHO_PCPNC: WHO Pregnancy, childbirth, postpartum and newborn care: a guide for essential practice, 3rd ed., 2015.
- KEMOH_OBSPERI: Kenya National Guidelines for Quality Obstetrics and Perinatal Care. The official MOH guidelines portal (guidelines.health.go.ke, entry 76) lists the guideline as published 2011, second edition, state "CURRENT". PDF page = printed page.

---

## 1. Number of antenatal contacts (real conflict)

| | WHO2016ANC | KEMOH_OBSPERI |
|---|---|---|
| Minimum | 8 contacts. Rec E.7, PDF p.119 / printed p.101: "Antenatal care models with a minimum of eight contacts are recommended to reduce perinatal mortality and improve women's experience of care." | 4 visits. FANC, Schedule of Visits, p.61: "the pregnant woman should attend a minimum of four comprehensive personalized antenatal visits spread out during the entire pregnancy". |
| View of the other model | E.7 Remarks, PDF p.119: "the four-visit focused ANC (FANC) model does not offer women adequate contact with health-care practitioners and is no longer recommended." | p.61: "Women can benefit from just a few antenatal visits, as long as those visits are thorough." Side note: "Depending on individual need, some women will require additional visits." |

Why the two differ: the Kenya guideline (2011) predates WHO 2016. Reports mention a newer Kenyan guideline, possibly with 8 contacts, but I did not obtain the newer guideline from an official site. Its content stays UNVERIFIED (see `docs/STEPS.md`, Step 1 gaps).

Decision (Kenya MOH default for local context): the chatbot presents the Kenya schedule (at least 4 visits, KB010 to KB012) as the national guideline. The chatbot also says WHO (2016) recommends at least 8 contacts (KB013 to KB016), and always tells the user to follow the schedule her own clinic gives her. All these entries end with this advice. The chatbot must never call 4 visits "enough" in a way which discourages extra visits her clinic asks for.

## 2. Timing of visits and contacts (real conflict, follows from 1)

| Visit | WHO2016ANC 2016 model (Box 5, PDF p.123 / printed p.105) | KEMOH_OBSPERI FANC (p.61) |
|---|---|---|
| First | up to 12 weeks | before 16 weeks |
| Then | 20, 26 weeks (2nd trimester), 30, 34, 36, 38, 40 weeks (3rd trimester) | 16-28 weeks, 28-32 weeks, 32-40 weeks |
| After the due date | "Return for delivery at 41 weeks if not given birth." | not stated in the FANC schedule |

WHO's own description of the four-visit FANC model (E.7 Remarks PDF p.119: first visit before 12 weeks, about 26, about 32, 36-38 weeks. Box 5: 8-12, 24-26, 32, 36-38 weeks) differs from Kenya's FANC windows (under 16, 16-28, 28-32, 32-40 weeks). The chatbot must not describe Kenya's schedule with WHO's FANC timings.

Decision: Kenya timings for local context (KB011). WHO timings only with a WHO label (KB014, KB015).

## 3. Danger signs in pregnancy (different lists, no contradiction)

| Sign | WHO_PCPNC C15 PDF p.58 "go ... immediately, day or night, WITHOUT waiting" | WHO_PCPNC C15 PDF p.58 "as soon as possible" | WHO_PCPNC Quick check PDF p.22 "EMERGENCY FOR WOMAN" | KEMOH_OBSPERI p.65 "Danger signs in pregnancy" |
|---|---|---|---|---|
| Vaginal bleeding | yes | | yes ("bleeding") | yes ("Bleeding per vagina") |
| Convulsions | yes | | yes | yes |
| Severe headache | with blurred vision | | "headache and visual disturbance" | yes ("Severe headaches", no vision qualifier) |
| Severe abdominal pain | yes | abdominal pain | yes | yes |
| Fever | "fever and too weak to get out of bed" | fever | yes | not listed |
| Fast or difficult breathing | yes | | "severe difficulty breathing" | not listed |
| Swelling | | "swelling of fingers, face, legs" | | "Generalized body swelling" (a danger sign) |
| Waters breaking, fluid leaking | listed under labour signs ("waters have broken": go to facility) | | | "Drainage of liquor" (a danger sign) |
| Reduced fetal movements | not in C15 | | | yes ("Reduced foetal movements") |
| Unconscious, looks gravely ill, severe vomiting | | "feels ill" | yes | not listed |

Differences: Kenya adds reduced fetal movements and drainage of liquor as pregnancy danger signs. WHO C15 adds fever and breathing difficulty. WHO treats swelling as "go as soon as possible", while Kenya lists generalized swelling as a danger sign.

Decision: Kenya MOH for local context. For safety, the emergency filter (the chatbot step) uses the union of both lists. The union is the more cautious choice and agrees with both sources. No source says any of these signs is safe to leave until later. KB029 to KB035 keep each list attributed to its own source.

## 4. Iron and folic acid dose (no conflict for the chatbot)

- WHO2016ANC Rec A.2.1, PDF p.41 / printed p.23: daily oral iron, 30-60 mg elemental iron and 400 µg folic acid.
- KEMOH_OBSPERI p.49 (Essential Nutrition Actions table): "Take 60 mg of iron and 400µg of folic acid every day for 180 days". p.44, general recommendations: "60mg of iron and 400 µg folic acid every day".

Kenya uses the top of the WHO range. The chatbot gives no doses (brief section 1), so the difference has no effect on answers. KB021 to KB023 contain no doses.

## 5. Calcium (difference of scope)

- WHO2016ANC Rec A.3, PDF p.45 / printed p.27: "In populations with low dietary calcium intake, daily calcium supplementation ... is recommended for pregnant women to reduce the risk of pre-eclampsia. (Context-specific recommendation)".
- KEMOH_OBSPERI s.4.2.5, p.44: dietary calcium advice only (milk, fermented milk, yoghurt, cheese, sardines, and p.48 "sardines (Omena)"). A text search of the whole Kenya extract for "calcium supplement" and "calcium tablet" found no supplement recommendation.

Decision: Kenya default. The knowledge base gives food sources only (KB027). Any question about calcium tablets or doses goes to the medication refusal path.

## 6. Nausea and vomiting (complementary)

- WHO2016ANC Rec D.1, PDF p.92 / printed p.74: recommends ginger, chamomile, vitamin B6 and/or acupuncture. About 70% of women are affected.
- KEMOH_OBSPERI s.8.1, p.49-50: dietary and lifestyle tips. "Fifty to eighty percent of pregnant women experience nausea and vomiting". Mentions "approved anti-nausea medication" without naming one. No mention of ginger, chamomile or acupuncture.

No contradiction: the WHO figure of 70% sits inside Kenya's range of 50-80%. The knowledge base keeps both, each attributed (KB001 to KB003 and KB009 WHO, KB004 to KB008 Kenya).

## 7. Caffeine and tea (different emphasis)

- WHO2016ANC Rec A.10, PDF p.56 / printed p.38: reduce caffeine only for women with a high intake (over 300 mg a day).
- KEMOH_OBSPERI p.40 and p.49: restrict tea, coffee and cocoa, above all with or right after meals, because they reduce iron absorption.

Compatible. The knowledge base keeps KB026 (Kenya: avoid tea and coffee with meals) and KB028 (WHO: cut down when intake is high), each attributed.

## 8. Weight gain (not in the knowledge base)

- WHO2016ANC A.1.1 Remarks, PDF p.33: the target gain depends on pre-pregnancy BMI (for example 11.5-16 kg for a normal BMI).
- KEMOH_OBSPERI p.44: "Weight gain: 12–16 kg throughout the course of pregnancy".

The knowledge base leaves weight gain out. Weight targets need an individual assessment, so the chatbot refers the user to a health worker.
