#!/usr/bin/env python3
"""
AI Chat Application (CLI)
--------------------------
A terminal-based chat app powered by the Anthropic Claude API.

Features:
  - Streaming responses (tokens print as they arrive)
  - Persistent conversation history within a session
  - Save / load conversations to/from JSON files
  - System prompt customization
  - Simple slash-commands: /help /save /load /reset /system /model /quit

Setup:
  1. pip install -r requirements.txt
  2. export ANTHROPIC_API_KEY="your-key-here"
  3. python chat_app.py

Usage:
  python chat_app.py                      # start with defaults
  python chat_app.py --model claude-opus-4-8
  python chat_app.py --system "You are a terse pirate."
  python chat_app.py --load mychat.json   # resume a saved conversation
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

try:
    import anthropic
except ImportError:
    print("Missing dependency. Run: pip install anthropic")
    sys.exit(1)


DEFAULT_MODEL = "claude-sonnet-4-6"
DEFAULT_SYSTEM_PROMPT = "You are a helpful, concise AI assistant."
HISTORY_DIR = Path.home() / ".ai_chat_app" / "conversations"

# ANSI colors (falls back gracefully on terminals without color support)
class Color:
    USER = "\033[1;36m"      # cyan
    ASSISTANT = "\033[1;32m"  # green
    SYSTEM = "\033[2;37m"    # dim gray
    ERROR = "\033[1;31m"     # red
    RESET = "\033[0m"


def supports_color() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


USE_COLOR = supports_color()


def colorize(text: str, color: str) -> str:
    if not USE_COLOR:
        return text
    return f"{color}{text}{Color.RESET}"


class ChatSession:
    """Holds conversation state and talks to the Anthropic API."""

    def __init__(self, model: str, system_prompt: str, max_tokens: int = 2048):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            print(colorize(
                "ERROR: ANTHROPIC_API_KEY environment variable is not set.\n"
                "Set it with: export ANTHROPIC_API_KEY='your-key-here'",
                Color.ERROR,
            ))
            sys.exit(1)

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.system_prompt = system_prompt
        self.max_tokens = max_tokens
        self.messages: list[dict] = []  # [{"role": "user"/"assistant", "content": str}]

    def add_user_message(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content})

    def stream_reply(self) -> str:
        """Streams the assistant's reply to stdout and returns the full text."""
        full_text = ""
        print(colorize("Claude> ", Color.ASSISTANT), end="", flush=True)
        try:
            with self.client.messages.stream(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system_prompt,
                messages=self.messages,
            ) as stream:
                for text in stream.text_stream:
                    print(text, end="", flush=True)
                    full_text += text
            print()  # newline after the reply finishes
        except anthropic.APIError as e:
            print()
            print(colorize(f"[API error: {e}]", Color.ERROR))
            return ""
        except KeyboardInterrupt:
            print()
            print(colorize("[Response interrupted]", Color.SYSTEM))
            return full_text

        self.messages.append({"role": "assistant", "content": full_text})
        return full_text

    def reset(self) -> None:
        self.messages = []

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "system_prompt": self.system_prompt,
            "messages": self.messages,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
        }

    def load_dict(self, data: dict) -> None:
        self.model = data.get("model", self.model)
        self.system_prompt = data.get("system_prompt", self.system_prompt)
        self.messages = data.get("messages", [])


HELP_TEXT = """
Slash commands:
  /help            Show this help message
  /system <text>   Change the system prompt (clears history context, keeps messages)
  /model <name>    Switch model for subsequent turns
  /save [file]     Save the conversation (default: timestamped file)
  /load <file>     Load a conversation from a file
  /reset           Clear the current conversation history
  /history         Print the full conversation so far
  /quit or /exit   Leave the chat
""".strip()


def print_history(session: ChatSession) -> None:
    if not session.messages:
        print(colorize("(no messages yet)", Color.SYSTEM))
        return
    for msg in session.messages:
        label = "You" if msg["role"] == "user" else "Claude"
        color = Color.USER if msg["role"] == "user" else Color.ASSISTANT
        print(colorize(f"{label}> ", color) + msg["content"])


def default_save_path() -> Path:
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return HISTORY_DIR / f"conversation_{ts}.json"


def save_conversation(session: ChatSession, path: str | None) -> None:
    target = Path(path) if path else default_save_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(session.to_dict(), f, indent=2)
    print(colorize(f"[Saved to {target}]", Color.SYSTEM))


def load_conversation(session: ChatSession, path: str) -> bool:
    p = Path(path)
    if not p.exists():
        print(colorize(f"[File not found: {path}]", Color.ERROR))
        return False
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    session.load_dict(data)
    print(colorize(f"[Loaded {len(session.messages)} messages from {path}]", Color.SYSTEM))
    return True


def handle_command(session: ChatSession, raw: str) -> bool:
    """Returns False if the app should exit."""
    parts = raw.strip().split(maxsplit=1)
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if cmd in ("/quit", "/exit"):
        return False
    elif cmd == "/help":
        print(HELP_TEXT)
    elif cmd == "/reset":
        session.reset()
        print(colorize("[Conversation history cleared]", Color.SYSTEM))
    elif cmd == "/history":
        print_history(session)
    elif cmd == "/system":
        if arg:
            session.system_prompt = arg
            print(colorize(f"[System prompt updated: {arg}]", Color.SYSTEM))
        else:
            print(colorize(f"[Current system prompt: {session.system_prompt}]", Color.SYSTEM))
    elif cmd == "/model":
        if arg:
            session.model = arg
            print(colorize(f"[Model set to {arg}]", Color.SYSTEM))
        else:
            print(colorize(f"[Current model: {session.model}]", Color.SYSTEM))
    elif cmd == "/save":
        save_conversation(session, arg or None)
    elif cmd == "/load":
        if arg:
            load_conversation(session, arg)
        else:
            print(colorize("[Usage: /load <path>]", Color.ERROR))
    else:
        print(colorize(f"[Unknown command: {cmd}. Type /help for options]", Color.ERROR))
    return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI Chat Application (CLI, powered by Claude)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Model name to use")
    parser.add_argument("--system", default=DEFAULT_SYSTEM_PROMPT, help="System prompt")
    parser.add_argument("--max-tokens", type=int, default=2048, help="Max tokens per reply")
    parser.add_argument("--load", metavar="FILE", help="Load a saved conversation on startup")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    session = ChatSession(model=args.model, system_prompt=args.system, max_tokens=args.max_tokens)

    if args.load:
        load_conversation(session, args.load)

    print(colorize("AI Chat Application", Color.SYSTEM))
    print(colorize(f"Model: {session.model} | Type /help for commands, /quit to exit", Color.SYSTEM))
    print()

    while True:
        try:
            user_input = input(colorize("You> ", Color.USER)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            should_continue = handle_command(session, user_input)
            if not should_continue:
                break
            continue

        session.add_user_message(user_input)
        session.stream_reply()

    print(colorize("Goodbye!", Color.SYSTEM))


if __name__ == "__main__":
    main()
