# kiro-credit-usage

[EN](README.md) | [繁中](README.zh-TW.md)

> **⚠️ Unofficial tool, undocumented API.** This calls an internal AWS API
> operation (`GetUsageLimits`) that isn't part of AWS's public, documented
> API surface — it's the same one the official Kiro account page uses
> internally. It works today, but AWS could change or remove it at any time
> without notice. It's read-only and only queries your own account. See the
> full caveats section below before relying on it.

Check your official [Kiro](https://kiro.dev) credit usage — the same number
shown at app.kiro.dev/settings/account — from the command line or from
Python, without opening a browser.

Kiro's CLI and IDE don't expose any built-in way to check how many credits
you've used. The only way is to open
[app.kiro.dev/settings/account](https://app.kiro.dev/settings/account) in a
browser. This tool calls the same backend AWS API that page uses, reusing the
SSO session you already have from `kiro-cli login` / the Kiro IDE — no
separate login, no browser, no API key setup.

```
$ kiro-credit-usage
Plan: KIRO PRO
Next reset: 2026-08-01

Credits: 10523.22 / 1000.00 (1052.3%)
  Overage: 9523.22 credits -> est. 380.93 USD
```

## ⚠️ Please read before using

This is **not an official Kiro or AWS tool**, and it is **not endorsed by
either**. It calls an internal AWS API operation (`GetUsageLimits`) that the
official account page uses — that operation is not part of AWS's public,
documented API surface.

Concretely, that means:

- **It may break at any time.** AWS can change the response shape, add
  stricter validation, or remove the operation entirely without notice.
- **It's read-only and only queries your own account.** It never writes to
  any file, never prints or transmits your tokens, and only talks to AWS's
  own endpoints (`oidc.<region>.amazonaws.com`,
  `codewhisperer.<region>.amazonaws.com`).
- **Use at your own risk.** If you're in an enterprise environment, check
  with your AWS/Kiro admin before relying on this for anything
  billing-critical. Always treat the official
  [app.kiro.dev/settings/account](https://app.kiro.dev/settings/account) page
  as the source of truth for what you'll actually be billed.

### SSO region and service region

The region in the cached Kiro SSO token is the **SSO/OIDC region**. It is used
only to refresh the token, for example `oidc.eu-west-1.amazonaws.com`. The
CodeWhisperer Runtime API uses a separate **service region**, which defaults to
`us-east-1` in this project. Do not edit the cached token's `region` field to
change the service endpoint.

The CLI uses the correct split by default:

```bash
kiro-credit-usage --json
```

If the service endpoint ever needs to be overridden, use `--service-region`;
this does not affect the SSO region:

```bash
kiro-credit-usage --service-region us-east-1 --json
```

### SSO region and service region

The region in the cached Kiro SSO token is the **SSO/OIDC region**. It is used
only to refresh the token, for example `oidc.eu-west-1.amazonaws.com`. The
CodeWhisperer Runtime API uses a separate **service region**, which defaults to
`us-east-1` in this project. Do not edit the cached token's `region` field to
change the service endpoint.

The CLI uses the correct split by default:

```bash
kiro-credit-usage --json
```

If the service endpoint ever needs to be overridden, use `--service-region`;
this does not affect the SSO region:

```bash
kiro-credit-usage --service-region us-east-1 --json
```
### Which login methods are supported?

Kiro supports five login methods: GitHub, Google, AWS Builder ID, AWS IAM
Identity Center, and external identity providers (Microsoft Entra ID, Okta,
etc.).

**Only AWS IAM Identity Center (Enterprise SSO) has been verified to work.**
That's the only login method the author has access to test with. The other
four *might* work — Builder ID in particular is architecturally similar — but
nobody has confirmed it. If your cached token uses a different `authMethod`,
this tool will raise a clear `UnsupportedAuthMethodError` instead of silently
failing or doing something wrong.

If you've tried this with another login method, please [open an
issue](../../issues) and report whether it worked — that's the fastest way to
expand support.

## Install

```bash
pip install git+https://github.com/deltaguita/kiro-credit-usage.git
```

To pin a specific version instead of tracking `master` (recommended if you're
depending on this from another project):

```bash
pip install git+https://github.com/deltaguita/kiro-credit-usage.git@v0.1.0
```

Or just clone and install locally:

```bash
git clone https://github.com/deltaguita/kiro-credit-usage.git
cd kiro-credit-usage
pip install -e .
```

No third-party dependencies — pure Python standard library.

## CLI usage

```bash
kiro-credit-usage                # human-readable summary
kiro-credit-usage --json         # raw JSON from the GetUsageLimits API
python -m kiro_usage       # same thing, if you didn't install the entry point
```

## Library usage

```python
from kiro_usage import get_usage

usage = get_usage()

print(usage.subscription_title)      # "KIRO PRO"
print(usage.next_date_reset)         # datetime, when the plan resets

credits = usage.credits              # UsageBreakdown | None
if credits:
    print(credits.current_usage)     # 10523.22
    print(credits.usage_limit)       # 1000.0
    print(credits.percent_used)      # 1052.3
    print(credits.is_over_limit)     # True
    print(credits.overage_charges)   # estimated USD
```

This is meant to be usable as a small building block — e.g. for a desktop
widget, a Telegram/Slack bot that pings you when you're close to your limit,
or a cron job that logs usage to a file. `get_usage()` raises typed exceptions
(all subclasses of `KiroUsageError`) instead of exiting the process, so you
can handle failures however fits your use case:

```python
from kiro_usage import get_usage, KiroUsageError, UnsupportedAuthMethodError

try:
    usage = get_usage()
except UnsupportedAuthMethodError:
    print("This login method isn't verified to work yet.")
except KiroUsageError as e:
    print(f"Couldn't fetch usage: {e}")
```

## How it works

1. Reads the AWS IAM Identity Center (IdC) SSO token that `kiro-cli` / the
   Kiro IDE already cached at `~/.aws/sso/cache/kiro-auth-token.json` after
   you logged in.
2. Exchanges it for a fresh access token via the official, documented [AWS SSO
   OIDC `CreateToken`
   API](https://docs.aws.amazon.com/singlesignon/latest/OIDCAPIReference/API_CreateToken.html)
   (`refresh_token` grant).
3. Calls `ListAvailableProfiles` to discover your CodeWhisperer profile ARN.
4. Calls `GetUsageLimits` on the AWS CodeWhisperer Runtime service — the same
   internal API the Kiro account settings page uses — to get current usage,
   plan limits, overage, and reset date.

Steps 3 and 4 use an internal, undocumented AWS operation. Steps 1 and 2 use
official, documented AWS APIs.

## Development

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

Tests are fully mocked — no real Kiro/AWS credentials are needed to run them.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
