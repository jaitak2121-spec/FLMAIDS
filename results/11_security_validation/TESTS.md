# Validation log

[Dashboard](../README.md) · [Test descriptions](README.md) · [Full setup](../../docs/paper/METHODS.md)

Run from the project root in the study environment. The native helper needs a temporary authority and local TCP sockets. The hybrid suite uses an isolated dependency directory.

~~~bash
bash scripts/build_security.sh
python -m pytest -q tests
python -m pytest -q krish/tests
PYTHONPATH="$PWD/results/team/legacy" python -m pytest -q hybrid_krish/tests
python -m scripts.verify_dashboard
~~~

The detector study at c5cf682 passed 102 main tests and five and four contributor tests. The results package adds three main regression checks. The dashboard verification adds publication checks. It visits local Markdown references, validates the source CSV catalog, checks 22 PNG/PDF pairs and recalculates table values from matching seed rows. The [replay](../../scripts/result_curves.py) also checks both areas, AP, balanced accuracy and four confusion counts for 40 locked models.

## Review branch

| Suite | Passed | Failed |
|---|---:|---:|
| Core, security, historical and results publication | 105 | 0 |
| Krish’s AEE | 5 | 0 |
| Krish’s isolated hybrid implementation | 4 | 0 |
| **Total** | **114** | **0** |

The first dashboard run identified a root link to a folder where the publication regression required a file. The link now targets the study source. The full rerun passed. Two upstream Typer deprecation warnings occur in the core environment. The contributor workflow also has a legacy Python string-escape warning in clean caches.
