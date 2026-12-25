#!/usr/bin/env python3
"""Apple / ChatGPT 用の iOS ショートカットを生成し、Shortcuty Sign で公開署名する。"""

from __future__ import annotations

import argparse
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
        "llm_model": "Apple Intelligence",
        "continue_in_app": False,
    },
    {
        "id": "chatgpt",
        "ai_name": "ChatGPT",
        "display_name": "スクショでChatGPTに質問",
        "filename": "screenshot-ai-chatgpt.shortcut",
        "icon_color": 4292093695,  # Green
        "llm_model": "ChatGPT",
        "continue_in_app": True,
        "continue_url": "chatgpt://",
        "continue_title": "ChatGPT アプリで続ける",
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
RESULT_MENU_PROMPT = "回答のあとどうしますか？"
COPY_ANSWER_TITLE = "回答をコピー"
DONE_TITLE = "完了"
SCREENSHOT_VARIABLE = "Screenshot"
QUESTION_VARIABLE = "質問"
ANSWER_VARIABLE = "回答"
ASKLLM_OUTPUT_NAME = "Response"
PLACEHOLDER = "\ufffc"
LLM_PROMPT_PREFIX = (
    "次のスクリーンショットを見て、質問に日本語で答えてください。\n\n質問:\n"
)
LLM_PROMPT_MIDDLE = "\n\nスクリーンショット:\n"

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


def utf16_len(value: str) -> int:
    """Shortcuts の attachmentsByRange は NSString と同じ UTF-16 単位で数える。"""
    return len(value.encode("utf-16-le")) // 2


def token_text(value: str) -> dict:
    return {
        "Value": {"string": value, "attachmentsByRange": {}},
        "WFSerializationType": "WFTextTokenString",
    }


def token_with_variables(parts: list[str | dict]) -> dict:
    """文字列と名前付き変数を WFTextTokenString に組み立て、UTF-16 位置を正確に記録する。"""
    chunks: list[str] = []
    attachments: dict[str, dict] = {}
    position = 0
    for part in parts:
        if isinstance(part, str):
            chunks.append(part)
            position += utf16_len(part)
            continue
        chunks.append(PLACEHOLDER)
        attachments[f"{{{position}, 1}}"] = part
        position += 1
    return {
        "Value": {
            "string": "".join(chunks),
            "attachmentsByRange": attachments,
        },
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


def llm_prompt_token() -> dict:
    return token_with_variables(
        [
            LLM_PROMPT_PREFIX,
            named_variable(QUESTION_VARIABLE),
            LLM_PROMPT_MIDDLE,
            named_variable(SCREENSHOT_VARIABLE),
        ]
    )


def result_menu_items(shortcut: dict) -> list[str]:
    items = [COPY_ANSWER_TITLE]
    if shortcut.get("continue_in_app"):
        items.append(shortcut["continue_title"])
    items.append(DONE_TITLE)
    return items


def build_actions(shortcut: dict) -> list[dict]:
    sid = shortcut["id"]
    screenshot_uuid = stable_uuid(sid, "takescreenshot")
    question_menu = stable_uuid(sid, "question-menu")
    result_menu = stable_uuid(sid, "result-menu")
    askllm_uuid = stable_uuid(sid, "askllm")
    menu_items = [title for title, _text in MENU_ITEMS] + [FREE_INPUT_TITLE]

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
                "UUID": stable_uuid(sid, "question-menu-start"),
                "GroupingIdentifier": question_menu,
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
                        "UUID": stable_uuid(sid, f"question-menu-case-{index}"),
                        "GroupingIdentifier": question_menu,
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
                    "UUID": stable_uuid(sid, "question-menu-case-free"),
                    "GroupingIdentifier": question_menu,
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
                    "UUID": stable_uuid(sid, "question-menu-end"),
                    "GroupingIdentifier": question_menu,
                    "WFControlFlowMode": 2,
                },
            ),
            action(
                "is.workflow.actions.askllm",
                {
                    "UUID": askllm_uuid,
                    "CustomOutputName": ASKLLM_OUTPUT_NAME,
                    "WFLLMModel": shortcut["llm_model"],
                    "WFLLMPrompt": llm_prompt_token(),
                    "WFGenerativeResultType": "Text",
                    "FollowUp": True,
                },
            ),
            action(
                "is.workflow.actions.setvariable",
                {
                    "UUID": stable_uuid(sid, "set-answer"),
                    "WFVariableName": ANSWER_VARIABLE,
                    "WFInput": attachment(
                        action_output(askllm_uuid, ASKLLM_OUTPUT_NAME)
                    ),
                },
            ),
            action(
                "is.workflow.actions.choosefrommenu",
                {
                    "UUID": stable_uuid(sid, "result-menu-start"),
                    "GroupingIdentifier": result_menu,
                    "WFControlFlowMode": 0,
                    "WFMenuPrompt": token_text(RESULT_MENU_PROMPT),
                    "WFMenuItems": result_menu_items(shortcut),
                },
            ),
            action(
                "is.workflow.actions.choosefrommenu",
                {
                    "UUID": stable_uuid(sid, "result-menu-copy"),
                    "GroupingIdentifier": result_menu,
                    "WFControlFlowMode": 1,
                    "WFMenuItemTitle": COPY_ANSWER_TITLE,
                },
            ),
            action(
                "is.workflow.actions.setclipboard",
                {
                    "UUID": stable_uuid(sid, "copy-answer"),
                    "WFInput": attachment(named_variable(ANSWER_VARIABLE)),
                },
            ),
        ]
    )

    if shortcut.get("continue_in_app"):
        actions.extend(
            [
                action(
                    "is.workflow.actions.choosefrommenu",
                    {
                        "UUID": stable_uuid(sid, "result-menu-continue"),
                        "GroupingIdentifier": result_menu,
                        "WFControlFlowMode": 1,
                        "WFMenuItemTitle": shortcut["continue_title"],
                    },
                ),
                action(
                    "is.workflow.actions.setclipboard",
                    {
                        "UUID": stable_uuid(sid, "copy-answer-continue"),
                        "WFInput": attachment(named_variable(ANSWER_VARIABLE)),
                    },
                ),
                action(
                    "is.workflow.actions.openurl",
                    {
                        "UUID": stable_uuid(sid, "open-chatgpt"),
                        "WFInput": token_text(shortcut["continue_url"]),
                    },
                ),
            ]
        )

    actions.extend(
        [
            action(
                "is.workflow.actions.choosefrommenu",
                {
                    "UUID": stable_uuid(sid, "result-menu-done"),
                    "GroupingIdentifier": result_menu,
                    "WFControlFlowMode": 1,
                    "WFMenuItemTitle": DONE_TITLE,
                },
            ),
            action("is.workflow.actions.nothing", {}),
            action(
                "is.workflow.actions.choosefrommenu",
                {
                    "UUID": stable_uuid(sid, "result-menu-end"),
                    "GroupingIdentifier": result_menu,
                    "WFControlFlowMode": 2,
                },
            ),
        ]
    )
    return actions


