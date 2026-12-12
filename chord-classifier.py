# CURRENTLY ONLY CLASSIFIES MAJOR & MINOR CHORDS
# check README.md

import json
import math
import sys

# load the chord database
with open("guitar.json") as f:
    chords = json.load(f)

notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# this is so I can reference chords by different names, since it stores D# as Eb for example
# also because it stores sharps as "sharp" instead of "#"
ALIASES = {
    "C#": "Csharp", "Db": "Csharp",
    "D#": "Eb",
    "F#": "Fsharp", "Gb": "Fsharp",
    "G#": "Ab",
    "A#": "Bb",
}

# ALIASES translates into the database's names (ex: D# -> Eb), but the model itself names notes with sharps (see notes list)
# so this goes the other way: flat -> sharp, so a flat like "Bb" can be compared to the model's "A#"
FLAT_TO_SHARP = {
    "Db": "C#",
    "Eb": "D#",
    "Gb": "F#",
    "Ab": "G#",
    "Bb": "A#",
}

# this database uses the concept of base frets, which I wasn't familiar with until now
# instead of it giving the actual fret numbers for each string, it gives the fret numbers relative to a base fret
# for example, if the base fret is 5, and the frets are [0, 2, 2, 1, 0, -1], that means the actual frets are [5, 7, 7, 6, 5, -1]
# the formula is actual = base fret + fret number - 1, except for -1 and 0 (muted and open strings)
# i prefer seeing the actual frets for my own understanding, so I will convert them

# find all chord voicings for a given chord (key, suffix) [ex: ("D", "major")]
def get_chord(key, suffix):
    #key = key.replace("#", "sharp") # replace "#" with "sharp" to match the format of the database
    key = ALIASES.get(key, key)
    for chord in chords["chords"][key]:
        if chord["suffix"] == suffix:
            voicings = []
            for p in chord["positions"]:
                # find the actual fret from the base fret
                actual = []
                for fret in p["frets"]:
                    if fret > 0: # skip muted (-1) and open (0)
                        # actual = base fret + fret number - 1
                        actual.append(fret + p["baseFret"] - 1)
                    else:
                        actual.append(fret)
                new_p = p.copy()          # copy dict
                new_p["frets"] = actual   # change the copy, not the original data
                voicings.append(new_p)
            return voicings

# Test get_chord function
# print("Testing get_chord function...")
# test_key = "A"
# test_suffix = "minor"
# for p in get_chord(test_key, test_suffix):
#     print(f"{test_key} {test_suffix}: {p['frets']}")

# turn fret numbers from one chord into list of notes
def fret_to_note(frets):
    chord_notes = []
    for i in range(len(frets)): # length should always be 5 (6 strings, 0 indexed)
        fret = frets[i]
        if fret == -1:
            chord_notes.append("X")  # muted string stays the same
        #elif fret == 0:
            #chord_notes.append("O")  # open string stays the same
        # check which string we are on and calculate the note
        else:
            if i == 0:  # the first index is the 6th string, which is E
                # starting note + fret number = actual note
                # mod 12 to wrap around (12 possible notes)
                note_index = (notes.index("E") + fret) % 12   
                chord_notes.append(notes[note_index])
            elif i == 1: # the second index is the 5th string, which is A
                note_index = (notes.index("A") + fret) % 12
                chord_notes.append(notes[note_index])
            elif i == 2: # the third index is the 4th string, which is D
                note_index = (notes.index("D") + fret) % 12
                chord_notes.append(notes[note_index])
            elif i == 3: # the fourth index is the 3rd string, which is G
                note_index = (notes.index("G") + fret) % 12
                chord_notes.append(notes[note_index])
            elif i == 4: # the fifth index is the 2nd string, which is B
                note_index = (notes.index("B") + fret) % 12
                chord_notes.append(notes[note_index])
            elif i == 5: # the sixth index is the 1st string, which is E
                note_index = (notes.index("E") + fret) % 12
                chord_notes.append(notes[note_index])
    return chord_notes

