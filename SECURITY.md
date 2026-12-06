# Security

- Operate initially with synthetic data on loopback. Protect the operator key and the database directory. A temporary key is printed to the local terminal only when `--demo` is used without a key.
- The dashboard and operator actions require a header bearer key. The browser holds the key only in memory. Loopback host checks, origin validation for browser mutations, JSON-only request bodies, byte and time limits, text-only rendering, and security headers limit demo exposure.
- Protect exports and backups as private records. Use distinct credentials per copy. Rotate the key by restarting with a new value. Review actions and retention before handling real data.
- Never commit secrets or deploy using workshop or customer credentials. The local scanner detects selected recognizable key formats and accidental state files. Run `python3 tests/scan.py` before committing.
- For a public deployment, replace the development HTTP server with a reviewed production boundary, TLS, per-user identity where appropriate, and deployment-specific monitoring and rate limits. The current loopback design is intended for single-operator demos.

The assistant uses deterministic routing. Browser audio depends on local recognition and synthesis support. Live AI, telephony, call transfer, speech accuracy and latency need a separate implementation and validation.

Send a private report to the repository owner for suspected sensitive-data exposure or vulnerabilities.
