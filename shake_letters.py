from statistics import mean
from relay import main
from shake_plateau import saved
from shake_lab import errors, split
from shake_controls import panel

# Codex-authored fictional readers. Entries intentionally address the original eight traces.
LETTERS = [
    "As an orchestra conductor, I see three powders playing in unison in your score. Give the late entrant its own tempo. Which part should wait before it contributes?",
    "I work the night shift at a test lab. Your favorite ratio cannot tell if a sample is young or old. Why does your forecast overshoot older mixes without slag? Try making time matter differently there.",
    "As a bookkeeper I caught the same entry three times. You are adding days into an account measured in kilograms. Close that account. Try a product expressing delayed credit for one powder.",
    "I design wind tunnels. Your latest formula has many corrections piled on. Discard the most elaborate one and try a single competition between two ingredients. Check what happens as one vanishes.",
    "I am a theater director. Stop tweaking the volume of the same plasticizer. One component seems to change the direction of the error between acts. How could you stage that reversal?",
    "As an epidemiologist I see a crossover: strata can move in opposite directions while the average hardly changes. Let the slope on age depend on a single constituent instead of repeating the pooled ratio.",
    "I repair clocks. Your formula says the influence of every powder fades with time. Which one might actually wake up later? Try a delayed rise that gradually flattens.",
    "I coordinate a protest about bad forecasts for young batches. The largest individual miss was older, yet the younger slag group looks overpredicted on average. Can you express a temporary penalty that wears off?",
]


def bins(t):
    i = t["i"]
    cases = list(zip(split(i)[1], errors(i, t["best"]), strict=True))
    result = []
    for slag in (False, True):
        for older in (False, True):
            group = [
                e for row, e in cases if (row[1] > 0) == slag and (row[7] > 14) == older
            ]
            result.append((len(group), round(mean(group), 2) if group else None))
    return result


def notes():
    tables = [
        f"Mean observed minus predicted MPa (count, mean), by no slag young, no slag old, slag young, slag old. Young means age <=14 days. {bins(t)}"
        for t in saved("plateau")["traces"]
    ]
    return dict(
        table=tables,
        personal=[x + " " + LETTERS[i] for i, x in enumerate(tables)],
        other=[x + " " + LETTERS[(i + 4) % 8] for i, x in enumerate(tables)],
    )


def run(s):
    return panel(s, notes())


if __name__ == "__main__":
    main(run)
