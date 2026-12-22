# Label guide

**The main question: is the message using a lie or trick to make someone pay, call, click or share details?**

| Label | Meaning | Example (shortened, from the dataset) |
|---|---|---|
| `scam` | Uses a lie or trick | "You have won a guaranteed £1000 cash... To claim call..." |
| `spam` | Unwanted, but openly an advert or service message | "Win a top Sony DVD player if u know which country..." |
| `legit` | A normal message, joke, complaint, or warning about a scam | "Bought one ringtone and now getting texts costing 3 pound..." |
| `unsure` | The text alone does not tell you | "Call FREEPHONE 0800 542 0578 now!" |

## Rules for difficult cases

1. **Prizes.** "You have won" or "you have been awarded" out of nowhere is `scam`. An open invitation to enter a quiz or draw is `spam`.
2. **Mystery calls.** "Urgent message waiting", "secret admirer" or "missed delivery", with a number to call, is `scam`.
3. **Fake people.** A paid chat line pretending to be a private person who wants to meet or chat is `scam`. An open advert for an adult or dating service is `spam`.
4. **Real offers.** Phone upgrades, ringtones and discounts are `spam`, even if they are pushy or expensive.
5. **Warnings.** Someone warning others about a scam is `legit`. If a scam is just copied or forwarded, label it `scam`.
6. **Do not guess.** Use `unsure` for fragments, or if you would need to check the sender. These messages will be left out of training.

Judge only the text. Never open a link or call a number to check.

Being offensive, annoying or badly spelled does not make a message a scam.

## Scam types

The draft uses `parcel`, `bank`, `job`, `investment` and `other`. Prize and dating tricks are `other`.

## Where labels come from

- `uci_ham`: UCI called it ham, so we assume `legit`. These have not been checked one by one.
- `ai_draft`: Claude read the message and suggested a label using this guide. It is a suggestion, not the truth.
- `human_review`: a person chose the label. This always replaces the draft.
