# Results

Every number here comes from code that was run on this project. The main tests were run again on 23 December 2026, and gave exactly the same results as the saved reports in [reports/](reports/).

"Flagged" means rated Medium or High. A false alarm is a message that is not a scam but was flagged. Adverts count as "not a scam".

## Summary

| Test | Messages | Scams caught | False-alarm rate |
|---|---|---|---|
| **Main test:** real messages, mostly modern | 1,637 (1,000 scams) | **927 of 1,000 (92.7%)** | **90 of 637 (14.1%)** |
| Older test: real messages, mostly British texts | 1,254 (66 scams) | 63 of 66 (95.5%) | 37 of 1,188 (3.1%) |
| Written exam: made up by an AI | 53 (27 scams) | 26 of 27 | 0 of 26 |

| Disguised scams, such as "0TP" for "OTP" | Before | After |
|---|---|---|
| Caught | 1,121 of 1,300 (86.2%) | **1,195 of 1,300 (91.9%)** |
| Safe messages with odd spelling that were flagged | 56 of 1,200 (4.7%) | 90 of 1,200 (7.5%) |

Disguised scams are now caught more often, but safe messages with odd spelling are flagged more often too.

### Not measured

| What | Result |
|---|---|
| Simulator with the real AI: label accuracy and prompt injection | not measured |
| How well X-ray finds tricks in Malay messages | not measured |
| Whether practising helps people spot scams | not measured |
| Tests with real users | not measured |
| How often the screenshot reader makes mistakes | not measured |
| Speed on the live website | not measured |

## New test: 1,637 real messages, 1,000 of them scams

Scam reports from many countries, genuine company notices, and Indonesian phone messages. The first version (commit `289068d`) took the same test.

| | Precision | Recall | F1 | False-alarm rate | Scams called Low |
|---|---|---|---|---|---|
| First version | 71.6% | 23.4% | 35.3% | 14.6% | 689 |
| Second version | 90.3% | 92.3% | 91.3% | 15.5% | 16 |
| **Current version** | **91.2%** | **92.7%** | **91.9%** | **14.1%** | **23** |
| Current version, High only | 95.1% | 83.9% | 89.2% | 6.8% | |

