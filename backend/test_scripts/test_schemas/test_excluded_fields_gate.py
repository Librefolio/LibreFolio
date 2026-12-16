"""CF-7a-bis gate: a field off the wire (``exclude=True``) never stays required.

A response model must read back what it writes: ``Model.model_validate(answer.model_dump(mode="json"))``. A field with
``exclude=True`` and no default leaves the answer yet stays required, so every client that validates the answer fails
on it (the red of train 3, ``ToolDiagnosticsResponse.capabilities``). Such a field gets a default (``X | None =
Field(default=None, exclude=True)``) or leaves the model; an input contract that needs it required keeps it on its own
input model, which no answer reuses (B1 of CF-7a-bis).

The gate walks every Pydantic model of ``backend.app.schemas`` and every model an API route answers with or receives,
nested ones included.
"""

from __future__ import annotations

import importlib
import pkgutil
import typing
from datetime import date

from fastapi.routing import APIRoute
from pydantic import BaseModel, Field, TypeAdapter

import backend.app.schemas as schemas_package

#: ``(module.Class, field)`` → the written reason it may stay required off the wire. Starts empty (CF-7a-bis): an
#: exception is a decision of the contract's designer, with its reason beside it.
EXCEPTIONS: dict[tuple[str, str], str] = {}


def _models_in(annotation: object, found: set[type[BaseModel]]) -> None:
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if annotation in found:
            return
        found.add(annotation)
        for field in annotation.model_fields.values():
            _models_in(field.annotation, found)
        return
    for argument in typing.get_args(annotation):
        _models_in(argument, found)


def _routes(routes: list) -> typing.Iterator[APIRoute]:
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "original_router"):
            yield from _routes(route.original_router.routes)
        elif hasattr(route, "routes"):
            yield from _routes(route.routes)


def _all_models() -> set[type[BaseModel]]:
    found: set[type[BaseModel]] = set()
    for module_info in pkgutil.walk_packages(schemas_package.__path__, schemas_package.__name__ + "."):
        module = importlib.import_module(module_info.name)
        for value in vars(module).values():
            if isinstance(value, type) and issubclass(value, BaseModel) and value.__module__.startswith(schemas_package.__name__):
                _models_in(value, found)
    from backend.app.main import app  # noqa: PLC0415 - the real app, as api sync reads it; imported when first needed

    for route in _routes(app.routes):
        _models_in(route.response_model, found)
        for extra in (route.responses or {}).values():
            if isinstance(extra, dict):
                _models_in(extra.get("model"), found)
        for parameter in route.dependant.body_params:
            _models_in(parameter.field_info.annotation, found)
    return found


def _required_off_the_wire(models: typing.Iterable[type[BaseModel]]) -> list[tuple[str, str]]:
    return sorted((f"{model.__module__}.{model.__qualname__}", name) for model in models for name, field in model.model_fields.items() if field.exclude is True and field.is_required())


def test_no_field_leaves_the_wire_and_stays_required():
    found = _required_off_the_wire(_all_models())
    unexplained = [item for item in found if item not in EXCEPTIONS]
    assert not unexplained, "fields off the wire (exclude=True) that stay required: give them a default or take them off the model (CF-7a-bis):\n" + "\n".join(f"  {model}.{field}" for model, field in unexplained)


def test_every_exception_still_names_a_required_excluded_field_and_says_why():
    found = set(_required_off_the_wire(_all_models()))
    assert all(reason.strip() for reason in EXCEPTIONS.values()), "an exception carries its written reason"
    stale = sorted(set(EXCEPTIONS) - found)
    assert not stale, f"exceptions that no longer apply, to remove: {stale}"


def test_the_gate_sees_a_required_excluded_field_and_lets_a_defaulted_one_pass():
    class _Probe(BaseModel):
        kept: int
        off_required: int = Field(exclude=True)
        off_defaulted: int | None = Field(default=None, exclude=True)

    assert _required_off_the_wire([_Probe]) == [(f"{_Probe.__module__}.{_Probe.__qualname__}", "off_required")]


def test_the_walk_reaches_route_models_and_nested_ones():
    names = {model.__name__ for model in _all_models()}
    # A route answer (tools diagnostics) and a model only nested in an answer (the pool snapshot inside it).
    assert {"ToolDiagnosticsResponse", "ToolPoolSnapshot"} <= names


# =============================================================================
# Read-back on real instances: the defaults let the answer validate, the validators must also accept the None
# =============================================================================


