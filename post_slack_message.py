#!/usr/bin/env python3
"""指定した Slack チャンネルにメッセージを投稿するスクリプト。"""

from __future__ import annotations

import os
import sys

from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


ERROR_GUIDANCE = {
    "invalid_auth": (
        "認証に失敗しました（invalid_auth）。\n"
        "確認先: .env の SLACK_BOT_TOKEN が Bot User OAuth Token（xoxb- で始まる値）か、"
        "トークンが正しいか、アプリがワークスペースにインストール済みかを確認してください。"
    ),
    "missing_scope": (
        "必要な権限が不足しています（missing_scope）。\n"
        "確認先: Slack アプリの「OAuth & Permissions」で Bot Token Scopes に "
        "chat:write が追加されているか確認し、スコープ変更後はワークスペースへ再インストールしてください。"
    ),
    "not_in_channel": (
        "Bot がチャンネルに参加していません（not_in_channel）。\n"
        "確認先: 投稿先チャンネルで /invite @Bot名 を実行するか、"
        "チャンネル詳細の「インテグレーション」から Bot を追加してください。"
    ),
    "channel_not_found": (
        "チャンネルが見つかりません（channel_not_found）。\n"
        "確認先: .env の SLACK_CHANNEL_ID が正しいか、"
        "チャンネルが存在するか、Bot がアクセスできるチャンネルかを確認してください。"
    ),
}


def load_settings() -> tuple[str | None, str | None]:
    """スクリプトと同じフォルダの .env から設定を読み込む。"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    load_dotenv(os.path.join(script_dir, ".env"))
    return os.getenv("SLACK_BOT_TOKEN"), os.getenv("SLACK_CHANNEL_ID")


def get_message_text(argv: list[str]) -> str:
    """コマンドライン引数から投稿本文を取得する。"""
    if len(argv) < 2:
        return ""
    return " ".join(argv[1:]).strip()


def format_api_error(error_code: str) -> str:
    """Slack API のエラーコードに応じた日本語メッセージを返す。"""
    if error_code in ERROR_GUIDANCE:
        return ERROR_GUIDANCE[error_code]
    return (
        f"Slack API エラーが発生しました（{error_code}）。\n"
        "確認先: .env の設定、Bot の権限、チャンネルへの追加状況を確認してください。"
    )


def post_message(token: str, channel_id: str, text: str) -> dict:
    """chat_postMessage でメッセージを投稿する。"""
    client = WebClient(token=token)
    return client.chat_postMessage(channel=channel_id, text=text)


def main() -> int:
    text = get_message_text(sys.argv)
    if not text:
        print(
            "投稿する本文が空です。\n"
            "確認先: 実行例のようにメッセージを引数で渡してください。\n"
            '例: python post_slack_message.py "Slack APIの投稿テストです"'
        )
        return 1

    token, channel_id = load_settings()
    missing = []
    if not token:
        missing.append("SLACK_BOT_TOKEN")
    if not channel_id:
        missing.append("SLACK_CHANNEL_ID")
    if missing:
        print(
            "必要な設定が不足しています: "
            + ", ".join(missing)
            + "\n"
            "確認先: スクリプトと同じフォルダの .env に上記の項目を設定してください。"
            "雛形は .env.example を参照してください。"
        )
        return 1

    if not token.startswith("xoxb-"):
        print(
            "SLACK_BOT_TOKEN の形式が正しくありません。\n"
            "確認先: Bot User OAuth Token（xoxb- で始まる値）を .env に設定してください。"
            "トークンの値自体は表示しません。"
        )
        return 1

    try:
        response = post_message(token, channel_id, text)
    except SlackApiError as exc:
        error_code = exc.response.get("error", "unknown_error")
        print(format_api_error(error_code))
        return 1
    except Exception as exc:  # noqa: BLE001 - 利用者向けに原因を表示する
        print(
            f"予期しないエラーが発生しました: {exc}\n"
            "確認先: ネットワーク接続と .env の設定を確認してください。"
        )
        return 1

    print("Slackへの投稿に成功しました")
    print(f"チャンネルID: {response.get('channel')}")
    print(f"投稿時刻(ts): {response.get('ts')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
