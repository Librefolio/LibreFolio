"""``BRIMAssetNotice.reason_code``: the stable code of a per-asset notice's motivation.

``reason`` stays the plugin-language text (the fallback a client prints when it has no translation); ``reason_code`` is the
stable key a client translates, ``None`` while a plugin does not give one. The field is optional and LAST, so an older
payload (a stored parse output, a snapshot) that lacks it still validates.

Pure: no database, no server, no network, no file.
"""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from backend.app.schemas.brim import BRIMAssetNotice, BRIMExtractedAssetInfo

KIND = "maturity_suspected"
REASON = "Invented reason, in the plugin's language."


def _notice(**extra) -> BRIMAssetNotice:
    return BRIMAssetNotice(kind=KIND, reason=REASON, transaction_indexes=[3], **extra)


class TestReasonCodeOfAnAssetNotice:
    def test_it_defaults_to_none_and_the_two_old_fields_are_unchanged(self) -> None:
        notice = BRIMAssetNotice(kind=KIND, reason=REASON)
        assert notice.reason_code is None
        assert (notice.kind, notice.reason, notice.transaction_indexes) == (KIND, REASON, [])

    def test_it_is_the_last_field(self) -> None:
        assert list(BRIMAssetNotice.model_fields) == ["kind", "reason", "transaction_indexes", "reason_code"]

    def test_it_accepts_a_text(self) -> None:
        assert _notice(reason_code="maturity_detected").reason_code == "maturity_detected"

    def test_a_number_is_refused(self) -> None:
        with pytest.raises(ValidationError) as caught:
            _notice(reason_code=5)
        assert [error["loc"] for error in caught.value.errors()] == [("reason_code",)]

    def test_it_round_trips_through_dump_and_json(self) -> None:
        coded = _notice(reason_code="maturity_detected")
        # CF-1: transaction_indexes stays in process, off the wire; everything on the wire reads back.
        assert coded.model_dump() == {"kind": KIND, "reason": REASON, "reason_code": "maturity_detected"}
        assert BRIMAssetNotice.model_validate(coded.model_dump()).model_dump() == coded.model_dump()
        assert BRIMAssetNotice.model_validate_json(coded.model_dump_json()).model_dump() == coded.model_dump()
        uncoded = _notice()
        assert json.loads(uncoded.model_dump_json())["reason_code"] is None
        assert BRIMAssetNotice.model_validate_json(uncoded.model_dump_json()).reason_code is None

    def test_a_payload_without_it_still_validates(self) -> None:
        """An output stored by a version that did not know the field."""
        old = {"kind": KIND, "reason": REASON, "transaction_indexes": [0]}
        assert BRIMAssetNotice.model_validate(old).reason_code is None

    def test_it_travels_inside_the_extracted_asset(self) -> None:
        info = BRIMExtractedAssetInfo(extracted_name="BTP INVENTED 1/1/2030", notices=[_notice(reason_code="maturity_detected")])
        again = BRIMExtractedAssetInfo.model_validate_json(info.model_dump_json())
        assert [(item.kind, item.reason_code) for item in again.notices] == [(KIND, "maturity_detected")]

    def test_the_json_schema_lists_it_as_an_optional_text_and_the_old_fields_stay_required(self) -> None:
        """What the OpenAPI document (and the generated client) is built from."""
        schema = BRIMAssetNotice.model_json_schema()
        # One shape both ways: a field off the wire is off the schema too, or the client gets an «_Input» and an «_Output».
        assert list(schema["properties"]) == ["kind", "reason", "reason_code"]
        assert BRIMAssetNotice.model_json_schema(mode="serialization")["properties"].keys() == schema["properties"].keys()
        assert sorted(schema["required"]) == ["kind", "reason"]
        field = schema["properties"]["reason_code"]
        assert sorted(item["type"] for item in field["anyOf"]) == ["null", "string"]
        assert field.get("default") is None
