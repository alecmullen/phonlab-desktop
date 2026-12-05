"""Make the project database from the files of a project folder, and bring it up to date
as the folder gains recordings and annotation files, the way the app does when it opens
a project, for scripts. The folder is read as its layout says: the one given, else the
one saved in its `phonlab.toml`, else one inferred from the files. An inferred layout is
saved to the `[import]` section of `phonlab.toml` when the database is made, so the
project is read the same way afterwards, and the `[corpus]` section is filled from a
corpus description file the folder has."""

from dataclasses import dataclass, field
from pathlib import Path

from core.annotation.repository.annotation_repository import AnnotationRepository
from core.base.use_case_sync import UseCaseSync
from core.parse_textgrid.parse_textgrid import ParseTextGrid
from core.project.add_project_files import AddProjectFiles
from core.project.corpus import adopt_corpus_description
from core.project.entity.project_error import ProjectError
from core.project.entity.project_import_result import ProjectImportResult
from core.project.repository.project_databases import ProjectDatabases
from core.project_layout.entity.project_file import ProjectFile
from core.project_layout.entity.project_layout import ProjectLayout
from core.project_layout.entity.project_plan import ProjectPlan
from core.project_layout.plan_project import plan_project
from core.project_layout.project_layout_file import save_layout


class ImportNeedsReview(ProjectError):
    """Raised by `import_project` when the project needs a look before it is imported.

    The project has things its layout does not account for, or its layout was guessed
    and the guess is not clear, and nothing was imported. It is a `ProjectError`.

    Attributes
    ----------

    plan : ProjectPlan
        What was found. `str(plan)` describes it and `plan.problems` lists what needs
        a look. Fix the layout (a `phonlab.toml` in the folder, or the `layout` argument)
        or import anyway with `strict=False`."""

    def __init__(self, plan: ProjectPlan):
        self.plan = plan
        listed = "\n".join(f"  - {problem}" for problem in plan.problems)
        super().__init__(f"The project needs a look before it is imported:\n{listed}")


@dataclass(frozen=True)
class ImportResult:
    """What an import did. Recordings are named by their file stem.

    Attributes
    ----------

    created : int
        Recordings added to the database.

    updated : int
        Recordings whose files and talkers were brought up to date.

    removed : int
        Recordings that left the folder and had no annotation, so were removed.

    read : list of str
        Recordings whose annotation file was read.

    kept : list of str
        Recordings that already had an annotation, which was left as it was.

    failed : dict
        Recording -> why its annotation file could not be read. An unreadable file never
        stops the others or damages an annotation the database has.

    plan : ProjectPlan
        What the folder was found to hold."""

    created: int = 0  # recordings added to the database
    updated: int = 0  # recordings whose files and talkers were brought up to date
    removed: int = 0  # recordings no longer in the project that had no annotation
    read: list[str] = field(default_factory=list)  # annotations read
    kept: list[str] = field(default_factory=list)  # had an annotation, left as it was
    failed: dict[str, str] = field(default_factory=dict)  # annotation -> why not read
    plan: ProjectPlan | None = None


def folder_of(path: str | Path) -> Path:
    folder = Path(path)
    if not folder.is_dir():
        raise ProjectError(f"{folder} is not a folder")
    return folder


def describe_project(
    path: str | Path, layout: ProjectLayout | None = None
) -> ProjectPlan:
    """Read a project folder and say what it holds, writing nothing.

    Parameters
    ----------

    path : path-like
        The project folder.

    layout : ProjectLayout, optional
        How the folder is organized. By default the layout saved in the folder's
        `phonlab.toml` is used, and if there is none one is inferred from the files.

    Returns
    -------

    plan : ProjectPlan
        The recordings (`plan.recordings`), the layout and where it came from, and
        `plan.problems`, what a person should look at before importing. `print(plan)`
        describes it.

    Raises
    ------

    ProjectError
        If `path` is not a folder.

    Examples
    --------

    >>> plan = describe_project("my_corpus")  # doctest: +SKIP
    >>> print(plan)  # doctest: +SKIP
    >>> plan.recordings[0].talkers  # doctest: +SKIP"""
    return plan_project(str(folder_of(path)), layout)


def _add(
    repository: AnnotationRepository,
    plan: ProjectPlan,
    files: list[ProjectFile],
    replace: bool,
    remove_others: bool,
) -> ImportResult:
    """Run AddProjectFiles over `files` to the end, and say what it did"""
    add_project_files = AddProjectFiles(repository, ParseTextGrid(repository))
    last = ProjectImportResult()
    for last in add_project_files(files, replace=replace, remove_others=remove_others):
        pass
    return ImportResult(
        created=last.registered,
        updated=last.updated,
        removed=last.removed,
        read=list(last.imported),
        kept=list(last.kept),
        failed=dict(last.why_failed),
        plan=plan,
    )


