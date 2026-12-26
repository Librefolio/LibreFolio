"""The drawings the sample assets and brokers wear: invented ones, never the mark of a company.

They are uploaded files, as the icon a user chooses is. ``icons.json`` beside them says which drawing is whose and under
which file id, always the same: the public demo (``frontend/scripts/demo/icons.mjs``) reads the same list, and
publishes those drawings and no other image.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from backend.app.services.files import static_uploads

FOLDER = Path(__file__).resolve().parents[1] / "fixtures" / "sample_icons"


@dataclass(frozen=True)
class SampleIcon:
    id: str
    file: str
    asset: str | None = None
    broker: str | None = None
    in_the_demo: bool = True

    @property
    def path(self) -> Path:
        return FOLDER / self.file

    @property
    def address(self) -> str:
        return f"/api/v1/uploads/file/{self.id}"

    def upload(self, user_id: int, at: datetime) -> str:
        """Put the drawing among the uploaded files, as ``user_id``'s; its address."""
        content = self.path.read_bytes()
        folder = static_uploads.get_uploads_dir()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{self.id}{self.path.suffix}").write_bytes(content)
        metadata = {
            "id": self.id,
            "original_name": self.file,
            "extension": self.path.suffix,
            "mime_type": "image/png",
            "size_bytes": len(content),
            "uploaded_at": at.isoformat(),
            "uploaded_by_user_id": user_id,
            "description": "Sample icon",
        }
        static_uploads._save_metadata(self.id, metadata)
        return self.address


SAMPLE_ICONS = [SampleIcon(**row) for row in json.loads((FOLDER / "icons.json").read_text(encoding="utf-8"))]
