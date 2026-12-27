#!/usr/bin/env bash
# Spouští kroky dabingu ze složky projektu (tam, kde je serial.json). Dá se pustit znovu, hotové přeskočí.
#   dab.sh hlasy [postava ...] | uloz-hlas <postava> <1|2|g6> | vzor6 [postava ...] | prizvuk <nahrávka.wav ...> | hlasky <nahrávka.wav ...> | stejny-hlas <postava ...> | emoce-vzory [jméno ...]
#   dab.sh <id> oddel|scenar|vek [postava [čas záběru ...] ...]|hraj [postava ...]|spolu [63,64 ...]|klid|oprav|volba [výstup]|volba-zapis <1X 2Y 3=|zbytek>|emoce|vyber|herectvi [číslo ...]|rezie [kontrola] <postava-g-nálada ...>|prostor|efekty [postava] [půltóny]|kriky-hledej|kriky|mix <video> <výstup>|ukazka <video> <od> <do> <výstup>|kontrola <video>|napisy <video> <výstup>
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
vzor6) "$OMNI" "$S/vzor6.py" "${@:2}"; exit;;
stejny-hlas) "$D/venv-prevod/bin/python" "$S/stejny_hlas.py" "${@:2}"; exit;;
prizvuk) "$OMNI" "$S/prizvuk.py" "${@:2}"; exit;;
hlasky) "$OMNI" "$S/hlasky.py" "${@:2}"; exit;;
uloz-hlas) "$MIX" "$S/hlasy.py" uloz "$2" "$3"; exit;;
emoce-vzory) "$MIX" "$S/vzory_emoci.py" zahraj "${@:2}"; prevlec ukoly-vzory.json; "$MIX" "$S/vzory_emoci.py" uloz; exit;;
esac
[ $# -ge 2 ] || { sed -n 2,4p "$0"; exit 1; }
I=$1; K=$2; shift 2
case $K in
oddel) "$MIX" "$S/oddel.py" "$I" "$@";;
scenar) "$MIX" "$S/sestav.py" "$I" && "$MIX" "$S/casuj.py" "$I";;
vek) "$MIX" "$S/vek.py" "$I" "$@";;
hraj) "$OMNI" -u "$S/herec.py" "$I" "$@";;
spolu) "$OMNI" -u "$S/spolu.py" "$I" "$@";;
klid) V=$(vety "$I" klid); [ -z "$V" ] || "$OMNI" -u "$S/namluv.py" "$I" jen=$V chybi=1;;
oprav) V=$(vety "$I" klid); [ -z "$V" ] || "$OMNI" -u "$S/namluv.py" "$I" jen=$V oprav=8 seed="${1:-100}";;
volba) V=$("$MIX" "$S/volba.py" "$I" vety); if [ -z "$V" ]; then echo "všechny emoce už mají volbu"; exit; fi
  "$OMNI" -u "$S/kandidati.py" "$I" $V 8 2; "$OMNI" -u "$S/s2mluv.py" "$I" $V 1; "$MIX" "$S/volba.py" "$I" ukazka "${1:-volba-emoci.mp4}";;
volba-zapis) "$MIX" "$S/volba.py" "$I" zapis "$@";;
emoce) V=$("$MIX" "$S/volba.py" "$I" vety); [ -z "$V" ] || { echo "Nejdřív volba a volba-zapis, bez volby zůstávají emoce u vět: $V"; exit 1; }
  V=$("$MIX" "$S/volba.py" "$I" s2); [ -z "$V" ] || "$OMNI" -u "$S/s2mluv.py" "$I" $V 3
  V=$("$MIX" "$S/volba.py" "$I" gemini); [ -z "$V" ] || "$OMNI" -u "$S/kandidati.py" "$I" $V 8 4;;
vyber) V=${1:-$(vety "$I" emoce)}; [ -z "$V" ] || "$MIX" "$S/vyber.py" "$I" $V;;
herectvi) "$MIX" "$S/herectvi.py" "$I" "$@";;
rezie) "$MIX" "$S/rezie.py" "$I" "$@";;
prostor) "$MIX" "$S/prostor.py" "$I";;
efekty) "$MIX" "$S/efekt_original.py" "$I" "$@";;
kriky-hledej) "$MIX" "$S/krikyhledej.py" "$I";;
kriky) "$MIX" "$S/krikyvyrez.py" "$I"; prevlec "work/$I/ukoly-kriky.json"; "$MIX" "$S/sestav.py" "$I" && "$MIX" "$S/casuj.py" "$I";;
mix) "$MIX" "$S/dabuj.py" "$I" "$@";;
ukazka) "$MIX" "$S/ukazka.py" "$I" "$@";;
napisy) "$MIX" "$S/napisy.py" "$I" "$@";;
kontrola) "$OMNI" "$S/kontrola.py" "$I" "$@";;
*) echo "neznámý krok $K"; exit 1;;
esac