# Test fret_to_note function
# print("Testing fret_to_note function...")
# voicings = get_chord(test_key, test_suffix)
# for p in voicings:
#     notes_list = fret_to_note(p["frets"])
#     print(f"{test_key} {test_suffix}: {notes_list}")

# UNUSED
# def extractor(chord, root, suffix):
#     # this function takes the notes of a chord and it's root note/key and suffix, and determines information about it 
#     # this is the home function that calls different helper functions
#     # eventually this function will be used by training() to teach the model about common features of certain chords
#     # criteria to check for:
#         # if major chord - check if there's a major 3rd
#         # if minor chord - check if there's a minor 3rd
#         # check if the lowest played note is the root note 
#         # check if it has a perfect 5th
#     print(f"extractor() called with chord: {root} {suffix}: {chord}")
#     print(f"Third is present: {check_for_third(chord, root, suffix)}")
#     print(f"Perfect fifth is present: {check_for_perfect_fifth(chord, root)}")
#     print(f"Bass is root: {bass_is_root(chord, root)}")
#     print(f"Root appears multiple times: {root_appears_multiple_times(chord, root)}")
#     return

# check for major or minor 3rd (most chords have one)
def check_for_third(chord, root, suffix):
    # this function checks if the chord has a major or minor 3rd
    # ex: major 3rd for C is E, minor 3rd for C is Eb
    # it will return True if it does, False if it doesn't

    if suffix == "major":
        # check for major 3rd
        # calculate what major 3rd would be based on root note, then look for it
        major_third_note = (notes.index(root) + 4) % 12
        if notes[major_third_note] in chord:
            return True
        else:
            return False

    if suffix == "minor":
        # check for minor 3rd
        # calculate what minor 3rd would be based on root note, then look for it
        minor_third_note = (notes.index(root) + 3) % 12
        if notes[minor_third_note] in chord:
            return True
        else:
            return False

# check for perfect 5th (most chords have one)
def check_for_perfect_fifth(chord, root):
    # this function checks if the chord has a perfect 5th
    # ex: perfect 5th for C is G
    # it will return True if it does, False if it doesn't

    perfect_fifth_note = (notes.index(root) + 7) % 12
    if notes[perfect_fifth_note] in chord:
        return True
    else:
        return False

# check if the lowest played note is the root note of the chord (usually the case)
def bass_is_root(chord, root):
    for i in range(len(chord)):
        # check the lowest string
        # if its muted, skip to the next string until we find the lowest played note
        current_note = chord[i]
        if current_note != 'X': # 'X' = muted string, skip
            if current_note == root:
                return True
            else:
                return False

# check if the root appears multiple times (helps affirm that suggested root is correct)
def root_appears_multiple_times(chord, root):
    count = 0
    for note in chord:
        if note == root:
            count += 1
    if count > 1:
        return True
    else:
        return False

# Test fret_to_note function
# print("Testing fret_to_note function...")
# voicings = get_chord(test_key, test_suffix)
# test_voicing = voicings[0]
# test_voicing = voicings[2]
# test_chord_notes = fret_to_note(test_voicing["frets"])
# extractor(test_chord_notes, test_key, test_suffix)

