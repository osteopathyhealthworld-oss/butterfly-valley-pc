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

## GitHub Actions: public file input

Add or update a UTF-8 .md or .txt file inside `tools/text-inspector/input/` on the `tools/text-inspector` branch. The push workflow examines the input files and writes JSON reports under the `text-inspector-reports` artifact. No secret is required. Check the Actions tab for the run and its status.

**Public repository: only submit texts you are willing to publish.** The input files and commit history are public, and the reports are public too. For unpublished manuscripts use local execution or an isolated workflow in a private repository, subject to the private Actions allowance. The public-domain control file is from Jane Austen, Pride and Prejudice (1813), chapter 1. Its classification is a smoke test, not a validation study.
