# Chord Classifier

A Naive Bayes classifier, written from scratch in pure Python with no external libraries, that identifies major and minor guitar chords from fret notation.

```
$ python3 chord-classifier.py
Enter a chord voicing: x32010

*** The model suggests this is a C major chord (99.2% confidence) ***
```

## How It Works

### 1. Input

A chord is entered as six values, one per string from low E to high E (standard tuning: E A D G B E).

- `0`–`24`: the fret played on that string (`0` = open string)
- `x`: the string is muted

There are two ways to enter a chord:

- **Compact:** six characters with no separators, such as `x32010`. This works only for frets 0–9.
- **Separated:** values split by spaces or commas, such as `x 3 2 0 1 0` or `8,10,10,9,8,8`. Use this form for frets 10 and up.

If the input has the wrong number of strings, a character other than a digit or `x`, a fret above 24, or every string muted, the program explains the problem and asks again. Type `q` at the prompt to quit.

For example, `x32010` is a C major chord: low E muted, A string 3rd fret (C), D string 2nd fret (E), G string open (G), B string 1st fret (C), high E open (E).

### 2. Frets to Notes

Each fret number is added to its string's open-string pitch and reduced to one of the 12 pitch classes (C, C#, D, …, B). Muted strings are skipped.

### 3. Candidate Roots

Every distinct sounded note is treated as a possible root, and each is paired with both qualities (major and minor). A chord with 3 distinct notes produces 6 hypotheses to score.

### 4. Features

Each hypothesis is described by five binary features, measured as intervals relative to the candidate root:

| Feature | Meaning |
| --- | --- |
| Has the hypothesis's 3rd | Major 3rd (root + 4 semitones) for major, minor 3rd (root + 3) for minor |
| Has the opposite 3rd | The 3rd belonging to the other quality |
| Has a perfect 5th | Root + 7 semitones |
| Root in the bass | The lowest sounded string plays the root |
| Root doubled | The root appears on more than one string |

### 5. Training

The model is trained on every major and minor voicing in `guitar.json`, across all 12 keys.

**Priors** are the share of training voicings in each class, with add-one (Laplace) smoothing:

$$P(\text{major}) = \frac{N_{\text{major}} + 1}{N_{\text{major}} + N_{\text{minor}} + 2}$$

**Likelihoods** for each binary feature are estimated the same way:

$$P(f_i = 1 \mid c) = \frac{\text{count}(f_i = 1, c) + 1}{N_c + 2}$$

Smoothing keeps a feature that never appeared in training from forcing a probability of zero.

### 6. Classification

Under the Naive Bayes assumption, features are treated as independent given the class, so each hypothesis is scored as:

$$P(c) \prod_{i=1}^{5} P(f_i \mid c)$$

#### Log Probabilities

Multiplying many probabilities below 1 produces very small numbers, which can lose precision or underflow to zero as more features are added. The classifier instead adds their logarithms:

$$\text{score}(r, c) = \log P(c) + \sum_{i=1}^{5} \log P(f_i \mid c)$$

Because the logarithm is increasing, the hypothesis with the highest log score is the same one that would have the highest product. Log scores are always negative; values closer to zero are more likely.

#### Normalizing to Percentages

Log scores rank the hypotheses, but they don't say how confident the model is. To get a confidence, the scores are converted back to probabilities and normalized so that every hypothesis for the chord adds up to 100% (a softmax):

$$P(r, c \mid \text{chord}) = \frac{e^{\text{score}(r, c)}}{\sum_{(r', c')} e^{\text{score}(r', c')}}$$

Before exponentiating, the highest score is subtracted from every score (the log-sum-exp trick). This leaves the percentages unchanged, since the shift cancels out in the fraction, but keeps the winner at $e^0 = 1$, so no value underflows to zero.

The percentages are relative to the hypotheses tried for that chord: they compare the candidate roots and qualities against each other. They are not the probability that the chord is major or minor at all.

#### Output

The highest-scoring root and quality is returned as the suggested chord, along with its confidence. Every hypothesis is listed with its percentage and log score:

```
*** The model suggests this is a C major chord (99.2% confidence) ***

All scores:
#1: C major, 99.2% (log score -1.065)
#2: E minor, 0.7% (log score -5.998)
#3: C minor, 0.0% (log score -9.042)
#4: G minor, 0.0% (log score -11.882)
#5: E major, 0.0% (log score -13.859)
#6: G major, 0.0% (log score -13.859)
```

