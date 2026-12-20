"""
Caffeine timing neural network.

Inputs  : mg of caffeine in each 3-hour block after waking
Outputs : focus score (0-10), sleep quality that night (0-10)

Reads caffeine_log.csv (made by log_caffeine.py).
Until it has 30 days, the script trains on made-up demo data.
"""
import csv
import os
from itertools import combinations_with_replacement
import numpy as np
from log_caffeine import convert_old_log

rng = np.random.default_rng(0)
BLOCKS = ["0-3 h", "3-6 h", "6-9 h", "9+ h"]

# ---------- 1. Load data ----------
def to_features(doses):
    """Turn any number of (hours, mg) drinks into 4 numbers: mg per block."""
    x = np.zeros(len(BLOCKS))
    for hours, mg in doses:
        x[min(int(hours // 3), len(BLOCKS) - 1)] += mg
    return x

def fake_data(n=300):
    """Invented patterns so the demo runs. NOT real science about you."""
    X, Y = [], []
    for _ in range(n):
        x = to_features([(rng.uniform(0, 12), rng.uniform(40, 200))
                         for _ in range(rng.integers(0, 4))])
        focus = 4 + 4 * np.tanh(x @ [1.0, 0.8, 0.4, 0.2] / 150) - max(x.sum() - 300, 0) / 100
        sleep = 9 - x @ [0.1, 0.5, 1.5, 2.5] / 100
        X.append(x)
        Y.append(np.clip([focus, sleep] + rng.normal(0, 0.4, 2), 0, 10))
    return np.array(X), np.array(Y)

def load_log():
    X, Y = [], []
    if os.path.exists("caffeine_log.csv"):
        with open("caffeine_log.csv") as f:
            for r in csv.DictReader(f):
                doses = [map(float, d.split(":")) for d in r["doses"].split(";") if d]
                X.append(to_features(doses))
                Y.append([float(r["focus"]), float(r["sleep_quality"])])
    return np.array(X), np.array(Y)

MIN_DAYS = 30
convert_old_log()
X, Y = load_log()
days_logged = len(X)
using_demo = days_logged < MIN_DAYS
if not using_demo:
    print(f"Loaded {len(X)} days from caffeine_log.csv")
else:
    print(f"You have {len(X)} of {MIN_DAYS} days logged, using fake demo data")
    X, Y = fake_data()

# ---------- 2. Normalize (keeps training stable) ----------
x_mean, x_std = X.mean(0), X.std(0)
y_mean, y_std = Y.mean(0), Y.std(0)
x_std[x_std == 0] = 1  # avoid dividing by zero if a value never changes
y_std[y_std == 0] = 1
Xn, Yn = (X - x_mean) / x_std, (Y - y_mean) / y_std

# Hold back 20% of days to check the model works on data it hasn't seen
idx = rng.permutation(len(Xn))
split = int(0.8 * len(Xn))
tr, te = idx[:split], idx[split:]

# ---------- 3. Network: 4 -> 16 -> 16 -> 2 ----------
sizes = [len(BLOCKS), 16, 16, 2]
W = [rng.normal(0, 1 / np.sqrt(a), (a, b)) for a, b in zip(sizes, sizes[1:])]
b = [np.zeros((1, s)) for s in sizes[1:]]

def forward(x):
    acts = [x]
    for i in range(len(W)):
        z = acts[-1] @ W[i] + b[i]
        acts.append(z if i == len(W) - 1 else np.tanh(z))  # last layer is linear
    return acts

# ---------- 4. Train with backprop + gradient descent ----------
lr = 0.05
for epoch in range(3001):
    acts = forward(Xn[tr])
    err = acts[-1] - Yn[tr]
    grad = 2 * err / len(tr)
    for i in reversed(range(len(W))):
        dW = acts[i].T @ grad
        db = grad.sum(0, keepdims=True)
        if i > 0:
            grad = (grad @ W[i].T) * (1 - acts[i] ** 2)  # tanh derivative
        W[i] -= lr * dW
        b[i] -= lr * db
    if epoch % 500 == 0:
        test_loss = np.mean((forward(Xn[te])[-1] - Yn[te]) ** 2)
        print(f"epoch {epoch:4d}  train loss {np.mean(err**2):.3f}  test loss {test_loss:.3f}")

# ---------- 4b. Save the trained model ----------
# A model is just these arrays: the weights, biases and normalization numbers.
arrays = {f"W{i}": w for i, w in enumerate(W)}
arrays.update({f"b{i}": v for i, v in enumerate(b)})
np.savez("caffeine_model.npz", x_mean=x_mean, x_std=x_std, y_mean=y_mean, y_std=y_std,
         demo_data=using_demo, days=days_logged, **arrays)
print("Saved model to caffeine_model.npz")

# ---------- 5. Ask the model: how should I spread my drinks? ----------
CUPS, MG_PER_CUP = 2, 100   # change these to match your habits

def predict(x):
    return forward((x[None, :] - x_mean) / x_std)[-1][0] * y_std + y_mean

results = []
for plan in combinations_with_replacement(range(len(BLOCKS)), CUPS):
    x = np.zeros(len(BLOCKS))
    for block in plan:
        x[block] += MG_PER_CUP
    focus, sleep = predict(x)
    results.append((focus + sleep, focus, sleep, plan))  # equal weights

print(f"\nTop plans for {CUPS} drinks of {MG_PER_CUP} mg (hours after waking):")
for _, focus, sleep, plan in sorted(results, reverse=True)[:3]:
    print(f"  {' and '.join(BLOCKS[i] for i in plan):16}  focus {focus:4.1f}  sleep {sleep:4.1f}")
