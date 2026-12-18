from pathlib import Path

from core.settings.formant_layout import LoadFormantLayout, SaveFormantLayout
from core.settings.save_display_plan import SaveDisplayPlan


def test_saved_formant_settings_load_again_and_none_removes_them(tmp_path: Path):
    SaveDisplayPlan()(["spectrogram"], str(tmp_path))

    SaveFormantLayout()({"method": "lpc", "order": 12}, str(tmp_path))
    assert LoadFormantLayout()(str(tmp_path)) == {"method": "lpc", "order": 12}

    SaveFormantLayout()(None, str(tmp_path))
    assert LoadFormantLayout()(str(tmp_path)) is None
    assert "plan" in (tmp_path / "phonlab.toml").read_text()


def test_a_project_without_them_has_none(tmp_path: Path):
    assert LoadFormantLayout()(str(tmp_path)) is None
