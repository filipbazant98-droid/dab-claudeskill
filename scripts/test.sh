#!/usr/bin/env bash
# Vlastní testy skriptů bez modelů a bez sítě: bash test.sh
set -euo pipefail
S=$(cd "$(dirname "$0")" && pwd); D=${DAB_HOME:-$HOME/.dab}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cp -r "$S/../priklad/." "$T"; cd "$T"
for f in casy efekty mistr krikyhledej vek napisy; do "$D/venv-mix/bin/python" "$S/$f.py"; done; "$D/venv-omni/bin/python" "$S/namluv_klid.py"; "$D/venv-omni/bin/python" "$S/spolu.py"; "$D/venv-omni/bin/python" -c "import sys; sys.path.insert(0, '$S'); import s2mluv, volba, vzor6, nalady, hlasky, prizvuk, herec, rezie"
"$D/venv-mix/bin/python" "$S/sestav.py" ukazka
"$D/venv-mix/bin/python" - <<'E'
import json; R = json.load(open("work/ukazka/repliky.json"))["repliky"]; assert R[-1].get("pod") and R[1]["nalada"] == "g-vztek" and [l["od"] for l in R[:-1]] == sorted(l["od"] for l in R[:-1])
E
echo "testy v pořádku"
