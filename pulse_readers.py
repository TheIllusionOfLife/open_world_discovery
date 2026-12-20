from pulse_closed import read, extend
from pulse_once import difference
from relay import main

NOTES = [
    "I grade essays. Everything gets a small bonus except the top third of w, where you overshoot badly. Stop rubbing out tiny fractions. Put a hinge near the upper third of w.",
    "I reconcile shipments. One account, c, runs from positive to negative, while p goes the other way. I would isolate those two as a contrast and curve it, rather than carry every column.",
    "I draw landscapes. I see a ridge in s, not a steady ramp. Your tweaks to the denominator have barely moved it. Make one peak without using p.",
    "I tune amplifiers. c is the problem at the quiet end. Try a response that changes quickly at low c and flattens off. Don't add another linear correction.",
    "I am a potter. The dip in the middle of f is still there. Why dilute its curve with the average of five unrelated measurements? Try a bowl made of f alone.",
    "I design skate parks. c has positive errors at both edges and a deep negative middle. Your products have bought nothing. Draw a simple U in c, with the center near 1.5.",
    "I make lenses. The middle of s is out of focus while the two edges miss in the opposite direction. Use one curved surface in s alone. Its linear part is already accounted for.",
    "I price concert seats. The cheap and premium ends of w look different from the middle. Let the slope break at the middle of w and throw out the other variables for one round.",
]


def letter(t, j, offset=0):
    i = t["i"]
    return NOTES[i // 4 * 4 + (i + offset) % 4] if j == 9 else ""


def experiment(s, offset):
    out = extend(s, read("closed")["states"], lambda t, j: letter(t, j, offset), 9)
    out["increment"] = difference(out["states"], "closed")
    return {"increment": out["increment"], "states": out["states"]}


def run(s):
    return experiment(s, 0)


if __name__ == "__main__":
    main(run)
