"""Generate English narration and word timings for one scene per line."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import urlretrieve

import numpy as np
from scipy.io import wavfile
import torch
from kokoro import KModel, KPipeline
from scipy.signal import resample_poly
from whisperx.alignment import align, load_align_model

ROOT = Path.home() / ".local/share/linux-custom-commands/tutorial/models"
KOKORO = "https://huggingface.co/hexgrad/Kokoro-82M/resolve/f3ff3571791e39611d31c381e3a41a3af07b4987/"
ALIGNMENT = "https://download.pytorch.org/torchaudio/models/wav2vec2_fairseq_base_ls960_asr_ls960.pth"


def prepare_models():
    """Verify cached weights before loading, even after an interrupted install."""
    ROOT.mkdir(parents=True, exist_ok=True)
    for url, expected in [
        (KOKORO + "config.json", "5abb01e2403b072bf03d04fde160443e209d7a0dad49a423be15196b9b43c17f"),
        (KOKORO + "kokoro-v1_0.pth", "496dba118d1a58f5f3db2efc88dbdc216e0483fc89fe6e47ee1f2c53f18ad1e4"),
        (KOKORO + "voices/af_heart.pt", "0ab5709b8ffab19bfd849cd11d98f75b60af7733253ad0d67b12382a102cb4ff"),
        (ALIGNMENT, "488fd4f16de84438ffc945334278c1b9fb9b7159a806c1080b16111a958c945d"),
    ]:
        path = ROOT / Path(url).name
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            source = path if path.exists() else Path(folder) / path.name
            if not source.exists():
                urlretrieve(url, source)
            with source.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError(f"Unexpected checksum for {path.name}")
            if source != path:
                source.replace(path)


def narrate(lines, destination, device):
    """Match the original script to Kokoro's voice without transcribing it again."""
    print(f"Narrating on {device}", flush=True)
    model = KModel(config=str(ROOT / "config.json"), model=str(ROOT / "kokoro-v1_0.pth"))
    speak = KPipeline(lang_code="a", model=model.to(device).eval())
    aligner, metadata = load_align_model("en", device, model_dir=str(ROOT))
    timeline = []
    for index, line in enumerate(lines, 1):
        clips = speak(line, voice=str(ROOT / "af_heart.pt"), speed=0.88)
        audio = np.concatenate([clip.audio.numpy() for clip in clips])
        segment = dict(start=0, end=len(audio) / 24000, text=line)
        # WhisperX expects 16 kHz, but retain the full 24 kHz voice for export.
        words = align([segment], aligner, metadata, resample_poly(audio, 2, 3), device)["word_segments"]
        if not words or any("start" not in word or "end" not in word for word in words):
            raise ValueError(f"Check the narration for scene {index}")
        wavfile.write(destination / f"{index:02}.wav", 24000, audio)
        timeline.append(dict(**segment, words=words))
        print(f"Scene {index}: {segment['end']:.2f} seconds", flush=True)
    (destination / "timings.json").write_text(json.dumps(timeline, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("output", type=Path, help="A new directory for the audio and timing files")
    args = parser.parse_args()
    lines = [line.strip() for line in args.script.read_text().splitlines() if line.strip()]
    if not lines:
        parser.error("Provide at least one scene.")
    args.output.mkdir()
    prepare_models()
    torch.set_num_threads(min(4, torch.get_num_threads()))
    if torch.cuda.is_available():
        try:
            narrate(lines, args.output, "cuda")
        except RuntimeError as error:
            print(f"GPU run failed ({error}). Retrying on CPU.")
            narrate(lines, args.output, "cpu")
    else:
        narrate(lines, args.output, "cpu")
