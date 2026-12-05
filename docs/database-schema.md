# The project database (`phonlab.db`)

A phonlab project keeps what it knows about its recordings in one database file,
`phonlab.db`, in the project folder. The desktop app makes it, corrects it, and adds
information to it; analysis scripts read it. This page says what is in it and how to
find your way around, without assuming which optional information a project has.

Every query below was run against a database made by the app's own import code.

## Three kinds of table and column

A table or column is one of:

- **Core**: always there, and what scripts can rely on. Changing or removing one is a
  change of schema version.
- **Optional** (tables only): made by the app when a project first has something to
  put in them, so a project with no word table has no `word` table. A script asks
  whether it is there before using it.
- **Open**: added by the researcher (age and sex of talkers, frequency and part of
  speech of words, any column of a CSV file added to recordings). The schema promises
  nothing about them except what they are called and what type they were given.

The tables and their core columns are defined in one place, the SQLAlchemy entities of
the app's data layer (`src/data/*/entity/`); this page describes them.

## Finding out what a project has

```python
from sqlalchemy import create_engine, inspect

# read only: the app may be open on the same file
engine = create_engine("sqlite:///file:phonlab.db?mode=ro&uri=true")
con = engine.connect()

tables = inspect(engine).get_table_names()


def columns(table):
    """{name: declared type} of a table"""
    return {c["name"]: str(c["type"]) for c in inspect(engine).get_columns(table)}


"word" in tables  # has a word table been added?
"pos" in columns("word")  # does it have part of speech?
```

The queries below pass `con` to `pandas.read_sql`. Open a database you only read with `mode=ro`: the app may be open on the same file.
`bootstrap.project_scripting` (below) does all of this for you.

## Tables

### `recording` (core)

One row per recording.

| column | type | |
|---|---|---|
| `id` | INTEGER | primary key |
| `file_stem` | VARCHAR | unique; the path of the recording without its extension, relative to the project folder (`aa1/aa1_01`) |
| `audio_file` | VARCHAR | path of the sound file, relative to the project folder; null if the recording has none |
| `annotation_file` | VARCHAR | the file the annotation was read from, if it came from one |
| `data_files` | JSON | `{kind: path}` of files that go with the recording (formant tracks...) |
| `fields` | JSON | `{name: value}` of variables taken from folder and file names (`{"dialect": "north"}`) |
| `video_file` | TEXT | a video of the recording, as a path in the project, or the name an ELAN file gives it |
| `media_offset` | REAL | seconds, as an ELAN file gives for its sound; annotation times are not shifted by it |
| `target_talker` | TEXT | the talker the folders and file names say, kept when the annotation file names talkers of its own |
| *others* | | **open**: columns added from a CSV file of recording information |

`fields` is JSON, so a value is read with `json_extract(fields, '$.dialect')`.

### `talker` (core)

One row per talker who is in a recording.

| column | type | |
|---|---|---|
| `id` | INTEGER | primary key |
| `name` | VARCHAR | unique |
| *others* | | **open**: columns added from a CSV file of talker information (`age`, `sex`...) |

### `recording_talker` (core)

Who is in which recording: one row for each recording and talker. A recording with
several talkers has several rows, in the order they were recorded.

| column | type | |
|---|---|---|
| `id` | INTEGER | |
| `recording_id` | INTEGER | → `recording.id` |
| `talker_id` | INTEGER | → `talker.id` |

### `annotation_type` (core)

One row per tier of a recording. Recordings have their own tiers: tier `word` of
one recording and tier `word` of another are two rows.

| column | type | |
|---|---|---|
| `id` | INTEGER | |
| `annotation_id` | INTEGER | → `recording.id` (the name is older than the table) |
| `name` | VARCHAR | the tier's name |
| `talker_id` | INTEGER | → `talker.id`, empty when no source says; who produced the tier, when its source says (ELAN participant, subtitle talker) or the project works it out (CHAT speaker). |

### `annotation_node` (core)

A point in time of a recording. Tiers share nodes: when the end of a word and of its
last phone are the same time they are the same node, and moving it moves both.

