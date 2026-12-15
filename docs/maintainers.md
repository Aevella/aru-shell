# First release checklist

1. Review repository ownership, author email, project name and MIT attribution. Check registry names again. An absent package page does not reserve a name.
2. After public release approval, create the public repository with main as default branch. Enable private vulnerability reporting. Confirm the Python/Node checks and browser artifact complete on the exact revision.
3. Build from a clean checkout. Run the checks, review the package contents and verify installation outside the source tree. Verify both SDK licenses match the root license. Generate checksums after the final builds.
4. Tag the verified revision v0.3.0. Prepare a GitHub release with [these notes](release.md), the wheel, npm archive, standalone HTML and checksums. Convert relative Markdown links in the release text to repository links. Test downloads anonymously before announcing.
5. Publish to PyPI and npm only after the respective accounts, access and publication are approved. Verify fresh installs before changing the README from source instructions. Keep signing credentials out of the repository and issues.

Suggested description: A local command interface for AI tools, with typed arguments and on-demand help. Python, TypeScript and an offline playground.

Suggested topics: tool-calling, mcp, ai-agents, context-engineering, typescript, python
