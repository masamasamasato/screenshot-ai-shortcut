#!/usr/bin/env python3
"""署名済み 2 本と、未署名 plist の WFLLMPrompt 位置を検証する。"""

from __future__ import annotations

import argparse
import importlib.util
import plistlib
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = ROOT / "scripts" / "build-shortcuts.py"
OUTPUT_DIR = ROOT / "site" / "shortcuts"
REMOVED = (
    "screenshot-ai-claude.shortcut",
    "screenshot-ai-gemini.shortcut",
    "screenshot-ai-grok.shortcut",
)


def load_builder():
    spec = importlib.util.spec_from_file_location("build_shortcuts", BUILD_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("build-shortcuts.py を読み込めません")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def assert_unsigned(builder) -> None:
    if len(builder.SHORTCUTS) != 2:
        raise RuntimeError("生成対象は Apple と ChatGPT の 2 本だけである必要があります")
    ids = [item["id"] for item in builder.SHORTCUTS]
    if ids != ["apple", "chatgpt"]:
        raise RuntimeError(f"生成対象の ID が不正です: {ids}")

    with tempfile.TemporaryDirectory(prefix="screenshot-ai-test-") as tmp:
        unsigned_dir = Path(tmp)
        for shortcut in builder.SHORTCUTS:
            path = unsigned_dir / shortcut["filename"]
            builder.write_unsigned(shortcut, path)
            workflow = plistlib.loads(path.read_bytes())
            builder.validate_unsigned_workflow(shortcut, workflow)

            prompt = None
            for action in workflow["WFWorkflowActions"]:
                if action["WFWorkflowActionIdentifier"] == "is.workflow.actions.askllm":
                    prompt = action["WFWorkflowActionParameters"]["WFLLMPrompt"]
                    break
            if prompt is None:
                raise RuntimeError(f"{shortcut['filename']} に askllm がありません")

            value = prompt["Value"]
            string = value["string"]
            attachments = value["attachmentsByRange"]
            expected_positions = []
            units = 0
            for char in string:
                if char == builder.PLACEHOLDER:
                    expected_positions.append(units)
                units += builder.utf16_len(char)

            actual_positions = []
            for key, attachment in attachments.items():
                start_text, length_text = key.strip("{}").split(",")
                start = int(start_text.strip())
                length = int(length_text.strip())
                if length != 1:
                    raise RuntimeError(f"{shortcut['filename']} の range 長が 1 ではありません")
                actual_positions.append(start)
                if attachment.get("Type") != "Variable":
                    raise RuntimeError(
                        f"{shortcut['filename']} の添付が名前付き変数ではありません"
                    )

            if actual_positions != expected_positions:
                raise RuntimeError(
                    f"{shortcut['filename']} の文字インデックスがずれています: "
                    f"{actual_positions} != {expected_positions}"
                )
            if expected_positions != [36, 50]:
                raise RuntimeError(
                    f"想定プロンプト位置が変わっています: {expected_positions}"
                )
            names = [
                attachments[f"{{{position}, 1}}"]["VariableName"]
                for position in expected_positions
            ]
            if names != [builder.QUESTION_VARIABLE, builder.SCREENSHOT_VARIABLE]:
                raise RuntimeError(f"{shortcut['filename']} の変数順が不正です: {names}")

            identifiers = [
                item["WFWorkflowActionIdentifier"]
                for item in workflow["WFWorkflowActions"]
            ]
            if "is.workflow.actions.share" in identifiers:
                raise RuntimeError(f"{shortcut['filename']} に共有シートが残っています")
            if identifiers.count("is.workflow.actions.askllm") != 1:
                raise RuntimeError(f"{shortcut['filename']} の askllm 件数が不正です")
            if workflow.get("WFWorkflowHasShortcutInputVariables") is not False:
                raise RuntimeError(
                    f"{shortcut['filename']} が共有入力待ちになる設定です"
                )


def assert_signed(builder) -> None:
    expected = [item["filename"] for item in builder.SHORTCUTS]
    present = sorted(path.name for path in OUTPUT_DIR.glob("*.shortcut"))
    if present != sorted(expected):
        raise RuntimeError(f"配布ファイル一覧が不正です: {present}")
    for name in REMOVED:
        if (OUTPUT_DIR / name).exists():
            raise RuntimeError(f"削除対象が残っています: {name}")
    for shortcut in builder.SHORTCUTS:
        path = OUTPUT_DIR / shortcut["filename"]
        builder.validate_signed(path)
        payload = path.read_bytes()
        print(f"{path.relative_to(ROOT)}  {len(payload)} bytes  {payload[:4]!r}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--unsigned-only",
        action="store_true",
        help="署名済みファイルの検査を省略する",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    builder = load_builder()
    assert_unsigned(builder)
    print("unsigned WFLLMPrompt attachmentsByRange: ok")
    if not args.unsigned_only:
        assert_signed(builder)
        print("signed shortcuts: ok")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001
        print(error, file=sys.stderr)
        raise SystemExit(1)
