"""Translations: same structure in every language, every key used exists."""

from __future__ import annotations

import json
import pathlib
import re

import yaml

from custom_components.se7enx.binary_sensor import BINARY_SENSORS
from custom_components.se7enx.const import ZONE_NAMES
from custom_components.se7enx.sensor import SENSORS

# works from the SE7ENX repository and from the standalone integration repository
COMPONENT = next(
    p / "custom_components" / "se7enx"
    for p in pathlib.Path(__file__).resolve().parents
    if (p / "custom_components" / "se7enx" / "manifest.json").exists()
)
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def flatten(obj, prefix=""):
    for key, value in obj.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            yield from flatten(value, path + ".")
        else:
            yield path, value


def load(name: str) -> dict:
    return json.loads((COMPONENT / name).read_text(encoding="utf-8"))


def test_all_languages_have_the_same_keys_and_placeholders() -> None:
    strings = dict(flatten(load("strings.json")))
    assert strings == dict(flatten(load("translations/en.json")))
    for lang in ("fr", "ar"):
        other = dict(flatten(load(f"translations/{lang}.json")))
        assert set(other) == set(strings), lang
        for key, text in strings.items():
            assert set(PLACEHOLDER.findall(text)) == set(PLACEHOLDER.findall(other[key])), (lang, key)
            assert other[key].strip(), (lang, key)


# The URL pattern of Home Assistant's hassfest (script/hassfest/translations.py):
# translation strings must not contain URLs; they are passed as placeholders.
RE_URL = re.compile(
    r"(((ftp|ftps|scp|http|https|mqtt|mqtts|socket|socks5):\/\/|www\.)"
    r"[a-z0-9]+([\-\.]{1}[a-z0-9]+)*\.[a-z]{2,5}(:[0-9]{1,5})?(\/.*)?)",
    re.IGNORECASE,
)


def test_no_urls_in_translation_strings() -> None:
    for name in ("strings.json", "translations/en.json", "translations/fr.json", "translations/ar.json"):
        found = [(key, text) for key, text in flatten(load(name)) if RE_URL.search(text)]
        assert found == [], (name, found)
    # the placeholders of the URL field are provided by the config flow
    source = (COMPONENT / "config_flow.py").read_text()
    text = dict(flatten(load("strings.json")))["config.step.user.data_description.url"]
    for placeholder in PLACEHOLDER.findall(text):
        assert f'"{placeholder}":' in source, placeholder
    assert "description_placeholders=URL_EXAMPLES" in source


def test_every_translation_key_in_code_exists() -> None:
    entity = load("strings.json")["entity"]
    for desc in SENSORS:
        assert desc.translation_key in entity["sensor"], desc.key
    for desc in BINARY_SENSORS:
        assert desc.translation_key in entity["binary_sensor"], desc.key
    for zone in ZONE_NAMES:
        assert f"zone_{zone}_temperature" in entity["sensor"]
    assert "zone_temperature" in entity["sensor"]
    options = set(entity["sensor"]["next_prayer"]["state"])
    assert options == set(next(d for d in SENSORS if d.key == "next_prayer").options)

    exceptions = load("strings.json")["exceptions"]
    # exceptions raised by the services carry translation_domain=DOMAIN
    source = (COMPONENT / "services.py").read_text()
    used = set(re.findall(r'translation_domain=DOMAIN,\s*translation_key="(\w+)"', source))
    assert len(used) >= 7, used
    flow_errors = set(re.findall(r'"(invalid_\w+|cannot_connect|insufficient_permissions|not_se7enx|unknown)"', (COMPONENT / "config_flow.py").read_text()))
    assert used <= set(exceptions), used - set(exceptions)
    assert flow_errors <= set(load("strings.json")["config"]["error"])


def test_services_are_documented_in_every_language() -> None:
    services = yaml.safe_load((COMPONENT / "services.yaml").read_text())
    for lang in ("en", "fr", "ar"):
        tr = load(f"translations/{lang}.json")["services"]
        assert set(tr) == set(services), lang
        for name, spec in services.items():
            assert set(tr[name]["fields"]) == set(spec["fields"]), (lang, name)


def test_manifest() -> None:
    manifest = load("manifest.json")
    assert manifest["domain"] == "se7enx"
    assert manifest["config_flow"] is True
    assert manifest["iot_class"] == "local_polling"
    assert manifest["requirements"] == []
    assert re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
    package = COMPONENT.parents[1] / "package.json"
    if package.exists():  # SE7ENX repository: integration version = server version
        assert manifest["version"] == json.loads(package.read_text())["version"]
