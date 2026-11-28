"""Provider adapter contract shared by local and remote generation backends."""
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ProviderCapabilities:
    image_references: bool
    first_frame: bool
    audio: bool
    cancellation: str
    remote_execution: bool


class GenerationProvider(Protocol):
    provider_id: str
    version: str
    display_name: str
    capabilities: ProviderCapabilities

    def prepare(self, project_root, shot, *, job_id: str, seed: int, gpu_profile: str) -> dict[str, Any]:
        """Return a validated, revision-pinned provider request snapshot."""
        ...

    def validate_snapshot(self, project_root, snapshot, *, job_id: str) -> list[dict[str, Any]]:
        """Revalidate a persisted request and return its pinned asset hashes."""
        ...

    def public_descriptor(self) -> dict[str, Any]:
        """Return non-secret metadata suitable for the local UI/API."""
        ...