def build_workflow(shortcut: dict) -> dict:
    return {
        "WFWorkflowName": shortcut["display_name"],
        "WFWorkflowActions": build_actions(shortcut),
        "WFWorkflowClientVersion": "2700.0.4",
        "WFWorkflowClientRelease": "3.0",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {
            "WFWorkflowIconGlyphNumber": 61440,
            "WFWorkflowIconStartColor": shortcut["icon_color"],
        },
        "WFWorkflowTypes": ["NCWidget", "WatchKit", "ActionExtension"],
        "WFQuickActionSurfaces": [],
        "WFWorkflowInputContentItemClasses": INPUT_CONTENT_CLASSES,
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowImportQuestions": [],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowHasOutputFallback": False,
    }


def expected_prompt_attachments() -> dict[str, dict]:
    prompt = llm_prompt_token()["Value"]
    return prompt["attachmentsByRange"]


def validate_unsigned_workflow(shortcut: dict, workflow: dict) -> None:
    if workflow.get("WFWorkflowName") != shortcut["display_name"]:
        raise RuntimeError(f"{shortcut['filename']} の表示名が一致しません")
    if workflow.get("WFWorkflowHasShortcutInputVariables") is not False:
        raise RuntimeError(
            f"{shortcut['filename']} は共有入力待ちにならない設定である必要があります"
        )
    types = workflow.get("WFWorkflowTypes") or []
    if "ActionExtension" not in types:
        raise RuntimeError(f"{shortcut['filename']} に ActionExtension がありません")

    actions = workflow["WFWorkflowActions"]
    identifiers = [item["WFWorkflowActionIdentifier"] for item in actions]
    for identifier in identifiers:
        if not identifier.startswith("is.workflow.actions."):
            raise RuntimeError(f"未検証のアクション識別子です: {identifier}")

    forbidden = {
        "is.workflow.actions.share",
        "is.workflow.actions.notification",
    }
    for identifier in identifiers:
        if identifier in forbidden:
            raise RuntimeError(f"旧フローのアクションが残っています: {identifier}")

    askllm_actions = [
        item
        for item in actions
        if item["WFWorkflowActionIdentifier"] == "is.workflow.actions.askllm"
    ]
    if len(askllm_actions) != 1:
        raise RuntimeError(f"{shortcut['filename']} の askllm が 1 件ではありません")

    params = askllm_actions[0]["WFWorkflowActionParameters"]
    if params.get("WFLLMModel") != shortcut["llm_model"]:
        raise RuntimeError(f"{shortcut['filename']} の WFLLMModel が不正です")
    if params.get("FollowUp") is not True:
        raise RuntimeError(f"{shortcut['filename']} の FollowUp が True ではありません")

    prompt = params.get("WFLLMPrompt") or {}
    if prompt.get("WFSerializationType") != "WFTextTokenString":
        raise RuntimeError(f"{shortcut['filename']} の WFLLMPrompt 形式が不正です")
    value = prompt.get("Value") or {}
    string = value.get("string") or ""
    attachments = value.get("attachmentsByRange") or {}
    expected = expected_prompt_attachments()
    if attachments != expected:
        raise RuntimeError(
            f"{shortcut['filename']} の attachmentsByRange が期待値と一致しません: "
            f"{attachments} != {expected}"
        )

    placeholder_positions = [
        utf16_len(string[:index])
        for index, char in enumerate(string)
        if char == PLACEHOLDER
    ]
    range_positions = []
    for key in sorted(
        attachments, key=lambda item: int(item.strip("{}").split(",")[0].strip())
    ):
        start_text, length_text = key.strip("{}").split(",")
        start = int(start_text.strip())
        length = int(length_text.strip())
        if length != 1:
            raise RuntimeError(f"attachmentsByRange の長さが 1 ではありません: {key}")
        range_positions.append(start)
        if start < 0 or start >= utf16_len(string):
            raise RuntimeError(f"attachmentsByRange が文字列範囲外です: {key}")
        unit_index = 0
        found = False
        for char in string:
            if unit_index == start:
                if char != PLACEHOLDER:
                    raise RuntimeError(
                        f"{shortcut['filename']} の {key} がプレースホルダを指していません"
                    )
                found = True
                break
            unit_index += utf16_len(char)
        if not found:
            raise RuntimeError(f"{shortcut['filename']} の {key} を文字列上で特定できません")

    if placeholder_positions != range_positions:
        raise RuntimeError(
            f"{shortcut['filename']} のプレースホルダ位置と attachmentsByRange がずれています: "
            f"{placeholder_positions} != {range_positions}"
        )

    variable_names = [
        attachments[key].get("VariableName")
        for key in sorted(attachments, key=lambda item: int(item.strip("{}").split(",")[0]))
    ]
    if variable_names != [QUESTION_VARIABLE, SCREENSHOT_VARIABLE]:
        raise RuntimeError(
            f"{shortcut['filename']} のプロンプト変数が質問 / Screenshot ではありません"
        )

    clipboard_actions = [
        item
        for item in actions
        if item["WFWorkflowActionIdentifier"] == "is.workflow.actions.setclipboard"
    ]
    if not clipboard_actions:
        raise RuntimeError(f"{shortcut['filename']} に回答コピーがありません")
    for item in clipboard_actions:
        wf_input = item["WFWorkflowActionParameters"].get("WFInput") or {}
        value = wf_input.get("Value") or {}
        if value.get("VariableName") != ANSWER_VARIABLE:
            raise RuntimeError(
                f"{shortcut['filename']} のクリップボード対象が回答以外です"
            )


