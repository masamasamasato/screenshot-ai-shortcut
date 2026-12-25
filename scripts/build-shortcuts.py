#!/usr/bin/env python3
"""5 本の iOS ショートカットを生成し、Shortcuty Sign で公開署名する。"""

from __future__ import annotations

import plistlib
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "site" / "shortcuts"
SIGN_URL = "https://sign.shortcuty.app/sign"
SIGN_USER_AGENT = "cherri/1.0"
MIN_SIGNED_BYTES = 2 * 1024
MAX_SIGNED_BYTES = 200 * 1024
SIGN_RETRIES = 4

SHORTCUTS = (
    {
        "id": "apple",
        "ai_name": "Apple",
        "display_name": "スクショでAppleに質問",
        "filename": "screenshot-ai-apple.shortcut",
        "icon_color": 946986751,  # Dark Blue
    },
    {
        "id": "chatgpt",
        "ai_name": "ChatGPT",
        "display_name": "スクショでChatGPTに質問",
        "filename": "screenshot-ai-chatgpt.shortcut",
        "icon_color": 4292093695,  # Green
    },
    {
        "id": "claude",
        "ai_name": "Claude",
        "display_name": "スクショでClaudeに質問",
        "filename": "screenshot-ai-claude.shortcut",
        "icon_color": 4271458815,  # Orange
    },
    {
        "id": "gemini",
        "ai_name": "Gemini",
        "display_name": "スクショでGeminiに質問",
        "filename": "screenshot-ai-gemini.shortcut",
        "icon_color": 463140863,  # Blue
    },
    {
        "id": "grok",
        "ai_name": "Grok",
        "display_name": "スクショでGrokに質問",
        "filename": "screenshot-ai-grok.shortcut",
        "icon_color": 2846468607,  # Dark Gray
    },
)

MENU_ITEMS = (
    ("要約して", "この画面の内容を3行で要約してください。"),
    ("翻訳して", "この画面の内容を自然な日本語に翻訳してください。"),
    ("わかりやすく解説して", "この画面の内容を初心者にもわかりやすく解説してください。"),
)
FREE_INPUT_TITLE = "自由に入力する"
MENU_PROMPT = "どうしますか？"
ASK_PROMPT = "質問を入力"
SCREENSHOT_VARIABLE = "Screenshot"
QUESTION_VARIABLE = "質問"

UUID_NAMESPACE = uuid.UUID("8f3c1d2a-6b47-4e91-9c0a-2d7e5f18a4b3")

INPUT_CONTENT_CLASSES = [
    "WFAppContentItem",
    "WFAppStoreAppContentItem",
    "WFArticleContentItem",
    "WFContactContentItem",
    "WFDateContentItem",
    "WFEmailAddressContentItem",
    "WFGenericFileContentItem",
    "WFImageContentItem",
    "WFiTunesProductContentItem",
    "WFLocationContentItem",
    "WFDCMapsLinkContentItem",
    "WFAVAssetContentItem",
    "WFPDFContentItem",
    "WFPhoneNumberContentItem",
    "WFRichTextContentItem",
    "WFSafariWebPageContentItem",
    "WFStringContentItem",
    "WFURLContentItem",
]


def stable_uuid(shortcut_id: str, role: str) -> str:
    return str(uuid.uuid5(UUID_NAMESPACE, f"{shortcut_id}:{role}")).upper()


def token_text(value: str) -> dict:
    return {
        "Value": {"string": value, "attachmentsByRange": {}},
        "WFSerializationType": "WFTextTokenString",
    }


def action_output(output_uuid: str, output_name: str) -> dict:
    return {
        "Type": "ActionOutput",
        "OutputUUID": output_uuid,
        "OutputName": output_name,
    }


def named_variable(name: str) -> dict:
    return {"Type": "Variable", "VariableName": name}


def attachment(value: dict) -> dict:
    return {"Value": value, "WFSerializationType": "WFTextTokenAttachment"}


def action(identifier: str, parameters: dict) -> dict:
    return {
        "WFWorkflowActionIdentifier": identifier,
        "WFWorkflowActionParameters": parameters,
    }


