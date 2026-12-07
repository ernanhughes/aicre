# Model providers

Runtime providers have no AIRCE tools and receive only the dossier text —
never labels, never reference answers. Modes: `fixture` (deterministic),
`cassette` (recorded replay; a missing cassette reports `cassette_missing`
and never falls back to live), `local`/`ollama`/`llama.cpp` (loopback HTTP),
and `external` (HTTPS only, explicit authorisation, budgets and disclosure
review required). Responses are schema-bound, output-capped and retried at
most as configured; incomplete responses are preserved as diagnostics.

The development baseline used Muse Spark 1.3 via OpenCode Go (21/24
decisive facts, 7 requests, $0.00551 calculated token value). The R02
reference candidate is DeepSeek V4 Pro. No provider is contacted unless a
separately authorised run explicitly enables it.
