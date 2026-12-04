# OpenRouter smoke test

Manual procedure to confirm the configured `OPENROUTER_API_KEY` can reach OpenRouter
using the `openai/gpt-oss-120b` model. Automated tests never make this call; they
mock the HTTP boundary in `backend/tests/test_openrouter.py`.

Run from `backend/`, with `OPENROUTER_API_KEY` set in the root `.env`:

```sh
uv run --env-file ../.env python -c "
import asyncio
from app.openrouter import complete

print(asyncio.run(complete([{'role': 'user', 'content': 'What is 2+2? Reply with only the number.'}])))
"
```

A successful run prints the model's reply (e.g. `4`). The command never prints or
logs the API key. If `OPENROUTER_API_KEY` is missing, `complete()` raises
`OpenRouterError` before making a network call.
