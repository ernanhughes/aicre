# Failure diagnosis and recovery

The Operations page hosts a failure laboratory: ten scenarios (provider
outage, malformed responses, invented references, output exhaustion,
budget exhaustion, contradictory evidence, snapshot tampering,
unauthorised approval, concurrent reviews, database loss) each mapped to
the expected safe response and the existing test or artifact that proves
it. Demonstrations are recorded history or isolated fixtures — never fault
injection into live data, never a paid call.

Recovery is transactional: failed runs keep full attempt detail, replay
re-derives classifications from stored facts, and the audit chain verifies
before any approval or replay is permitted.
