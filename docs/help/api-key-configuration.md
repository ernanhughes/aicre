# API key configuration

Keys live in server environment variables only — never in the browser,
never in the repository, never in Docker layers (see `.dockerignore`).
A named external profile needs its own `AIRCE_PROVIDER_KEY_*` variable;
`PUT /settings/provider` only selects among owner-configured profiles,
and `connection-test` reads provider metadata without submitting dossier
evidence or generating a completion.

The 8-step owner procedure is shown in-app under Settings → “Optional
live-model setup”. Paid runs additionally require frozen labels, workload
entitlement and a separate run authorisation (see `evaluation/r02/`).
