# TipuTak?

Paste a suspicious message in English or Malay and get a risk rating, the warning signs, and safe next steps. The feedback is in the language you choose on the page, whatever language the message is in.

**This is guidance, not a guarantee. It still misses some scams and wrongly flags some genuine company messages (see [Results](#results)).**

![Scam X-ray marking the tricks in a fake parcel message](docs/demo.png)

## How it works

1. **Common disguises are undone** for the checks only: "0TP" is read as "OTP" and "p.a.s.s" as "pass". A change is made only if it gives a word seen in the training messages, so "RM50" and "4G" stay as they are.
2. **Three small models** score the message. One counts telling words and word pairs, and one counts short runs of letters, which helps with odd spelling. They share half of the score. The third, the other half, uses [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), a language model that turns a message into numbers describing its meaning, so it copes with new wording and with Malay.
3. **Written rules** in English and Malay look for clear signs, such as asking for an OTP, "keep this secret", upfront fees and fake bank links.
4. **High** and **Medium** need a high score or clear signs. **Low** needs a low score *and* no warning signs.
5. When the model and rules disagree, the text is unclear, or a link is unknown, the answer is **Not sure** instead of a guess.

Users can also upload a screenshot. The text is read in the server's memory and shown for correction before it is checked.

The checker runs entirely on the computer that hosts the app. Messages are not stored, and links are never opened. Only the [Scam Simulator](#scam-simulator) can use an outside AI, and only if you add a key.

## Scam X-ray

After each check, the page shows the original message with every trick coloured **and** labelled: urgency, authority or impersonation, fear or threat, greed or reward, request for money or details, and suspicious link. Tap a phrase, or read the list below it, to see what the trick means and what to do, in English or Malay.

It gives two separate answers:

- **Warning signs found**: phrases that matched our written rules, with their exact positions.
- **Words that influenced the AI**: each word's TF-IDF value times its logistic regression weight. This explains the word model only, which is a quarter of the AI. The rest looks at letter patterns and the overall meaning, and cannot be shown word by word.

If nothing is found, the page says so, and that this does not mean the message is safe. Pasted HTML is shown as plain text, and the display uses no JavaScript. X-ray does not change the risk rating: the scores and ratings of 5,539 messages were identical before and after it was added. Disguised words are highlighted exactly as they were pasted.

## Scam Simulator

Practise by chatting with a pretend scammer, in English or Malay, at three difficulties. There are three scenarios: a held parcel, a fake job and a bank call. At the end you get a score out of 100 and a replay showing each trick, what you did and a safer reply. "Training simulation" is always on screen.

- **The plan is fixed.** Each scenario lists its stages, tricks and facts in [sim_scenarios.py](tiputak/sim_scenarios.py). An AI may reword the lines, but never picks what happens next. All companies, people and links are made up.
- **The code calculates the score**, in [sim_score.py](tiputak/sim_score.py). The AI only picks a label for each reply from a fixed list. After any risky reply, the score cannot go above 50.
- **Private numbers are hidden first.** Anything that looks like an OTP, card, phone, IC or account number is masked before it is kept or sent to the AI. Names, addresses and passwords made only of letters are not caught, so the page tells people not to type real details.
- **The AI that writes never sees what the user typed.** It gets only a label and a topic from fixed lists. Its line is then checked for real companies, other links, phone numbers and missing facts. If a check fails, the scripted line is used.
- **Limits:** 300 characters for each reply, 8 replies for each chat and 5 chats for each visit. Refreshing the page starts a new visit, so also set a spending limit with the AI provider.
- **It always works.** Without a key, or if the AI fails, the scripted version takes over. If it does not understand a reply to a request, it asks the player what they meant.

### Turn on the AI (optional)

It uses Claude Haiku 5.5. Create the file `.streamlit/secrets.toml`, which Git and Docker ignore, with this line:

```toml
ANTHROPIC_API_KEY = "your key"
```

Then restart the website. On Streamlit Community Cloud, paste the same line under **Settings > Secrets**. Masked replies are then sent to Anthropic.

### Simulator results

**The real AI has not been measured yet, because no key was available.** These results are for the backup and our own checks.

*Labels chosen by the word rules (the backup).* An AI (Claude) wrote the sample replies and chose the labels they are compared with. No person has checked them, so these results show agreement with Claude's labels, not with a person's.

| Replies | Same label as Claude | Risky replies missed |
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

```powershell
python -m tiputak.sim_label_replies    # optional: label the 50 replies yourself
python -m tiputak.sim_measure_labels   # compare the labels, and the AI if a key is saved
python -m tiputak.sim_attack_test      # the 15 attempts, and the AI if a key is saved
```

## Results

"Flagged" means Medium or High. Every choice was made on the validation messages. Each version took each test once, after its choices were made.

### New test: 1,637 real messages, 1,000 of them scams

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

### The first version's test again: 1,254 messages, 66 scams

This set had been opened once before. It was not used to choose anything in the current version.

| | Precision | Recall | F1 | False-alarm rate | Malaysian job scams caught |
|---|---|---|---|---|---|
| First version | 61.8% | 83.3% | 71.0% | 2.9% | 7 of 17 |
| Second version | 63.4% | 97.0% | 76.6% | 3.1% | 16 of 17 |
| **Current version** | **63.0%** | **95.5%** | **75.9%** | **3.1%** | **16 of 17** |

### Written exam: 53 messages, 27 scams

[These messages](data/challenge/exam.csv) are **not real**. An AI (Claude) wrote them in English and Malay, in pairs such as a fake and a genuine bank alert, and locked them away before the current version was built.

| | Scams caught | False alarms |
|---|---|---|
| First version | 10 of 27 | 2 of 26 |
| Second version | 25 of 27 | 0 of 26 |
| **Current version** | **26 of 27** | **0 of 26** |

The same author wrote the rules and this exam, so the real messages above are the fairer test.

### Disguised scams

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

### Scam X-ray: finding each trick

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

## Limitations

- **Genuine company notices are often flagged**, as shown above. There are few public examples of real ones to learn from.
- **Very little real Malay scam data.** There are only 32 real Malaysian scams, all about jobs. For the rest, the model relies on English and Indonesian examples having a similar meaning.
- **Quiet scams are hard.** A "wrong number" or romance scam can look like a normal chat at first.
- **Many labels come from AI.** The scam reports were labelled by their publishers with help from AI, and Claude labelled the 642 UCI spam messages using [the label guide](docs/label_guide.md). Some are wrong: we found genuine receipts labelled as scams.
- **More than half of the new training messages were written by AI** (17,116 of 31,016). They come from Scam Shield, are used only for training, and never count in the real-message results.
- **Disguises still work sometimes**, above all misspellings, softer wording and mixed languages. Safe messages with odd spelling are also flagged more often.
- **X-ray misses tricks**, especially rewards, misspelled words, and brands that are not on its list. It can also mark a genuine company's link or wording.
- **The simulator's backup often misreads replies**, and the real AI has not been measured yet.
- **No scam type is shown.** The labels are not reliable enough yet.

## Mistakes and what they taught us

- **A shortcut in the data.** UCI hides numbers in normal messages as `&lt;#&gt;`, and the model learned that mark as proof of safety. It is now treated as an ordinary number.
- **A bad first split.** The first Malaysian split had no Malay scams in the test set. It was redone before any training.
- **The first test set hid the biggest problem.** The first version scored 83% recall on mostly British texts from the 2000s, then caught only 23% of modern scams. A test only tells you about messages like the ones in it.
- **"Free money" and "we will obtain your OTP" were rated Low.** Low only meant that nothing was recognised. Low now needs a low score and no warning signs.
- **A genuine bank alert was rated Medium.** The training data had almost no genuine bank messages, so bank words alone looked suspicious.
- **Another shortcut in the data.** The real scam reports had names and dates cut out, but normal messages did not, so the model learned "text with gaps = scam". We now cut the same gaps into half of the written normal messages.
- **The model was jumpy.** Small training changes flipped borderline messages. Averaging five copies made it steadier.

- **Copying a disguise can break the data.** Our first disguised training copies also scrambled the dataset's own marks, such as `<PHONE_NUMBER>`. We found it by reading the examples, and restarted before any result was used.

The best next step is more real Malaysian messages, both scams and genuine notices.

## Run it

The first check downloads the language model (about 490 MB). After that it works without the internet.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py          # website
uvicorn api:app               # API, with docs at http://127.0.0.1:8000/docs
```

With Docker:

```powershell
docker build -t tiputak .
docker run -p 8501:8501 tiputak      # add -v "${PWD}/.streamlit/secrets.toml:/app/.streamlit/secrets.toml:ro" for the simulator's AI
docker run -p 8000:8000 tiputak uvicorn api:app --host 0.0.0.0 --port 8000
```

The Docker image has not been built or tested yet.

### Rebuild the results

```powershell
python -m pip install -r requirements-dev.txt
python -m tiputak.download_data
python -m tiputak.malaysian_data
python -m tiputak.build_dataset
python -m tiputak.modern_data         # downloads about 15 MB of messages
python -m tiputak.train_model         # about 20 minutes the first time
python -m pytest
```

Full numbers are in [reports/](reports/). `python -m tiputak.train_transformer` repeats an older experiment that the website does not use. The splits in `data/labels/` should not change.

### Improve the data

```powershell
python -m tiputak.review_labels   # check the draft labels
python -m tiputak.add_message     # add a real message, with personal details removed
python -m tiputak.label_tricks    # label tricks to test the Scam X-ray
python -m tiputak.save_baseline   # check that the saved old model still behaves the same
python -m tiputak.measure_disguises    # the second version on the improvement group
python -m tiputak.compare_fixes        # try each fix (about 20 minutes)
python -m tiputak.check_xray_disguises # X-ray on disguised messages
```

## Deploy for free

1. Push this repository to GitHub.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io) and create an app from the repository.
3. Choose `app.py` as the main file and Python 3.12 in the advanced settings.

The app needs roughly 1 GB of memory because of the language model, so a free plan may be too small. This has not been tested.

`packages.txt` lists the system libraries the screenshot reader needs there.

## Data and credits

- [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) by Tiago A. Almeida and José María Gómez Hidalgo.
- [OfferCheck](https://github.com/ShermaineYap/offercheck) by Shermaine Yap (MIT licence): 78 real Malaysian messages. Its made-up training messages are not used here.
- [Scam Shield](https://huggingface.co/datasets/rasheq/scam-shield-sms) (CC BY 4.0), which includes:
  - Agarwal et al., [Fishing for Smishing](https://doi.org/10.1145/3730567.3764431), ACM IMC 2025 (CC BY 4.0).
  - Nahapetyan et al., On SMS Phishing Tactics and Infrastructure, IEEE S&P 2024 (MIT).
  - Messages written by AI for that dataset.
- [Indonesian SMS Spam Filtering](https://github.com/agustinustheo/indonesian-sms-spam-filtering) by Agustinus Theodorus and contributors, and the Indonesian SMS set by Ferdila Rahmi and Yudi Wibisono that it includes (both CC BY-SA 4.0).
- [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) by Wang et al. (MIT).
- [Tatoeba](https://tatoeba.org) (CC BY 2.0 FR): 500 Malay sentences. Each row in `data/labels/malay_everyday.csv` keeps its Tatoeba ID.
- The three examples on the website were written for the demo and are not training data.
