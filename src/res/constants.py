from core.project.constants import PROJECT_DATABASE_FILENAME, PROJECT_FILE_NAME
from ui.document.state.plot_layout_state import PlotType

# -- Settings files --
DISPLAY_SECTION = "display"
PLAN_KEY = "plan"
HIDDEN_TIERS_KEY = "hidden_tiers"
TIER_ORDER_KEY = "tier_order"
TIER_FONTS_KEY = "tier_fonts"
# Where each kind of time-series data was last exported to
EXPORT_FOLDERS_KEY = "export_folders"
# The formant tracking settings a project opens with, if any
FORMANTS_KEY = "formants"
# Long recordings are measured over time a chunk of this many seconds at a time
TIME_SERIES_CHUNK_SEC = 30
# The source of each time-series pane, top to bottom
TIME_SERIES_PLAN_KEY = "time_series"

# -- Files --
# Opening either of these opens the directory that holds it as a project
PROJECT_MARKER_FILES = (PROJECT_FILE_NAME, PROJECT_DATABASE_FILENAME)

# -- Mouse --
DOUBLE_CLICK_INTERVAL_MS = 250

# -- Document Window --
DEFAULT_WINDOW_LENGTH = 10
PLOT_ROW_SPACING = 8
PLOT_ROW_WEIGHT = {
    PlotType.WAVEFORM: 50,
    PlotType.SPECTROGRAM: 100,
    PlotType.ANNOTATION: 50,
    PlotType.TIME_SERIES: 60,
}
# The most time-series panes a document offers to show
MAX_TIME_SERIES_PANES = 4

# -- Document Plot --
LEFT_AXIS_WIDTH = 70

# -- Audio Editing --
MAX_UNDO_HISTORY = 10
ZERO_CROSSING_SEARCH_MS = 5

# -- Audio Player --
LATENCY_WARNING_THRESHOLD_S = 0.1
PLAYBACK_POST_ROLL_S = 0.5
PLAYBACK_FINISH_TIMEOUT_MARGIN_S = 2.0
DEFAULT_PLAYBACK_SPEED = 1.0
PLAYBACK_SPEEDS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0)

# -- Spectrogram --
MAX_SGRAM_LENGTH = 10
DEFAULT_GRAY_CUTOFF = 0.6
SPECTROGRAM_PRE_EMPHASIS = 0.94
SPECTROGRAM_LOW_PERCENTILE = 20
SPECTROGRAM_HIGH_PERCENTILE = 80
SPECTROGRAM_PERCENTILE_SAMPLE_SIZE = 100_000
SPECTROGRAM_WINDOW_SEC = {
    "fft": 0.008,
    "multitaper": 0.02,
    "cepstral": 0.04,
    "lpc": 0.03,
    "mel": 0.064,  # fixed by phonlab
}
SPECTROGRAM_STEP_SEC = {
    "fft": 0.001,
    "multitaper": 0.004,
    "cepstral": 0.004,
    "lpc": 0.004,
    "mel": 0.001,
}
SPECTROGRAM_MULTITAPER_NW = 3.0
SPECTROGRAM_CEPSTRAL_LIFT_SEC = 0.003
PHONLAB_DOCS_URL = "https://phonlab.readthedocs.io/en/latest/"
SPECTROGRAM_DOCS = {
    "fft": "acoustphon.html#phonlab.compute_sgram",
    "multitaper": "acoustphon.html#phonlab.compute_mt_sgram",
    "cepstral": "acoustphon.html#phonlab.cepstral_smooth",
    "lpc": "acoustphon.html#phonlab.RLPC_formants",
    "mel": "audphon.html#phonlab.compute_mel_sgram",
}
MEL_MIN_TOP_FREQUENCY = 8000
MEL_AXIS_TICKS_HZ = (
    100,
    200,
    300,
    500,
    700,
    1000,
    1500,
    2000,
    3000,
    4000,
    5000,
    6000,
    7000,
)
CEPSTRAL_SEGMENT_SEC = 5

# -- Spectral Slice --
GOLDEN_RATIO = 1.618
SPECTRAL_SLICE_MAX_RANGE_DB = 100  # most dB shown below the loudest spectrum
SPECTRAL_SLICE_SIZE = (480, 320)  # px, of the figure
# The colors of the two spectra, which the tabs for their settings share (Okabe-Ito:
# distinguishable by color-blind viewers)
SPECTRUM_COLORS = ("#0072B2", "#D55E00")

