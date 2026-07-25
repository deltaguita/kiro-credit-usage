# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-07-25

### Added

- Initial release.
- `get_usage()` library function and `kiro-credit-usage` CLI to fetch Kiro
  credit usage (subscription plan, current usage, limit, overage, next reset
  date) by reusing the local AWS IAM Identity Center (IdC) SSO session created
  by `kiro-cli login` / the Kiro IDE.
- Read-only: never writes to `~/.aws/sso/cache/` or any other file, never
  prints or transmits tokens.
- Zero third-party dependencies (Python standard library only).
- Typed exceptions (`NotLoggedInError`, `UnsupportedAuthMethodError`,
  `TokenRefreshError`, `ProfileResolutionError`, `UsageQueryError`), all
  subclasses of `KiroUsageError`.
- Only verified against AWS IAM Identity Center login. GitHub, Google, AWS
  Builder ID, and external identity provider logins are untested — see
  README.

[0.1.0]: https://github.com/deltaguita/kiro-credit-usage/releases/tag/v0.1.0
