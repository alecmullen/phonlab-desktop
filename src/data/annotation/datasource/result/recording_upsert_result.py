from dataclasses import dataclass


@dataclass(frozen=True)
class RecordingUpsertResult:
    created: int = 0
    updated: int = 0
    removed: int = 0
