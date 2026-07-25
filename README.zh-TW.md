# kiro-credit-usage

[EN](README.md) | [繁中](README.zh-TW.md)

> **⚠️ 非官方、逆向工程工具。** 做法是逆向分析 `kiro-cli` 執行檔，找出官方帳號
> 頁面實際呼叫的內部 AWS API operation（`GetUsageLimits`）——這個 operation 並
> 不屬於 AWS 公開文件化的 API。它是唯讀、只查詢你自己的帳號，但隨時可能失效。
> 使用前請詳閱下方完整警語段落。

查詢你的官方 [Kiro](https://kiro.dev) credits 用量——跟
app.kiro.dev/settings/account 頁面上顯示的是同一份數字——透過命令列或 Python
呼叫，不需要開瀏覽器。

Kiro 的 CLI 與 IDE 本身都沒有提供任何方式查詢已用了多少 credits，唯一的方法是
打開瀏覽器登入
[app.kiro.dev/settings/account](https://app.kiro.dev/settings/account)。這個工具
呼叫該頁面背後使用的同一個 AWS 官方 API，並重複使用你已經透過 `kiro-cli login` /
Kiro IDE 建立好的 SSO session——不需要另外登入、不需要開瀏覽器、不需要設定任何
API key。

```
$ kiro-credit-usage
Plan: KIRO PRO
Next reset: 2026-08-01

Credits: 10523.22 / 1000.00 (1052.3%)
  Overage: 9523.22 credits -> est. 380.93 USD
```

## ⚠️ 使用前請先閱讀

這**不是 Kiro 或 AWS 的官方工具**，也**未經任一方背書認可**。做法是逆向分析
`kiro-cli` 執行檔，找出官方帳號頁面實際呼叫的內部 AWS API operation
（`GetUsageLimits`）——這個 operation 並不屬於 AWS 公開文件化的 API。

具體來說這意味著：

- **隨時可能失效。** AWS 可以在不通知的情況下改變回應格式、加嚴格驗證、或直接
  移除這個 operation。
- **唯讀，且只查詢你自己的帳號。** 不會寫入任何檔案，不會印出或傳送你的 token，
  只會跟 AWS 自己的端點溝通（`oidc.<region>.amazonaws.com`、
  `codewhisperer.<region>.amazonaws.com`）。
- **風險自行承擔。** 如果你在企業環境下使用，建議先跟你的 AWS/Kiro 管理員確認，
  再把它用在任何跟帳單相關的關鍵用途上。實際會被收多少費用，永遠以官方
  [app.kiro.dev/settings/account](https://app.kiro.dev/settings/account) 頁面
  為準。

### 支援哪些登入方式？

Kiro 支援五種登入方式：GitHub、Google、AWS Builder ID、AWS IAM Identity
Center、以及外部身份提供者（如 Microsoft Entra ID、Okta）。

**目前只驗證過 AWS IAM Identity Center（企業 SSO）可以正常運作。** 這是作者
唯一能實測的登入方式。其他四種**可能**也能動——尤其 Builder ID 架構上比較接
近——但沒有人驗證過。如果你的本機快取 token 使用不同的 `authMethod`，這個工具
會丟出明確的 `UnsupportedAuthMethodError`，而不是默默失敗或做出錯誤的行為。

如果你用其他登入方式試過，歡迎[開 issue](../../issues) 回報有沒有成功——這是
最快能擴大支援範圍的方式。

## 安裝

```bash
pip install git+https://github.com/deltaguita/kiro-credit-usage.git
```

（刻意不發佈到 PyPI——這個工具的定位是「有需要就 clone 來用」，而不是會出現在
套件搜尋結果裡讓人隨手安裝的東西。）

如果你是從另一個專案依賴這個工具，建議釘住特定版本，而不是永遠追蹤 `master`：

```bash
pip install git+https://github.com/deltaguita/kiro-credit-usage.git@v0.1.0
```

或直接 clone 後本機安裝：

```bash
git clone https://github.com/deltaguita/kiro-credit-usage.git
cd kiro-credit-usage
pip install -e .
```

沒有任何第三方依賴——純 Python 標準庫。

## CLI 用法

```bash
kiro-credit-usage                # 人類可讀的摘要
kiro-credit-usage --json         # GetUsageLimits API 的原始 JSON
python -m kiro_usage       # 沒安裝到 entry point 時的替代方式
```

## Library 用法

```python
from kiro_usage import get_usage

usage = get_usage()

print(usage.subscription_title)      # "KIRO PRO"
print(usage.next_date_reset)         # datetime，方案重置時間

credits = usage.credits              # UsageBreakdown | None
if credits:
    print(credits.current_usage)     # 10523.22
    print(credits.usage_limit)       # 1000.0
    print(credits.percent_used)      # 1052.3
    print(credits.is_over_limit)     # True
    print(credits.overage_charges)   # 估算超額費用（USD）
```

這個工具設計成一個小型的可組合元件——例如可以拿去做桌面小工具、在快用完額度
時發通知的 Telegram/Slack bot、或是定期記錄用量到檔案的排程任務。`get_usage()`
遇到錯誤會丟出型別化的例外（全部繼承自 `KiroUsageError`），而不是直接讓程式
結束，讓你可以依照自己的使用情境決定怎麼處理：

```python
from kiro_usage import get_usage, KiroUsageError, UnsupportedAuthMethodError

try:
    usage = get_usage()
except UnsupportedAuthMethodError:
    print("這個登入方式還沒被驗證可用。")
except KiroUsageError as e:
    print(f"無法取得用量資料：{e}")
```

## 運作原理

1. 讀取 `kiro-cli` / Kiro IDE 登入後已快取在
   `~/.aws/sso/cache/kiro-auth-token.json` 的 AWS IAM Identity Center（IdC）
   SSO token。
2. 透過官方、文件化的 [AWS SSO OIDC `CreateToken`
   API](https://docs.aws.amazon.com/singlesignon/latest/OIDCAPIReference/API_CreateToken.html)
   （`refresh_token` grant）換發新的 access token。
3. 呼叫 `ListAvailableProfiles` 找出你的 CodeWhisperer profile ARN。
4. 呼叫 AWS CodeWhisperer Runtime 服務的 `GetUsageLimits`——也就是 Kiro 帳號
   設定頁面背後使用的同一個內部 API——取得目前用量、方案額度、超額與重置日期。

步驟 3、4 使用的是未文件化的 AWS 內部 operation。步驟 1、2 使用的是官方文件化
的 AWS API。

## 開發

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

測試全部使用 mock，不需要真實的 Kiro/AWS 憑證即可執行。

## Changelog

見 [CHANGELOG.md](CHANGELOG.md)。

## 授權

[MIT](LICENSE)
