#!/usr/bin/env bash
# Spouští kroky dabingu ze složky projektu (tam, kde je serial.json). Dá se pustit znovu, hotové přeskočí.
#   dab.sh hlasy [postava ...] | uloz-hlas <postava> <1|2> | emoce-vzory [jméno ...]
#   dab.sh <id> oddel|scenar|klid|oprav|emoce|vyber|kriky-hledej|kriky|mix <video> <výstup>|ukazka <video> <od> <do> <výstup>|kontrola <video>
set -euo pipefail
S=$(cd "$(dirname "$0")" && pwd); D=${DAB_HOME:-$HOME/.dab}; MIX="$D/venv-mix/bin/python"; OMNI="$D/venv-omni/bin/python"; export HF_HUB_DISABLE_XET=1
[ -f serial.json ] || { echo "Spusť ve složce projektu se serial.json (vzor je v priklad/)"; exit 1; }
prevlec() { local u; u=$(realpath "$1"); (cd "$D/seed-vc" && "$D/venv-prevod/bin/python" "$S/prevod.py" "$u"); }
vety() { "$MIX" - "$1" "$2" <<'E'
import json, sys
print(",".join(str(i) for i, l in enumerate(json.load(open(f"work/{sys.argv[1]}/repliky.json"))["repliky"]) if l.get("nalada", "").startswith("g-") == (sys.argv[2] == "emoce")))
E
}
case ${1:-} in
hlasy) "$OMNI" "$S/hlasy.py" navrhni "${@:2}"; exit;;
uloz-hlas) "$MIX" "$S/hlasy.py" uloz "$2" "$3"; exit;;
emoce-vzory) "$MIX" "$S/vzory_emoci.py" zahraj "${@:2}"; prevlec ukoly-vzory.json; "$MIX" "$S/vzory_emoci.py" uloz; exit;;
esac
[ $# -ge 2 ] || { sed -n 2,4p "$0"; exit 1; }
I=$1; K=$2; shift 2
case $K in
oddel) "$MIX" "$S/oddel.py" "$I" "$@";;
scenar) "$MIX" "$S/sestav.py" "$I" && "$MIX" "$S/casuj.py" "$I";;
klid) V=$(vety "$I" klid); [ -z "$V" ] || "$OMNI" -u "$S/namluv.py" "$I" jen=$V chybi=1;;
oprav) V=$(vety "$I" klid); [ -z "$V" ] || "$OMNI" -u "$S/namluv.py" "$I" jen=$V oprav=8 seed="${1:-100}";;
emoce) V=$(vety "$I" emoce); [ -z "$V" ] || "$OMNI" -u "$S/kandidati.py" "$I" $V 8 4;;
vyber) V=${1:-$(vety "$I" emoce)}; [ -z "$V" ] || "$MIX" "$S/vyber.py" "$I" $V;;
kriky-hledej) "$MIX" "$S/krikyhledej.py" "$I";;
kriky) "$MIX" "$S/krikyvyrez.py" "$I"; prevlec "work/$I/ukoly-kriky.json"; "$MIX" "$S/sestav.py" "$I" && "$MIX" "$S/casuj.py" "$I";;
mix) "$MIX" "$S/dabuj.py" "$I" "$@";;
ukazka) "$MIX" "$S/ukazka.py" "$I" "$@";;
kontrola) "$OMNI" "$S/kontrola.py" "$I" "$@";;
*) echo "neznámý krok $K"; exit 1;;
esac
