# TipuTak?

**Check a suspicious message, see how the scam works, then practise spotting one. In English and Malay.**

"Tipu tak?" is Malay for "Is it a trick?"

| Check | Explain | Practise |
|---|---|---|
| ![A fake parcel message rated High risk, with the tricks it uses and what to do](docs/check.png) | ![Each trick in the message explained in its own colour](docs/explain.png) | ![The simulator's score and a replay of each message](docs/practise.png) |

- **Check:** paste a message or a screenshot. You get Low, Medium, High or Not sure, the tricks found and what to do next.
- **Explain:** the Scam X-ray colours each trick in the message, such as urgency or a suspicious link, and explains it.
- **Practise:** chat with a pretend scammer, then get a score out of 100 and a replay with safer replies.

This is guidance, not a guarantee. It misses some scams and wrongly flags some genuine messages.

## Results

| Test | Result |
|---|---|
| Scams caught | **927 of 1,000 (92.7%)** |
| False alarms | **90 of 637 messages that were not scams (14.1%)** |
| Disguised scams caught, such as "0TP" | **1,195 of 1,300 (91.9%)**, up from 86.2% |

The first two rows are from 1,637 real messages that were kept out of training. The first version of this project caught only 23.4% of the same scams. [RESULTS.md](RESULTS.md) has every test, what got worse, and what was not measured.

## How it works

```mermaid
flowchart TD
    A[Message or screenshot] --> B[Undo disguises: 0TP becomes OTP]
    B --> C[Three small models give a scam score]
    B --> D[Written rules look for clear signs]
    C --> E{Do they agree?}
    D --> E
    E -->|Yes| F[Low, Medium or High]
    E -->|No, or unclear| G[Not sure]
    D --> H[Scam X-ray shows each trick]
```

1. **Common disguises are undone**, but only if the result is a known word. "RM50" stays as it is.
2. **Three small models** score the message. One looks at words, one at short runs of letters, and one at the overall meaning, using a language model that understands Malay and English.
3. **Written rules** look for clear signs, such as asking for an OTP or using a fake bank link.
4. **Low needs a low score and no warning signs.** If the models and rules disagree, the answer is "Not sure" instead of a guess.

**The simulator** follows a fixed plan, and the code calculates the score. An optional AI (Claude Haiku 5.5) can reword the scammer's lines and label your replies. It is off unless you add a key.

**Privacy and safety:** messages are not saved, and links are never opened. The checker runs on the website's own computer and sends messages to no one. In the simulator, numbers that look like an OTP, card, phone or IC are hidden before a reply is kept or sent to the AI. The AI that writes the scammer's lines never sees what you typed.

## Built with

Python, scikit-learn, pandas, [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) with ONNX Runtime, Streamlit, FastAPI, RapidOCR, the Anthropic SDK (optional), pytest and Docker.

## Run it

You need Python 3.12. The first check downloads the language model (about 490 MB).

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py          # website
uvicorn api:app               # API, with docs at http://127.0.0.1:8000/docs
```

**To turn on the simulator's AI (optional, paid):** create `.streamlit/secrets.toml`, which Git and Docker ignore, with the line below. On Streamlit Community Cloud, put the same line in the app's **Secrets**. Set a spending limit with Anthropic too, because refreshing the page resets the limit of 5 chats for each visit.

```toml
ANTHROPIC_API_KEY = "your key"
```

<details>
<summary>Run the tests, rebuild the results, or use Docker</summary>

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest

# Rebuild the results
python -m tiputak.download_data
python -m tiputak.malaysian_data
python -m tiputak.build_dataset
python -m tiputak.modern_data         # downloads about 15 MB of messages
python -m tiputak.train_model         # about 20 minutes the first time

# Improve the data
python -m tiputak.review_labels       # check the draft labels
python -m tiputak.add_message         # add a real message, with personal details removed
python -m tiputak.label_tricks        # label tricks, to test the X-ray
python -m tiputak.sim_label_replies   # label the simulator's sample replies again

# Docker (this image has not been built or tested yet)
docker build -t tiputak .
docker run -p 8501:8501 tiputak
```

The splits in `data/labels/` should not change. `python -m tiputak.train_transformer` repeats an older experiment that the website does not use.

</details>

## Limitations

- **Genuine company notices are often flagged:** 53 of 89 in the main test. There are few public examples of real ones to learn from.
- **Very little real Malay scam data.** There are only 32 real Malaysian scams, all about jobs.
- **Quiet scams are hard.** A "wrong number" or romance scam can look like a normal chat at first.
- **Many labels come from AI.** The scam reports were labelled by their publishers with help from AI, and Claude labelled 642 of the older messages using [the label guide](docs/label_guide.md). Some are wrong.
- **More than half of the new training messages were written by AI** (17,116 of 31,016). They never count in the results on real messages.
- **Disguises still work sometimes**, above all misspellings, softer wording and mixed languages.
- **X-ray misses tricks**, especially rewards and brands that are not on its list. It can also mark a genuine company's wording.
- **Without AI, the simulator often misreads typed replies** (10 of 30 labels matched in a fair test). When it is unsure after a request, it asks what you meant.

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
- The examples on the website were written for the demo and are not training data.