def _stress_output():
    from backend.app.schemas.risk.outputs import RiskStressBucketAudit, RiskStressConfiguredBucketImpact, RiskStressImpact, RiskStressOutput  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.risk.scenarios import RiskScenarioDimension  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.risk.vocabulary import RiskStressApplicationRule, RiskStressMethod  # noqa: PLC0415 - one builder, one import

    def audit(bucket: str, exposure: float, applied: str, shock: float, rule) -> RiskStressBucketAudit:
        return RiskStressBucketAudit(exposure_bucket_id=bucket, exposure=exposure, candidate_bucket_ids=[applied], applied_bucket_id=applied, bucket_shock=shock, shock_contribution=exposure * shock, rule=rule)

    return RiskStressOutput(
        method=RiskStressMethod.HYPOTHETICAL,
        dimension=RiskScenarioDimension.SECTOR,
        classification_coverage=1,
        impacts=[
            RiskStressImpact(
                asset_id=7,
                shock_return=-0.16,
                dimension=RiskScenarioDimension.SECTOR,
                bucket_audit=[audit("Technology", 0.6, "Technology", -0.2, RiskStressApplicationRule.DIRECT), audit("Financials", 0.4, "Other", -0.1, RiskStressApplicationRule.OTHER)],
            )
        ],
        configured_buckets=[
            RiskStressConfiguredBucketImpact(bucket_id="Other", shock=-0.1, applied_asset_count=1, asset_exposure_total=0.4),
            RiskStressConfiguredBucketImpact(bucket_id="Technology", shock=-0.2, applied_asset_count=1, asset_exposure_total=0.6),
        ],
    )


def _replay_audit():
    from backend.app.schemas.risk.results import RiskHistoricalReplayAudit, RiskHistoricalReplayExcludedAsset, RiskHistoricalReplayExclusionTreatment, RiskHistoricalReplayProxyAsset  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.risk.scenarios import RiskScenarioMissingHistoryPolicy  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.risk.vocabulary import RiskCompositionPolicy  # noqa: PLC0415 - one builder, one import

    return RiskHistoricalReplayAudit(
        proxy_count=1,
        proxy_assets=[RiskHistoricalReplayProxyAsset(asset_id=7, proxy_asset_id=9)],
        excluded_count=1,
        excluded_assets=[RiskHistoricalReplayExcludedAsset(asset_id=11, weight=0.2, treatment=RiskHistoricalReplayExclusionTreatment.ZERO_RETURN_RESIDUAL)],
        excluded_weight_total=0.2,
        missing_history_policy=RiskScenarioMissingHistoryPolicy.MANUAL_PROXY_OR_EXCLUDE,
        composition_policy=RiskCompositionPolicy.CURRENT_BUY_AND_HOLD,
    )


def _risk_outputs() -> list[BaseModel]:
    from backend.app.schemas.risk.outputs import RiskAssetSetDrawdownOutput, RiskAssetSetVarCvarOutput, RiskContributionOutput, RiskVarCvarOutput  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.risk.vocabulary import RiskReturnBasis  # noqa: PLC0415 - one builder, one import
    from backend.test_scripts.test_schemas.test_risk_schemas import _asset_set_drawdown_item, _chart_var_cvar_payload, _contribution_output  # noqa: PLC0415 - the factories of their own suite
    from backend.test_scripts.test_services.test_risk_simulation import bootstrap_output  # noqa: PLC0415 - the factory of its own suite

    return [
        _stress_output(),
        bootstrap_output(),
        RiskContributionOutput(**_contribution_output()),
        RiskVarCvarOutput(**_chart_var_cvar_payload(horizon_days=30, horizon_observations=21, observations=20)),
        RiskAssetSetVarCvarOutput(confidence_level=0.95, horizon_days=30, horizon_observations=21, observations=20, items=[{"asset_id": 1, "value_at_risk": 0.03, "conditional_value_at_risk": 0.04}]),
        RiskAssetSetDrawdownOutput(available_start=date(2026, 1, 1), available_end=date(2026, 1, 9), calculation_basis="joint_calendar", return_basis=RiskReturnBasis.PRICE_ONLY, items=[_asset_set_drawdown_item()]),
    ]