def write_unsigned(shortcut: dict, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    workflow = build_workflow(shortcut)
    validate_unsigned_workflow(shortcut, workflow)
    with destination.open("wb") as handle:
        plistlib.dump(workflow, handle, fmt=plistlib.FMT_BINARY)
    raw = destination.read_bytes()
    if not raw.startswith(b"bplist00"):
        raise RuntimeError(f"{destination.name} が binary plist ではありません")
    loaded = plistlib.loads(raw)
    validate_unsigned_workflow(shortcut, loaded)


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


def build_one(shortcut: dict, workdir: Path, skip_sign: bool) -> Path:
    unsigned = workdir / f"{shortcut['id']}-unsigned.shortcut"
    write_unsigned(shortcut, unsigned)
    if skip_sign:
        return unsigned
    signed_tmp = workdir / f"{shortcut['id']}-signed.shortcut"
    output = OUTPUT_DIR / shortcut["filename"]
    sign_shortcut(unsigned, signed_tmp)
    validate_signed(signed_tmp)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output.write_bytes(signed_tmp.read_bytes())
    validate_signed(output)
    return output


def remove_obsolete_shortcuts() -> None:
    keep = {item["filename"] for item in SHORTCUTS}
    if not OUTPUT_DIR.exists():
        return
    for path in OUTPUT_DIR.glob("*.shortcut"):
        if path.name not in keep:
            path.unlink()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-sign",
        action="store_true",
        help="署名せず、未署名 binary plist だけを書き出す",
    )
    parser.add_argument(
        "--unsigned-dir",
        type=Path,
        help="未署名ファイルの出力先。省略時は一時ディレクトリ",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    remove_obsolete_shortcuts()

    if args.skip_sign:
        destination = args.unsigned_dir or Path(
            tempfile.mkdtemp(prefix="screenshot-ai-unsigned-")
        )
        destination.mkdir(parents=True, exist_ok=True)
        for shortcut in SHORTCUTS:
            output = destination / shortcut["filename"]
            write_unsigned(shortcut, output)
            print(f"{output}  unsigned")
        return 0

    with tempfile.TemporaryDirectory(prefix="screenshot-ai-shortcuts-") as tmp:
        workdir = Path(tmp)
        if args.unsigned_dir:
            args.unsigned_dir.mkdir(parents=True, exist_ok=True)
        for shortcut in SHORTCUTS:
            if args.unsigned_dir:
                write_unsigned(shortcut, args.unsigned_dir / shortcut["filename"])
            output = build_one(shortcut, workdir, skip_sign=False)
            size = output.stat().st_size
            print(f"{output.relative_to(ROOT)}  {size} bytes  AEA1")
    leftovers = sorted(OUTPUT_DIR.glob("*-unsigned.shortcut"))
    if leftovers:
        raise RuntimeError("未署名ファイルが出力先に残っています")
    extras = sorted(
        path.name
        for path in OUTPUT_DIR.glob("*.shortcut")
        if path.name not in {item["filename"] for item in SHORTCUTS}
    )
    if extras:
        raise RuntimeError(f"配布対象外のショートカットが残っています: {extras}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - CLI として理由を出して終了する
        print(error, file=sys.stderr)
        raise SystemExit(1)
