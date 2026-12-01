from pathlib import Path

import pandas as pd
import pytest
from support.textgrid import textgrid_project

from core.import_words.import_word_table import ImportWordTable
from core.project.entity.project_error import ProjectError
from core.project.import_project import ImportProject
from core.project_layout.entity.project_layout import FolderLevel, ProjectLayout
from core.read_project.open_project import OpenProject
from data.project.project_databases import SQLiteProjectDatabases

databases = SQLiteProjectDatabases()
import_project = ImportProject(databases)
open_project = OpenProject(databases)
import_words = ImportWordTable(databases)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Talkers aa1 and bb2; the word tier has "hi" and "yo" in each of four recordings,
    and the phone tier h, i, y, o"""
    textgrid_project(tmp_path)
    import_project(tmp_path, ProjectLayout(levels=(FolderLevel(1, "talker"),)))
    return tmp_path


def test_what_a_table_says_about_words_makes_the_word_table(project: Path):
    table = pd.DataFrame(
        {"word": ["hi", "yo"], "pos": ["interjection", "pronoun"], "freq": [10, 3]}
    )

    result = import_words(project, table)

    assert (result.rows, result.columns) == (2, ["pos", "freq"])
    with open_project(project) as p:
        words = p.words(count="phone")
        assert words.pos.tolist() == ["interjection", "pronoun"] * 4
        assert words.n_phone.tolist() == [2] * 8
        assert str(p.columns("word").set_index("name").type.freq) == "INTEGER"


def test_a_word_table_is_replaced_by_the_next(project: Path):
    import_words(project, pd.DataFrame({"word": ["hi"], "pos": ["x"]}))

    import_words(project, pd.DataFrame({"word": ["yo"], "freq": [3]}))

    with open_project(project) as p:
        assert p.columns("word").name.tolist() == ["id", "word", "freq"]
        assert p.table("word").word.tolist() == ["yo"]


def test_words_the_tier_lacks_and_the_table_lacks_are_reported(project: Path):
    table = pd.DataFrame({"word": ["hi", "Hi", "zebra", "hi"], "pos": list("abcd")})

    result = import_words(project, table)

    # compared as written: "Hi" and "zebra" are not in the tier, and "yo" is not in
    # the table; the first of a repeated word is used
    assert result.rows == 3 and result.duplicates == 1
    assert result.unmatched_rows == ["Hi", "zebra"] and result.n_unmatched_rows == 2
    assert result.missing == ["yo"]
    with open_project(project) as p:
        words = p.table("word").set_index("word")
        assert words.pos["hi"] == "a"


def test_a_long_list_of_unmatched_words_is_cut_short_but_counted(project: Path):
    words = ["hi", *(f"w{n}" for n in range(200))]

    result = import_words(project, pd.DataFrame({"word": words, "n": range(201)}))

    assert result.n_unmatched_rows == 200 and len(result.unmatched_rows) == 50


def test_another_tier_can_be_the_words(project: Path):
    result = import_words(
        project, pd.DataFrame({"phone": ["h", "i"], "kind": ["c", "v"]}), tier="phone"
    )

    assert result.rows == 2 and result.missing == ["o", "y"]


def test_a_tier_the_project_lacks_raises_and_changes_nothing(project: Path):
    import_words(project, pd.DataFrame({"word": ["hi"], "pos": ["x"]}))

    with pytest.raises(ProjectError, match="no tier 'syllable'"):
        import_words(
            project, pd.DataFrame({"word": ["yo"], "pos": ["y"]}), tier="syllable"
        )

    with open_project(project) as p:
        assert p.table("word").word.tolist() == ["hi"]