def _answers(tmp_path) -> list[BaseModel]:
    from backend.app.schemas.portfolio.yield_on_cost import YieldOnCostFxProvenance  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.settings import SchedulerLogCurrentPriceItem, SchedulerStateResponse  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.signals.result import SignalResult  # noqa: PLC0415 - one builder, one import
    from backend.app.schemas.signals.vocabulary import SignalAvailabilityReason, SignalErrorCode, SignalStatus  # noqa: PLC0415 - one builder, one import
    from backend.app.services.risk.scenario_catalog import load_risk_scenario_catalog  # noqa: PLC0415 - one builder, one import
    from backend.test_scripts.test_schemas.test_admin_contract_fields import CREATED, _report  # noqa: PLC0415 - the factory of its own suite
    from backend.test_scripts.test_schemas.test_signal_schemas import _raw_availability, _raw_result, _raw_warning  # noqa: PLC0415 - the factories of their own suite

    job = {"last_run_at": CREATED.isoformat(), "last_duration_s": 12.5, "last_status": "ok", "last_items_ok": 7, "last_items_err": 1, "last_items_deferred": 0, "retry_at": None, "consecutive_failures": 0, "next_attempt_at": None}
    return [
        *_risk_outputs(),
        _replay_audit(),
        # A signal result of every status, availability, coverage and warm-up populated; a partial one also on its
        # coverage. Without data_quality: see KNOWN_NOT_READABLE.
        *[SignalResult.model_validate(_raw_result(status)) for status in (SignalStatus.OK, SignalStatus.PARTIAL, SignalStatus.UNAVAILABLE)],
        SignalResult.model_validate(_raw_result(SignalStatus.FAILED, SignalErrorCode.COMPUTE_ERROR)),
        SignalResult.model_validate(
            {
                **_raw_result(SignalStatus.PARTIAL),
                "availability": _raw_availability(partial_coverage_used=True, reason=SignalAvailabilityReason.DATA_GAP),
                "warmup": _raw_result(SignalStatus.OK)["warmup"],
                "warnings": [_raw_warning()],
            }
        ),
        _report(),
        SchedulerStateResponse.model_validate({"current_price": job, "history_sync": job, "profile_read": job, "server_tz": "UTC", "server_now_utc": "09:30", "scheduler_timezone": "UTC"}),
        SchedulerLogCurrentPriceItem(asset_id=41, name="Invented Fund", ok=False, deferred=True, retry_after=90.0),
        YieldOnCostFxProvenance(purpose="income", requested_date=date(2026, 3, 2), rate_date=date(2026, 2, 27), from_currency="USD", to_currency="EUR", days_back=3),
        # B1: the built-in catalogue's answer, projected from the YAML files' models.
        load_risk_scenario_catalog(host_dir=tmp_path / "host").response,
    ]


def test_every_answer_reads_back_what_it_writes(tmp_path):
    """Each populated answer validates its own wire form, with every excluded field absent there (None on the copy)."""
    for answer in _answers(tmp_path):
        wire = answer.model_dump(mode="json")
        again = type(answer).model_validate(wire)
        assert again.model_dump(mode="json") == wire, type(answer).__name__


#: Answers that do not read back for a reason other than an excluded field: a `computed_field` on a model that forbids
#: extra inputs comes back as an unknown key. Found by the read-back above (CF-7a-bis) and reported to the coordinator;
#: the fix is a decision of its own. A fixed entry turns `test_the_known_unreadable_answers_still_fail` red: remove it.
KNOWN_NOT_READABLE: dict[str, str] = {
    "DataQualityReport": "computed `data_quality_status`, derived from lists that are off the wire (CF-5a)",
    "ToolComputeBatchResponse": "computed `success_count` and `failed_count`",
}


def test_the_known_unreadable_answers_still_fail():
    """Each one still refuses its own computed fields as input; the day it accepts them, it leaves the list."""
    from pydantic import ValidationError  # noqa: PLC0415 - one test, one import

    from backend.app.schemas.portfolio.data_quality import DataQualityReport  # noqa: PLC0415 - one test, one import
    from backend.app.schemas.tools import ToolComputeBatchResponse  # noqa: PLC0415 - one test, one import

    models = (DataQualityReport, ToolComputeBatchResponse)
    assert {model.__name__ for model in models} == set(KNOWN_NOT_READABLE)
    for model in models:
        computed = set(model.model_computed_fields)
        try:
            model.model_validate(dict.fromkeys(computed))
        except ValidationError as error:
            refused = {item["loc"][0] for item in error.errors() if item["type"] == "extra_forbidden"}
            assert refused == computed, (model.__name__, refused)
        else:
            raise AssertionError(f"{model.__name__} reads back now: remove it from KNOWN_NOT_READABLE")


def test_every_risk_output_reads_back_through_the_published_union():
    from backend.app.schemas.risk.outputs import RiskAnalyticOutput  # noqa: PLC0415 - one test, one import

    adapter = TypeAdapter(RiskAnalyticOutput)
    for output in _risk_outputs():
        wire = output.model_dump(mode="json")
        again = adapter.validate_python(wire)
        assert type(again) is type(output) and again.model_dump(mode="json") == wire, type(output).__name__