# verbose = whether to print the probability table (turned off when running tests)
def training(verbose=True):
    # will take in information and then create tables using Naive Bayes which it wil use 
    # to determine the probability of a chord being a certain type based on its features

    # we'll train on just major and minor chords for now, but later we can add more chord types
    # so prior probabilities will just be P(major) and P(minor) for now

    # conditional probablities to find are:
    # P(major 3rd | major) and P(minor 3rd | minor) <-- these are the main ones that will distinguish major and minor chords
    # P(perfect 5th | major) and P(perfect 5th | minor)
    # P(bass is root | major) and P(bass is root | minor)
    # P(root appears multiple times | major) and P(root appears multiple times | minor)

    # then we will evaluate each individual chord and see which type it is more likely to be based on the features it has
    # and the training data we have collected

    # the process is grab a major/minor chord from the db, extract its features, and then update the table based on
    # the features it has and what type of chord it is

    num_major_chords = 0
    num_major_chords_with_major_3rd = 0
    num_major_chords_with_minor_3rd = 0
    num_major_chords_with_perfect_5th = 0
    num_major_chords_with_bass_is_root = 0
    num_major_chords_with_root_multiple_times = 0
    num_minor_chords = 0
    num_minor_chords_with_minor_3rd = 0
    num_minor_chords_with_major_3rd = 0
    num_minor_chords_with_perfect_5th = 0
    num_minor_chords_with_bass_is_root = 0
    num_minor_chords_with_root_multiple_times = 0

    # get major chord data in every key:
    for key in notes:
        major_chords = get_chord(key, "major")
        for chord in major_chords:
            num_major_chords += 1
            chord_notes = fret_to_note(chord["frets"])
            if check_for_third(chord_notes, key, "major"):
                num_major_chords_with_major_3rd += 1
            if check_for_third(chord_notes, key, "minor"):
                num_major_chords_with_minor_3rd += 1
            if check_for_perfect_fifth(chord_notes, key):
                num_major_chords_with_perfect_5th += 1
            if bass_is_root(chord_notes, key):
                num_major_chords_with_bass_is_root += 1
            if root_appears_multiple_times(chord_notes, key):
                num_major_chords_with_root_multiple_times += 1

    # get minor chord data in every key:
    for key in notes:
        minor_chords = get_chord(key, "minor")
        for chord in minor_chords:
            num_minor_chords += 1
            chord_notes = fret_to_note(chord["frets"])
            if check_for_third(chord_notes, key, "minor"):
                num_minor_chords_with_minor_3rd += 1
            if check_for_third(chord_notes, key, "major"):
                num_minor_chords_with_major_3rd += 1
            if check_for_perfect_fifth(chord_notes, key):
                num_minor_chords_with_perfect_5th += 1
            if bass_is_root(chord_notes, key):
                num_minor_chords_with_bass_is_root += 1
            if root_appears_multiple_times(chord_notes, key):
                num_minor_chords_with_root_multiple_times += 1

    # now we have our numbers, we can calculate the probabilities and store them in a table for later use
    # print the numbers to see if they make sense
    # print(f"Number of major chords: {num_major_chords}")
    # print(f"Number of major chords with major 3rd: {num_major_chords_with_major_3rd}")
    # print(f"Number of major chords with perfect 5th: {num_major_chords_with_perfect_5th}")
    # print(f"Number of major chords with bass is root: {num_major_chords_with_bass_is_root}")
    # print(f"Number of major chords with root appears multiple times: {num_major_chords_with_root_multiple_times}")

    # print(f"Number of minor chords: {num_minor_chords}")
    # print(f"Number of minor chords with minor 3rd: {num_minor_chords_with_minor_3rd}")
    # print(f"Number of minor chords with perfect 5th: {num_minor_chords_with_perfect_5th}")
    # print(f"Number of minor chords with bass is root: {num_minor_chords_with_bass_is_root}")
    # print(f"Number of minor chords with root appears multiple times: {num_minor_chords_with_root_multiple_times}")

    # now we can calculate the probabilities based on the numbers we collected
    # for laplace smoothing:
    a = 1   
    k = 2   # k is 2 because each of these are binary. the chord either has this feature or it doesn't
    probabilities = {
        "major": {
            "P(major)": (num_major_chords + a) / (num_major_chords + num_minor_chords + (a*k)),
            "P(major 3rd | major)": (num_major_chords_with_major_3rd + a) / (num_major_chords + (a*k)),
            "P(no major 3rd | major)": (num_major_chords - num_major_chords_with_major_3rd + a) / (num_major_chords + (a*k)),
            "P(minor 3rd | major)": (num_major_chords_with_minor_3rd + a) / (num_major_chords + (a*k)),
            "P(no minor 3rd | major)": (num_major_chords - num_major_chords_with_minor_3rd + a) / (num_major_chords + (a*k)),
            "P(perfect 5th | major)": (num_major_chords_with_perfect_5th + a) / (num_major_chords + (a*k)),
            "P(no perfect 5th | major)": (num_major_chords - num_major_chords_with_perfect_5th + a) / (num_major_chords + (a*k)),
            "P(bass is root | major)": (num_major_chords_with_bass_is_root + a) / (num_major_chords + (a*k)),
            "P(bass is not root | major)": (num_major_chords - num_major_chords_with_bass_is_root + a) / (num_major_chords + (a*k)),
            "P(root appears multiple times | major)": (num_major_chords_with_root_multiple_times + a) / (num_major_chords + (a*k)),
            "P(root does not appear multiple times | major)":
                (num_major_chords - num_major_chords_with_root_multiple_times + a) / (num_major_chords + (a*k))
        },
        "minor": {
            "P(minor)": (num_minor_chords + a) / (num_major_chords + num_minor_chords + (a*k)),
            "P(minor 3rd | minor)": (num_minor_chords_with_minor_3rd + a) / (num_minor_chords + (a*k)),
            "P(no minor 3rd | minor)": (num_minor_chords - num_minor_chords_with_minor_3rd + a) / (num_minor_chords + (a*k)),
            "P(major 3rd | minor)": (num_minor_chords_with_major_3rd + a) / (num_minor_chords + (a*k)),
            "P(no major 3rd | minor)": (num_minor_chords - num_minor_chords_with_major_3rd + a) / (num_minor_chords + (a*k)),
            "P(perfect 5th | minor)": (num_minor_chords_with_perfect_5th + a) / (num_minor_chords + (a*k)),
            "P(no perfect 5th | minor)": (num_minor_chords - num_minor_chords_with_perfect_5th + a) / (num_minor_chords + (a*k)),
            "P(bass is root | minor)": (num_minor_chords_with_bass_is_root + a) / (num_minor_chords + (a*k)),
            "P(bass is not root | minor)": (num_minor_chords - num_minor_chords_with_bass_is_root + a) / (num_minor_chords + (a*k)),
            "P(root appears multiple times | minor)": (num_minor_chords_with_root_multiple_times + a) / (num_minor_chords + (a*k)),
            "P(root does not appear multiple times | minor)":
                (num_minor_chords - num_minor_chords_with_root_multiple_times + a) / (num_minor_chords + (a*k))
        }
    }
    # test probabilities by printing them out
    if verbose:
        print("Probabilities:")
        for chord_type in probabilities:
            print(f"{chord_type}:")
            for prob in probabilities[chord_type]:
                print(f"  {prob}: {probabilities[chord_type][prob]}")

    # return the probabilities dict to be used by the classify_chord() function.
    return probabilities