| column | type | |
|---|---|---|
| `id` | INTEGER | |
| `annotation_id` | INTEGER | → `recording.id` |
| `time` | DOUBLE | seconds from the start of the annotation |

### `annotation_label` (core)

An interval of a tier with its text.

| column | type | |
|---|---|---|
| `id` | INTEGER | |
| `annotation_type_id` | INTEGER | → `annotation_type.id` |
| `label_text` | TEXT | |
| `start_node_id`, `end_node_id` | INTEGER | → `annotation_node.id` |

### `word` (optional table; open columns)

Made when the user adds a table of words (a frequency list, a lexicon). It is not
linked to the labels by an id: a word of the table is the label text of a tier, compared as
written (the case counts), so the tier it applies to is the one the user matched it
with.

| column | type | |
|---|---|---|
| `id` | INTEGER | |
| `word` | TEXT | unique |
| *others* | | **open**: whatever the user's table had (`pos`, `freq`...) |

### `recording_channel` (optional table)

Only for a recording stored as one sound file per channel.

| column | type | |
|---|---|---|
| `id` | INTEGER | |
| `recording_id` | INTEGER | → `recording.id` |
| `channel` | VARCHAR | the label of the channel |
| `audio_file` | VARCHAR | path of that channel's file |
| `talker_id` | INTEGER | → `talker.id`, if known |

## Names that mean the same thing in every project

The names of open columns are the researcher's. Where people usually add the same kind of
information, use the same name so scripts can be shared; this is a recommendation,
the database does not check it.

| table | name | values |
|---|---|---|
| `word` | `pos` | part of speech: `noun`, `verb`, `adjective`, `determiner`... |
| `word` | `freq` | frequency, a number |
| `talker` | `sex`, `age` | as the researcher records them |

Column names are letters, digits and underscores, and start with a letter or underscore.

## Using it

### A flat table of labels

The tables are joined by id, which is awkward for analysis. This view gives one row per
label:

```sql
CREATE TEMP VIEW label_table AS
SELECT r.file_stem AS recording, t.name AS tier,
       s.time AS t1, e.time AS t2, l.label_text AS label
FROM annotation_label AS l
JOIN annotation_type  AS t ON t.id = l.annotation_type_id
JOIN recording        AS r ON r.id = t.annotation_id
JOIN annotation_node  AS s ON s.id = l.start_node_id
JOIN annotation_node  AS e ON e.id = l.end_node_id;
```

A temporary view lives only in your connection, so it works on a read-only file.

```python
import pandas as pd

labels = pd.read_sql("SELECT * FROM label_table WHERE tier = 'word'", con)
```

### Who is in each recording

```python
pd.read_sql(
    """
SELECT r.file_stem, k.name AS talker, r.target_talker
FROM recording AS r
JOIN recording_talker AS rt ON rt.recording_id = r.id
JOIN talker AS k ON k.id = rt.talker_id""",
    con,
)
```

Add `k.age` (or any open column) only after checking `columns("talker")` has it.

### What is under a label: count the phones in each word

What a label contains is not stored; it is the labels of another tier within its time
span. Compare times (not node ids: two nodes may be the same time without being shared):

```sql
SELECT w.recording, w.t1, w.t2, w.label AS word,
       (SELECT COUNT(*) FROM label_table AS p
         WHERE p.recording = w.recording AND p.tier = 'phone'
           AND p.t1 >= w.t1 AND p.t2 <= w.t2) AS n_phones
FROM label_table AS w
WHERE w.tier = 'word';
```

### Are words with the same number of phones longer as verbs than as adjectives?

Only for a project whose word table has `pos`:

```python
if "pos" not in columns("word"):
    raise SystemExit("this project's word table has no part of speech")

words = pd.read_sql(
    """
SELECT w.recording, w.t1, w.t2, w.label AS word,
       (SELECT COUNT(*) FROM label_table AS p
         WHERE p.recording = w.recording AND p.tier = 'phone'
           AND p.t1 >= w.t1 AND p.t2 <= w.t2) AS n_phones
FROM label_table AS w WHERE w.tier = 'word'""",
    con,
)
words = words.merge(pd.read_sql("SELECT word, pos FROM word", con), on="word")
words["duration"] = words.t2 - words.t1
words.groupby(["n_phones", "pos"]).duration.agg(["mean", "count"])
```

