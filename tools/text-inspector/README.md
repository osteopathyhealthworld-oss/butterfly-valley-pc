# Text Inspector

Isolated CPU-only English text classifier. The game and its build are unrelated.

Two independently trained classifiers using the same RoBERTa architecture:
- [TMR](https://huggingface.co/Oxidane/tmr-ai-text-detector), MIT.
- [Fakespot](https://huggingface.co/fakespot-ai/roberta-base-ai-text-detection-v1), Apache-2.0.

Model revisions are pinned, only SafeTensors weights are loaded, remote model code is disabled, and class labels are checked before inference. Long texts are split into token windows. The output preserves each window's class scores; do not interpret them as percentages of AI-written words or as calibrated probabilities of authorship. Both models may share biases. Academic prose, short samples, translated and edited writing may produce false positives.

## Run locally (Python 3.11)

From this folder:

```sh
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows instead: .venv\Scripts\activate
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python detect.py --smoke
python detect.py /path/to/your/private-draft.txt
```

The first model run downloads about 1 GB of weights in total. The manuscript is read locally, not sent to an inference API. For offline use after downloading, set HF_HUB_OFFLINE=1 and TRANSFORMERS_OFFLINE=1 in your shell.

`python detect.py --stats-only your-draft.txt` computes descriptive statistics without third-party dependencies. This is not an AI detector.

## GitHub Actions

The branch-specific workflow runs only on pushes affecting the inspector. It tests the two non-confidential examples included in the script. It does not accept or publish manuscripts. A successful smoke test proves only that the model inference works, not that the classifications are accurate. Check the Actions tab for logs and the JSON artifact.

Never commit private drafts to this public repository or supply them as public workflow inputs. Run those locally.