# test training data collection
# training()

# classify a chord based on its features and the training data we collected
# only takes in a chord and past probabilities from training data
# reads the notes, tries every combination of root and suffix, outputs the most likely based on its probabillity
# verbose = whether to print the features and scores (turned off when running tests)
# returns the winner as [root, suffix, score], ex: ["C", "major", 0.34]
def classify_chord(frets, probabilities, verbose=True):
    # test every different note in chord as root, and test it with major and minor, best probability wins

    # convert to notes
    chord = fret_to_note(frets)
    # again, just major and minor right now
    suffixes = ["major", "minor"]
    chord_scores = []
    for suffix in suffixes:
        other_suffix = "minor" if suffix == "major" else "major"
        visited_roots = []
        for note in chord:
            if note != 'X': # skip muted strings
                if note not in visited_roots:
                    visited_roots.append(note)
                    # get features assuming 'note' as key
                    has_third = check_for_third(chord, note, suffix)
                    has_opposite_third = check_for_third(chord, note, other_suffix)
                    has_perfect_fifth = check_for_perfect_fifth(chord, note)
                    has_bass_as_root = bass_is_root(chord, note)
                    has_root_appear_multiple_times = root_appears_multiple_times(chord, note)

                    if verbose:
                        print("\n")
                        print(f"{note} {suffix} has {suffix} third? {has_third}")
                        print(f"{note} {suffix} has {other_suffix} third? {has_opposite_third}")
                        print(f"{note} {suffix} has perfect fifth? {has_perfect_fifth}")
                        print(f"{note} {suffix} has bass as root? {has_bass_as_root}")
                        print(f"{note} {suffix} has root appear multiple times? {has_root_appear_multiple_times}")

                    new_probabilities = []

                    # get prior probability - P(major) or P(minor)
                    new_probabilities.append(probabilities[suffix][f"P({suffix})"])

                    # get conditional probabilities
                    if has_third:
                        new_probabilities.append(probabilities[suffix][f"P({suffix} 3rd | {suffix})"])
                    else:
                        new_probabilities.append(probabilities[suffix][f"P(no {suffix} 3rd | {suffix})"])

                    if has_opposite_third:
                        new_probabilities.append(probabilities[suffix][f"P({other_suffix} 3rd | {suffix})"])
                    else:
                        new_probabilities.append(probabilities[suffix][f"P(no {other_suffix} 3rd | {suffix})"])

                    if has_perfect_fifth:
                        new_probabilities.append(probabilities[suffix][f"P(perfect 5th | {suffix})"])
                    else:
                        new_probabilities.append(probabilities[suffix][f"P(no perfect 5th | {suffix})"])

                    if has_bass_as_root:
                        new_probabilities.append(probabilities[suffix][f"P(bass is root | {suffix})"])
                    else:
                        new_probabilities.append(probabilities[suffix][f"P(bass is not root | {suffix})"])

                    if has_root_appear_multiple_times:
                        new_probabilities.append(probabilities[suffix][f"P(root appears multiple times | {suffix})"])
                    else: 
                        new_probabilities.append(probabilities[suffix][f"P(root does not appear multiple times | {suffix})"])

                    # print(f"num of new probs in loop: {len(new_probabilities)}")

                    # in form (key, suffix, probability)
                    # print("Suffix, probabilities, and final probability:")
                    # print(suffix, new_probabilities, math.prod(new_probabilities))
                    chord_scores.append([note, suffix, math.prod(new_probabilities)])

    # Sort greatest to least
    # this line was sorting alphabetically in reverse, so it was picking F every time because it comes last alphabetically..
    # sorted_probabilities = sorted(chord_probabilities, reverse=True)

    # correctly sorts greatest to least
    # inline lambda function to sort the list by scores (second index)
    sorted_scores = sorted(chord_scores, key=lambda x: x[2], reverse=True)
    wkey, wsuffix, wprob = sorted_scores[0] # winner, highest prob is first index after sort

    # Output winning chord
    if verbose:
        print("\n")
        print(f"The inputted chord was: {frets}")
        print(f"The chord is consisted of the notes: {chord}")
        print(f"{len(sorted_scores)} scores were found")
        print(f"\n*** The model suggests this is a {wkey} {wsuffix} chord, with a score of {wprob} ***\n")
        print(f"All scores: ")
        for i in range(len(sorted_scores)):
            key, suffix, prob = sorted_scores[i]
            print(f"#{i+1}: {key} {suffix}, with a score of {prob}")

    # return the winner so other code (like run_tests) can check it
    return [wkey, wsuffix, wprob]