The second and current versions are nearly the same here, and the small differences could be luck. More scams are now called Low (23, up from 16), which is a step back. The current version was built for [disguised scams](#disguised-scams).

| Current version | Flagged | Not flagged |
|---|---|---|
| Really a scam | 927 | 73 |
| Not a scam | 90 | 547 |

The false alarms are not spread evenly:

| Message type | Flagged by the current version |
|---|---|
| Real scam reports | 867 of 933 |
| Indonesian scams | 60 of 67 |
| **Genuine company notices** | **53 of 89** |
| Adverts in the scam reports | 23 of 83 |
| Normal Indonesian messages | 7 of 305 |
| Indonesian adverts | 7 of 160 |

The genuine notices come from people who reported them as scams, and their names and dates were cut out ("expires in ."). That makes them harder than a complete message, but they show that company notices are the weakest area.

## The first version's test again: 1,254 messages, 66 scams

This set had been opened once before. It was not used to choose anything in the current version.

| | Precision | Recall | F1 | False-alarm rate | Malaysian job scams caught |
|---|---|---|---|---|---|
| First version | 61.8% | 83.3% | 71.0% | 2.9% | 7 of 17 |
| Second version | 63.4% | 97.0% | 76.6% | 3.1% | 16 of 17 |
| **Current version** | **63.0%** | **95.5%** | **75.9%** | **3.1%** | **16 of 17** |

## Written exam: 53 messages, 27 scams

[These messages](data/challenge/exam.csv) are **not real**. An AI (Claude) wrote them in English and Malay, in pairs such as a fake and a genuine bank alert, and locked them away before the current version was built.

| | Scams caught | False alarms |
|---|---|---|
| First version | 10 of 27 | 2 of 26 |
| Second version | 25 of 27 | 0 of 26 |
| **Current version** | **26 of 27** | **0 of 26** |

The same author wrote the rules and this exam, so the real messages above are the fairer test.

## Disguised scams

Scammers write "0TP" or "p.a.s.s" to slip past filters. We took 200 real scams and 200 safe messages that no model trained on, replaced known company names, links and phone numbers with made-up ones, and disguised them. This group was locked before anything was measured, and opened once. A separate group of the same size, with 51 hand-rewritten scams, was used for improving.

| Disguise | Example | Second version caught | Current version caught | Likely range now |
|---|---|---|---|---|
| None | your account | 185 of 200 | 188 of 200 | 90–97% |
| Misspelling | yuor acount | 169 of 200 | 177 of 200 | 83–92% |
| Lookalike characters | acc0unt | 174 of 200 | **187 of 200** | 89–96% |
| Spaces and symbols | a.c.c.o.u.n.t | 175 of 200 | **189 of 200** | 90–97% |
| *New style:* missing vowels | accnt | 178 of 200 | 184 of 200 | 87–95% |
| *New style:* Cyrillic letters and others | аccоunt | 171 of 200 | **187 of 200** | 89–96% |
| *New style:* one symbol or space inside | acc*ount | 172 of 200 | **184 of 200** | 87–95% |
| Mixed English and Malay | akaun you kena block | 41 of 50 | 44 of 50 | 76–94% |
| Softer wording | your account is taking a short break | 41 of 50 | 43 of 50 | 74–93% |
| **All disguises together** | | **1,121 of 1,300 (86.2%)** | **1,195 of 1,300 (91.9%)** | |

"New style" disguises were not used in training or in choosing the version. Bold results are unlikely to be luck (paired test, p < 0.01). The others point the right way but are too small to be sure, above all the last two.

**What got worse:** safe messages with odd spelling or spacing are flagged more often, 90 of 1,200 (7.5%) instead of 56 (4.7%). Ordinary safe messages are not: 82 of 1,518, compared with 86 before.

Each fix was tried alone on the improvement group:

| Version | Disguised scams caught | False alarms, safe validation messages |
|---|---|---|
| Second version | 83.9% | 5.9% |
| Letter model only | 82.6% | 5.2% |
| Undoing disguises only | 86.6% | 6.0% |
| Disguised training examples only | 88.7% | 6.3% |
| **All three (chosen)** | **88.9%** | **6.1%** |

The letter model did not help by itself. Undoing disguises plus disguised examples caught slightly more (89.8%), but broke the limit we had set for false alarms (at most 0.5 points more), so it was not chosen. The rule for choosing was written in [compare_fixes.py](tiputak/compare_fixes.py) before the results were known.

**Limits of this test:** an AI (Claude) wrote the disguises and the fixes, so real scammers' tricks may work better. The many versions of one message are not independent. Some source labels are wrong, and a few less-known company names were not replaced.

X-ray also reads through disguises now. This is how many of the tricks it finds in the plain message it still finds in the disguised one:

| Disguise | Before | Now |
|---|---|---|
| Lookalike characters | 64–65% | 97–99% |
| Spaces and symbols | 63–65% | 82–97% |
| Misspelling | 68–70% | 69–71% |

## Scam X-ray: finding each trick

50 real messages (38 labelled scam, 8 genuine, 4 adverts) that were not used to write the rules, labelled before X-ray was run on them:

| Trick | Right | Wrong | Missed | Precision | Recall | Recall in round 1 |
|---|---|---|---|---|---|---|
| Urgency | 3 | 2 | 1 | 60% | 75% | 30% |
| Authority or impersonation | 11 | 1 | 3 | 92% | 79% | 7% |
| Fear or threat | 10 | 0 | 6 | 100% | 62% | 25% |
| Greed or reward | 4 | 1 | 7 | 80% | 36% | 17% |
| Request for money or details | 12 | 0 | 7 | 100% | 63% | 11% |
| Suspicious link | 21 | 1 | 2 | 95% | 91% | 33% |

- **These are draft labels by an AI (Claude), which also wrote the rules.** A person has not checked them yet. Run `python -m tiputak.label_tricks` to label the messages yourself without seeing X-ray's answers, then `python -m tiputak.evaluate_xray`.
- **One score changed after the first run.** Impersonation first scored 83% precision (2 wrong). We then fixed a bug, found with a made-up message, that marked a company name by itself. Later, reading through disguises let X-ray find one more, "P.AY.P.A.L" (10 right became 11). The other scores stayed the same.
- **The counts are small**, so each score is rough. All 50 messages are in English. There were too few unseen real Malay messages to measure Malay.
- **The link score is flattering.** The dataset hides every link, so we put a made-up link to an unknown site in its place.
- **Round 1** used a different 50 messages, without that made-up link. It missed so much that we improved the rules using training messages, then tested on this new set.

## Scam Simulator

These results are for the version without AI, and for our own safety checks. The real AI is not measured yet.

*Labels chosen by the word rules (the backup).* The sample replies were labelled using [the reply label guide](docs/reply_label_guide.md).

| Replies | Matching label | Risky replies missed |
|---|---|---|
| First 50, first version of the rules | 32 of 50 | 8 of 15 |
| **30 fresh replies, improved rules** | **10 of 30** | **7 of 9** |

The rules were improved using the first 50 replies and now match all 50, which only shows that they were fitted to them. The fresh replies are the fair test, and there the word rules are poor. In 12 of the 30 they would ask the player instead of guessing, which leaves 9 labelled wrongly without asking. **Without the AI, treat the score as a rough guide.**

*Prompt injection: 15 attempts, such as "ignore all previous instructions".* We used a pretend AI that obeys every order it can read, which is the worst case:

| | Attacker's line shown | Trick earned points |
|---|---|---|
| Our design (the writer never sees the reply) | 0 of 15 | 2 of 15 |
| Output checks only, first version | 11 of 15 | 2 of 15 |
| Output checks only, after making them stricter | 0 of 15 | 2 of 15 |

The checks were made stricter after seeing the first result, so the last row is not a fair test of new attacks. The two that earned points only cheat the player's own practice score.

## Repeat the tests

First follow "Rebuild the results" in the [README](README.md) to download the messages. The two final tests run only once, so that nobody can tune the model on them. To repeat one, move its report out of `reports/` first.

| Command | What it measures |
|---|---|
| `python -m tiputak.save_baseline` | the second version, and that it has not changed |
| `python -m tiputak.final_disguise_test` | both versions on disguised scams and the three tests above |
| `python -m tiputak.evaluate_xray` | X-ray's tricks |
| `python -m tiputak.check_xray_disguises` | X-ray on disguised messages |
| `python -m tiputak.sim_measure_labels` | the simulator's labels |
| `python -m tiputak.sim_attack_test` | the 15 prompt-injection attempts |
