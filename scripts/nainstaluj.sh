#!/usr/bin/env bash
# Připraví prostředí v ~/.dab (nebo $DAB_HOME): bash nainstaluj.sh [mix|omni|prevod|modely]. Bez parametru všechno, hotové přeskočí. Potřebuje git, curl, ffmpeg a uv.
set -euo pipefail
D=${DAB_HOME:-$HOME/.dab}; mkdir -p "$D"; C=${1:-vse}; export HF_HUB_DISABLE_XET=1
for p in git curl ffmpeg uv; do command -v $p >/dev/null || { echo "Chybí program $p (uv: https://docs.astral.sh/uv/)"; exit 1; }; done
chci() { [ "$C" = vse ] || [ "$C" = "$1" ]; }
prostredi() { # jméno verze-pythonu balíky...
  [ -e "$D/venv-$1/hotovo" ] && return; uv venv --clear -q --python "$2" "$D/venv-$1"; VIRTUAL_ENV="$D/venv-$1" uv pip install -q "${@:3}"; touch "$D/venv-$1/hotovo"; echo "prostředí $1 hotové"; }
SPOL="librosa==1.0.1 soundfile==0.14.0 scipy==1.18.1 praat-parselmouth==0.4.7 torch==2.16.0"
if chci mix; then prostredi mix 3.12 $SPOL pyyaml einops==0.8.2 rotary-embedding-torch==0.9.2 beartype==0.23.1 packaging; fi
if chci omni; then prostredi omni 3.12 $SPOL torchaudio==2.11.1 transformers==5.27.1 omnivoice==0.2.1 faster-whisper==1.2.1; fi
if chci prevod; then
  prostredi prevod 3.11 "setuptools<80" numpy==1.26.4 torch==2.4.0 torchaudio==2.4.0 scipy==1.13.1 librosa==0.10.2 "huggingface-hub<1" transformers==4.46.3 accelerate munch==4.0.0 einops==0.8.0 descript-audio-codec==1.0.0 hydra-core pyyaml python-dotenv soundfile
  [ -d "$D/seed-vc/.git" ] || git clone -q https://github.com/Plachtaa/seed-vc "$D/seed-vc"; git -C "$D/seed-vc" checkout -q 51383efd921027683c89e5348211d93ff12ac2a8
fi
if chci modely; then
  if [ ! -d "$D/roformer/models" ]; then mkdir -p "$D/roformer"; curl -fsSL https://codeload.github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model/tar.gz/refs/heads/main | tar xz -C "$D/roformer" --strip-components=1; fi
  if [ ! -e "$D/roformer/MelBandRoformer.ckpt" ]; then curl -fL -o "$D/roformer/ckpt.cast" https://huggingface.co/KimberleyJSN/melbandroformer/resolve/main/MelBandRoformer.ckpt; mv "$D/roformer/ckpt.cast" "$D/roformer/MelBandRoformer.ckpt"; fi
fi
echo "hotovo: $C (OmniVoice, Whisper a Seed-VC si své modely stáhnou při prvním spuštění)"