# some test chords, many of which the model wasn't trained on (old)
# test_frets = [0, 2, 2, 1, 0, 0]    # E major open
# test_frets = [-1, -1, 0, 7, 6, 5]   # D minor triad
# test_frets = [-1, -1, -1, 9, 8, 7] # E minor triad
# test_frets = [5, 7, -1, -1, -1, -1] # should be tie between A major, A minor, it's an A5 chord
# test_frets = [-1, 5, 7, 5, 6, 5] # d minor 7, d minor should win
# test_frets = [-1, 5, 7, 5, 7, 5] # d major 7, d major should win
# test_frets = [-1, 2, 3, 4, 3, 1] # b dim, b minor should win
# test_frets = [-1, 2, 5, 4, 4, 3] # b aug, b major should win
# test_frets = [-1, -1, 7, 7, 7, -1] # d major with A in the bass, d major still wins
# test_frets = [-1, -1, 2, 2, 2, 0] # a major with E in bass and E appearing twice, a major still wins

MAX_FRET = 24  # most guitars have 21-24 frets

# parse user input into a list of 6 frets (-1 = muted)
# accepts two forms:
#   compact:   x32010            (one character per string, only works for frets 0-9)
#   separated: x 3 2 0 1 0  or  8,10,10,9,8,8   (needed for frets 10+)
# raises ValueError with a message explaining what's wrong
def parse_frets(text):
    text = text.strip().lower()
    if not text:
        raise ValueError("no input given.")

    # if there are any spaces or commas, split on them. otherwise treat each character as a string
    if any(sep in text for sep in " ,"):
        tokens = [t for t in text.replace(",", " ").split() if t]
    else:
        tokens = list(text)

    if len(tokens) != 6:
        raise ValueError(f"expected 6 strings, got {len(tokens)}. "
                         "for frets 10+, separate with spaces or commas (ex: 8 10 10 9 8 8).")

    frets = []
    for i, token in enumerate(tokens):
        if token == "x":
            frets.append(-1)  # x = muted = -1
        elif token.isdigit():
            fret = int(token)
            if fret > MAX_FRET:
                raise ValueError(f"string {i+1} fret {fret} is too high (max is {MAX_FRET}).")
            frets.append(fret)
        else:
            raise ValueError(f"'{token}' on string {i+1} isn't valid. use a fret number or x for muted.")

    if all(fret == -1 for fret in frets):
        raise ValueError("all strings are muted. at least one string must be played.")

    return frets

