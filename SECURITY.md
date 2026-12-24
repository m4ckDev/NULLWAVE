# Security and privacy

NULLWAVE binds its HTTP server to 127.0.0.1. Keep it local; do not publish or forward its port onto a shared network. The dashboard is designed for a trusted single-user workstation, not a multi-user production service.

- Only aggregate adapter counters and limited device-health information are displayed.
- The serial parser accepts an allowlist of recognized fields and discards arbitrary serial text.
- Device controls are restricted to connection management, information requests, telemetry pause/resume, and a stop request.
- Optional health queries address one manually confirmed private IPv4 endpoint and do not perform subnet discovery.
- The card-reader check does not list or read files.
- Keep personal identifiers, credentials, raw captures, and device configuration out of public commits and issue reports.
- Use owned or explicitly authorized lab infrastructure. Keep test networks separate from sensitive environments.

Report suspected security issues using a sanitized description of the affected code and behavior. Do not include secrets, private network identifiers, or unrelated personal data in public issues.
