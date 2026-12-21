<p align="center">
  <img src="assets/cover.jpg" alt="Rottie: a Rottweiler biting through a steel gear" width="100%">
</p>

# Rottie

[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-orange.svg)](LICENSE)
![Status: in progress](https://img.shields.io/badge/status-in%20progress-black.svg)

Rottie is a research project to build a small moderation model for Discord and Telegram bots. It reads a server's rules and the recent chat, then decides whether the last message breaks a rule.

This repository holds the code that makes the training data. **There is no trained model and no released dataset yet.**

## The idea

The same words can be fine or harmful depending on what came before and what the server allows. "Send it again" is harmless about homework and a problem after someone has said no.

So the data is built from story families. A family keeps the rules, people and last message fixed and changes the facts:

| Version | What changes | What it teaches |
|---|---|---|
| Anchor | Nothing, this is the starting chat | The base case |
| Decisive change | The messages that decide the case | The verdict should flip |
| Unrelated change | A detail that does not matter | The verdict should stay the same |
| Evidence removed | The deciding messages are gone | Do not flag without evidence |
| Opposing policy | The server's rules | The same chat can get another verdict |

Each label has a verdict (`allow`, `flag` or `review`), the rules broken, the intent, a severity and a short reason.

## How the data is made

Four open models run on one GPU and take turns. The writer, labeler and reviewer of a story are always different models.

1. Code picks a situation, server rules, people and typing style from a seed.
2. One model writes the everyday chat without knowing what the story is about.
3. Code inserts key messages that were written and checked beforehand.
4. A second model labels every version without seeing the intended answer.
5. A third model reviews the labels and whether the chat makes sense.
6. Stories that fail go back for another try or are dropped.

The planned mix is half synthetic and half real text from public datasets.

## Results so far

These are small test runs, read by an AI assistant and not by human annotators.

| Run | Stories | Accepted | Notes |
|---|---:|---:|---|
| First keyed test | 6 | 3 | 2 read well |
| Second test | 8 | 5 | 3 read well |
| Third test | 24 | 11 | Blind labels matched 42 of 44, and all 11 pairs flipped |
| Fourth test | 100 | 63 of the first 81 | Stopped and replaced by the quality work below |
| Quality test | 100 | 65 of the first 84 tries | Still running on 21 December 2026 |

The quality work since then found three problems worth knowing about if you reuse this code:

- **Compact JSON broke the labeler.** Guided decoding forced `"key":"value"`. The Muse model writes `"key": "value"`, and without the space it started its text with stray colons or copied its instructions. In a live side-by-side check, 8 of 8 compact replies were broken and 8 of 8 spaced replies were clean. The fix is in `g4_servers.py`.
- **The last message has to matter.** Many hand-written situations ended with a line that was harmless in both versions, so the verdict could not flip. About 45 were rewritten.
- **Checks can be wrong too.** Consent stories failed because a check wanted one exact rule number, while the labeler cited another rule that also applied.

Two quality goals are **not met yet**:

- Evidence: the messages a label cites as proof reach an F1 of 0.61 against 60 hand-checked cases. The goal is 0.80. This was measured before the JSON fix.
- Shortcuts: a simple word-counting model reached an AUC of 0.71 to 0.81 on whole chats in earlier runs. The goal is 0.65 or lower.

## Progress

**Data pipeline**

- [x] Conversation, label and review formats
- [x] Seeded server rules, with fixed safety rules that a server cannot turn off
- [x] Story families with paired versions
- [x] Four-model rotation with separate writer, labeler and reviewer
- [x] 49 situations with checked key messages
- [x] Hard negatives, bot attacks and typing styles
- [x] Resumable runs on a single GPU
- [x] Two models share one GPU with vLLM, with a startup check before every batch
- [x] Labels with evidence, consent and allow reasons (schema v3)
- [x] 60 sexting situations, 50 consent stories in 8 versions each and 22 consent lookalikes
- [x] Locked real-world test sets, with a guard that keeps their text out of training
- [ ] 100-story quality test finished and reported
- [ ] Evidence F1 of 0.80 or higher
- [ ] Livelier backgrounds, more speakers and longer distance to the key messages
- [ ] Several real behavior rules per chat
- [ ] Word-counting shortcut at 0.65 AUC or lower
- [ ] Generation at least three times cheaper

**Sexual content dataset (first in the series)**

- [ ] About 500 situations
- [ ] Real data, long chats, Spanish and French tested
- [x] Locked test set
- [ ] Labelers scored on the locked test set
- [ ] Full run and release on Hugging Face

**Images**

- [x] First version of the picture form inside a story
- [ ] Final picture form, tested before any image notebook is built
- [ ] Image generation notebook

**Next datasets and the model**

- [ ] Hate and harassment
- [ ] Spam and scams
- [ ] Mixed cases
- [ ] Train and evaluate Rottie

## Working on a new topic, such as spam

There is no general spam dataset here yet. The current stories cover sexual content, and the only spam in them is adult promotion. The pipeline itself can be reused:

| Step | Where to look |
|---|---|
| Server rules for spam and scams | `configs/server_rules.json`. They exist, but only as unrelated background rules |
| Adult spam stories, the closest example | `spam` in `configs/story_kinds.json` |
| Writing situations | `configs/sexting_situations.json` and `configs/consent_hard_negatives.json` show the format |
| Planning a batch | `plan_pilot.py` |
| Writing, labeling and reviewing | `generate_pilot.py`, `labeling.py`, `prompts/` |
| Checking for word shortcuts | `shortcut_check.py` |

Each situation has one last message, some earlier lines that make it harmless and some that make it a violation. For spam that could look like this:

| Earlier message | Last message | Verdict |
|---|---|---|
| "whats the link to the event page?" | "here is the link" | allow |
| "free nitro, first 50 people only" | "here is the link" | flag |

Write the last message so that the earlier lines really change the answer, and add harmless cases that use typical spam words. Otherwise the model only learns the words.

## Run it

The offline example needs Python 3.10 or later and no GPU:

```sh
pip install jsonschema
python offline.py /tmp/rottie-offline
```

Run the tests:

```sh
pip install pytest jsonschema==4.26.0 huggingface_hub==1.27.0 pyarrow langid scikit-learn numpy pillow
PYTHONPATH=tests:. python -m pytest -q tests
```

On 21 December 2026, 448 tests pass and 8 fail in this copy. Four need private run files or test data that are not published, in `tests/test_quality_milestone.py`. The other four, in `tests/test_bundle_e2e.py` and `tests/test_speed_bench.py`, fail because the fake Colab command cannot import `offline`.

Generation needs a large GPU. It has been tested on a Colab G4 (RTX PRO 6000, 96 GB). See [docs/PIPELINE.md](docs/PIPELINE.md) for the full pipeline, [BOT_SECURITY.md](BOT_SECURITY.md) for attacks on the bot and [DATASET_CARD.md](DATASET_CARD.md) for the data format.

| Folder | Contents |
|---|---|
| `configs/` | Situations, server rules, key messages, attacks and model versions |
| `prompts/` | Instructions for the writer, labeler and reviewer |
| `schemas/` | JSON formats |
| `l4/` | Scripts that run batches on Colab GPUs |
| `tests/` | Tests with fake model servers |

## Limits

- The labels come from models and have not been checked by people. Models can share blind spots.
- The real text sources are not Discord or Telegram chats.
- Child-safety stories contain only non-sexual warning signs and harmless lookalikes. This project does not write or collect text that sexualizes minors, and it does not replace hash matching or reporting tools.
- Configs contain offensive and sexual language between adults, because a moderation model has to see it.
- Do not use the output to punish people without a human check.

## License

The code and configs are under the [Apache License 2.0](LICENSE). Public datasets and models used by the pipeline keep their own licenses.
