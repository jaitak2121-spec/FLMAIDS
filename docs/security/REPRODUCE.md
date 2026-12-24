# Reproduce the security benchmark

Use a disposable checkout of feature/flmaids-security-benchmark on Apple silicon, macOS 27.2.1. Tested with Python 3.11.15, OpenSSL 3.6.5 from Homebrew, cryptography 50.0.2, XGBoost 3.2.0, Flower 1.46.0, CFFI 2.1.1, pqcrypto 0.3.4 and psutil 7.2.2. The native binding is macOS-specific. Install Xcode command-line tools, Homebrew and uv first. Allow local TCP. Never disable Python assertions.

~~~bash
brew install libomp openssl@3
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt -r configs/security/requirements.txt
uv pip check
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MPLCONFIGDIR="$PWD/data/mpl" MPLBACKEND=Agg
/opt/homebrew/opt/openssl@3/bin/openssl version
/opt/homebrew/opt/openssl@3/bin/openssl list -tls-groups
/opt/homebrew/opt/openssl@3/bin/openssl list -tls-signature-algorithms
bash scripts/build_security.sh
python -m src.security.smoke
python -m pytest -q tests --junitxml=results/security/tests.xml
~~~

## Frozen references

Follow the [validation guide](../validation/REPRODUCE.md) through src.validation.extend to obtain the frame and reference files. If these already exist, reuse them. The parent process needs the original validation thresholds and saved test predictions for exact equality checks. Acquire [CERT](https://www.sei.cmu.edu/library/insider-threat-test-dataset/) separately under its terms. The archive's ExactData agreement restricts redistribution. Report aggregates only. Keep data, feature matrices, model bytes, raw request records, key material and personal paths outside Git. The PR reconstruction temporarily expands about 16 GB. The runtime uses the standard private temporary directory.

## Review checkout

These optional comparison and legacy policy commands import contributor source. Inspect and pin the commit first. Export only the reviewed package and fixtures. No checkout of the target branch is required.

~~~bash
git fetch origin refs/pull/1/head
pr=a0e3a650c8f3c792a4e2a893fb1af4b9fa369a0e
git cat-file -e "$pr^{commit}"
mkdir -p results/security/review
git archive "$pr" flmaids docs/aee tests/test_aee_workflow.py | tar -x -C results/security/review
export PYTHONPATH="$PWD/results/security/review"
python -m pytest -q results/security/review/tests/test_aee_workflow.py
python -m src.security.review
python -m src.security.unseen
~~~

## Experiments

Use a separate disposable checkout for performance reruns. The runners resume by output filename and scenario. Existing aggregate CSVs must be set aside in that checkout to force fresh training. Do not reuse a tag with different settings. The security experiments do not modify the validated models. Run each command to completion before the next to reduce contention.

~~~bash
mkdir -p results/security/published
mv docs/security/{training,fresh,scale,delivery}.csv results/security/published/
python -m src.security.experiment
python -m src.security.experiment --fresh --tag fresh
python -m src.security.experiment --clients 3 7 10 --seeds 17 29 43 --profiles S0 S2 S4 S5 S6 H1 H2 HA --tag scale
python -m src.security.micro
python -m src.security.policy
python -m src.security.cascade
python -m src.security.experiment --policy --tag delivery --profiles H1
python -m src.security.report
python -m src.security.figures
~~~

The two service commands require the reviewed package path above. The standalone numerical and graph summaries can also be rebuilt from the published aggregate files with the test XML. For a small data-backed smoke test use the following command in a prepared checkout.

~~~bash
python -m src.security.experiment --tag quick --profiles S0 S4 S6 H1 --seeds 17
~~~

The executable profile manifest is [suites.json](../../configs/security/suites.json). HA selects H1 or H2 in the runner. Use a new tag after any changes. Only the tested configurations in this branch are comparable. Test results and predictions should be deterministic on the pinned environment. Timing, sampled memory and credential encoding sizes can vary.

## Balanced test replay

After preparing the frozen references and exporting the PR checkout above, run `PYTHONPATH="$PWD/results/security/review" python -m src.security.balance` to regenerate docs/security/balance.csv.
