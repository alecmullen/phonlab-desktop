import pytest

from bootstrap.use_case_factory_impl import UseCaseFactory
from core.annotation.add_tiers import AddTiers
from core.annotation.clear_interval import ClearInterval
from core.annotation.create_label import CreateLabel
from core.annotation.delete_node import DeleteNode
from core.annotation.list_tier_names import ListTierNames
from core.annotation.load_annotation import LoadAnnotation
from core.annotation.replace_in_tier import ReplaceInTier
from core.annotation.repository.in_mem_annotation_repository import (
    InMemAnnotationRepository,
)
from core.annotation.search_tier import SearchTier
from core.annotation.update_label import UpdateLabel
from core.annotation.update_node import UpdateNode
from core.edit_audio.edit_audio import EditAudio
from core.import_metadata.apply_information_sources import ApplyInformationSources
from core.import_metadata.import_metadata import ImportMetadata
from core.import_metadata.information_sources_file import (
    LoadInformationSources,
    SaveInformationSource,
)
from core.import_metadata.match_metadata import MatchMetadata
from core.import_metadata.read_metadata_csv import ReadMetadataCsv
from core.import_words.import_words import ImportWords
from core.import_words.match_words import MatchWords
from core.import_words.save_unmatched_words import SaveUnmatchedWords
from core.import_words.word_source_file import LoadWordSource, SaveWordSource
from core.inspect_database.inspect_database import ListTables, ReadTable
from core.load_audio.load_audio import LoadAudio
from core.parse_textgrid.parse_textgrid import ParseTextGrid
from core.project.add_project_files import AddProjectFiles
from core.project.close_project import CloseProject
from core.project.rebuild_project import RebuildProject
from core.project_layout.infer_layout import InferLayout
from core.project_layout.project_layout_file import (
    LoadProjectLayout,
    SaveProjectLayout,
)
from core.project_layout.resolve_recordings import ResolveRecordings
from core.project_layout.scan_project_tree import ScanProjectTree
from core.project_layout.suggest_talker_names import SuggestTalkerNames
from core.read_tiers.preview_annotation_table import PreviewAnnotationTable
from core.save_audio.save_audio import SaveAudio
from core.spectrogram.compute_sgram import ComputeSpectrogram
from core.spectrogram.compute_sgram_mmap import ComputeSpectrogramMmap
from core.time_series.preview_time_series_file import PreviewTimeSeriesFile
from core.time_series.track_time_series import TrackTimeSeries
from core.track_formants.warm_up_formants import WarmUpFormantTracking
from core.transform_audio.filter_audio import FilterAudio
from core.transform_audio.prep_audio import PrepAudio

USE_CASE_TYPES = [
    EditAudio,
    LoadAudio,
    PrepAudio,
    FilterAudio,
    SaveAudio,
    TrackTimeSeries,
    WarmUpFormantTracking,
    ComputeSpectrogram,
    ComputeSpectrogramMmap,
    ClearInterval,
    CreateLabel,
    UpdateLabel,
    UpdateNode,
    DeleteNode,
    LoadAnnotation,
    ParseTextGrid,
    AddTiers,
    ListTierNames,
    AddProjectFiles,
    RebuildProject,
    CloseProject,
    SearchTier,
    ReplaceInTier,
    ScanProjectTree,
    InferLayout,
    ResolveRecordings,
    LoadProjectLayout,
    SaveProjectLayout,
    SuggestTalkerNames,
    PreviewAnnotationTable,
    PreviewTimeSeriesFile,
    ReadMetadataCsv,
    MatchMetadata,
    ImportMetadata,
    LoadInformationSources,
    SaveInformationSource,
    ApplyInformationSources,
    MatchWords,
    ImportWords,
    SaveUnmatchedWords,
    LoadWordSource,
    SaveWordSource,
    ListTables,
    ReadTable,
]


@pytest.mark.parametrize("use_case_type", USE_CASE_TYPES)
def test_provide_returns_instance_of_requested_use_case(use_case_type: type):
    factory = UseCaseFactory(InMemAnnotationRepository())

    assert isinstance(factory.provide(use_case_type), use_case_type)


def test_provide_returns_same_instance_each_time():
    factory = UseCaseFactory(InMemAnnotationRepository())

    assert factory.provide(EditAudio) is factory.provide(EditAudio)


def test_provide_raises_for_unknown_use_case():
    factory = UseCaseFactory(InMemAnnotationRepository())

    with pytest.raises(TypeError):
        factory.provide(int)
