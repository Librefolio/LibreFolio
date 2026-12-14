# Security Policy

## Supported versions

Security fixes go into the latest release of LibreFolio. Before reporting a problem, check that it still happens there.

## Reporting a vulnerability

**Please do not open a public issue, discussion or pull request for a security problem.**

Report it privately through GitHub: open the **Security** tab of this repository and choose **Report a vulnerability**,
or go straight to the [private report form](https://github.com/Librefolio/LibreFolio/security/advisories/new). You need
a GitHub account. Only you and the maintainers can read the report.

## What to include

- The LibreFolio version, and how you installed it (Docker image tag, or from the source).
- The steps to reproduce the problem, and what an attacker could gain from it.
- Any configuration that matters: reverse proxy, settings changed from their defaults.

Never include real financial data, passwords, tokens or keys: use invented values, and check logs and screenshots before
attaching them.

## After you report

Every report is looked into as soon as possible. Please give us the time to release a fix before you make the problem
public.

## Dependencies

GitHub's Dependabot alerts watch the dependencies of this repository for known vulnerabilities and malware.
