"""
Daily caffeine logger.  Run:  python log_caffeine.py

Run it as often as you like: add each drink as you have it (just give the clock time;
you enter your wake-up time once a day), and your focus when you know it.
The next morning, rate your sleep. Finished days go into caffeine_log.csv,
where drinks are stored as hours:mg pairs, e.g. 1.5:100;6.0:80
"""
import csv
import json
import os
import re
from datetime import date, datetime

LOG = "caffeine_log.csv"
PENDING = "pending.json"   # days still waiting for a sleep rating
OLD_LOG = "my_log.csv"     # one-drink format from the previous version
MY_DRINKS = "my_drinks.json"     # drinks you add yourself
HISTORY = "drink_history.csv"    # which drinks you had on finished days

# Rough mg of caffeine per serving. Real drinks vary, so edit to match yours.
DRINKS = {
    "Cola (12 oz)": 57,
    "RedBull (8.4 oz)": 80,
    "RedBull (12 oz)": 114,
    "C4 Can": 200,
    "C4 Powder (1 Scoop)": 200,
    "MTN Dew": 98,
}

def ask(prompt, low, high):
    while True:
        try:
            value = float(input(f"{prompt} ({low}-{high}): "))
            if low <= value <= high:
                return value
        except ValueError:
            pass
        print(f"  Please enter a number from {low} to {high}.")

def parse_time(text):
    """Read '7', '7:30', '730', '7:30am', '7 pm' or '19:30' as minutes after midnight."""
    m = re.fullmatch(r"(\d{1,2})(?::?(\d{2}))?\s*([ap]m?)?", text.strip().lower())
    if not m:
        return None
    hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ampm:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if ampm[0] == "p" else 0)
    if hour > 23 or minute > 59:
        return None
    return hour * 60 + minute

def ask_time(prompt, default_now=False):
    """Ask for a clock time. Returns minutes after midnight."""
    hint = "press Enter for now" if default_now else "e.g. 7:30am"
    while True:
        text = input(f"{prompt} ({hint}): ")
        if default_now and not text.strip():
            now = datetime.now()
            return now.hour * 60 + now.minute
        minutes = parse_time(text)
        if minutes is not None:
            return minutes
        print("  Try something like 7:30am, 14:15 or 8.")

def clock(minutes):
    return f"{minutes // 60}:{minutes % 60:02d}"

def hours_since(wake, when):
    """Hours from waking to a drink, allowing drinks after midnight."""
    return round(((when - wake) % 1440) / 60, 2)

def yes(prompt):
    return input(f"{prompt} (y/n): ").strip().lower().startswith("y")

def save_pending(pending):
    with open(PENDING, "w") as f:
        json.dump(pending, f)

def choose_drink():
    """Show the menu and return (name, mg for the amount you had)."""
    drinks = dict(DRINKS)
    if os.path.exists(MY_DRINKS):
        with open(MY_DRINKS) as f:
            drinks.update(json.load(f))
    names = list(drinks)
    for number, name in enumerate(names, 1):
        print(f"  {number:2}. {name}: {drinks[name]:g} mg")
    other = len(names) + 1
    print(f"  {other:2}. Something else")

    choice = ask("  Which one", 1, other)
    while choice != int(choice):
        choice = ask("  Enter a whole number", 1, other)
    if choice < other:
        name = names[int(choice) - 1]
        mg = drinks[name]
    else:
        name = input("  Name of the drink: ").strip() or "Other"
        mg = ask("  Caffeine in mg per serving", 0, 600)
        saved = {}
        if os.path.exists(MY_DRINKS):
            with open(MY_DRINKS) as f:
                saved = json.load(f)
        saved[name] = mg
        with open(MY_DRINKS, "w") as f:
            json.dump(saved, f)
    servings = ask("  How many servings (0.5 = half)", 0.25, 6)
    return name, mg * servings

def save_history(day, doses):
    new_file = not os.path.exists(HISTORY)
    with open(HISTORY, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["date", "hours_after_waking", "drink", "mg"])
        for h, mg, *name in doses:
            writer.writerow([day, h, name[0] if name else "", mg])

def add_day(doses, focus, sleep):
    new_file = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["doses", "focus", "sleep_quality"])
        writer.writerow([";".join(f"{h}:{mg}" for h, mg, *_ in doses), focus, sleep])

def convert_old_log():
    """Bring over days saved by the previous version (runs once)."""
    if os.path.exists(OLD_LOG) and not os.path.exists(LOG):
        with open(OLD_LOG) as f:
            for r in csv.DictReader(f):
                add_day([(r["hours_after_waking"], r["dose_mg"])], r["focus"], r["sleep_quality"])
        print("Copied your earlier days into caffeine_log.csv")

def main():
    convert_old_log()
    pending = {}
    if os.path.exists(PENDING):
        with open(PENDING) as f:
            pending = json.load(f)
    for entry in pending.values():  # upgrade entries from the previous version
        if "doses" not in entry:
            entry["doses"] = [[entry.pop("hours"), entry.pop("dose")]]

    today = date.today().isoformat()

    # 1. Finish earlier days
    for day in sorted(d for d in pending if d < today):
        if not yes(f"Rate your sleep for the night of {day}?"):
            if yes("  Discard that day?"):
                del pending[day]
                save_pending(pending)
            continue
        entry = pending[day]
        if entry.get("focus") is None:
            entry["focus"] = ask("  Focus that day", 0, 10)
        sleep = ask("  Sleep quality", 0, 10)
        add_day(entry["doses"], entry["focus"], sleep)
        save_history(day, entry["doses"])
        del pending[day]
        save_pending(pending)
        print("  Saved.")

    # 2. Today's drinks
    entry = pending.get(today, {"doses": [], "focus": None})
    if entry.get("wake") is not None:
        print(f"Wake-up time today: {clock(entry['wake'])}")
    for h, mg, *name in entry["doses"]:
        print(f"Already logged today: {name[0] if name else 'caffeine'}, {mg:g} mg at {h:g} h after waking")
    while yes("Add a drink?"):
        if entry.get("wake") is None:
            entry["wake"] = ask_time("  What time did you wake up today?")
        while True:
            when = ask_time("  What time was the drink?", default_now=True)
            h = hours_since(entry["wake"], when)
            if h <= 18:
                break
            print(f"  That's {h:g} hours after waking ({clock(entry['wake'])}), which is too long. Check the time.")
        name, mg = choose_drink()
        entry["doses"].append([h, mg, name])
        pending[today] = entry
        save_pending(pending)
        total = sum(d[1] for d in entry["doses"])
        print(f"  Added {name}: {mg:g} mg at {clock(when)} ({h:g} h after waking). Today's total: {total:g} mg")
        if total > 400:
            print("  Heads up: that's over 400 mg, the usual daily limit for healthy adults.")

    # 3. Today's focus (skip until you're ready to judge the day)
    if yes("Rate today's focus now?"):
        entry["focus"] = ask("  Focus today", 0, 10)
        pending[today] = entry   # also covers caffeine-free days
        save_pending(pending)

    done = 0
    if os.path.exists(LOG):
        with open(LOG) as f:
            done = sum(1 for line in f if line.strip()) - 1
    print(f"Completed days: {done}")

if __name__ == "__main__":
    main()