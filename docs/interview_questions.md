# Interview practice

Answer each question yourself before checking it with someone.

**Stage 3: rules**
1. Why does "Never share your OTP" not trigger the OTP rule, when "Send me your OTP" does?
2. How can you spot a fake bank link without opening it?
3. What are rules better at than the model, and what are they worse at?

**Stage 4: website**
1. How does the page decide which words to highlight?
2. Why must a pasted message be escaped before it is shown on the page?
3. When should the page say "Not sure" instead of "Low risk"?

**Stage 5: Malaysian data**
1. Why did we add everyday Malay sentences that are not scams?
2. Why must messages from one conversation stay in the same split?
3. Why did we leave out the made-up messages from OfferCheck?

**Stage 6: transformer**
1. What can a transformer learn that TF-IDF cannot?
2. How did we make the comparison fair?
3. Which model would you use on this website, and why?

**Stage 7: API and Docker**
1. Why do the website and the API share `analyzer.py`?
2. What does Docker solve that `requirements.txt` does not?
3. How does the API avoid storing users' messages?

**Stage 8: screenshots**
1. Why does the user get to correct the text before it is checked?
2. Why do we limit both the file size and the number of pixels?
3. What kinds of screenshot would you expect the reader to get wrong?

**Version 2: more data and a better model**
1. The first version had 83% recall on its test, then caught 23% of modern scams. How can both be true?
2. Why did we cut names and dates out of half of the normal training messages?
3. Why may AI-written messages be used for training, but not to report accuracy on real messages?

**Scam X-ray**
1. Why should a rule match never be shown as the AI's reasoning?
2. Why could adding a pattern to `rules.py` change a rating, even if the model stays the same?
3. Why must positions be mapped back to the original text?
4. Why does "Words that influenced the AI" explain only part of the score?
5. Why is escaping the message needed even though the page uses no JavaScript?
6. Why did the second evaluation need 50 new messages?

**Disguised scams**
1. Why isn't saving the model file enough to keep the old model the same?
2. Why must we split the original messages before making disguised versions?
3. Why did we add typing mistakes to normal training messages too?
4. Why does "0TP" become "OTP" while "RM50" stays the same?
5. The letter model did worse alone. Why can it still be in the chosen version?
6. Why did the locked group include disguises that were never used in training?
7. The new model catches more scams but flags more safe messages with typos. How would you decide if that is worth it?

**Scam Simulator**
1. Why should the code calculate the score instead of the AI?
2. Why mask an OTP before it reaches the AI, rather than asking the AI to ignore it?
3. How can the scammer's answers stay relevant if the AI that writes them never sees the reply?
4. The word rules matched 50 of 50 replies, then 10 of 30. Which number would you report, and why?
5. Why does the simulator stop trying the AI after one failure in a chat?
6. Why is a limit kept in the browser session not enough to control the cost?