# ======================================================================
# TEST DATA
# ======================================================================
# this is where the test set goes. the model is trained on guitar.json,
# so ideally most of these are voicings that AREN'T in guitar.json, that way
# we're measuring how well it handles chords it's never seen (not just memorizing)
#
# each entry is (voicing, root, suffix)
#   voicing: same format as typing a chord in (x32010, or 8 10 10 9 8 8 for frets 10+)
#   root:    the correct root note. sharps or flats both work, ex: "A#" or "Bb"
#   suffix:  the correct quality, "major" or "minor"
#
# run the tests with:
#   python3 chord-classifier.py test
#
# these are placeholder voicings just to show the format. replace them with the real test set

# CHORD SHAPES FOR TESTING
# movable chord shapes, written as the open-position version (barre at fret 0)
# each number is how far above the barre that string is fretted. -1 = muted
# root_string is which string (0 = low E) has the root note, so we can name the chord
CHORD_SHAPES = {
    "e-barre": {
        "root_string": 0,  # root is on the low E string, 0 = low E
        "major": [0, 2, 2, 1, 0, 0],  # open E major
        "minor": [0, 2, 2, 0, 0, 0],  # open E minor
    },
    "a-barre": {
            "root_string": 1,  # root is on the A string
            "major": [-1, 0, 2, 2, 2, 0],  # open A major
            "minor": [-1, 0, 2, 2, 1, 0],  # open A minor
    },
    "d-triad": {
            "root_string": 2,  # root is on the D string
            "major": [-1, -1, 2, 1, 0, -1],  # open E major triad
            "minor": [-1, -1, 2, 0, 0, -1],  # open E minor triad
    },
    "g-triad": {
                "root_string": 3,  # root is on the G string
                "major": [-1, -1, -1, 2, 2, 0],  # open A major triad
                "minor": [-1, -1, -1, 2, 1, 0],  # open A minor triad d-triad-5th-on-a
    },
    "d-triad-5th-on-a": {
                    "root_string": 2,  # root is on the D string, but we start on A
                    "major": [-1, 2, 2, 1, 0, -1],  # open E major triad (aka B6sus)
                    "minor": [-1, 2, 2, 0, 0, -1],  # open E minor triad (aka Bsusb6)
    },
    "d-triad-5th-on-a": {
                        "root_string": 2,  # root is on the D string, but we start on A
                        "major": [-1, 2, 2, 1, 0, -1],  # open E major triad (aka B6sus)
                        "minor": [-1, 2, 2, 0, 0, -1],  # open E minor triad (aka Bsusb6)
    },
    "g-triad-5th-on-d": {
                            "root_string": 3,  # root is on the g string, but we start on d
                            "major": [-1, -1, 2, 2, 2, 0],  # open E major triad (aka B6sus)
                            "minor": [-1, -1, 2, 2, 1, 0],  # open E minor triad (aka Bsusb6)
    },
    "reverse-triad-root-on-b": {
                                "root_string": 4,  # root is on the b string, but we start on d
                                "major": [-1, -1, 2, 0, 1, -1],  # open C major triad (aka Eb6)
                                "minor": [-1, -1, 1, 0, 1, -1],  # open C minor triad (aka Emb6)
    },
    "d-root-g-3rd": {
                                    "root_string": 2,  # root is on the d string
                                    "major": [-1, -1, 2, 1, -1, -1],  # open E major (just root and third)
                                    "minor": [-1, -1, 2, 0, -1, -1],  # open E minor (just root and third)
        },
}

