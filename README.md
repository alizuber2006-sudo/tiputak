# TipuTak?

Paste a suspicious message in English or Malay and get a risk rating, the warning signs, and safe next steps. The feedback is in the language you choose on the page, whatever language the message is in.

**This is guidance, not a guarantee. It still misses some scams and wrongly flags some genuine company messages (see [Results](#results)).**

![Scam X-ray marking the tricks in a fake parcel message](docs/demo.png)

## How it works

1. **Two small models** score the message, and we use the average. One counts telling words and word pairs. The other uses [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), a language model that turns a message into numbers describing its meaning, so it copes with new wording and with Malay.
2. **Written rules** in English and Malay look for clear signs, such as asking for an OTP, "keep this secret", upfront fees and fake bank links.
3. **High** and **Medium** need a high score or clear signs. **Low** needs a low score *and* no warning signs.
4. When the model and rules disagree, the text is unclear, or a link is unknown, the answer is **Not sure** instead of a guess.

Users can also upload a screenshot. The text is read in the server's memory and shown for correction before it is checked.

Everything runs on the computer that hosts the app. Messages are not stored, and links are never opened.

## Scam X-ray

After each check, the page shows the original message with every trick coloured **and** labelled: urgency, authority or impersonation, fear or threat, greed or reward, request for money or details, and suspicious link. Tap a phrase, or read the list below it, to see what the trick means and what to do, in English or Malay.

It gives two separate answers:

- **Warning signs found**: phrases that matched our written rules, with their exact positions.
- **Words that influenced the AI**: each word's TF-IDF value times its logistic regression weight. This explains the word model only, which is half of the AI. The other half looks at the overall meaning and cannot be shown word by word.

If nothing is found, the page says so, and that this does not mean the message is safe. Pasted HTML is shown as plain text, and the display uses no JavaScript. X-ray does not change the risk rating: the scores and ratings of 5,539 messages were identical before and after it was added.

## Results

"Flagged" means Medium or High. Every choice was made on the validation messages. Each test below was opened once, after that.

### New test: 1,637 real messages, 1,000 of them scams

Scam reports from many countries, genuine company notices, and Indonesian phone messages. The first version (commit `289068d`) took the same test.

| | Precision | Recall | F1 | False-alarm rate | Scams called Low |
|---|---|---|---|---|---|
| First version | 71.6% | 23.4% | 35.3% | 14.6% | 689 |
| **Current version** | **90.3%** | **92.3%** | **91.3%** | **15.5%** | **16** |
| Current version, High only | 95.4% | 82.2% | 88.3% | 6.3% | |

| Current version | Flagged | Not flagged |
|---|---|---|
| Really a scam | 923 | 77 |
| Not a scam | 99 | 538 |

The false alarms are not spread evenly:

| Message type | Flagged by the current version |
|---|---|
| Real scam reports | 864 of 933 |
| Indonesian scams | 59 of 67 |
| **Genuine company notices** | **56 of 89** |
| Adverts in the scam reports | 28 of 83 |
| Normal Indonesian messages | 8 of 305 |
| Indonesian adverts | 7 of 160 |

The genuine notices come from people who reported them as scams, and their names and dates were cut out ("expires in ."). That makes them harder than a complete message, but they show that company notices are the weakest area.

### The first version's test again: 1,254 messages, 66 scams

This set had been opened once before. It was not used to choose anything in the current version.

| | Precision | Recall | F1 | False-alarm rate | Malaysian job scams caught |
|---|---|---|---|---|---|
| First version | 61.8% | 83.3% | 71.0% | 2.9% | 7 of 17 |
| **Current version** | **63.4%** | **97.0%** | **76.6%** | **3.1%** | **16 of 17** |

### Written exam: 53 messages, 27 scams

[These messages](data/challenge/exam.csv) are **not real**. An AI (Claude) wrote them in English and Malay, in pairs such as a fake and a genuine bank alert, and locked them away before the current version was built.

| | Scams caught | False alarms |
|---|---|---|
| First version | 10 of 27 | 2 of 26 |
| **Current version** | **25 of 27** | **0 of 26** |

Of the two it missed, one was a "wrong number" chat rated Low and the other was rated Not sure. The same author wrote the rules and this exam, so the real messages above are the fairer test.

### Scam X-ray: finding each trick

50 real messages (38 labelled scam, 8 genuine, 4 adverts) that were not used to write the rules, labelled before X-ray was run on them:

| Trick | Right | Wrong | Missed | Precision | Recall | Recall in round 1 |
|---|---|---|---|---|---|---|
| Urgency | 3 | 2 | 1 | 60% | 75% | 30% |
| Authority or impersonation | 10 | 1 | 4 | 91% | 71% | 7% |
| Fear or threat | 10 | 0 | 6 | 100% | 62% | 25% |
| Greed or reward | 4 | 1 | 7 | 80% | 36% | 17% |
| Request for money or details | 12 | 0 | 7 | 100% | 63% | 11% |
| Suspicious link | 21 | 1 | 2 | 95% | 91% | 33% |

- **These are draft labels by an AI (Claude), which also wrote the rules.** A person has not checked them yet. Run `python -m tiputak.label_tricks` to label the messages yourself without seeing X-ray's answers, then `python -m tiputak.evaluate_xray`.
- **One score changed after the first run.** Impersonation first scored 83% precision (2 wrong). We then fixed a bug, found with a made-up message, that marked a company name by itself. The other scores stayed the same.
- **The counts are small**, so each score is rough. All 50 messages are in English. There were too few unseen real Malay messages to measure Malay.
- **The link score is flattering.** The dataset hides every link, so we put a made-up link to an unknown site in its place.
- **Round 1** used a different 50 messages, without that made-up link. It missed so much that we improved the rules using training messages, then tested on this new set.

## Limitations

- **Genuine company notices are often flagged**, as shown above. There are few public examples of real ones to learn from.
- **Very little real Malay scam data.** There are only 32 real Malaysian scams, all about jobs. For the rest, the model relies on English and Indonesian examples having a similar meaning.
- **Quiet scams are hard.** A "wrong number" or romance scam can look like a normal chat at first.
- **Many labels come from AI.** The scam reports were labelled by their publishers with help from AI, and Claude labelled the 642 UCI spam messages using [the label guide](docs/label_guide.md). Some are wrong: we found genuine receipts labelled as scams.
- **More than half of the new training messages were written by AI** (17,116 of 31,016). They come from Scam Shield, are used only for training, and never count in the real-message results.
- **X-ray misses tricks**, especially rewards, unusual spelling such as "P.AY.P.A.L", and brands that are not on its list. It can also mark a genuine company's link or wording.
- **No scam type is shown.** The labels are not reliable enough yet.

## Mistakes and what they taught us

- **A shortcut in the data.** UCI hides numbers in normal messages as `&lt;#&gt;`, and the model learned that mark as proof of safety. It is now treated as an ordinary number.
- **A bad first split.** The first Malaysian split had no Malay scams in the test set. It was redone before any training.
- **The first test set hid the biggest problem.** The first version scored 83% recall on mostly British texts from the 2000s, then caught only 23% of modern scams. A test only tells you about messages like the ones in it.
- **"Free money" and "we will obtain your OTP" were rated Low.** Low only meant that nothing was recognised. Low now needs a low score and no warning signs.
- **A genuine bank alert was rated Medium.** The training data had almost no genuine bank messages, so bank words alone looked suspicious.
- **Another shortcut in the data.** The real scam reports had names and dates cut out, but normal messages did not, so the model learned "text with gaps = scam". We now cut the same gaps into half of the written normal messages.
- **The model was jumpy.** Small training changes flipped borderline messages. Averaging five copies made it steadier.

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
docker run -p 8501:8501 tiputak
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
