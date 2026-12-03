"""Vega-Lite chart specifications from the shared reporting view."""

from reporting_poc.reporting import ReportingView
from reporting_poc.standard_model import COVERED, MISSING_RECORD, PARTIAL_SCOPE, SCOPE_LABELS

TEAL = "#087F75"
BLUE = "#275D9D"
AMBER = "#A95610"
RED = "#AD3842"
COVERAGE_COLORS = {COVERED: TEAL, MISSING_RECORD: RED, PARTIAL_SCOPE: AMBER}
SCOPE_COLORS = {"Scope 1": BLUE, "Scope 2": TEAL, "Scope 3": "#7352A2"}


def _field(name: str, kind: str, **options) -> dict:
    return {"field": name, "type": kind, **options}


def _chart(title: str, rows: list[dict], encoding: dict, height: int) -> dict:
    return {
        "title": {"text": title, "anchor": "start", "offset": 12},
        "data": {"values": rows},
        "height": height,
        "mark": {"type": "bar", "cornerRadiusEnd": 3},
        "encoding": encoding,
    }


def _colors(field: str, colors: dict[str, str]) -> dict:
    return _field(field, "nominal", scale={"domain": list(colors), "range": list(colors.values())})


def exposure_chart(view: ReportingView) -> dict:
    rows = []
    for subsector, summary in view.by_subsector.items():
        for status, amount, order in (
            ("Covered", summary.covered_exposure_gbp, 0), ("Uncovered", summary.uncovered_exposure_gbp, 1),
        ):
            rows.append({
                "Sub-sector": subsector, "Status": status, "Exposure": int(amount), "Order": order,
                "Total exposure": int(summary.gross_exposure_gbp),
                "Coverage": f"{summary.coverage_percent:.1f}%" if summary.coverage_percent is not None else "Unavailable",
            })
    return _chart("Exposure by sub-sector", rows, {
        "y": _field("Sub-sector", "nominal", sort=list(view.by_subsector), axis={"labelLimit": 210, "title": None}),
        "x": _field("Exposure", "quantitative", stack="zero", title="Gross exposure (£)", axis={"format": "~s"}),
        "color": _colors("Status", {"Covered": TEAL, "Uncovered": RED}),
        "order": _field("Order", "ordinal"),
        "tooltip": [
            _field("Sub-sector", "nominal"), _field("Status", "nominal"), _field("Exposure", "quantitative", format=",.0f"),
            _field("Total exposure", "quantitative", format=",.0f"), _field("Coverage", "nominal"),
        ],
    }, 175)


def scope_chart(view: ReportingView) -> dict:
    rows = [
        {"Sub-sector": subsector, "Scope": label, "Emissions": float(amount), "Order": order}
        for subsector, summary in view.by_subsector.items()
        for order, (label, amount) in enumerate(zip(SCOPE_LABELS, summary.financed_emissions.scopes, strict=True))
        if amount is not None
    ]
    return _chart("Supplied financed emissions by scope", rows, {
        "y": _field("Sub-sector", "nominal", sort=list(view.by_subsector), axis={"labelLimit": 210, "title": None}),
        "x": _field("Emissions", "quantitative", stack="zero", title="Supplied emissions (tCO₂e)"),
        "color": _colors("Scope", SCOPE_COLORS),
        "order": _field("Order", "ordinal"),
        "tooltip": [_field("Sub-sector", "nominal"), _field("Scope", "nominal"),
                    _field("Emissions", "quantitative", format=",.1f")],
    }, 175)


def gap_chart(view: ReportingView) -> dict:
    total = view.total.gross_exposure_gbp
    rows = [
        {
            "Coverage status": status, "Exposure": int(amount), "Order": order, "Portfolio": "Exposure",
            "Share": f"{100 * amount / total:.1f}%" if total else "Unavailable",
        }
        for order, (status, amount) in enumerate(view.exposure_by_status.items())
    ]
    return _chart("Exposure coverage and gap composition", rows, {
        "y": _field("Portfolio", "nominal", axis=None),
        "x": _field("Exposure", "quantitative", stack="normalize", title="Share of gross exposure", axis={"format": "%"}),
        "color": _colors("Coverage status", COVERAGE_COLORS),
        "order": _field("Order", "ordinal"),
        "tooltip": [_field("Coverage status", "nominal"), _field("Exposure", "quantitative", format=",.0f"),
                    _field("Share", "nominal")],
    }, 40)


def loan_chart(view: ReportingView, sort_by_emissions: bool) -> dict:
    rows = []
    for trace in view.traces:
        loan = trace.canonical
        amount = loan.financed_emissions.total_tco2e
        if loan.is_emissions_covered and amount is not None:
            rows.append({
                "Loan": loan.loan_id, "Sub-sector": loan.manufacturing_subsector, "Emissions": float(amount),
                "Source": "Simulated" if loan.simulated_scopes else loan.emissions_source or "Source unspecified",
            })
    order = sorted(rows, key=lambda row: (-row["Emissions"], row["Loan"]) if sort_by_emissions else row["Loan"])
    chart = _chart("Supplied emissions by loan", rows, {
        "y": _field("Loan", "nominal", sort=[row["Loan"] for row in order], title=None),
        "x": _field("Emissions", "quantitative", title="Supplied emissions (tCO₂e)"),
        "tooltip": [_field("Loan", "nominal"), _field("Sub-sector", "nominal"),
                    _field("Emissions", "quantitative", format=",.1f"), _field("Source", "nominal")],
    }, max(110, len(rows) * 20))
    chart["mark"]["color"] = TEAL
    return chart


def completeness_chart(rows: list[dict]) -> dict:
    chart = _chart("Emissions field completeness", rows, {
        "y": _field("Field", "nominal", sort=list(SCOPE_LABELS), title=None),
        "x": _field("Populated loans", "quantitative", title="Distinct financial loans",
                    scale={"domain": [0, max((row["Total loans"] for row in rows), default=1) or 1]}),
        "tooltip": [_field("Field", "nominal"), _field("Populated loans", "quantitative"),
                    _field("Total loans", "quantitative")],
    }, 105)
    chart["mark"]["color"] = BLUE
    return chart
