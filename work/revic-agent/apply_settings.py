"""REVICエージェントの既存Bot設定を検証・適用する。"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
STANDARD_SCRIPTS = SCRIPT_DIR.parents[1] / ".github" / "skills" / "standard" / "scripts"
sys.path.insert(0, str(STANDARD_SCRIPTS))

from auth_helper import api_get, api_patch, api_post  # noqa: E402


def deep_merge(original: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(original)
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def bot_id_from_environment() -> str:
    bot_id = os.environ.get("BOT_ID", "").strip()
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", bot_id):
        raise ValueError("BOT_ID must be the exact GUID of a Bot created in Copilot Studio UI")
    return bot_id


def json_configuration(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError("Bot configuration must be a JSON object")
    return parsed


def load_definition() -> tuple[dict[str, Any], str]:
    definition = json.loads((SCRIPT_DIR / "agent-config.json").read_text(encoding="utf-8"))
    source_document = (SCRIPT_DIR / definition["instructionsFile"]).read_text(encoding="utf-8")
    match = re.search(r"```text\r?\n([\s\S]*?)\r?\n```", source_document)
    if not match:
        raise ValueError("Instructions code block was not found in the specification source")
    instructions = match.group(1)
    return definition, instructions


def component_data(component: dict[str, Any]) -> str:
    return component.get("data") or component.get("content") or ""


def icon_base64(filename: str) -> str:
    return base64.b64encode((SCRIPT_DIR.parent / "spec" / "icon" / filename).read_bytes()).decode("ascii")


def icon_overrides() -> dict[str, Any]:
    return {
        "iconbase64": icon_base64("icon_A_240.png"),
        "applicationmanifestinformation": json.dumps(
            {
                "teams": {
                    "colorIcon": icon_base64("icon_A_color_192.png"),
                    "outlineIcon": icon_base64("icon_A_outline_32.png"),
                }
            },
                ensure_ascii=False,
            ),
    }


def find_gpt_component(bot_id: str, schema_name: str) -> dict[str, Any]:
    result = api_get(
        "botcomponents?"
        f"$select=botcomponentid,componenttype,_parentbotid_value,schemaname,data,content&"
        f"$filter=_parentbotid_value eq '{bot_id}' and componenttype eq 15"
    )
    candidates = [
        component
        for component in result.get("value", [])
        if component.get("componenttype") == 15
    ]
    matching = [
        component
        for component in candidates
        if component.get("schemaname") == schema_name
    ]
    if len(matching) != 1:
        raise RuntimeError(
            f"Expected one GPT component for defaultSchemaName={schema_name!r}; "
            f"found {len(matching)} matching component(s) among {len(candidates)} GPT component(s)"
        )
    return matching[0]


def build_gpt_data(definition: dict[str, Any], instructions: str, existing: str) -> str:
    starters = definition["conversationStarters"]
    instruction_block = "\n".join(f"  {line}" for line in instructions.splitlines())
    starter_block = "\n\n".join(
        f"  - title: {item['title']}\n    text: {item['text']}" for item in starters
    )
    base = (
        "kind: GptComponentMetadata\n\n"
        f"displayName: {definition['displayName']}\n\n"
        f"instructions: |-\n{instruction_block}\n\n"
        f"conversationStarters:\n\n{starter_block}\n\n"
    )

    # Preserve UI-selected model metadata and other trailing GPT settings.
    match = re.search(r"(?:^|\n)(aISettings:.*)\Z", existing, flags=re.DOTALL)
    return base + ("\n" + match.group(1).rstrip() + "\n" if match else "")


def configuration_overrides() -> dict[str, Any]:
    return {
        "$kind": "BotConfiguration",
        "settings": {"GenerativeActionsEnabled": True},
        "aISettings": {
            "$kind": "AISettings",
            "useModelKnowledge": False,
            "isFileAnalysisEnabled": False,
            "isSemanticSearchEnabled": True,
            "optInUseLatestModels": False,
        },
        "recognizer": {"$kind": "GenerativeAIRecognizer"},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="apply configuration and GPT data")
    parser.add_argument("--publish", action="store_true", help="publish after --apply")
    args = parser.parse_args()
    if args.publish and not args.apply:
        parser.error("--publish requires --apply")

    bot_id = bot_id_from_environment()
    definition, instructions = load_definition()
    # The Copilot list endpoint can expose Bots that are not addressable through
    # the Dataverse single-record route, so resolve the record from the collection.
    bot_result = api_get(
        "bots?"
        "$select=botid,name,configuration,iconbase64,applicationmanifestinformation&"
        "$filter=contains(name,'Teams')"
    )
    bots = bot_result.get("value", [])
    if len(bots) != 1:
        raise RuntimeError(f"Expected one Teams Bot; found {len(bots)}")
    bot = bots[0]
    if bot.get("name") != "Teams・会議 回答案アシスタント":
        raise RuntimeError(f"Unexpected Bot returned: {bot.get('name')!r}")
    bot_id = bot.get("botid", "").strip()
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", bot_id):
        raise RuntimeError("The returned Bot ID is not a valid GUID")

    config = json_configuration(bot.get("configuration"))
    schema_name = config.get("gPTSettings", {}).get("defaultSchemaName")
    if not schema_name:
        raise RuntimeError("configuration.gPTSettings.defaultSchemaName is missing")
    component = find_gpt_component(bot_id, schema_name)
    print(f"Bot: {bot.get('name', '<unnamed>')} ({bot_id})")
    print(f"GPT component: {component['botcomponentid']} ({schema_name})")
    print(f"Instructions: {len(instructions)} characters")

    if not args.apply:
        print("Read-only validation complete; no changes were made.")
        return 0

    merged = deep_merge(config, configuration_overrides())
    manifest = json_configuration(bot.get("applicationmanifestinformation"))
    icon_manifest = json.loads(icon_overrides()["applicationmanifestinformation"])
    merged_manifest = deep_merge(manifest, icon_manifest)
    api_patch(
        f"bots({bot_id})",
        {
            "configuration": json.dumps(merged, ensure_ascii=False),
            "iconbase64": icon_overrides()["iconbase64"],
            "applicationmanifestinformation": json.dumps(
                merged_manifest, ensure_ascii=False
            ),
        },
    )
    updated_data = build_gpt_data(definition, instructions, component_data(component))
    api_patch(f"botcomponents({component['botcomponentid']})", {"data": updated_data})
    print("Applied configuration and GPT instructions.")
    if args.publish:
        api_post(f"bots({bot_id})/Microsoft.Dynamics.CRM.PvaPublish", {})
        print("Published Bot.")
    else:
        print("Publish was not requested; verify in Copilot Studio UI before publishing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())