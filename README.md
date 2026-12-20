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
| Fourth test | 100 | 63 of the first 81 | Still running on 20 December 2026 |

An audit of 54 accepted stories found weaknesses that are being fixed now:

- The background chat is too clean: 1 of 460 messages had a sexual or heated word.
- A chat has at most one server rule about behavior that matters.
- Chats have at most three speakers, and the key messages always sit right before the last one.
- A simple word-counting model reaches an AUC of 0.83 from the last three messages alone, on situations it has not seen. The goal is 0.65 or lower. The last message alone gives 0.49, which is chance level.

## Progress

**Data pipeline**

- [x] Conversation, label and review formats
- [x] Seeded server rules, with fixed safety rules that a server cannot turn off
- [x] Story families with paired versions
- [x] Four-model rotation with separate writer, labeler and reviewer
- [x] 49 situations with checked key messages
- [x] Hard negatives, bot attacks and typing styles
- [x] Resumable runs on a single GPU
- [ ] 100-story test finished and reported
- [ ] Livelier backgrounds, more speakers and longer distance to the key messages
- [ ] Several real behavior rules per chat
- [ ] Word-counting shortcut at 0.65 AUC or lower
- [ ] Generation at least three times cheaper

**Sexual content dataset (first in the series)**

- [ ] About 500 situations
- [ ] Real data, long chats, Spanish and French tested
- [ ] Locked test set
- [ ] Full run and release on Hugging Face

**Images**

- [x] First version of the picture form inside a story
- [ ] Final picture form, tested before any image notebook is built
- [ ] Image generation notebook

**Next datasets and the model**

- [ ] Hate and harassment
- [ ] Scams
- [ ] Mixed cases
- [ ] Train and evaluate Rottie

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
