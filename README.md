# TipuTak?

A tool that will help people check suspicious messages in English or Malay. Work in progress: Stage 1 (data and labels) is built.

Results will be guidance, not a guarantee.

## Set up (Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

```powershell
python -m tiputak.download_data   # get the UCI dataset
python -m tiputak.explore         # see a summary
python -m tiputak.review_labels   # label the spam messages yourself
python -m tiputak.build_dataset   # combine messages and labels
python -m pytest                  # run the tests
```

The labelling rules are in [docs/label_guide.md](docs/label_guide.md).

## Data

[UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) by Tiago A. Almeida and José María Gómez Hidalgo. The raw messages are downloaded, not stored in this repository.