### Added columns whose names you do not know

```python
columns("talker")  # everything, core and added
set(columns("talker")) - {"id", "name"}  # what the researcher added
```

## The schema version

The table `schema_info` holds the version of the schema in its one row, an integer that
goes up when a change would break a script that knew the older schema (a column renamed
or removed, a table split). Adding an open column does not change it. The app marks a
database with the current version when it makes or opens one.

A database with no version was made before versions were kept and is read as version 1;
the app brings such a database up to date when it opens it (the table of recordings was
called `annotation` then). `Project.schema_version` says which a project has. A database
whose version is newer than the one this phonlab knows is refused (`ProjectError`) for
reading: what it has may not be what the code expects.

## What is not promised yet

- **Changes to the schema.** The file carries a version number in `schema_info` (now
  1; see above).
- **Types.** Added columns are `TEXT`, `INTEGER` or `REAL`. A column of numbers read
  from a CSV file that had a stray word in it is `TEXT`; check the type before averaging.
- **Writing.** The app and the functions in "Making and updating a database" below write
  to the file. A script that writes with SQL of its own can break rules they keep (nodes
  shared between tiers, the order of tiers), so read the file with `mode=ro`.
- **Names of core columns.** Some are older than what they mean: `annotation_id` in
  `annotation_type` and `annotation_node` points at a recording. They would be renamed
  together with the first version number.

## Making and updating a database from files

`bootstrap.project_scripting` also makes and updates the database from the files of a
project folder. It runs the use cases the app runs (`src/core/project`), which read the
files and work out the layout (folders, file names, channels) with `src/core/read_tiers`
and `src/core/project_layout`, so a database made this way is the one the app makes.

```python
from bootstrap.project_scripting import describe_project, import_project

plan = describe_project("my_corpus")  # reads the folder, writes nothing
print(plan)  # layout, counts, and what needs a look
plan.problems  # [] when the project reads cleanly

result = import_project("my_corpus")  # makes phonlab.db (and phonlab.toml)
```

`describe_project` and `import_project` take the folder and, optionally, a `ProjectLayout`.
The layout used is the one given, else the one in the folder's `phonlab.toml`, else one
inferred from the files; an inferred or given layout is saved to `phonlab.toml` so the
folder reads the same way next time. The file is TOML and can be edited by hand. Its
`[import]` section is the layout: folder levels (`[[import.levels]]`, each with a `field`
and an optional `template` that splits the folder name into variables), the filename
template (`[import.filename]`), and a talker template (`[import.talker]`) that builds the
talker's name from those variables (`{region}_{session}_{gender}_{num}`). A `[corpus]`
section holds what the project says about the corpus as a whole (`title`, `creator`,
`doi`...); `import_project` fills it from a corpus description file the folder has
(`0metadata.cdc`) when it is empty, and `open_project(...).corpus()`, `load_corpus` and
`save_corpus` read and write it.

**What needs a look.** Inference is a guess. `import_project` is `strict` by default: if
`plan.problems` is not empty (annotation files that belong to no sound file, sound files
that look like copies or do not fit the filename template, annotation files kept in
several folders for the same recordings, sound files named like channels that cannot be
read to check, no sound files at all) it writes nothing and raises `ImportNeedsReview`,
whose `plan` says what was found. Fix the layout in `phonlab.toml`, or pass
`strict=False` to import as the layout reads the folder.

**Bringing a database up to date.** Each takes the folder, and none replaces an annotation
the database has unless asked, because the database is where corrections are kept:

| function | does |
|---|---|
| `import_project(folder)` | makes the database if it is missing; adds and updates recordings, removes ones that left the folder and have no annotation, reads annotation files of recordings whose annotation is empty |
| `add_recordings(folder)` | adds only recordings the database lacks, with their annotations |
| `update_annotations(folder, recordings=None, overwrite=False)` | reads annotation files of recordings the database has: fills in empty ones; with `overwrite` replaces annotations that exist (all, or the file stems in `recordings`) |