def build_actions(shortcut: dict) -> list[dict]:
    sid = shortcut["id"]
    screenshot_uuid = stable_uuid(sid, "takescreenshot")
    menu_group = stable_uuid(sid, "menu-group")
    menu_items = [title for title, _text in MENU_ITEMS] + [FREE_INPUT_TITLE]
    notice = (
        f"質問をコピーしました。次の画面で貼り付けて送信してください（{shortcut['ai_name']}）"
    )

    actions: list[dict] = [
        action(
            "is.workflow.actions.takescreenshot",
            {
                "UUID": screenshot_uuid,
                "CustomOutputName": SCREENSHOT_VARIABLE,
            },
        ),
        action(
            "is.workflow.actions.setvariable",
            {
                "UUID": stable_uuid(sid, "set-screenshot"),
                "WFVariableName": SCREENSHOT_VARIABLE,
                "WFInput": attachment(action_output(screenshot_uuid, SCREENSHOT_VARIABLE)),
            },
        ),
        action(
            "is.workflow.actions.choosefrommenu",
            {
                "UUID": stable_uuid(sid, "menu-start"),
                "GroupingIdentifier": menu_group,
                "WFControlFlowMode": 0,
                "WFMenuPrompt": token_text(MENU_PROMPT),
                "WFMenuItems": menu_items,
            },
        ),
    ]

    for index, (title, prompt_text) in enumerate(MENU_ITEMS):
        text_uuid = stable_uuid(sid, f"menu-text-{index}")
        actions.extend(
            [
                action(
                    "is.workflow.actions.choosefrommenu",
                    {
                        "UUID": stable_uuid(sid, f"menu-case-{index}"),
                        "GroupingIdentifier": menu_group,
                        "WFControlFlowMode": 1,
                        "WFMenuItemTitle": title,
                    },
                ),
                action(
                    "is.workflow.actions.gettext",
                    {
                        "UUID": text_uuid,
                        "CustomOutputName": "Text",
                        "WFTextActionText": token_text(prompt_text),
                    },
                ),
                action(
                    "is.workflow.actions.setvariable",
                    {
                        "UUID": stable_uuid(sid, f"set-question-{index}"),
                        "WFVariableName": QUESTION_VARIABLE,
                        "WFInput": attachment(action_output(text_uuid, "Text")),
                    },
                ),
            ]
        )

    ask_uuid = stable_uuid(sid, "ask")
    actions.extend(
        [
            action(
                "is.workflow.actions.choosefrommenu",
                {
                    "UUID": stable_uuid(sid, "menu-case-free"),
                    "GroupingIdentifier": menu_group,
                    "WFControlFlowMode": 1,
                    "WFMenuItemTitle": FREE_INPUT_TITLE,
                },
            ),
            action(
                "is.workflow.actions.ask",
                {
                    "UUID": ask_uuid,
                    "CustomOutputName": "Provided Input",
                    "WFAskActionPrompt": token_text(ASK_PROMPT),
                    "WFInputType": "Text",
                },
            ),
            action(
                "is.workflow.actions.setvariable",
                {
                    "UUID": stable_uuid(sid, "set-question-free"),
                    "WFVariableName": QUESTION_VARIABLE,
                    "WFInput": attachment(action_output(ask_uuid, "Provided Input")),
                },
            ),
            action(
                "is.workflow.actions.choosefrommenu",
                {
                    "UUID": stable_uuid(sid, "menu-end"),
                    "GroupingIdentifier": menu_group,
                    "WFControlFlowMode": 2,
                },
            ),
            action(
                "is.workflow.actions.getvariable",
                {
                    "UUID": stable_uuid(sid, "get-question"),
                    "CustomOutputName": QUESTION_VARIABLE,
                    "WFVariable": attachment(named_variable(QUESTION_VARIABLE)),
                },
            ),
            action(
                "is.workflow.actions.setclipboard",
                {
                    "UUID": stable_uuid(sid, "setclipboard"),
                    "WFInput": attachment(
                        action_output(stable_uuid(sid, "get-question"), QUESTION_VARIABLE)
                    ),
                },
            ),
            action(
                "is.workflow.actions.notification",
                {
                    "UUID": stable_uuid(sid, "notification"),
                    "WFNotificationActionTitle": token_text(shortcut["display_name"]),
                    "WFNotificationActionBody": token_text(notice),
                    "WFNotificationActionSound": True,
                },
            ),
            action(
                "is.workflow.actions.getvariable",
                {
                    "UUID": stable_uuid(sid, "get-screenshot"),
                    "CustomOutputName": SCREENSHOT_VARIABLE,
                    "WFVariable": attachment(named_variable(SCREENSHOT_VARIABLE)),
                },
            ),
            action(
                "is.workflow.actions.share",
                {
                    "UUID": stable_uuid(sid, "share"),
                    "WFInput": attachment(
                        action_output(stable_uuid(sid, "get-screenshot"), SCREENSHOT_VARIABLE)
                    ),
                },
            ),
        ]
    )
    return actions