`classify_chord` returns the winner as `[root, suffix, log_score, percent]`, for example `["C", "major", -1.065, 99.2]`.

## Data

`guitar.json` is a guitar chord database (https://github.com/tombatossals/chords-db). It covers 12 keys and many chord types. Each chord has up to four voicings, stored as per-string frets (`-1` = muted) along with a base fret, fingerings, barres, and MIDI note numbers. The classifier uses only the major and minor voicings.

## Usage

Requires Python 3. No packages to install.

```
git clone https://github.com/ronakslamba/Chord-Classifier.git
cd Chord-Classifier
python3 chord-classifier.py
```

To run the test set instead of entering a chord:

```
python3 chord-classifier.py test
```

## Testing

Test mode runs the classifier on every chord in `TEST_CHORDS`, a list in `chord-classifier.py`, and reports how many it identified correctly. The test set is meant to be mostly voicings that are not in `guitar.json`, so the result measures how well the model handles chords it hasn't seen.

Each test chord is a `(voicing, root, suffix)` entry:

```python
TEST_CHORDS = [
    ("022100",           "E",  "major"),
    ("x 13 15 15 14 13", "Bb", "minor"),
]
```

- **voicing:** the same format as typing a chord in: compact (`022100`) or separated (`x 13 15 15 14 13`)
- **root:** the correct root note, with sharps or flats (`A#` and `Bb` are treated as the same note)
- **suffix:** `major` or `minor`

A test chord counts as correct only when both the root and the quality match. The report lists every missed chord, then the overall accuracy and how the misses break down:

```
Missed chords:
  xx777x               expected D major    got A major

85.7% accuracy on 7 test chords (6/7 correct)
  right root, wrong quality: 0
  wrong root:                1
```

If a test entry has an invalid voicing, root, or suffix, the run stops with an error naming that entry. This keeps a typo from quietly counting as a miss.

### Generated Test Set

Instead of being typed out one by one, the test chords are generated from movable chord shapes. Each shape in `CHORD_SHAPES` is written in open position (barre at fret 0) and records which string holds the root:

```python
"e-barre": {
    "root_string": 0,                # root is on the low E string
    "major": [0, 2, 2, 1, 0, 0],     # open E major
    "minor": [0, 2, 2, 0, 0, 0],     # open E minor
},
```

`create_chord_shapes(shape, quality)` slides the shape up the neck one fret at a time, from open position until its highest note would pass fret 24. It names each chord by the note on the root string, and returns entries in the usual `(voicing, root, suffix)` format:

```python
create_chord_shapes("e-barre", "major")
# [("0 2 2 1 0 0", "E", "major"), ("1 3 3 2 1 1", "F", "major"), ...]
```

The current test set includes conventional barre and triad chord shapes, but also less conventional shapes with non-root bass notes and shapes with no fifth played:

| Shape | Description |
| --- | --- |
| `e-barre` | Full barre chord, root on the low E string |
| `a-barre` | Barre chord, root on the A string |
| `d-triad` | Three-note triad, root on the D string |
| `g-triad` | Three-note triad, root on the G string |
| `d-triad-5th-on-a` | D-string triad with the 5th added below it on the A string |
| `g-triad-5th-on-d` | G-string triad with the 5th added below it on the D string |
| `reverse-triad-root-on-b` | 5th on D, 3rd on G, root on B (root on top, not in the bass) |
| `d-root-g-3rd` | Root on D and 3rd on G only, with no 5th |

To add a shape, add an entry to `CHORD_SHAPES` and two `*create_chord_shapes(...)` lines (major and minor) to `TEST_CHORDS`. Individual voicings can still be added to `TEST_CHORDS` directly.

oolimo.com (https://www.oolimo.com/en/guitar-chords/analyze) is a guitar chord analyzer that was used to help validate test chord shapes.

### Results

```
100.0% accuracy on 369 test chords (369/369 correct)
  right root, wrong quality: 0
  wrong root:                0
```

Some of these voicings, such as open-position and standard barre shapes, also appear in `guitar.json`, so this is not a fully held-out test. The less common shapes (5th below the triad, root on top, no 5th) are a better measure of how the model handles voicings it wasn't trained on.

## Files

| File | Description |
| --- | --- |
| `chord-classifier.py` | Input parsing, feature extraction, training, classification, and test mode |
| `guitar.json` | Chord voicing database used for training |

## Limitations

- Classifies major and minor chords only.

## Planned Improvements

- More chord types: 7th, diminished, and sus chords