Each returns an `ImportResult`: how many recordings were `created`, `updated`, `removed`,
which annotations were `read`, which were `kept` as they were, and which files `failed`
(an unreadable file never stops the others or damages the annotation the database has).

**Talkers and words.** A table (a DataFrame or a CSV file) with a row per talker or word:

```python
from bootstrap.project_scripting import import_talkers, import_words

import_talkers("my_corpus", "talkers.csv")  # first column names the talker
import_words("my_corpus", words_df, tier="word")  # first column has the words
```

The other columns become columns of the talker table (updated if they are there already)
or make the word table (replaced each time). Column names are made safe (`Age (years)`
becomes `Age_years`) and typed `INTEGER`, `REAL` or `TEXT` from their values. Talkers
match ignoring case; words match as written, with the label text of the tier. The
`TableImportResult` says how many rows were stored and which rows matched nothing in the
project and which talkers or words the table lacks (the first 50 of each, and how many
there are).

**While the app is open.** A write to a database the app is writing at that moment
raises `ProjectError` rather than waiting; close the project in the app or try again.
A database with a newer schema version than the package knows is refused.

## Reading a single annotation file

`read_annotation` reads a file of any format phonlab reads (`.TextGrid`, `.eaf`, `.srt`,
CHAT `.cha`, Buckeye `.words`, TIMIT `.wrd`) into the same table `Project.labels()` gives, for a
script that needs the labels of one file (a figure for a paper, say):

```python
from core.read_tiers.read_annotation import read_annotation

labels = read_annotation("S24-003.srt")  # tier, talker, t1, t2, label
words = read_annotation("s1.TextGrid", tier="word")
```

`read_tiers` gives the same tiers as a list of dicts, as `phonlab.read_textgrid_with` does.

## Where the code is

What a script uses is in `bootstrap.project_scripting`: reading a database
(`open_project`, `Project`) and making and updating one (`describe_project`,
`import_project`, `add_recordings`, `update_annotations`, `import_talkers`,
`import_words`). Each is a use case of `src/core` given the data layer's databases, and
is documented where it is defined. The readers of annotation files are in
`src/core/read_tiers`, the layout and the corpus description in `phonlab.toml` in
`src/core/project_layout` and `src/core/project`. `data` and these parts of `core` import
nothing of the desktop app (`test/test_portable_layers.py`), as they are meant to move into
the phonlab library.

## The Python interface (`bootstrap.project_scripting`)

`open_project` does what the sections above do by hand. It is the `OpenProject` use case
of `src/core/read_project`, given the data layer's databases, which define the tables.
It opens the file read only.

```python
from bootstrap.project_scripting import open_project

with open_project("my_corpus") as project:  # the folder, or the phonlab.db in it
    project.tables()  # ['annotation_label', ..., 'word']
    project.columns("talker")  # DataFrame: name, type, kind
    project.has_column("word", "pos")  # True

    project.recordings()  # every column, 'fields' made columns
    project.talkers()  # every column, added ones too
    project.recording_talkers()  # recording, talker
    project.tiers()  # recording, tier, talker, n_labels

    project.labels(tier="word")  # recording, tier, talker, t1, t2, label
    project.labels(tier=["word", "phone"], talker="Ann", recording="aa1/aa1_01")

    project.count_within("word", "phone")  # labels of 'word' + n_phone
    words = project.words(count="phone")  # + the word table's columns (pos, freq...)
```

The question about part of speech then is:

```python
words = project.words(count="phone")
words["duration"] = words.t2 - words.t1
words.groupby(["n_phone", "pos"]).duration.agg(["mean", "count"])
```

What it does when the project lacks something:

- A tier, talker or recording that is not there raises `ProjectError` and names the ones
  that are: `The project has no tier ['syllable']; it has ['word', 'phone']`.
- A project with no word table, or asking for a talker when no tier has one, raises
  `ProjectError` with what to do, instead of returning nothing.
- The `talker` column of `labels()` and `tiers()` is always there, and empty when the
  source files did not say who made a tier.

Not done yet: a project of tens of thousands of words has not been timed.
