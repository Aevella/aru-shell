# Security

Please report security issues privately through GitHub's **Security → Report a vulnerability** if available. If the repository has no private channel yet, open an issue asking the maintainer to arrange one without including sensitive details. Never post credentials, real tool results or private schemas.

Include the affected version and runtime, impact, and a minimal synthetic example in the private report. The latest release is the active maintenance target.

Use trusted catalog definitions. Treat model arguments as untrusted. Recheck the current user, service identity, resource and permission before dispatch. The parser cannot approve actions. Never pass a model command to a shell.
