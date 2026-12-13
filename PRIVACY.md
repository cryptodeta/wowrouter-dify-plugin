# Privacy

This plugin sends requests only to the WowRouter API endpoint configured in
the model settings (default `https://api.wowrouter.org/v1`).

Each request can include the model name, prompts, conversation messages, tool
definitions and request parameters. The API key is sent as a `Bearer` token in
the `Authorization` header. Responses, token usage and errors go back to Dify.

The plugin does not add persistent storage, analytics or telemetry. WowRouter
controls what happens to the data after it arrives; see https://wowrouter.org
for its terms and privacy policy.
