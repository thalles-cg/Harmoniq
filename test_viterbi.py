import numpy as np
import librosa

from utils.mir_eval_modules import idx2voca_chord

# Parâmetros do experimento
PROBABILITIES_FILE = "probabilities_5.npy"
SECONDS_PER_FRAME = 10.0 / 108.0
MIN_DURATION = 0.30
SELF_PERSISTENCE = 0.90

probabilities = np.load(PROBABILITIES_FILE)
chord_map = idx2voca_chord()

# Previsão original: classe de maior probabilidade em cada frame.
raw_indices = np.argmax(probabilities, axis=1)
raw_labels = [chord_map[int(index)] for index in raw_indices]

# Mantém como estados apenas as classes presentes na previsão original.
states = list(dict.fromkeys(raw_labels))
state_index = {label: i for i, label in enumerate(states)}

# Agrega as probabilidades das classes BTC que tenham o mesmo rótulo.
# Neste vocabulário, cada classe possui seu próprio rótulo, incluindo X e N.
observations = np.zeros((len(states), len(raw_labels)), dtype=np.float64)

for class_index, label in chord_map.items():
  if label in state_index:
    observations[state_index[label]] += probabilities[:, class_index]

# Formato esperado pelo Viterbi: estados x frames.
observations = np.maximum(observations, 1e-12)
observations /= observations.sum(axis=0, keepdims=True)

# Modelo de transição: favorece permanência no estado atual.
num_states = len(states)
transition = np.full(
  (num_states, num_states),
  (1.0 - SELF_PERSISTENCE) / max(num_states - 1, 1),
  dtype=np.float64,
)

np.fill_diagonal(transition, SELF_PERSISTENCE)

if num_states == 1:
  transition[0, 0] = 1.0

# Viterbi discriminativo do librosa.
smoothed_indices = librosa.sequence.viterbi_discriminative(
  observations,
  transition,
)

smoothed_labels = [states[int(index)] for index in smoothed_indices]


def to_events(labels):
  events = []
  start = 0

  for i in range(1, len(labels) + 1):
    if i == len(labels) or labels[i] != labels[start]:
      begin_time = start * SECONDS_PER_FRAME
      end_time = min(i * SECONDS_PER_FRAME, 24.59)
      duration = end_time - begin_time

      if duration >= MIN_DURATION and labels[start] != "N":
        events.append(
          (begin_time, end_time, labels[start], duration)
        )

      start = i

  return events


raw_events = to_events(raw_labels)
smoothed_events = to_events(smoothed_labels)

print("\n=== BTC original (sem suavização) ===")
for start, end, chord, duration in raw_events:
  print(f"{start:6.2f}s - {end:6.2f}s | {chord:10s} | {duration:.2f}s")

print("\n=== Após Viterbi ===")
for start, end, chord, duration in smoothed_events:
  print(f"{start:6.2f}s - {end:6.2f}s | {chord:10s} | {duration:.2f}s")

print("\nEventos originais:", len(raw_events))
print("Eventos após Viterbi:", len(smoothed_events))