"""Turns an error into an instruction the user can see or feel, never one they must hear.

These come from standard articulatory phonetics. A speech-language pathologist
has not reviewed them.
"""
from .phones import CONSONANTS, VOWELS

EXAMPLE = {
    "p": "pie", "b": "boy", "m": "my", "w": "we", "f": "fun", "v": "van", "θ": "think", "ð": "this", "t": "two", "d": "do",
    "n": "no", "s": "sun", "z": "zoo", "l": "low", "ɹ": "red", "ʃ": "she", "ʒ": "measure", "tʃ": "chair", "dʒ": "job",
    "j": "yes", "k": "key", "ɡ": "go", "ŋ": "sing", "h": "hat", "i": "see", "ɪ": "sit", "eɪ": "day", "ɛ": "bed", "æ": "cat",
    "ʌ": "cup", "ɚ": "bird", "ɑ": "hot", "oʊ": "go", "ʊ": "book", "u": "blue", "aɪ": "my", "aʊ": "now", "ɔɪ": "boy",
}
HOW = {
    "p": "Press your lips together, then release a puff of air. A tissue in front of your mouth should move.",
    "b": "Press your lips together, turn your voice on, then open them.",
    "m": "Keep your lips closed and hum. Feel the buzz in your nose.",
    "w": "Round your lips tightly, then open them as you voice.",
    "f": "Rest your top teeth on your bottom lip and blow, with no throat buzz.",
    "v": "Rest your top teeth on your bottom lip and blow with your voice on. Your lip should tingle.",
    "θ": "Put your tongue tip lightly between your teeth and blow, with no throat buzz.",
    "ð": "Put your tongue tip lightly between your teeth and voice. Your tongue should tingle.",
    "t": "Touch your tongue tip to the ridge behind your top teeth, then release a puff of air.",
    "d": "Touch your tongue tip to the ridge behind your top teeth, voice, then release.",
    "n": "Hold your tongue tip on the ridge behind your top teeth and hum through your nose.",
    "s": "Keep your teeth nearly closed and your tongue behind them. Blow a thin stream of air.",
    "z": "Make the mouth shape for s, then turn your voice on. Feel the throat buzz.",
    "l": "Hold your tongue tip on the ridge behind your top teeth and let your voice flow around the sides.",
    "ɹ": "Pull your tongue back without touching the roof of your mouth, and round your lips slightly.",
    "ʃ": "Push your lips forward, pull your tongue back a little, and blow a wide stream of air.",
    "ʒ": "Make the mouth shape for sh, then turn your voice on.",
    "tʃ": "Start with your tongue tip on the ridge, then release into sh in one quick move.",
    "dʒ": "Start with your tongue tip on the ridge, voice on, and release in one quick move.",
    "j": "Raise the middle of your tongue towards the roof of your mouth, then glide into the vowel.",
    "k": "Press the back of your tongue up, then release a puff of air. Your tongue tip stays down.",
    "ɡ": "Press the back of your tongue up, voice, then release. Your tongue tip stays down.",
    "ŋ": "Press the back of your tongue up and hum through your nose. Your tongue tip stays down.",
    "h": "Open your mouth and breathe out, as if fogging a mirror.",
    "i": "Smile wide with your tongue high and forward. Hold it long.",
    "ɪ": "Relax your lips, with your tongue a little lower than for 'see'. Keep it short.",
    "eɪ": "Start with your mouth half open, then close towards a smile.",
    "ɛ": "Open your mouth halfway with relaxed lips. Keep it short.",
    "æ": "Drop your jaw and spread your lips, with your tongue low and forward.",
    "ʌ": "Relax your mouth and open it slightly. Keep it short.",
    "ɚ": "Bunch your tongue up and back, round your lips slightly, and hold.",
    "ɑ": "Drop your jaw wide, with your tongue low and flat.",
    "oʊ": "Round your lips, then tighten the circle as you finish.",
    "ʊ": "Round your lips loosely. Keep it short.",
    "u": "Push your lips into a small tight circle. Hold it long.",
    "aɪ": "Start with your jaw wide open, then close towards a smile.",
    "aʊ": "Start with your jaw wide open, then close into rounded lips.",
    "ɔɪ": "Start with rounded lips, then spread them into a smile.",
}


def tip(expected: str, heard: str | None) -> str:
    base = HOW[expected]
    if heard is None:
        return "This sound was missing or too weak to detect. " + base
    if expected in CONSONANTS and heard in CONSONANTS:
        (pe, me, ve), (ph, mh, vh) = CONSONANTS[expected], CONSONANTS[heard]
        if (pe, me) == (ph, mh) and ve != vh:
            lead = "Your voice was off. Put a hand on your throat and make it buzz. " if ve else "Your voice was on. Put a hand on your throat and keep it still. "
            return lead + base
        if mh == "nasal" and me != "nasal":
            return "Air came out of your nose. Send it through your mouth instead. " + base
        if me == "fricative" and mh == "stop":
            return "You stopped the air. Leave a small gap so it keeps flowing. " + base
        if me == "stop" and mh == "fricative":
            return "Air leaked through. Block it fully, then release. " + base
    if expected in VOWELS and heard in VOWELS and "ɚ" not in (expected, heard):
        he, hh = VOWELS[expected][0], VOWELS[heard][0]
        if he - hh >= 0.8:
            return "Open your mouth wider. " + base
        if hh - he >= 0.8:
            return "Close your mouth a little more. " + base
    return base
