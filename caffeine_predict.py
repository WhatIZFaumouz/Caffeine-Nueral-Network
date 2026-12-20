"""
Load the saved model and predict focus and sleep for a plan. No retraining.

Usage:  python caffeine_predict.py 1:100 6:80
        (each drink is hours-after-waking:mg, so that's 100 mg at 1 h and 80 mg at 6 h)
"""
import sys
import numpy as np

BLOCKS = 4  # must match caffeine_net.py

def load_model(path="caffeine_model.npz"):
    return np.load(path)

def predict(model, doses):
    """doses: list of (hours_after_waking, mg). Returns (focus, sleep)."""
    x = np.zeros(BLOCKS)
    for hours, mg in doses:
        x[min(int(hours // 3), BLOCKS - 1)] += mg
    a = (x - model["x_mean"]) / model["x_std"]
    layers = sum(1 for k in model.files if k.startswith("W"))
    for i in range(layers):
        a = a @ model[f"W{i}"] + model[f"b{i}"]
        if i < layers - 1:
            a = np.tanh(a)
    focus, sleep = (a.ravel() * model["y_std"] + model["y_mean"])
    return focus, sleep

if __name__ == "__main__":
    try:
        model = load_model()
    except FileNotFoundError:
        raise SystemExit("No caffeine_model.npz yet. Run python caffeine_net.py first.")
    try:
        doses = [tuple(map(float, arg.split(":"))) for arg in sys.argv[1:]]
    except ValueError:
        raise SystemExit("Use hours:mg pairs, like 1:100 6:80")
    focus, sleep = predict(model, doses)
    print(f"Predicted focus {focus:.1f}/10, sleep {sleep:.1f}/10")
    if bool(model["demo_data"]):
        print("Warning: this model was trained on fake demo data, not your logs.")
    else:
        print(f"(Trained on {int(model['days'])} of your days)")
