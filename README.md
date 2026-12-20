# Caffeine-Nueral-Network
A neural network that trains on your caffeine habits. (Note that this project was made using AI)

A small neural network, built from scratch with NumPy, that learns from your own daily logs how the timing of caffeine affects your focus and your sleep. It then suggests how to spread your drinks across the day.

This is a learning project and a personal experiment, not medical advice.

## How it works

1. You log your drinks, a focus rating and a sleep rating each day.
2. The network takes the **mg of caffeine you had in each 3-hour block after waking** (0-3 h, 3-6 h, 6-9 h, 9+ h) and predicts two things: **focus** (0-10) and **sleep quality** that night (0-10).
3. After training, the script tries every way of spreading a set number of drinks across those blocks, runs each plan through the network, and prints the top three by combined focus and sleep score.

## Files

| File | What it does |
|---|---|
| `log_caffeine.py` | Daily logging tool. Run it whenever you have a drink, and again the next morning to rate your sleep. |
| `caffeine_net.py` | Trains the network on your log, saves the model and prints the top plans. |
| `caffeine_predict.py` | Loads the saved model and predicts focus and sleep for a plan you type in. No retraining. |

Files the scripts create in the same folder:

| File | Contents |
|---|---|
| `caffeine_log.csv` | Finished days: drinks, focus and sleep. This is the training data. |
| `drink_history.csv` | Which drinks you had on each finished day. |
| `pending.json` | Days still waiting for a sleep rating. |
| `my_drinks.json` | Custom drinks you added to the menu. |
| `caffeine_model.npz` | The trained model (weights, biases and normalization values). |

Keep all three scripts in the same folder and run them from it.

## Setup

You need Python 3 and NumPy:

```
pip install numpy
```

## Daily use

**During the day**, run:

```
python log_caffeine.py
```

- The first time you add a drink each day, it asks what time you woke up. After that you only enter the clock time of each drink, or press Enter for the current time.
- Times can be written as `7:30am`, `730`, `2 pm`, `14:15` or `8`.
- Pick the drink from the menu and say how many servings you had (0.5 means half). Choose "Something else" to add your own drink, which is saved for next time.
- Rate your focus when you're ready to judge the day. You can skip it and do it on a later run.
- A caffeine-free day still counts: add no drinks and just rate your focus.
- The script shows a running total and warns you above 400 mg.

**The next morning**, run it again. It asks you to rate last night's sleep (0-10) and then saves the finished day to `caffeine_log.csv`.

## Training and getting suggestions

```
python caffeine_net.py
```

This trains the network, saves `caffeine_model.npz` and prints the top three plans for 2 drinks of 100 mg.

Until you have **30 completed days**, it trains on made-up demo data instead. The output tells you how many days you have. Don't act on the suggestions until it says it loaded your own days.

## Trying a plan without retraining

```
python caffeine_predict.py 1:100 6:80
```

Each drink is `hours_after_waking:mg`, so that example is 100 mg at 1 hour and 80 mg at 6 hours after waking. It prints the predicted focus and sleep, and warns you if the model was trained on demo data.

To use the model from your own Python code:

```python
import caffeine_predict as cp

model = cp.load_model()
focus, sleep = cp.predict(model, [(1, 100), (6, 80)])
```

## Settings you can change

| Setting | Where | Effect |
|---|---|---|
| `DRINKS` | `log_caffeine.py` | The menu and the mg per serving. Edit the numbers to match your usual drinks. |
| `CUPS`, `MG_PER_CUP` | `caffeine_net.py` | The plans the final search considers. |
| `focus + sleep` | `caffeine_net.py`, in the final search | Change to `focus + 2 * sleep` if sleep matters more to you. |
| `MIN_DAYS` | `caffeine_net.py` | How many completed days are needed before your own data is used. |
| `BLOCKS` | `caffeine_net.py` and `caffeine_predict.py` | The time blocks. If you change them, change both files and retrain. |

## Data format

`caffeine_log.csv` has one row per day. Drinks are stored as `hours:mg` pairs separated by semicolons:

```
doses,focus,sleep_quality
1.5:95.0;6.0:80.0,7.0,8.0
```

If you used an earlier version that saved `my_log.csv`, those days are copied over automatically.

## Limitations

- **Correlation, not cause.** The network only sees patterns in your logs. It can't tell whether caffeine or something else (stress, exercise, a bad night before) caused a good or bad day.
- **Small data.** Thirty days is a minimum, not a guarantee. More days give more reliable results.
- **Vary your timing.** If you always drink coffee at the same time, the model has nothing to compare. Try different timings on different days, ideally chosen at random rather than by how tired you feel.
- **Stay within what you've logged.** Predictions for plans unlike anything in your log are guesses.
- **Rough numbers.** The mg values for each drink are typical figures, and real drinks vary a lot by brand and cup size.
- **Kinds of drinks.** The network only sees mg and timing, not which drink it came from.
- **Time blocks.** Two drinks in the same 3-hour block look identical to the network.

About 400 mg a day is the usual guideline limit for healthy adults, but your own limit may be lower, for example if you are pregnant, have a heart condition or take certain medications. Check with a doctor if you're unsure.

## Troubleshooting

- **"No caffeine_model.npz yet"**: run `python caffeine_net.py` first.
- **It keeps using demo data**: you need 30 completed days, meaning drinks, a focus rating and a sleep rating. Check the "Completed days" count printed by `log_caffeine.py`.
- **Drinks after midnight**: the script goes by the calendar date, so a drink logged after midnight counts as a new day and asks for your wake time again. Logging late drinks before you go to bed avoids this.
