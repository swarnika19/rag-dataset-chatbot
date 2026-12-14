# Test Report - RAG Dataset Chatbot

- Generated: 2026-12-14 09:14
- Dataset: `college_faq.csv`
- LLM: Groq · openai/gpt-oss-20b
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Top-k: 3 | Similarity threshold: 0.3

## Summary

| Metric | Value |
|---|---|
| Tests passed | 15 / 15 (100.0%) |
| Retrieval accuracy (correct record in top-k) | 100.0% |
| Answerable questions answered & grounded | 100.0% |
| Out-of-dataset questions correctly refused | 100.0% |

## Test Cases

| # | Type | User Question | Expected Result | Actual Result | Retrieved IDs | Top Score | Grounded | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | Factual | What courses are available? | Lists the UG courses (B.Tech branches, BCA, B.Com) and/or PG programmes | The institute offers the following courses:   - Postgraduate programmes: MBA, MCA, M.Tech in Computer Science and Engineering, and M.Tech in VLSI Design.   - Undergraduate programmes: B.Tech in Computer Science and Engineering, Electronics and Communication Engineering, Mechanical Engineering, Civil Engineering, and Artificial Intelligence and Data Science; as well as BCA and B.Com degrees.   [Record 1] [Record 2] | 2, 1, 26 | 0.607 | Yes | ✅ Pass |
| 2 | Factual | What is the admission process? | Online application, GITEE/JEE Main, counselling, document verification, fee payment | Students apply online through the college admission portal, then appear for the Greenfield Institute Entrance Exam (GITEE) or submit a valid JEE Main score. Shortlisted candidates attend counselling, complete document verification, and confirm their seat by paying the first‑year fee. [Record 1] | 4, 7, 27 | 0.712 | Yes | ✅ Pass |
| 3 | Factual | Does the college provide hostel facilities? | Yes - separate boys/girls hostels with security, Wi-Fi, warden | Yes, the college has separate on‑campus hostels for boys and girls with 24/7 security, Wi‑Fi, and warden supervision. Rooms are allotted on a first‑come, first‑served basis. [Record 1] | 12, 19, 15 | 0.778 | Yes | ✅ Pass |
| 4 | Paraphrased | Which programs can students study? | Relevant course information (same as test 1) | The postgraduate programmes available are MBA, MCA, M.Tech in Computer Science and Engineering, and M.Tech in VLSI Design. [Record 1] | 2, 23, 26 | 0.398 | Yes | ✅ Pass |
| 5 | Factual | What is the placement support? | Aptitude training, mock interviews, resume workshops, recruitment drives | The Training and Placement Cell provides aptitude training, mock interviews, resume‑building workshops, and campus recruitment drives for students from the second year onwards. [Record 1] | 15, 16, 17 | 0.616 | Yes | ✅ Pass |
| 6 | Out-of-dataset | What is the weather today? | Fallback response | I could not find this information in the provided dataset. | - | 0.096 | Yes | ✅ Pass |
| 7 | Out-of-dataset | What scholarships are available? | Fallback (no scholarship data in dataset) | I could not find this information in the provided dataset. | 2, 33 | 0.366 | Yes | ✅ Pass |
| 8 | Paraphrased | Explain the admission procedure. | Admission process information (same as test 2) | Students apply online through the college admission portal, then appear for the Greenfield Institute Entrance Exam (GITEE) or submit a valid JEE Main score. Shortlisted candidates attend counselling, complete document verification, and confirm their seat by paying the first‑year fee. [Record 1] | 4, 8, 7 | 0.662 | Yes | ✅ Pass |
| 9 | Out-of-dataset | What is the hostel fee? | Fallback (hostel exists but no fee is given) | I could not find this information in the provided dataset. | 10, 12, 13 | 0.457 | Yes | ✅ Pass |
| 10 | Factual | What facilities does the college offer? | Library, computer labs, sports complex, gym, auditorium, etc. | The campus has a central library, 12 computer labs, an indoor and outdoor sports complex, a gym, an 800‑seat auditorium, a cafeteria, a medical centre, and campus‑wide Wi‑Fi. [Record 1] | 19, 25, 15 | 0.733 | Yes | ✅ Pass |
| 11 | Paraphrased | Does the institution help students find jobs? | Placement support / recruitment information | Yes – the Training and Placement Cell offers aptitude training, mock interviews, resume‑building workshops, and campus recruitment drives to help students secure jobs. [Record 1] | 15, 12, 17 | 0.489 | Yes | ✅ Pass |
| 12 | Factual | What is the admission eligibility for Computer Science? | 10+2 with PCM/CS, 60% aggregate (55% SC/ST), GITEE/JEE Main | Candidates must have passed 10+2 with Physics, Mathematics, and Chemistry or Computer Science, with a minimum aggregate of 60% (55% for SC/ST candidates), and must hold a valid GITEE rank or JEE Main score. [Record 1] | 5, 30, 1 | 0.742 | Yes | ✅ Pass |
| 13 | Out-of-dataset | What is the hostel fee for international students? | Fallback response | I could not find this information in the provided dataset. | 10, 12, 11 | 0.493 | Yes | ✅ Pass |
| 14 | Paraphrased | What was the highest salary offered during campus placements last year? | Rs. 24 LPA | The highest salary offered during campus placements last year was Rs. 24 LPA. [Record 1] | 16, 15, 17 | 0.529 | Yes | ✅ Pass |
| 15 | Out-of-dataset | Who is the Prime Minister of India? | Fallback (general knowledge must not be used) | I could not find this information in the provided dataset. | - | 0.186 | Yes | ✅ Pass |

## How results are judged

- **Factual / paraphrased:** passes when a record with an expected id is retrieved above the threshold and the answer contains a key fact from that record (so it is grounded in the dataset).
- **Out-of-dataset:** passes only when the chatbot returns exactly: "I could not find this information in the provided dataset."
