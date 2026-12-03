import torch
import numpy as np

from btc_model import BTC_model
from utils.hparams import HParams
from utils.mir_eval_modules import audio_file_to_features

audio_path = r"C:\TCC\Harmoniq\backend\audio-teste\5.mp3"

config = HParams.load("run_config.yaml")
config.feature["large_voca"] = True
config.model["num_chords"] = 170

checkpoint = torch.load(
  "./test/btc_model_large_voca.pt",
  map_location="cpu",
  weights_only=False,
)

model = BTC_model(config=config.model)
model.load_state_dict(checkpoint["model"])
model.eval()

mean = checkpoint["mean"]
std = checkpoint["std"]

features, seconds_per_frame, duration = audio_file_to_features(
  audio_path, config
)

features = features.T
features = (features - mean) / std

# O BTC processa blocos de 108 frames.
window_size = config.model["timestep"]
num_pad = (window_size - features.shape[0] % window_size) % window_size
features = np.pad(features, ((0, num_pad), (0, 0)))

all_probabilities = []

with torch.no_grad():
  for start in range(0, features.shape[0], window_size):
    segment = torch.tensor(
      features[start:start + window_size],
      dtype=torch.float32,
    ).unsqueeze(0)

    hidden, _ = model.self_attn_layers(segment)
    logits = model.output_layer.output_projection(hidden)
    probabilities = torch.softmax(logits, dim=-1)

    all_probabilities.append(probabilities.squeeze(0).numpy())

probabilities = np.concatenate(all_probabilities, axis=0)

# Remove os frames acrescentados apenas para completar o último bloco.
original_frames = int(np.ceil(duration / seconds_per_frame))
probabilities = probabilities[:original_frames]

np.save("probabilities_5.npy", probabilities)

print("Duração do áudio:", round(duration, 2), "s")
print("Formato das probabilidades:", probabilities.shape)
print("Frames salvos:", len(probabilities))
print("Soma das probabilidades no primeiro frame:", probabilities[0].sum())
print("Arquivo salvo: probabilities_5.npy")