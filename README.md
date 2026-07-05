# AI Chat Application

A terminal-based chat app powered by the Anthropic Claude API. Responses stream
in token-by-token, and conversations can be saved and reloaded.

## Features

- 🔄 Streaming responses (tokens appear as they're generated)
- 💾 Save / load conversations as JSON
- ⚙️ Customizable system prompt and model, changeable mid-chat
- 🖥️ Simple slash-command interface

## Setup

1. Clone this repo:
   ```bash
   git clone https://github.com/your-username/ai-chat-app.git
   cd ai-chat-app
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Get an API key from [console.anthropic.com](https://console.anthropic.com)
   and set it as an environment variable:
   ```bash
   export ANTHROPIC_API_KEY="your-key-here"   # macOS/Linux
   set ANTHROPIC_API_KEY=your-key-here        # Windows (cmd)
   $env:ANTHROPIC_API_KEY="your-key-here"     # Windows (PowerShell)
   ```

   > ⚠️ **Never commit your API key or hardcode it in source files.** This
   > project reads it from an environment variable only. See `.env.example`
   > for the expected format.

## Run

```bash
python chat_app.py
```

Optional flags:

```bash
python chat_app.py --model claude-opus-4-8
python chat_app.py --system "You are a terse pirate."
python chat_app.py --max-tokens 4096
python chat_app.py --load conversation_20260101_120000.json
```

## In-chat commands

| Command | Description |
|---|---|
| `/help` | Show available commands |
| `/system <text>` | Change the system prompt |
| `/model <name>` | Switch model mid-conversation |
| `/save [file]` | Save the conversation (JSON) |
| `/load <file>` | Load a saved conversation |
| `/reset` | Clear conversation history |
| `/history` | Print the full conversation |
| `/quit` or `/exit` | Leave the chat |

Saved conversations default to `~/.ai_chat_app/conversations/`.

## Notes

- Set `NO_COLOR=1` to disable ANSI colors in output.
- The app uses the streaming API (`client.messages.stream`) so replies appear
  incrementally rather than all at once.
- Model names must match currently available Claude models — check
  Anthropic's docs if you get a "model not found" error.

## Security

- API keys are read only from the `ANTHROPIC_API_KEY` environment variable —
  never hardcoded.
- `.gitignore` excludes `.env` files and saved conversation JSON (which may
  contain personal chat content) from version control.
- If a key is ever accidentally exposed (e.g. pasted somewhere public),
  revoke it immediately in the [Anthropic Console](https://console.anthropic.com)
  and generate a new one.

## License

MIT — see [LICENSE](LICENSE).
