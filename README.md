# WowRouter

WowRouter is an OpenAI-compatible LLM router: one API key routes to models
from many providers, including many free models that need no card. Website:
https://wowrouter.org — docs: https://wowrouter.org/docs — model catalog
(prices and context sizes, no key needed): https://api.wowrouter.org/v1/models

## Setup

1. Get an API key from https://wowrouter.org.
2. In Dify, open **Settings → Model Provider → WowRouter** and enter the key.
   The API base URL defaults to `https://api.wowrouter.org/v1`.
3. Pick one of the predefined models (free models are listed first), or add
   any other WowRouter model ID as a custom model.

## Fallback model

Every predefined model has an optional **Fallback model** parameter. Set it to
a second WowRouter model ID and, if the primary model fails before producing
output, the plugin retries the same request once on the fallback model with
the same API key. This keeps a workflow running when one route is
rate-limited or unavailable.

## Contact

- Website: https://wowrouter.org
- Support: support@wowrouter.org
- Source repository: https://github.com/cryptodeta/wowrouter-dify-plugin