def build_workflow(shortcut: dict) -> dict:
    return {
        "WFWorkflowName": shortcut["display_name"],
        "WFWorkflowActions": build_actions(shortcut),
        "WFWorkflowClientVersion": "2607.0.3",
        "WFWorkflowClientRelease": "3.0",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {
            "WFWorkflowIconGlyphNumber": 61440,
            "WFWorkflowIconStartColor": shortcut["icon_color"],
        },
        "WFWorkflowTypes": ["NCWidget", "WatchKit"],
        "WFQuickActionSurfaces": [],
        "WFWorkflowInputContentItemClasses": INPUT_CONTENT_CLASSES,
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowImportQuestions": [],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowHasOutputFallback": False,
    }


def write_unsigned(shortcut: dict, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        plistlib.dump(build_workflow(shortcut), handle, fmt=plistlib.FMT_BINARY)
    raw = destination.read_bytes()
    if not raw.startswith(b"bplist00"):
        raise RuntimeError(f"{destination.name} が binary plist ではありません")
    loaded = plistlib.loads(raw)
    if loaded.get("WFWorkflowName") != shortcut["display_name"]:
        raise RuntimeError(f"{destination.name} の表示名が一致しません")
    identifiers = [
        item["WFWorkflowActionIdentifier"] for item in loaded["WFWorkflowActions"]
    ]
    allowed_prefixes = ("is.workflow.actions.",)
    for identifier in identifiers:
        if not identifier.startswith(allowed_prefixes):
            raise RuntimeError(f"未検証のアクション識別子です: {identifier}")


def sign_shortcut(unsigned: Path, signed: Path) -> None:
    last_error = "署名に失敗しました"
    for attempt in range(1, SIGN_RETRIES + 1):
        if signed.exists():
            signed.unlink()
        result = subprocess.run(
            [
                "curl",
                "-sS",
                "-A",
                SIGN_USER_AGENT,
                "-F",
                f"shortcut=@{unsigned}",
                SIGN_URL,
                "-o",
                str(signed),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 and signed.exists():
            payload = signed.read_bytes()
            if payload.startswith(b"AEA1"):
                return
            preview = payload[:200].decode("utf-8", "replace")
            last_error = f"署名結果が AEA1 ではありません: {preview}"
        else:
            stderr = (result.stderr or "").strip()
            last_error = stderr or f"curl が終了コード {result.returncode} で失敗しました"
        if attempt < SIGN_RETRIES:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"{unsigned.name} の署名に失敗しました: {last_error}")


def validate_signed(path: Path) -> None:
    if not path.is_file():
        raise RuntimeError(f"{path} がありません")
    payload = path.read_bytes()
    if payload[:4] != b"AEA1":
        raise RuntimeError(f"{path.name} の先頭が AEA1 ではありません")
    size = len(payload)
    if size < MIN_SIGNED_BYTES or size > MAX_SIGNED_BYTES:
        raise RuntimeError(
            f"{path.name} のサイズが妥当ではありません: {size} バイト"
        )


def build_one(shortcut: dict, workdir: Path) -> Path:
    unsigned = workdir / f"{shortcut['id']}-unsigned.shortcut"
    signed_tmp = workdir / f"{shortcut['id']}-signed.shortcut"
    output = OUTPUT_DIR / shortcut["filename"]
    write_unsigned(shortcut, unsigned)
    sign_shortcut(unsigned, signed_tmp)
    validate_signed(signed_tmp)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output.write_bytes(signed_tmp.read_bytes())
    validate_signed(output)
    return output


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="screenshot-ai-shortcuts-") as tmp:
        workdir = Path(tmp)
        for shortcut in SHORTCUTS:
            output = build_one(shortcut, workdir)
            size = output.stat().st_size
            print(f"{output.relative_to(ROOT)}  {size} bytes  AEA1")
    leftovers = sorted(OUTPUT_DIR.glob("*-unsigned.shortcut"))
    if leftovers:
        raise RuntimeError("未署名ファイルが出力先に残っています")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - CLI として理由を出して終了する
        print(error, file=sys.stderr)
        raise SystemExit(1)