# -- Formant Tracking --
FORMANT_PREEMPHASIS = {
    "ifc": 0.94,
    "lpc": 0.94,
    "rlpc": 0.94,
    "tvlp": 0.95,
    "dppt": 0.0,
}
FORMANT_STEP_SEC = 0.01
FORMANT_LENGTH_SEC = {
    "ifc": 0.03,  # placeholder: IFC doesn't have window length setting
    "lpc": 0.03,
    "rlpc": 0.03,
    "tvlp": 0.1,
    "dppt": 0.03,
}
FORMANT_VOICING_THRESHOLD = 0.5

# -- Time series --
# The defaults of phon.get_f0: the pitch range looked in (Hz) and the step (s)
F0_MIN_HZ = 63
F0_MAX_HZ = 400
F0_STEP_SEC = 0.005
# Usual names for the time column of a time-series file, in lower case
TIME_COLUMN_NAMES = ("sec", "secs", "seconds", "time", "times", "t")
# How far past the end of the audio the times of a time-series file may go
TIME_SERIES_DURATION_SLACK = 1.05
# The rows of a time-series file shown when checking how it reads
SERIES_PREVIEW_ROWS = 12
FORMANT_DOCS = {
    "ifc": "acoustphon.html#phonlab.IFC_formants",
    "lpc": "acoustphon.html#phonlab.LPC_formants",
    "rlpc": "acoustphon.html#phonlab.RLPC_formants",
    "tvlp": "acoustphon.html#phonlab.TVLP_formants",
    "dppt": "acoustphon.html#phonlab.DPPT_formants",
}
FORMANT_AUTO_ORDER = -1  # let phonlab choose the LPC order
FORMANT_MIN_ORDER = 6
FORMANT_MAX_ORDER = 30
FORMANT_TOP_FREQUENCY = 6000
FORMANT_MEDIAN_F0 = 200
FORMANT_DELTA_F = 1100
FORMANT_LPC_SAMPLE_RATE = 12000
# Audio analyzed each side of a chunk of formant tracking
FORMANT_CHUNK_OVERLAP_SEC = 1

# -- Audio Processing __
DEFAULT_FILTER_ORDER = 8

# -- Annotations --
NODE_V_MARGIN = 7
NODE_H_MARGIN = 5
POINT_LABEL_WIDTH = 100
LABEL_HEIGHT_RATIO = 0.8
# The tints that show whose tier a label is on, one for each talker in turn
TALKER_TINTS = (
    (31, 119, 180),
    (255, 127, 14),
    (44, 160, 44),
    (214, 39, 40),
    (148, 103, 189),
    (140, 86, 75),
)
LABEL_FONT_FAMILY = "Arial"
LABEL_FONT_SIZE = 16
SAME_NODE_PIXEL_THRESH = 7

# -- Project Import --
PROJECT_PREVIEW_ROWS = 15
PROJECT_REPORT_EXAMPLES = 8

# -- Legacy Annotation Formats --

# -- Added Information (CSV files) --

# -- Database Inspection --
DATABASE_VIEW_ROW_LIMIT = 5000
WORD_EXAMPLE_UNMATCHED = 8  # unmatched words shown in the word table dialog

# -- Toolbar --
# Dark text in light and dark mode alike, and a clear look for a view that is on
# Only the view toggles (buttons with the property `viewToggle`) are drawn as
# buttons; icon buttons keep the platform's look
TOOLBAR_STYLE = """
QToolBar QToolButton[viewToggle="true"] {
    color: #1a1a1a;
    background: #f2f2f2;
    border: 1px solid #b8b8b8;
    border-radius: 4px;
    padding: 2px 6px;
    margin: 1px;
}
QToolBar QToolButton[viewToggle="true"]:hover { background: #e2e2e2; }
QToolBar QToolButton[viewToggle="true"]:checked {
    color: #000000;
    background: #bcd6f7;
    border-color: #2f6fc4;
}
QToolBar QToolButton[viewToggle="true"]:disabled { color: #8c8c8c; }
QToolBar QToolButton[viewToggle="true"][popupMode="1"] { padding-right: 16px; }
QToolBar QToolButton[viewToggle="true"]::menu-button {
    border-left: 1px solid #b8b8b8;
    width: 14px;
}
QToolBar QToolButton[viewToggle="true"]::menu-arrow { width: 7px; height: 7px; }
QToolBar QToolButton[popupMode="1"] { padding-right: 18px; }
QToolBar QToolButton::menu-button {
    border-left: 1px solid #b8b8b8;
    width: 16px;
}
"""