# CREATE CHORD SHAPES FOR TESTING
# slide a shape up the neck one fret at a time, from open position until it would go past MAX_FRET
# returns test entries in the same (voicing, root, suffix) format as TEST_CHORDS
# ex: create_chord_shapes("e-barre", "major") -> [("0 2 2 1 0 0", "E", "major"), ("1 3 3 2 1 1", "F", "major"), ...]
def create_chord_shapes(shape, quality):
    offsets = CHORD_SHAPES[shape][quality]
    root_string = CHORD_SHAPES[shape]["root_string"]

    generated = []
    # the highest fret in the shape is barre + max(offsets), so stop before that passes MAX_FRET
    for barre in range(0, MAX_FRET - max(offsets) + 1):
        # move every played string up by the barre fret, leave muted strings alone
        frets = [o + barre if o != -1 else -1 for o in offsets]
        # the root is whatever note is on the root string
        root = fret_to_note(frets)[root_string]
        # join with spaces (not compact form) so frets 10+ work with parse_frets
        voicing = " ".join("x" if f == -1 else str(f) for f in frets)
        generated.append((voicing, root, quality))
    # output generated chords
    # print(f"CHORDS: {generated}")
    return generated


TEST_CHORDS = [
    # format:
    # ("022100",           "E",  "major"),  # open E
    # ("x 13 15 15 14 13", "Bb", "minor"),  # A minor shape barre, 13th fret

    # the * unpacks the returned list so each chord becomes its own entry in TEST_CHORDS

    # TYPICAL chord shapes
    # e string barre shapes, open position up to MAX_FRET
    *create_chord_shapes("e-barre", "major"),
    *create_chord_shapes("e-barre", "minor"),
    # a string barre shapes, open position up to MAX_FRET
    *create_chord_shapes("a-barre", "major"),
    *create_chord_shapes("a-barre", "minor"),
    # d string triad shapes
    *create_chord_shapes("d-triad", "major"),
    *create_chord_shapes("d-triad", "minor"),
    # g string triad shapes
    *create_chord_shapes("g-triad", "major"),
    *create_chord_shapes("g-triad", "minor"),

    # LESS TYPICAL chord shapes
    # d string triad, but the 5th is played on A string. this is technically a 6sus chord with the 5th as root, but can also be called a root/5th major/minor or just root major/minor chord
    *create_chord_shapes("d-triad-5th-on-a", "major"),
    *create_chord_shapes("d-triad-5th-on-a", "minor"),
    # g string triad, but the 5th is played on D string, same thing as above
    *create_chord_shapes("g-triad-5th-on-d", "major"),
    *create_chord_shapes("g-triad-5th-on-d", "minor"),
    # d string triad, 5th on d, 3rd on g, root on b
    *create_chord_shapes("reverse-triad-root-on-b", "major"),
    *create_chord_shapes("reverse-triad-root-on-b", "minor"),
    # d string root, g string 3rd, no fifth
    *create_chord_shapes("d-root-g-3rd", "major"),
    *create_chord_shapes("d-root-g-3rd", "minor"),
]

