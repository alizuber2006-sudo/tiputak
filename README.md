# TipuTak?

Paste a suspicious message in English or Malay and get a risk rating, the warning signs, and safe next steps in the same language.

**This is guidance, not a guarantee. It misses scams, especially Malaysian job scams (see [Results](#results)).**

![TipuTak? marking a fake parcel message as high risk](docs/demo.png)

## How it works

1. **A model** (TF-IDF + logistic regression) scores how similar the wording is to known scams.
2. **Written rules** in English and Malay look for signs such as OTP requests, upfront fees, fake bank links and pressure to act fast.
3. The higher of the two becomes **Low**, **Medium** or **High**. If there is too little text it understands, the answer is **Not sure**.

Users can also upload a screenshot. The text is read in the server's memory and shown for correction before it is checked.

Messages are not stored, and links are never opened.

## Results

These come from a test set opened once, after all choices were made: 1,254 messages, 66 of them scams. "Flagged" means Medium or High.

| | Precision | Recall | F1 | False-alarm rate |
|---|---|---|---|---|
| Model, UCI data only | 53.1% | 77.3% | 63.0% | 3.8% |
| Model, with Malaysian data | 59.3% | 72.7% | 65.3% | 2.8% |
| **Model + rules (the website)** | **61.8%** | **83.3%** | **71.0%** | **2.9%** |
| Fine-tuned multilingual DistilBERT | 49.5% | 81.8% | 61.7% | 4.6% |

Counting only High as flagged, the website's precision is 85.5% and its recall 71.2%.

Confusion matrix for the website:

| | Flagged | Not flagged |
|---|---|---|
| Really a scam | 55 | 11 |
| Not a scam | 34 | 1,154 |

The average hides a big difference between message types:

| Message type | Flagged by the website |
|---|---|
| UCI scams (British, 2000s) | 48 of 49 |
| **Malaysian job scams** | **7 of 17** |
| UCI adverts (not scams) | 28 of 64 |
| Genuine Malaysian job posts | 3 of 17 |
| Normal UCI messages | 3 of 907 |
| Everyday Malay sentences | 0 of 200 |

The transformer caught 8 of the 17 Malaysian scams, but also wrongly flagged 10 of the 17 genuine job posts. It took 21 minutes to train on a laptop CPU and is 520 MB, against 0.2 MB for the baseline. The website uses the baseline with rules because it had the best F1, is small, and can show its reasons.

## Limitations

- **Scam labels are drafts.** An AI (Claude) labelled the 642 UCI spam messages using [the label guide](docs/label_guide.md). A person has not reviewed them yet. UCI "ham" was assumed to be legitimate.
- **Malaysian data is very small.** There are 32 real scams, all about jobs. The 17 in the test set come from four conversations.
- **The rules may look better than they are.** The dataset messages had been read before the rules were written, so the rules were not tested on completely unseen text.
- **No scam type is shown.** There are too few labelled parcel, bank and investment scams to train or test it.
- **Everyday Malay is not chat.** Those sentences come from Tatoeba, not real messages.

## Mistakes and what they taught us

- **A shortcut in the data.** UCI hides numbers in normal messages as `&lt;#&gt;`, and the model learned that mark as proof of safety. It is now treated as an ordinary number.
- **A bad first split.** The first Malaysian split had no Malay scams in the test set. It was redone before any training.
- **More data did not fix everything.** With Malaysian data, the model alone gave fewer false alarms but caught none of the 17 Malaysian test scams. The rules caught all 7 that the website flags.
- **Genuine bank codes can be rated High.** "Your TAC is 482913 for RM50 transfer. Never share your TAC" is a false alarm, because the training data has no genuine bank messages.

The best next step is more real Malaysian messages, not a bigger model.

## Run it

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
python -m tiputak.train_baseline
python -m tiputak.train_transformer   # optional, slow on a CPU
python -m pytest
```

Full numbers are in [reports/](reports/). The splits in `data/labels/` should not change.

### Improve the data

```powershell
python -m tiputak.review_labels   # check the draft labels
python -m tiputak.add_message     # add a real message, with personal details removed
```

## Deploy for free

1. Push this repository to GitHub.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io) and create an app from the repository.
3. Choose `app.py` as the main file and Python 3.12 in the advanced settings.

`packages.txt` lists the system libraries the screenshot reader needs there.

## Data and credits

- [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) by Tiago A. Almeida and José María Gómez Hidalgo.
- [OfferCheck](https://github.com/ShermaineYap/offercheck) by Shermaine Yap (MIT licence): 78 real Malaysian messages. Its made-up training messages are not used here.
- [Tatoeba](https://tatoeba.org) (CC BY 2.0 FR): 500 Malay sentences. Each row in `data/labels/malay_everyday.csv` keeps its Tatoeba ID.
- The three examples on the website were written for the demo and are not training data.
