# Runtime provider qualification

AIRCE defines structured intelligence input and output in [providers.py](../../airce/providers.py). The governed pipeline validates quotes and values, waits for analyst acceptance, runs deterministic rules and reserves final approval for a separate reviewer. Runtime providers have no AIRCE tools. The standalone release's offline demonstration uses cassettes and a temporary local database. [Implementation and verification](R01.md)

| Runtime | Observed on 7 December 2026 | AIRCE disposition |
| --- | --- | --- |
| OpenAI-compatible HTTP | Mocked chat completions, controlled retries, privacy checks and cost accounting covered in tests. No paid inference ran. | Optional authenticated external HTTPS mode. Budget, owner authorisation and dossier disclosure checks apply. |
| Ollama 0.40.21 | Loopback model listing returned HTTP 200. Actual synthetic requests exercised Qwen 2.5 and Gemma 3. One response had two invalid source IDs and the other attempts timed out or failed validation. | Optional loopback profile, with a working metadata probe. Quality remains unqualified. [Ollama compatibility](https://docs.ollama.com/api/openai-compatibility) · [Local inference evidence](r01-local-smoke.json) |
| llama.cpp 1.1.0-dev, build 12800 | Server executable available. The default loopback address had no listening server during the probe. | Optional loopback profile using the OpenAI-compatible HTTP contract, verified with mocked transport. A real extraction run needs a running server and model. [llama.cpp server contract](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) |
| OpenCode CLI 2.4.1 | Local help confirms model selection and JSON output. The public OpenCode Go catalog listed `deepseek-v4.1-flash`, `gpt-6-luna` and `claude-haiku-5-5`. | AIRCE marks direct harness execution unsupported until isolation and subscription use are qualified. Public catalog visibility does not establish entitlement. An authorised inference-only HTTP endpoint can use the existing adapter when its provider permits the workload. [OpenCode CLI](https://opencode.ai/docs/cli/commands) · [OpenCode permissions](https://opencode.ai/docs/permissions/) · [OpenCode Go usage and endpoints](https://opencode.ai/docs/console/go/) |
| Pi 1.7.0 | Local help confirms JSON and RPC modes, ephemeral sessions and flags to suppress tools, extensions, skills, prompts and context files. | AIRCE marks direct harness execution unsupported. Installed switches are insufficient evidence of independent host filesystem, network and credential isolation. No owner Pi session or account was opened by AIRCE. [Pi CLI integration](https://docs.pi.dev/latest/cli-integration) · [Pi isolation guidance](https://docs.pi.dev/latest/containerization) |
| Cassettes | Two synthetic records exercised the real local HTTP sequence from evidence request to authorised classification. | Default release demonstration path. Replay records zero new model usage and preserves any historical usage separately. |

No coding harness was launched with evidence or an authenticated model. Before any future harness adapter is enabled, verify tool, shell, plugin, MCP, browsing, filesystem and credential isolation under an enforced execution boundary. Use fresh sessions with scoped credentials and a restricted provider destination. OpenCode Go applies workload, quota and session rules. Its public catalog call did not consume model tokens. Confirm that narrative governance extraction is eligible under the intended plan before proposing it for R02. [OpenCode Go usage terms](https://opencode.ai/docs/console/go/)

## Application settings

Configure named, owner-controlled profiles at server startup. For example, with Ollama listening locally and the named model available:

```powershell
$env:AIRCE_PROVIDER = 'fixture'
$env:AIRCE_MODEL_PROFILES = @{
  ollama_dev = @{ mode = 'ollama'; model = 'qwen2.5:1.5b' }
  llama_dev = @{ mode = 'llama.cpp'; model = 'your-loaded-model-id' }
} | ConvertTo-Json -Compress
```

Set `AIRCE_IDENTITIES` with a separate `admin` subject for provider changes. An authenticated actor can read `GET /settings/provider`. An admin selects a predefined profile with `PUT /settings/provider` and body `{"profile":"ollama_dev"}`. The selection is audited. `POST /settings/provider/connection-test` tests the selected model's metadata endpoint and reports the status and whether the model appears in its listing. It never submits dossier evidence or generates a completion. Settings responses omit endpoints and secrets. If a previously selected profile is removed, extraction abstains until an admin selects an available profile.

Optional loopback auth uses `AIRCE_LLM_LOCAL_API_KEY`; hosted auth uses `AIRCE_LLM_API_KEY`. A named external profile pointing at a different endpoint requires a specific environment variable such as `AIRCE_PROVIDER_KEY_EXPERIMENT`, named in its `api_key_env` setting. Keys and URLs are controlled on the server. Selectors can only choose a named profile. An external profile remains subject to all authorisation, data and budget checks.

For an approved subscription endpoint, set `AIRCE_LLM_BILLING_MODE=subscription`. The token-derived value is recorded as `subscription_usage_value`. It represents configured allowance economics and is separate from incremental invoice charges, which remain unknown without billing evidence. Local inference cost remains unknown unless an appropriate pricing basis is configured. The metrics include cost observations by basis. [Recorded qualification](provider-qualification.json)