class ImportProject(UseCaseSync[ImportResult]):
    def __init__(self, project_databases: ProjectDatabases):
        self.project_databases = project_databases

    def __call__(
        self, path: str | Path, layout: ProjectLayout | None = None, strict: bool = True
    ) -> ImportResult:
        """Make the project database (`phonlab.db`) of a folder, or bring it up to date.

        Every recording of the folder is added or updated, recordings that left the folder
        and have no annotation are removed, and the annotation file of each recording whose
        annotation is empty is read. An annotation the database already has is never
        replaced, so corrections made in it are kept (see `update_annotations`). A layout that
        was given or inferred is saved to the folder's `phonlab.toml`, so that the folder is
        read the same way next time. A corpus description file the folder has (a TalkBank
        `0metadata.cdc`) is copied into the `[corpus]` section of `phonlab.toml`, unless
        that section is already there.

        Parameters
        ----------

        path : path-like
            The project folder.

        layout : ProjectLayout, optional
            How the folder is organized. By default the layout saved in `phonlab.toml` is
            used, and if there is none one is inferred from the files.

        strict : bool (default True)
            Refuse a project whose plan has problems (annotation files that belong to no
            sound file, sound files that look like copies or do not fit the filename
            template, an unclear guess at the layout...): nothing is written and
            `ImportNeedsReview` is raised. If False the project is imported as the layout
            reads it.

        Returns
        -------

        result : ImportResult

        Raises
        ------

        ImportNeedsReview
            If `strict` and the project has problems.

        ProjectError
            If `path` is not a folder, the database is in use by another program (the desktop
            app may have the project open), or it was made by a newer version of phonlab.

        Examples
        --------

        >>> print(describe_project("my_corpus"))  # doctest: +SKIP
        >>> import_project("my_corpus")  # doctest: +SKIP"""
        folder = folder_of(path)
        plan = plan_project(str(folder), layout)
        if strict and plan.problems:
            raise ImportNeedsReview(plan)  # before anything is written
        with self.project_databases.writing(folder, create=True) as repository:
            result = _add(
                repository, plan, plan.files, replace=False, remove_others=True
            )
        if plan.layout_source != "saved":
            save_layout(str(folder), layout or plan.layout)
        adopt_corpus_description(folder)
        return result


class AddRecordings(UseCaseSync[ImportResult]):
    def __init__(self, project_databases: ProjectDatabases):
        self.project_databases = project_databases

    def __call__(
        self, path: str | Path, layout: ProjectLayout | None = None
    ) -> ImportResult:
        """Add the recordings a folder has and the database lacks, with their annotations.

        Recordings the database has are not touched.

        Parameters
        ----------

        path : path-like
            The project folder, which must have a project database.

        layout : ProjectLayout, optional
            As for `import_project`.

        Returns
        -------

        result : ImportResult

        Raises
        ------

        ProjectError
            If the folder has no project database, or as for `import_project`."""
        folder = folder_of(path)
        plan = plan_project(str(folder), layout)
        with self.project_databases.writing(folder) as repository:
            known = {r.file_stem for r in repository.list_recordings()}
            new = [file for file in plan.files if file.file_stem not in known]
            return _add(repository, plan, new, replace=False, remove_others=False)


class UpdateAnnotations(UseCaseSync[ImportResult]):
    def __init__(self, project_databases: ProjectDatabases):
        self.project_databases = project_databases

    def __call__(
        self,
        path: str | Path,
        recordings: list[str] | None = None,
        overwrite: bool = False,
        layout: ProjectLayout | None = None,
    ) -> ImportResult:
        """Read the annotation files of recordings the database has.

        A recording whose annotation is empty (it had no file before) is filled in. One that
        has an annotation is left as it is, because the database is where corrections are
        kept, unless `overwrite`.

        Parameters
        ----------

        path : path-like
            The project folder, which must have a project database.

        recordings : list of str, optional
            Only these recordings (file stems). All of them by default.

        overwrite : bool (default False)
            Replace annotations the database has with what the files say now.

        layout : ProjectLayout, optional
            As for `import_project`.

        Returns
        -------

        result : ImportResult
            `result.read` are the recordings whose annotation was read, `result.kept` those
            left as they were, and `result.failed` the files that could not be read (the
            annotation of such a recording is left as it was).

        Raises
        ------

        ProjectError
            If a recording named is not in the database, or as for `add_recordings`."""
        folder = folder_of(path)
        plan = plan_project(str(folder), layout)
        with self.project_databases.writing(folder) as repository:
            known = {r.file_stem for r in repository.list_recordings()}
            wanted = set(recordings) if recordings is not None else known
            if missing := sorted(wanted - known):
                raise ProjectError(f"The project has no recording {missing}")
            files = [file for file in plan.files if file.file_stem in wanted]
            result = _add(
                repository, plan, files, replace=overwrite, remove_others=False
            )
        # recordings the database has are not counted as made or brought up to date
        return ImportResult(
            0, len(result.read), 0, result.read, result.kept, result.failed, plan
        )
