"""Validate Interface Hub specs and generate the static registry."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
REPO_BLOB = "https://github.com/finnmcsherry21/interface-hub/blob/main/"
SEMVER = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
)
SNAKE = re.compile(r"^[a-z][a-z0-9_]*$")
URL_RE = re.compile(r"^https?://[^\s]+$")
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")

# Group order matches schemas/spec.schema.json and the architecture note.
TAXONOMY: dict[str, dict] = {
    "physical": {
        "title": "Physical",
        "domains": {
            "mechanical": "Mechanical (mounts, fasteners, shafts, tolerances)",
            "structural": "Structural",
            "kinematic_motion": "Kinematic and motion",
            "materials": "Materials",
            "manufacturing": "Manufacturing (GD&T, finishes, process callouts)",
        },
    },
    "energy": {
        "title": "Energy",
        "domains": {
            "electrical": "Electrical (connectors, pinouts)",
            "power_distribution": "Power distribution (buses, batteries, charging)",
            "electromechanical": "Electromechanical (motors, actuators, encoders)",
        },
    },
    "fluid_thermal": {
        "title": "Fluid and thermal",
        "domains": {
            "hydraulic": "Hydraulic",
            "pneumatic": "Pneumatic",
            "vacuum": "Vacuum",
            "fuel_propellant": "Fuel and propellant",
            "thermal": "Thermal (cooling plates, TIMs, heat pipes)",
        },
    },
    "signal_comms": {
        "title": "Signal and comms",
        "domains": {
            "rf_wireless": "RF and wireless",
            "optical_photonic": "Optical and photonic",
            "wired_buses": "Wired buses (CAN, EtherCAT, USB, SPI, I2C)",
            "timing_sync": "Timing and sync",
        },
    },
    "data_compute": {
        "title": "Data and compute",
        "domains": {
            "software_apis": "Software APIs and protocols",
            "data_formats": "Data formats and schemas",
            "storage_memory": "Storage and memory",
            "firmware_boot": "Firmware and boot",
            "security_crypto": "Security and crypto",
        },
    },
    "human_safety": {
        "title": "Human and safety",
        "domains": {
            "hmi": "HMI (controls, displays, haptics)",
            "ergonomics": "Ergonomics",
            "functional_safety": "Functional safety and interlocks",
            "emc_emi": "EMC and EMI",
        },
    },
    "environment_life": {
        "title": "Environment and life",
        "domains": {
            "environmental_sealing": "Environmental sealing",
            "vibration_shock": "Vibration and shock",
            "radiation_space": "Radiation and space",
            "acoustic": "Acoustic",
            "chemical": "Chemical",
            "biological_medical": "Biological and medical",
            "standards_certification": "Standards and certification crosswalks",
        },
    },
}

DOMAIN_PARENT = {
    domain: group
    for group, info in TAXONOMY.items()
    for domain in info["domains"]
}
DOMAIN_TITLE = {
    domain: title
    for info in TAXONOMY.values()
    for domain, title in info["domains"].items()
}

STATUS_LABEL = {
    "draft": "draft",
    "review": "in review",
    "stable": "stable",
    "deprecated": "deprecated",
}
KIND_LABEL = {
    "cad": "CAD",
    "wiring_diagram": "Wiring diagram",
    "driver": "Driver code",
    "other": "Other",
}
TEST_LABEL = {
    "not_written": "not written",
    "failing": "failing",
    "passing": "passing",
}
INDEX_KEYS = [
    "id",
    "title",
    "version",
    "status",
    "summary",
    "group",
    "domain",
    "components",
    "interface_type",
    "aliases",
    "path",
    "page",
    "api",
]
OUTSIDE_LINK_PREFIXES = (
    "schemas/",
    "standards/",
    "templates/",
    "reference-implementations/",
    ".github/",
    "scripts/",
)
OUTSIDE_LINK_EXACT = {"CODEOWNERS", "LICENSE", "mkdocs.yml", "requirements.txt"}


class ValidationFailed(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors


@dataclass
class SpecFile:
    path: Path
    rel: str
    folder_group: str
    folder_id: str
    spec: dict


def load_yaml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    return data


def load_schema(root: Path = ROOT) -> dict:
    return json.loads((root / "schemas" / "spec.schema.json").read_text(encoding="utf-8"))


def taxonomy_errors(schema: dict) -> list[str]:
    groups = schema["properties"]["group"]["items"]["enum"]
    domains = schema["properties"]["domain"]["items"]["enum"]
    expected_groups = list(TAXONOMY)
    expected_domains = [domain for info in TAXONOMY.values() for domain in info["domains"]]
    errors = []
    if groups != expected_groups:
        errors.append(
            "schemas/spec.schema.json group enum does not match the taxonomy: "
            f"schema={groups} taxonomy={expected_groups}"
        )
    if domains != expected_domains:
        errors.append(
            "schemas/spec.schema.json domain enum does not match the taxonomy: "
            f"schema={domains} taxonomy={expected_domains}"
        )
    return errors


def schema_errors(spec: dict, schema: dict, source: str) -> list[str]:
    validator = Draft202012Validator(schema)
    found = []
    for err in sorted(validator.iter_errors(spec), key=lambda item: list(item.absolute_path)):
        loc = "/".join(str(part) for part in err.absolute_path) or "(root)"
        found.append(f"{source}: {loc}: {err.message}")
    return found


def format_num(number: float | int) -> str:
    if isinstance(number, float):
        if number.is_integer():
            return str(int(number))
        return f"{number:.6f}".rstrip("0").rstrip(".")
    return str(number)


def is_quantity(node: object) -> bool:
    if not isinstance(node, dict):
        return False
    if not {"value", "unit", "source"} <= set(node):
        return False
    value = node["value"]
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isinstance(node["unit"], str)


def walk_numbers(node: object, errors: list[str], source: str, pointer: str) -> None:
    if isinstance(node, dict) and is_quantity(node):
        tol = node.get("tol")
        if isinstance(tol, list) and len(tol) == 2 and all(
            isinstance(item, (int, float)) and not isinstance(item, bool) for item in tol
        ):
            if tol[0] > tol[1]:
                errors.append(f"{source}: {pointer}/tol: min {tol[0]} is greater than max {tol[1]}")
        for key, value in node.items():
            if key not in {"value", "unit", "tol", "source"}:
                walk_numbers(value, errors, source, f"{pointer}/{key}")
        return
    if isinstance(node, dict):
        for key, value in node.items():
            walk_numbers(value, errors, source, f"{pointer}/{key}")
        return
    if isinstance(node, list):
        for index, value in enumerate(node):
            walk_numbers(value, errors, source, f"{pointer}/{index}")
        return
    if isinstance(node, bool) or node is None or isinstance(node, str):
        return
    if isinstance(node, (int, float)):
        key = pointer.rsplit("/", 1)[-1]
        if key == "pin":
            return
        errors.append(
            f"{source}: bare number at {pointer}. Use a quantity object with value, unit, and source."
        )


def placeholder_url(url: str) -> bool:
    if not URL_RE.match(url):
        return False
    host = url.split("/", 3)[2].split(":")[0].lower()
    return host.endswith(".invalid") or host == "example.com" or host.endswith(".example") or host in {
        "example.com",
        "example.org",
        "example.net",
    }


def structural_errors(
    spec: dict,
    *,
    source: str,
    folder_group: str | None,
    folder_id: str | None,
    root: Path | None,
    check_files: bool,
    is_template: bool,
) -> list[str]:
    errors: list[str] = []
    walk_numbers(spec, errors, source, "")

    if "\n" in spec["summary"] or spec["summary"] != spec["summary"].strip():
        errors.append(f"{source}: summary must be a single line")
    if spec["components"][0] == spec["components"][1]:
        errors.append(f"{source}: components must name two different sides")
    if not is_template and spec["id"] == "example_standard":
        errors.append(f"{source}: rename id example_standard before publishing")
    if folder_group is not None and folder_group != spec["group"][0]:
        errors.append(
            f"{source}: file must live at standards/{spec['group'][0]}/{spec['id']}/spec.yaml "
            f"(the first group is the directory)"
        )
    if folder_id is not None and folder_id != spec["id"]:
        errors.append(f"{source}: directory name {folder_id} must match id {spec['id']}")
    for domain in spec["domain"]:
        parent = DOMAIN_PARENT[domain]
        if parent not in spec["group"]:
            errors.append(
                f"{source}: domain {domain} belongs to group {parent}, which is missing from group"
            )

    author_names = [author["name"] for author in spec["authors"]]
    any_agent = any(author["agent"] for author in spec["authors"])
    if spec["agent_contributed"] != any_agent:
        errors.append(f"{source}: agent_contributed must match whether any author has agent: true")
    reviewer_names = [reviewer["name"] for reviewer in spec["reviewers"]]
    if len(reviewer_names) != len(set(reviewer_names)):
        errors.append(f"{source}: reviewer names must be unique")
    for reviewer in spec["reviewers"]:
        if reviewer["name"] in author_names:
            errors.append(
                f"{source}: reviewer {reviewer['name']} is also an author and cannot self-approve"
            )

    placeholders = bool(spec.get("example_placeholders"))
    if placeholders and spec["status"] != "draft":
        errors.append(f"{source}: example placeholders are allowed only while status is draft")
    uncertainty = spec["provenance"]["uncertainty"]
    if placeholders and "placeholder" not in uncertainty.lower():
        errors.append(f"{source}: provenance.uncertainty must say these are placeholders")
    if not check_date(spec["provenance"]["created"]):
        errors.append(f"{source}: provenance.created must be a YYYY-MM-DD date")

    source_ids = []
    notes = []
    for entry in spec["sources"]:
        source_ids.append(entry["id"])
        if not URL_RE.match(entry["url"]):
            errors.append(f"{source}: source {entry['id']} url must be an http(s) URL")
        elif not placeholders and placeholder_url(entry["url"]):
            errors.append(f"{source}: source {entry['id']} still uses a placeholder URL")
        if entry.get("note"):
            notes.append(entry["note"])
    if len(source_ids) != len(set(source_ids)):
        errors.append(f"{source}: source ids must be unique")
    if placeholders and not any("placeholder" in note.lower() for note in notes):
        errors.append(f"{source}: a placeholder spec needs a source note that says placeholder")

    known = set(source_ids)
    collect_source_refs(spec, known, errors, source, "")

    versions = []
    for entry in spec["changelog"]:
        versions.append(entry["version"])
        if not SEMVER.match(entry["version"]):
            errors.append(f"{source}: changelog version {entry['version']} is not semver")
        if not check_date(entry["date"]):
            errors.append(f"{source}: changelog date {entry['date']} must be YYYY-MM-DD")
    if spec["version"] not in versions:
        errors.append(f"{source}: changelog must include version {spec['version']}")

    if spec["status"] == "stable":
        humans = [
            reviewer
            for reviewer in spec["reviewers"]
            if reviewer["human"] and reviewer["name"] not in author_names
        ]
        if not humans:
            errors.append(f"{source}: stable requires a human reviewer who is not an author")

    mechanical = spec.get("mechanical")
    if mechanical:
        seen = [item["id"] for item in mechanical["size_classes"]]
        if len(seen) != len(set(seen)):
            errors.append(f"{source}: size class ids must be unique")
    electrical = spec.get("electrical")
    if electrical:
        pins = [item["pin"] for item in electrical["pinout"]]
        if len(pins) != len(set(pins)):
            errors.append(f"{source}: pin numbers must be unique")
    protocol = spec.get("protocol")
    if protocol:
        message_ids = [item["id"] for item in protocol["messages"]]
        message_names = [item["name"] for item in protocol["messages"]]
        if len(message_ids) != len(set(message_ids)):
            errors.append(f"{source}: message ids must be unique")
        if len(message_names) != len(set(message_names)):
            errors.append(f"{source}: message names must be unique")
        machine = protocol["state_machine"]
        states = [item["id"] for item in machine["states"]]
        if len(states) != len(set(states)):
            errors.append(f"{source}: state ids must be unique")
        state_set = set(states)
        if machine["initial"] not in state_set:
            errors.append(f"{source}: state_machine.initial is not a listed state")
        for transition in machine["transitions"]:
            if transition["from_state"] not in state_set or transition["to_state"] not in state_set:
                errors.append(
                    f"{source}: transition {transition['event']} references an unknown state"
                )

    if check_files and root is not None:
        talk = root / spec["talk_page"]
        if not talk.is_file():
            errors.append(f"{source}: missing talk page {spec['talk_page']}")
        for ref in spec.get("reference_implementations") or []:
            path = ref["path"]
            if ".." in Path(path).parts:
                errors.append(f"{source}: reference path must stay inside the repo ({path})")
            elif not (root / path).is_file():
                errors.append(f"{source}: missing reference implementation {path}")
    return errors


def check_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def collect_source_refs(node: object, known: set[str], errors: list[str], source: str, pointer: str) -> None:
    if isinstance(node, dict):
        # The sources list itself uses id, not a claim reference named source.
        if pointer != "/sources" and "source" in node and isinstance(node["source"], str):
            if node["source"] not in known:
                errors.append(f"{source}: {pointer}/source cites unknown source {node['source']}")
        for key, value in node.items():
            if key == "source":
                continue
            collect_source_refs(value, known, errors, source, f"{pointer}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            collect_source_refs(value, known, errors, source, f"{pointer}/{index}")


def validate_spec(
    spec: dict,
    schema: dict,
    *,
    source: str,
    folder_group: str | None = None,
    folder_id: str | None = None,
    root: Path | None = None,
    check_files: bool = False,
    is_template: bool = False,
) -> list[str]:
    errors = schema_errors(spec, schema, source)
    if errors:
        return errors
    return structural_errors(
        spec,
        source=source,
        folder_group=folder_group,
        folder_id=folder_id,
        root=root,
        check_files=check_files,
        is_template=is_template,
    )


def validate_repository(root: Path | None = None) -> tuple[list[SpecFile], list[str]]:
    root = root or ROOT
    schema = load_schema(root)
    errors = taxonomy_errors(schema)
    specs: list[SpecFile] = []
    standards = root / "standards"
    if not standards.is_dir():
        errors.append("missing standards/")
        return [], errors
    for group in TAXONOMY:
        if not (standards / group).is_dir():
            errors.append(f"missing standards/{group}/")
    for child in sorted(standards.iterdir(), key=lambda path: path.name):
        if child.name == "README.md" or child.name.startswith("."):
            continue
        if not child.is_dir():
            errors.append(f"unexpected file {child.relative_to(root).as_posix()}")
            continue
        if child.name not in TAXONOMY:
            errors.append(f"unknown group directory standards/{child.name}/")
            continue
        for spec_dir in sorted(child.iterdir(), key=lambda path: path.name):
            if spec_dir.name.startswith("."):
                continue
            if not spec_dir.is_dir():
                errors.append(f"unexpected file {spec_dir.relative_to(root).as_posix()}")
                continue
            spec_path = spec_dir / "spec.yaml"
            rel = spec_path.relative_to(root).as_posix()
            if not spec_path.is_file():
                errors.append(f"missing {rel}")
                continue
            try:
                spec = load_yaml(spec_path)
            except Exception as exc:  # noqa: BLE001 - report parse errors as validation
                errors.append(f"{rel}: {exc}")
                continue
            file_errors = validate_spec(
                spec,
                schema,
                source=rel,
                folder_group=child.name,
                folder_id=spec_dir.name,
                root=root,
                check_files=True,
            )
            errors.extend(file_errors)
            if not file_errors:
                specs.append(
                    SpecFile(
                        path=spec_path,
                        rel=rel,
                        folder_group=child.name,
                        folder_id=spec_dir.name,
                        spec=spec,
                    )
                )
    seen: dict[str, str] = {}
    talk_seen: dict[str, str] = {}
    for item in specs:
        previous = seen.get(item.spec["id"])
        if previous:
            errors.append(f"duplicate id {item.spec['id']} in {previous} and {item.rel}")
        seen[item.spec["id"]] = item.rel
        talk = item.spec["talk_page"]
        if talk in talk_seen:
            errors.append(f"duplicate talk page {talk} for {talk_seen[talk]} and {item.spec['id']}")
        talk_seen[talk] = item.spec["id"]

    template_path = root / "templates" / "spec.yaml"
    if not template_path.is_file():
        errors.append("missing templates/spec.yaml")
    else:
        try:
            template = load_yaml(template_path)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"templates/spec.yaml: {exc}")
        else:
            errors.extend(
                validate_spec(
                    template,
                    schema,
                    source="templates/spec.yaml",
                    is_template=True,
                )
            )
    return specs, errors


def md_cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def quantity_text(quantity: dict) -> str:
    text = f"{format_num(quantity['value'])} {quantity['unit']}"
    tol = quantity.get("tol")
    if tol:
        text += f" [{format_num(tol[0])}, {format_num(tol[1])}]"
    return text


def admonition(kind: str, title: str, body: str) -> str:
    lines = [f'!!! {kind} "{title}"']
    for line in body.splitlines() or [""]:
        lines.append(f"    {line}" if line else "")
    return "\n".join(lines)


def labeled_ids(ids: list[str], titles: dict[str, str]) -> str:
    return ", ".join(f"`{item}` ({titles[item]})" for item in ids)


def render_spec(spec: dict, rel_yaml: str) -> str:
    spec_id = spec["id"]
    status = STATUS_LABEL[spec["status"]]
    lines = [
        "---",
        f"title: {json.dumps(spec['title'])}",
        "---",
        "",
        "<!-- Generated from the canonical YAML. Do not edit this page. -->",
        "",
    ]
    if spec.get("example_placeholders"):
        lines.append(admonition("warning", "Example placeholders pending review", spec["provenance"]["uncertainty"]))
    else:
        lines.append(admonition("note", "Uncertainty", spec["provenance"]["uncertainty"]))
    lines.append("")
    lines.append(
        f"**Version** {spec['version']} · **Status** {status} (`{spec['status']}`) · "
        f"**API** [`/api/{spec_id}.json`](../api/{spec_id}.json) · "
        f"**Talk** [talk page](../talk/{spec_id}.md)"
    )
    lines.append("")
    lines.append(
        "Agents should read the canonical YAML or the API JSON. Do not scrape this page."
    )
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("|---|---|")
    rows = [
        ("id", f"`{spec_id}`"),
        ("summary", md_cell(spec["summary"])),
        ("groups", labeled_ids(spec["group"], {key: info["title"] for key, info in TAXONOMY.items()})),
        ("domains", labeled_ids(spec["domain"], DOMAIN_TITLE)),
        ("components", ", ".join(f"`{item}`" for item in spec["components"])),
        ("interface type", f"`{spec['interface_type']}`"),
        ("aliases", md_cell(", ".join(spec["aliases"]))),
        ("canonical file", f"[`{rel_yaml}`]({REPO_BLOB}{rel_yaml})"),
    ]
    for field, value in rows:
        lines.append(f"| {field} | {value} |")
    lines.append("")
    lines.append("## Overview and scope")
    lines.append("")
    lines.append(spec["overview"].strip())
    lines.append("")
    scope = spec.get("scope")
    if scope:
        lines.append("### In scope")
        lines.append("")
        for item in scope["in_scope"]:
            lines.append(f"- {item}")
        lines.append("")
        lines.append("### Out of scope")
        lines.append("")
        for item in scope["out_of_scope"]:
            lines.append(f"- {item}")
        lines.append("")

    mechanical = spec.get("mechanical")
    if mechanical:
        lines.append("## Mechanical dimensions and tolerances")
        lines.append("")
        if mechanical.get("notes"):
            lines.append(mechanical["notes"].strip())
            lines.append("")
        classes = ", ".join(item["id"] for item in mechanical["size_classes"])
        lines.append(f"Size classes: {classes}.")
        lines.append("")
        lines.append(
            "Tolerances are inclusive deviation pairs `[min, max]` in the same unit as the value. "
            "The allowed range runs from value + min through value + max."
        )
        lines.append("")
        lines.append("| Size | Bolt circle | Pilot bore | Output flange | Bolts | Thread |")
        lines.append("|---|---|---|---|---|---|")
        for item in mechanical["size_classes"]:
            lines.append(
                "| {id} | {bolt} | {pilot} | {flange} | {count} | {thread} |".format(
                    id=md_cell(item["id"]),
                    bolt=md_cell(quantity_text(item["bolt_circle"])),
                    pilot=md_cell(quantity_text(item["pilot_bore"])),
                    flange=md_cell(quantity_text(item["output_flange"])),
                    count=md_cell(quantity_text(item["bolt_count"])),
                    thread=md_cell(item["bolt_thread"]),
                )
            )
        lines.append("")

    electrical = spec.get("electrical")
    if electrical:
        lines.append("## Electrical pinout")
        lines.append("")
        if electrical.get("connector_name"):
            lines.append(f"Connector: {electrical['connector_name']}.")
            lines.append("")
        lines.append("| Pin | Signal | Voltage | Function |")
        lines.append("|---|---|---|---|")
        for pin in electrical["pinout"]:
            voltage = quantity_text(pin["voltage"]) if pin.get("voltage") else "—"
            lines.append(
                f"| {pin['pin']} | {md_cell(pin['signal'])} | {md_cell(voltage)} | {md_cell(pin['function'])} |"
            )
        lines.append("")

    protocol = spec.get("protocol")
    if protocol:
        lines.append("## Communication protocol")
        lines.append("")
        lines.append(f"Primary bus: {protocol['primary_bus']}.")
        lines.append("")
        if protocol.get("fallback_bus"):
            lines.append(f"Fallback bus: {protocol['fallback_bus']}.")
            lines.append("")
        if protocol.get("fallback_notes"):
            lines.append(protocol["fallback_notes"].strip())
            lines.append("")
        if protocol.get("notes"):
            lines.append(protocol["notes"].strip())
            lines.append("")
        lines.append("| ID | Name | Type | Unit | Direction |")
        lines.append("|---|---|---|---|---|")
        for message in protocol["messages"]:
            lines.append(
                "| {id} | `{name}` | `{type}` | {unit} | {direction} |".format(
                    id=md_cell(message["id"]),
                    name=message["name"],
                    type=message["type"],
                    unit=md_cell(message["unit"]),
                    direction=message["direction"],
                )
            )
        lines.append("")
        machine = protocol["state_machine"]
        lines.append("## State machine")
        lines.append("")
        lines.append(f"Initial state: `{machine['initial']}`.")
        lines.append("")
        lines.append("```mermaid")
        lines.append("stateDiagram-v2")
        lines.append(f"  [*] --> {machine['initial']}")
        for transition in machine["transitions"]:
            lines.append(
                f"  {transition['from_state']} --> {transition['to_state']}: {transition['event']}"
            )
        lines.append("```")
        lines.append("")
        lines.append("| State | Description |")
        lines.append("|---|---|")
        for state in machine["states"]:
            lines.append(f"| `{state['id']}` | {md_cell(state['description'])} |")
        lines.append("")
        if machine["transitions"]:
            lines.append("| From | Event | To |")
            lines.append("|---|---|---|")
            for transition in machine["transitions"]:
                lines.append(
                    f"| `{transition['from_state']}` | `{transition['event']}` | `{transition['to_state']}` |"
                )
            lines.append("")

    refs = spec.get("reference_implementations") or []
    if refs:
        lines.append("## Reference implementations")
        lines.append("")
        for ref in refs:
            label = KIND_LABEL[ref["kind"]]
            status = ref["status"].replace("_", " ")
            note = f" {ref['note']}" if ref.get("note") else ""
            lines.append(
                f"- **{label}** ({status}): [`{ref['path']}`]({REPO_BLOB}{ref['path']}).{note}"
            )
        lines.append("")

    tests = spec.get("conformance_tests") or []
    if tests:
        lines.append("## Conformance tests")
        lines.append("")
        lines.append("| Test | Status | Description |")
        lines.append("|---|---|---|")
        for test in tests:
            lines.append(
                f"| `{test['id']}` | {TEST_LABEL[test['status']]} | {md_cell(test['description'])} |"
            )
        lines.append("")

    lines.append("## Changelog")
    lines.append("")
    for entry in spec["changelog"]:
        lines.append(f"- **{entry['version']}** ({entry['date']}). {entry['notes'].strip()}")
    lines.append("")
    lines.append("## Sources")
    lines.append("")
    lines.append("| Source | Claim | URL | Note |")
    lines.append("|---|---|---|---|")
    for entry in spec["sources"]:
        note = md_cell(entry.get("note") or "—")
        lines.append(
            f"| `{entry['id']}` | {md_cell(entry['claim'])} | [{md_cell(entry['url'])}]({entry['url']}) | {note} |"
        )
    lines.append("")
    lines.append("## Provenance")
    lines.append("")
    provenance = spec["provenance"]
    authors = ", ".join(
        f"{author['name']} ({'agent' if author['agent'] else 'human'})" for author in spec["authors"]
    )
    if spec["reviewers"]:
        reviewers = ", ".join(
            f"{reviewer['name']} ({'human' if reviewer['human'] else 'not human'})"
            for reviewer in spec["reviewers"]
        )
    else:
        reviewers = "none yet"
    lines.append(f"- Agent id: {provenance['agent'] if provenance['agent'] else '—'}")
    lines.append(f"- Signature: {provenance['sig'] if provenance['sig'] else '—'}")
    lines.append(f"- Created: {provenance['created']}")
    lines.append(f"- Agent contributed: {'true' if spec['agent_contributed'] else 'false'}")
    lines.append(f"- Authors: {authors}")
    lines.append(f"- Reviewers: {reviewers}")
    lines.append(f"- Uncertainty: {provenance['uncertainty']}")
    lines.append("")
    lines.append("## Talk and review")
    lines.append("")
    lines.append(
        f"Discussion belongs on the [talk page](../talk/{spec_id}.md). "
        f"Edit [`{rel_yaml}`]({REPO_BLOB}{rel_yaml}). "
        "This page is generated from that file."
    )
    lines.append("")
    return "\n".join(lines)


def rendered_snippets(spec: dict) -> list[str]:
    """Strings that must survive into the generated page."""
    found = []

    def walk(node: object) -> None:
        if isinstance(node, dict) and is_quantity(node):
            found.append(quantity_text(node))
            return
        if isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(spec)
    electrical = spec.get("electrical") or {}
    for pin in electrical.get("pinout") or []:
        found.append(str(pin["signal"]))
    protocol = spec.get("protocol") or {}
    for message in protocol.get("messages") or []:
        found.append(str(message["id"]))
        found.append(message["name"])
    return found


def index_entry(spec: dict, rel_yaml: str) -> dict:
    entry = {
        "id": spec["id"],
        "title": spec["title"],
        "version": spec["version"],
        "status": spec["status"],
        "summary": spec["summary"],
        "group": spec["group"],
        "domain": spec["domain"],
        "components": spec["components"],
        "interface_type": spec["interface_type"],
        "aliases": spec["aliases"],
        "path": rel_yaml,
        "page": f"standards/{spec['id']}/",
        "api": f"api/{spec['id']}.json",
    }
    missing = [key for key in INDEX_KEYS if key not in entry]
    if missing:
        raise RuntimeError(f"index entry missing {missing}")
    return entry


def render_registry(specs: list[SpecFile]) -> str:
    lines = [
        "---",
        'title: "Standards registry"',
        "---",
        "",
        "<!-- Generated from standards/**/spec.yaml. Do not edit. -->",
        "",
        f"This registry lists **{len(specs)}** standard(s). "
        "Each row is generated from a `spec.yaml` file. "
        "Status `review` is shown as **in review**.",
        "",
        "Groups follow the seven-part taxonomy: physical, energy, fluid and thermal, "
        "signal and comms, data and compute, human and safety, environment and life. "
        "Mounts and tolerances sit in `physical` / `mechanical`. Connectors and pinouts sit in "
        "`energy` / `electrical`. Buses sit in `signal_comms`. APIs, schemas, and state machines "
        "sit in `data_compute`. E-stops and interlocks sit in `human_safety` / `functional_safety`.",
        "",
        "A standard with more than one group is listed under each of them. "
        "Its canonical file lives under the first group in `group`.",
        "",
        "Machine-readable registry: [`/api/index.json`](api/index.json).",
        "",
        "## All standards",
        "",
    ]
    lines.extend(registry_table(specs, include_groups=True))
    lines.append("")
    by_id = {item.spec["id"]: item for item in specs}
    for group, info in TAXONOMY.items():
        lines.append(f"## {info['title']}")
        lines.append("")
        lines.append(f"Group id `{group}`.")
        lines.append("")
        members = [by_id[spec_id] for spec_id in sorted(by_id) if group in by_id[spec_id].spec["group"]]
        # Keep taxonomy order of appearance rather than alpha only: still sort by id for stability.
        if not members:
            lines.append("_No standards yet._")
            lines.append("")
            continue
        lines.extend(registry_table(members, include_groups=False))
        lines.append("")
    return "\n".join(lines)


def registry_table(specs: list[SpecFile], *, include_groups: bool) -> list[str]:
    if include_groups:
        header = "| Standard | Version | Status | Groups | Domains | Summary |"
        rule = "|---|---|---|---|---|---|"
    else:
        header = "| Standard | Version | Status | Domains | Summary |"
        rule = "|---|---|---|---|---|"
    lines = [header, rule]
    for item in sorted(specs, key=lambda entry: entry.spec["id"]):
        spec = item.spec
        title = f"[{md_cell(spec['title'])}](standards/{spec['id']}.md)"
        status = STATUS_LABEL[spec["status"]]
        domains = ", ".join(f"`{domain}`" for domain in spec["domain"])
        summary = md_cell(spec["summary"])
        if include_groups:
            groups = ", ".join(f"`{group}`" for group in spec["group"])
            lines.append(
                f"| {title} | {spec['version']} | {status} | {groups} | {domains} | {summary} |"
            )
        else:
            lines.append(f"| {title} | {spec['version']} | {status} | {domains} | {summary} |")
    return lines


def rewrite_for_site(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        url = match.group(1)
        if url.startswith(("http://", "https://", "mailto:", "#")):
            return match.group(0)
        path, anchor = (url.split("#", 1) + [""])[:2]
        suffix = f"#{anchor}" if anchor else ""
        if path.startswith("docs/"):
            return f"]({path[len('docs/'):]}{suffix})"
        if path.startswith(OUTSIDE_LINK_PREFIXES) or path in OUTSIDE_LINK_EXACT:
            return f"]({REPO_BLOB}{path}{suffix})"
        return match.group(0)

    return LINK_RE.sub(repl, text)


def write_if_changed(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.write_text(text, encoding="utf-8")


def replace_files(directory: Path, files: dict[str, str]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    keep = set(files)
    for child in directory.iterdir():
        if child.is_file() and child.name not in keep:
            child.unlink()
    for name, text in files.items():
        write_if_changed(directory / name, text)


def search_stub() -> dict:
    return {
        "todo": True,
        "implemented": False,
        "endpoint": "/api/search",
        "method": "GET",
        "query_parameter": "q",
        "message": (
            "TODO: the LLM query parser, the vector fallback, and serverless /api/search "
            "are not implemented. This static file is a stub. Client-side search reads /api/index.json."
        ),
        "mcp_tool": "search_specs",
        "stubs": [
            "stubs/llm-query-parser/",
            "stubs/vector-fallback/",
            "stubs/api-search/",
            "stubs/mcp-search_specs/",
        ],
    }


def dump_json(payload: object) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def talk_site_copy(text: str, spec: dict | None, rel_yaml: str | None) -> str:
    if spec is None or rel_yaml is None:
        body = text
    else:
        banner = (
            f"> Rendered standard: [{spec['title']}](../standards/{spec['id']}.md).\n"
            f"> Canonical file: `{rel_yaml}`."
        )
        lines = text.splitlines()
        if lines and lines[0].startswith("# "):
            body = "\n".join([lines[0], "", banner, *lines[1:]])
        else:
            body = banner + "\n\n" + text
    if not body.endswith("\n"):
        body += "\n"
    return body


def assert_page_contains(spec: dict, markdown: str, source: str) -> None:
    missing = [snippet for snippet in rendered_snippets(spec) if snippet not in markdown]
    if missing:
        raise ValidationFailed([f"{source}: generated page is missing {missing[:8]}"])
    for heading in ("## Overview and scope", "## Sources", "## Provenance", "## Talk and review"):
        if heading not in markdown:
            raise ValidationFailed([f"{source}: generated page is missing {heading}"])


def build_all(root: Path | None = None) -> None:
    root = root or ROOT
    specs, errors = validate_repository(root)
    if errors:
        raise ValidationFailed(errors)
    docs = root / "docs"
    pages: dict[str, str] = {}
    api_files: dict[str, str] = {}
    index = []
    for item in sorted(specs, key=lambda entry: entry.spec["id"]):
        markdown = render_spec(item.spec, item.rel)
        assert_page_contains(item.spec, markdown, item.rel)
        pages[f"{item.spec['id']}.md"] = markdown
        api_files[f"{item.spec['id']}.json"] = dump_json(item.spec)
        index.append(index_entry(item.spec, item.rel))
    api_files["index.json"] = dump_json({"standards": index})
    api_files["search.json"] = dump_json(search_stub())
    replace_files(docs / "standards", pages)
    replace_files(docs / "api", api_files)
    write_if_changed(docs / "registry.md", render_registry(specs))

    contributing = (root / "CONTRIBUTING.md").read_text(encoding="utf-8")
    write_if_changed(docs / "contributing.md", rewrite_for_site(contributing))

    talk_dir = root / "talk"
    copies: dict[str, str] = {}
    by_talk = {item.spec["talk_page"]: item for item in specs}
    if talk_dir.is_dir():
        for path in sorted(talk_dir.glob("*.md")):
            rel_talk = f"talk/{path.name}"
            item = by_talk.get(rel_talk)
            copies[path.name] = talk_site_copy(
                path.read_text(encoding="utf-8"),
                item.spec if item else None,
                item.rel if item else None,
            )
    replace_files(docs / "talk", copies)
    names = ", ".join(item.spec["id"] for item in specs) or "(none)"
    print(f"generated {len(specs)} standard page(s): {names}")


def self_test() -> None:
    schema = load_schema()
    tax = taxonomy_errors(schema)
    if tax:
        raise AssertionError("\n".join(tax))
    contributing = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    for group in TAXONOMY:
        if f"`{group}`" not in contributing:
            raise AssertionError(f"CONTRIBUTING.md is missing group `{group}`")
    for domain in DOMAIN_PARENT:
        if f"`{domain}`" not in contributing:
            raise AssertionError(f"CONTRIBUTING.md is missing domain `{domain}`")
    sample = "See [review](docs/review.md) and [schema](schemas/spec.schema.json)."
    rewritten = rewrite_for_site(sample)
    if "](review.md)" not in rewritten or f"]({REPO_BLOB}schemas/spec.schema.json)" not in rewritten:
        raise AssertionError(f"rewrite failed: {rewritten}")

    spec = sample_spec()
    errors = validate_spec(spec, schema, source="self-test", folder_group="physical", folder_id="widget")
    if errors:
        raise AssertionError("sample spec should validate:\n" + "\n".join(errors))
    page = render_spec(spec, "standards/physical/widget/spec.yaml")
    assert_page_contains(spec, page, "self-test")

    bare: list[str] = []
    walk_numbers({"voltage_v": 24}, bare, "self-test", "")
    if not bare:
        raise AssertionError("bare numbers must be rejected")
    bad_tol = sample_spec()
    bad_tol["mechanical"]["size_classes"][0]["bolt_circle"]["tol"] = [0.2, -0.2]
    if not any("greater than max" in err for err in validate_spec(bad_tol, schema, source="self-test")):
        raise AssertionError("reversed tolerance must fail")
    bad_domain = sample_spec()
    bad_domain["group"] = ["physical"]
    bad_domain["domain"] = ["electrical"]
    if not any("energy" in err for err in validate_spec(bad_domain, schema, source="self-test")):
        raise AssertionError("domain/group mismatch must fail")
    stable = sample_spec()
    stable["status"] = "stable"
    stable["example_placeholders"] = False
    stable["provenance"]["uncertainty"] = "Reviewed against a vendor drawing."
    stable["sources"][0]["url"] = "https://vendor.example.test/drawing"
    stable["sources"][0]["note"] = "Vendor drawing."
    if not any("human reviewer" in err for err in validate_spec(stable, schema, source="self-test")):
        raise AssertionError("stable without a human reviewer must fail")
    stable["reviewers"] = [{"name": "Test Fixture", "human": True}]
    if not any("self-approve" in err for err in validate_spec(stable, schema, source="self-test")):
        raise AssertionError("author review must fail")
    stable["reviewers"] = [{"name": "Reviewer", "human": True}]
    if validate_spec(stable, schema, source="self-test"):
        raise AssertionError("stable spec with a human reviewer should pass: " + str(validate_spec(stable, schema, source="self-test")))
    one_side = sample_spec()
    one_side["components"] = ["only_one"]
    if not schema_errors(one_side, schema, "self-test"):
        raise AssertionError("components must be exactly two")


def sample_spec() -> dict:
    quantity = {
        "value": 10,
        "unit": "mm",
        "tol": [-0.1, 0.1],
        "source": "src_example",
    }
    return {
        "id": "widget",
        "title": "Widget face",
        "version": "0.1.0",
        "status": "draft",
        "summary": "A placeholder widget face used by the validator self-test.",
        "components": ["left_part", "right_part"],
        "interface_type": "widget_face",
        "aliases": ["widget"],
        "group": ["physical", "energy", "data_compute"],
        "domain": ["mechanical", "electrical", "software_apis"],
        "authors": [{"name": "Test Fixture", "agent": False}],
        "agent_contributed": False,
        "reviewers": [],
        "example_placeholders": True,
        "overview": "Overview used only by the self-test.",
        "scope": {"in_scope": ["One face."], "out_of_scope": ["Everything else."]},
        "mechanical": {
            "notes": "Placeholder geometry.",
            "size_classes": [
                {
                    "id": "S",
                    "bolt_circle": dict(quantity),
                    "pilot_bore": dict(quantity),
                    "output_flange": dict(quantity),
                    "bolt_count": {"value": 4, "unit": "count", "source": "src_example"},
                    "bolt_thread": "M2",
                }
            ],
        },
        "electrical": {
            "connector_name": "widget placeholder",
            "pinout": [
                {
                    "pin": 1,
                    "signal": "+5V",
                    "function": "Supply.",
                    "voltage": {"value": 5, "unit": "V", "source": "src_example"},
                }
            ],
        },
        "protocol": {
            "primary_bus": "EXAMPLE-BUS",
            "messages": [
                {
                    "id": "0x1",
                    "name": "ping",
                    "type": "uint8",
                    "unit": "flag",
                    "direction": "command",
                    "source": "src_example",
                }
            ],
            "state_machine": {
                "initial": "idle",
                "states": [{"id": "idle", "description": "Waiting."}],
                "transitions": [],
            },
        },
        "talk_page": "talk/widget.md",
        "sources": [
            {
                "id": "src_example",
                "url": "https://example.invalid/widget",
                "claim": "all_numeric_claims",
                "note": "Example placeholder for the self-test.",
            }
        ],
        "provenance": {
            "agent": None,
            "sig": None,
            "created": "2026-12-14",
            "uncertainty": "All numbers are placeholders.",
        },
        "changelog": [
            {"version": "0.1.0", "date": "2026-12-14", "notes": "Self-test fixture."}
        ],
    }
