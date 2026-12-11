# Chord Classifier

A Naive Bayes classifier, written from scratch in pure Python with no external libraries, that identifies major and minor guitar chords from fret notation.

```
$ python3 chord-classifier.py
Enter a chord voicing: x32010
Suggested chord: C major
```

## How It Works

### 1. Input

A chord is entered as six characters, one per string from low E to high E (standard tuning: E A D G B E).

- `0`–`9`: the fret played on that string (`0` = open string)
- `x`: the string is muted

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

$$\text{score}(r, c) = P(c) \prod_{i=1}^{5} P(f_i \mid c)$$

The highest-scoring root and quality is returned as the suggested chord.

## Data

`guitar.json` is a guitar chord database (https://github.com/tombatossals/chords-db). It covers 12 keys and many chord types. Each chord has up to four voicings, stored as per-string frets (`-1` = muted) along with a base fret, fingerings, barres, and MIDI note numbers. The classifier uses only the major and minor voicings.

## Usage

Requires Python 3. No packages to install.

```
git clone https://github.com/ronakslamba/Chord-Classifier.git
cd Chord-Classifier
python3 chord-classifier.py
```

## Files

| File | Description |
| --- | --- |
| `chord-classifier.py` | Feature extraction, training, and classification |
| `guitar.json` | Chord voicing database used for training |

## Limitations

- Classifies major and minor chords only.
- Only single-digit frets (0–9) can be entered.
- Input other than digits and `x` is not yet validated.
- An input with every string muted is not handled.

## Planned Improvements

- Input validation, plus support for frets 10 and up
- Evaluation on a held-out set of voicings, with accuracy reported here
- Log probabilities in place of multiplied raw probabilities
- More chord types: 7th, diminished, and sus chords