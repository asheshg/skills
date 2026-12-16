"""Validate an audit evidence record or legacy slide manifest."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRAMEWORK_STATES = {
    "tested-with-findings",
    "tested-no-supported-findings",
    "partially-tested",
    "not-tested",
}
AUDIT_FRAMEWORKS = {"core-ux", "wcag-2.2-aa", "deceptive-patterns"}
SCREENSHOT_ROLES = {"target-gap", "competitor-benchmark", "recommendation", "source"}


def registry() -> dict[str, set[str]]:
    sources = {
        "core-ux": ("references/core-ux-framework.md", r"\|\s*(NH(?:10|[1-9]))\s*\|"),
        "wcag-2.2-aa": ("references/wcag-accessibility-framework.md", r"\b(\d\.\d\.\d{1,2})\b"),
        "deceptive-patterns": ("references/deceptive-pattern-framework.md", r"\|\s*(DP-[A-Z]{3}-\d{2})\s*\|"),
        "fair-patterns": ("references/fair-pattern-remediation-framework.md", r"\|\s*(FP-\d{2})\s*\|"),
    }
    return {
        name: set(re.findall(pattern, (ROOT / path).read_text(encoding="utf-8")))
        for name, (path, pattern) in sources.items()
    }


def valid_dimensions(capture: dict) -> bool:
    dimensions = capture.get("screenshot_dimensions")
    return isinstance(dimensions, dict) and all(
        type(dimensions.get(axis)) is int and dimensions[axis] > 0
        for axis in ("width", "height")
    )


def valid_coordinates(pin: dict) -> bool:
    return isinstance(pin, dict) and all(
        type(pin.get(axis)) in (int, float) and 0 <= pin[axis] <= 100
        for axis in ("x_percent", "y_percent")
    )


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    codes = registry()
    audit = data.get("audit", {})
    frameworks = data.get("frameworks", {})
    audit_record = "evidence" in data
    selected = AUDIT_FRAMEWORKS
    if audit_record:
        requested = audit.get("selected_frameworks")
        if (
            isinstance(requested, list) and requested
            and all(isinstance(name, str) and name in AUDIT_FRAMEWORKS for name in requested)
            and len(set(requested)) == len(requested)
        ):
            selected = set(requested)
        else:
            errors.append("audit.selected_frameworks must contain distinct recognized framework IDs")
        if not audit.get("test_record"):
            errors.append("audit.test_record must link to the test log")
        if "slides" in data:
            errors.append("keep deck placement separate from the audit evidence record")
    for name in sorted(AUDIT_FRAMEWORKS):
        state = frameworks.get(name, {}).get("state")
        if state not in FRAMEWORK_STATES:
            errors.append(f"frameworks.{name}.state is invalid: {state!r}")
        elif name not in selected and state != "not-tested":
            errors.append(f"frameworks.{name} was not selected and must be not-tested")
    core_ux = frameworks.get("core-ux", {})
    parameter_codes = core_ux.get("parameter_codes", [])
    parameter_source = core_ux.get("parameter_source", "")
    if parameter_codes or parameter_source:
        if (
            not isinstance(parameter_source, str) or not parameter_source.strip()
            or not isinstance(parameter_codes, list) or not parameter_codes
            or any(not isinstance(code, str) or not code.strip() for code in parameter_codes)
        ):
            errors.append("supplied Core UX parameters require a source and nonempty code strings")
        else:
            codes["core-ux"] = set(parameter_codes)
    fair_state = frameworks.get("fair-patterns", {}).get("state")
    if fair_state not in FRAMEWORK_STATES | {"not-invoked"}:
        errors.append(f"frameworks.fair-patterns.state is invalid: {fair_state!r}")

    if "deceptive-patterns" not in selected and fair_state != "not-invoked":
        errors.append("fair-patterns requires a deceptive-pattern audit")

    items = data.get("evidence" if audit_record else "slides", [])
    if not isinstance(items, list):
        return errors + ["evidence or slides must be a list"]
    paired = audit_record or audit.get("evidence_format") == "paired"
    if not items and not paired:
        errors.append("slides must contain at least one evidence slide")
    evidence_ids: set[str] = set()
    for slide in items:
        label = f"slide {slide.get('slide', '?')}"
        if audit_record:
            evidence_id = slide.get("evidence_id")
            label = f"evidence {evidence_id!r}"
            if not isinstance(evidence_id, str) or not evidence_id.strip() or evidence_id in evidence_ids:
                errors.append(f"{label}: evidence_id must be unique and nonempty")
            else:
                evidence_ids.add(evidence_id)
        if slide.get("screenshot_role") not in SCREENSHOT_ROLES:
            errors.append(f"{label}: invalid screenshot_role")
        if not valid_dimensions(slide):
            errors.append(f"{label}: screenshot dimensions must be positive integers")

        paired_target = paired and slide.get("screenshot_role") == "target-gap"
        mobile = slide.get("mobile_capture") if paired_target else None
        if paired_target:
            fields = ("url", "viewport", "screenshot", "capture_date", "verification_method")
            if not all(slide.get(field) for field in fields):
                errors.append(f"{label}: incomplete primary capture")
            if not slide.get("findings"):
                errors.append(f"{label}: target evidence slide requires a finding")
            if mobile is None:
                if not slide.get("capture_limit"):
                    errors.append(f"{label}: record a second capture or capture_limit")
            elif not isinstance(mobile, dict) or not all(mobile.get(field) for field in fields):
                errors.append(f"{label}: incomplete mobile capture")
            elif not valid_dimensions(mobile):
                errors.append(f"{label}: invalid mobile screenshot dimensions")
            elif mobile["screenshot"] == slide.get("screenshot"):
                errors.append(f"{label}: captures must use distinct screenshots")

        pins: set[int] = set()
        for finding in slide.get("findings", []):
            pin = finding.get("pin")
            prefix = f"{label}, pin {pin!r}"
            if type(pin) is not int or pin < 1:
                errors.append(f"{prefix}: pin must be a positive integer")
            elif pin in pins:
                errors.append(f"{prefix}: duplicate pin")
            else:
                pins.add(pin)
            mobile_pin = finding.get("mobile_pin") if paired_target else None
            if mobile_pin is not None and (not mobile or not valid_coordinates(mobile_pin)):
                errors.append(f"{prefix}: mobile_pin requires a mobile capture and valid coordinates")
            mobile_only = mobile_pin is not None and finding.get("x_percent") is None and finding.get("y_percent") is None
            if not mobile_only and not valid_coordinates(finding):
                errors.append(f"{prefix}: x_percent and y_percent must be between 0 and 100")
            for field in ("title", "description", "recommendation", "source"):
                if not finding.get(field):
                    errors.append(f"{prefix}: missing {field}")

            supported_deceptive = False
            framework_results = finding.get("framework_results", [])
            if not framework_results:
                errors.append(f"{prefix}: at least one framework_result is required")
            for result in framework_results:
                framework = result.get("framework")
                code = result.get("code")
                if framework not in AUDIT_FRAMEWORKS:
                    errors.append(f"{prefix}: unknown framework {framework!r}")
                    continue
                if framework not in selected:
                    errors.append(f"{prefix}: result from unselected framework {framework!r}")
                if code not in codes[framework]:
                    errors.append(f"{prefix}: unknown {framework} code {code!r}")
                if framework in ("wcag-2.2-aa", "deceptive-patterns") and not result.get("reference"):
                    errors.append(f"{prefix}: {framework} result requires a reference")
                if framework == "wcag-2.2-aa" and not result.get("verification_method"):
                    errors.append(f"{prefix}: WCAG result requires verification_method")
                if framework == "deceptive-patterns" and result.get("result") in ("supported", "verified"):
                    supported_deceptive = True
                    if result.get("verified_by_human") is not True:
                        errors.append(f"{prefix}: supported deceptive result requires human verification")
                    if not finding.get("user_harm"):
                        errors.append(f"{prefix}: supported deceptive result requires user_harm")

            remediations = finding.get("remediations", [])
            if supported_deceptive and not remediations:
                errors.append(f"{prefix}: supported deceptive result requires remediation")
            if remediations and not supported_deceptive:
                errors.append(f"{prefix}: remediation requires a supported deceptive result")
            for remediation in remediations:
                code = remediation.get("code")
                if code != "custom" and code not in codes["fair-patterns"]:
                    errors.append(f"{prefix}: unknown Fair Pattern code {code!r}")

            if slide.get("screenshot_role") == "competitor-benchmark":
                if not finding.get("target_gap") or not finding.get("competitor_benchmark"):
                    errors.append(f"{prefix}: competitor benchmark requires target_gap and competitor_benchmark")
                if finding.get("same_task_verified") is not True or not slide.get("journey_stage"):
                    errors.append(f"{prefix}: competitor benchmark requires same task and journey stage")
    return errors


def self_test() -> int:
    data = {
        "frameworks": {
            "core-ux": {"state": "tested-with-findings"},
            "wcag-2.2-aa": {"state": "partially-tested"},
            "deceptive-patterns": {"state": "tested-with-findings"},
            "fair-patterns": {"state": "tested-with-findings"},
        },
        "slides": [{
            "slide": 1,
            "screenshot_role": "target-gap",
            "screenshot_dimensions": {"width": 1440, "height": 1000},
            "findings": [{
                "pin": 1,
                "x_percent": 50,
                "y_percent": 50,
                "title": "Hidden recurring charge",
                "description": "Recurrence is absent beside the purchase action.",
                "recommendation": "Disclose recurrence before commitment.",
                "source": "example.com checkout, desktop, captured YYYY-MM-DD, manual review",
                "user_harm": "The user may enter a recurring payment unintentionally.",
                "framework_results": [
                    {"framework": "core-ux", "code": "NH1", "result": "2"},
                    {
                        "framework": "deceptive-patterns",
                        "code": "DP-SNK-03",
                        "result": "supported",
                        "reference": "https://webtransparency.cs.princeton.edu/dark-patterns/",
                        "verified_by_human": True,
                    },
                ],
                "remediations": [{"code": "FP-02"}],
            }],
        }],
    }
    assert validate(data) == []
    data["slides"][0]["findings"][0]["x_percent"] = 101
    assert any("x_percent" in error for error in validate(data))
    data["audit"] = {"evidence_format": "paired"}
    slide = data["slides"][0]
    finding = slide["findings"][0]
    assert any("capture_limit" in error for error in validate(data))
    slide.update(
        url="https://example.com", viewport="1440x1000", screenshot="desktop.png",
        capture_date="2026-11-27", verification_method="browser",
    )
    slide["mobile_capture"] = {
        "url": "https://example.com", "viewport": "390x844", "screenshot": "mobile.png",
        "capture_date": "2026-11-27", "verification_method": "browser",
        "screenshot_dimensions": {"width": 390, "height": 844},
    }
    finding["x_percent"] = finding["y_percent"] = None
    finding["mobile_pin"] = {"x_percent": 20, "y_percent": 30}
    assert validate(data) == []
    finding["mobile_pin"]["x_percent"] = 101
    assert any("mobile_pin" in error for error in validate(data))
    finding["mobile_pin"]["x_percent"] = 20
    core_ux = data["frameworks"]["core-ux"]
    core_ux.update(parameter_source="Supplied parameters", parameter_codes=["UX-01"])
    assert any("unknown core-ux code" in error for error in validate(data))
    finding["framework_results"][0]["code"] = "UX-01"
    assert validate(data) == []
    slide["mobile_capture"]["screenshot"] = slide["screenshot"]
    assert any("distinct screenshots" in error for error in validate(data))
    del slide["mobile_capture"]
    slide["capture_limit"] = "Desktop-only scope"
    finding["mobile_pin"] = None
    finding["x_percent"] = finding["y_percent"] = 50
    slide["evidence_id"] = "E01"
    data["evidence"] = data.pop("slides")
    results = {
        result["framework"]: result for result in finding["framework_results"]
    }
    results["wcag-2.2-aa"] = {
        "framework": "wcag-2.2-aa", "code": "1.4.10", "result": "risk",
        "reference": "W3C Reflow", "verification_method": "viewport measurement",
    }
    for selection in ([name] for name in sorted(AUDIT_FRAMEWORKS)):
        data["audit"] = {
            "selected_frameworks": selection, "test_record": "test-log.md",
            "output_format": "audit-only",
        }
        for name in AUDIT_FRAMEWORKS:
            data["frameworks"][name]["state"] = "partially-tested" if name in selection else "not-tested"
        deceptive = "deceptive-patterns" in selection
        data["frameworks"]["fair-patterns"]["state"] = "tested-with-findings" if deceptive else "not-invoked"
        finding["remediations"] = [{"code": "FP-02"}] if deceptive else []
        finding["framework_results"] = [results[name] for name in selection]
        assert validate(data) == []
        finding["framework_results"] = list(results.values())
        assert any("unselected framework" in error for error in validate(data))

    data["audit"].update(selected_frameworks=sorted(AUDIT_FRAMEWORKS), output_format="PowerPoint")
    for name in AUDIT_FRAMEWORKS:
        data["frameworks"][name]["state"] = "partially-tested"
    data["frameworks"]["fair-patterns"]["state"] = "tested-with-findings"
    finding["remediations"] = [{"code": "FP-02"}]
    assert validate(data) == []
    data["evidence"].append(slide)
    assert any("evidence_id" in error for error in validate(data))
    data["evidence"] = []
    assert validate(data) == []
    print("OK: self-test")
    return 0


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        return self_test()
    if len(sys.argv) != 2:
        print("usage: validate_manifest.py <manifest.json> | --self-test", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