# run the model on every chord in test_chords and report how many it got right
# prints the chords it missed, then the overall accuracy
def run_tests(test_chords):
    # train once up front, then reuse the same probabilities for every test chord
    # verbose=False so it doesn't print the whole probability table
    probabilities = training(verbose=False)

    # counters for the final report
    correct = 0
    right_root_wrong_quality = 0  # ex: expected C major, got C minor (close, but still wrong)
    misses = []  # every wrong answer, stored as (voicing, expected, predicted) to print at the end

    # enumerate gives us the index too (i), so error messages can say which entry is bad
    # each entry gets unpacked into its 3 fields
    for i, (voicing, expected_root, expected_suffix) in enumerate(test_chords):

        # --- step 1: check the test entry itself is valid ---
        # if there's a typo in the test data, stop and say exactly which entry it is.
        # otherwise a typo would just quietly count as a miss and make the accuracy look worse than it is

        # turn the voicing string into a fret list, same as when typing a chord in
        try:
            frets = parse_frets(voicing)
        except ValueError as e:
            raise ValueError(f"test chord #{i+1} ({voicing!r}) is invalid: {e}")

        # the model names notes with sharps only (see notes list), so convert flats to sharps
        # ex: "Bb" -> "A#". if it's not a flat, .get() just returns it unchanged
        expected_root = FLAT_TO_SHARP.get(expected_root, expected_root)
        if expected_root not in notes:
            raise ValueError(f"test chord #{i+1} ({voicing!r}): {expected_root!r} isn't a valid root note")
        if expected_suffix not in ("major", "minor"):
            raise ValueError(f"test chord #{i+1} ({voicing!r}): suffix {expected_suffix!r} must be major or minor")

        # --- step 2: ask the model what it thinks the chord is ---
        # verbose=False so it doesn't print the features/scores for every single test chord
        # classify_chord returns [root, suffix, score]; the score isn't needed here
        root, suffix, score = classify_chord(frets, probabilities, verbose=False)

        # --- step 3: compare the model's answer with the correct answer ---
        # it only counts as correct if BOTH the root and the quality match
        if root == expected_root and suffix == expected_suffix:
            correct += 1
        else:
            # track "right root, wrong quality" separately since it's a different kind of mistake
            # (it found the root but mixed up major/minor, vs. getting the root itself wrong)
            if root == expected_root:
                right_root_wrong_quality += 1
            misses.append((voicing, f"{expected_root} {expected_suffix}", f"{root} {suffix}"))

    # --- step 4: report the results ---
    total = len(test_chords)
    accuracy = correct / total * 100  # as a percentage

    # list every miss first so it's easy to see which chords are tripping the model up
    # :<20 and :<10 pad the text with spaces so the columns line up
    if misses:
        print("Missed chords:")
        for voicing, expected, predicted in misses:
            print(f"  {voicing:<20} expected {expected:<10} got {predicted}")
        print()

    # :.1f rounds to 1 decimal place, ex: 95.238 -> 95.2
    print(f"{accuracy:.1f}% accuracy on {total} test chords ({correct}/{total} correct)")
    print(f"  right root, wrong quality: {right_root_wrong_quality}")
    # every miss is either "right root, wrong quality" or "wrong root", so the rest are wrong root
    print(f"  wrong root:                {len(misses) - right_root_wrong_quality}")

# test mode: "python3 chord-classifier.py test" runs the test set instead of asking for a chord
# sys.argv is the list of words typed on the command line: ["chord-classifier.py", "test"]
# so sys.argv[1:] is everything after the script name
if sys.argv[1:] == ["test"]:
    run_tests(TEST_CHORDS)
    raise SystemExit  # stop here, skip the normal chord prompt below

# normal mode: ask for a chord until a valid one is entered
while 1:
    try:
        raw = input("Enter a chord (ex: x32010, or 8 10 10 9 8 8 for frets 10+; x = muted; q = quit): ")
        # typing q (any case, surrounding spaces ignored) exits the program
        if raw.strip().lower() == "q":
            raise SystemExit
        test = parse_frets(raw)
    except ValueError as e:
        print(f"Invalid chord: {e}")
        continue
    except (EOFError, KeyboardInterrupt):
        print()
        raise SystemExit
    break

# print(f"test: {test}")

training_data = training()
classify_chord(test, training_data)
dog = create_chord_shapes("e-barre", "major")

# works for major and minor chords

# to do next: 
#   build a real test set for run_tests (see TEST_CHORDS)
#   log probabilities instead of multiplication
