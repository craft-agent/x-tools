# Reading accounts

A label names one reading account, `default` unless you name another; a call
picks one with its `account` argument, which may be left out while there is
only one. Everything the package keeps lives under the `state_dir`
[setting](settings.md), by default `$XDG_STATE_HOME/x-tools`, else
`~/.local/state/x-tools`, in one directory per role (each mode 700):

```text
<state root>/
  accounts/<label>/   one reading account: its cookie file, reads, lock, X's verdicts
  engine/venv/        the engine, shared by every account
  fxtwitter/          FxTwitter's reads and cooldown
  grants/             grants and their log, unless grants_dir moves them
```

The reading account reads X through
[twscrape](https://github.com/vladkens/twscrape), which needs Python; the
package builds it a venv with [uv](https://docs.astral.sh/uv/) from the
hash-pinned requirements it ships, so uv must be installed. Search needs a
reading account with a verified phone number: X refuses it to other
accounts. Every read of a label is paced: one at a time across
every process sharing the state directory, `read_gap_seconds` apart, and at
most `reads_per_hour` and `reads_per_day`. Past a cap, or while X
rate-limits the account, a call fails as `rate_limited` without contacting X.
A session X refuses is remembered, and nothing reaches X again until the
cookies change.

A label's cookies come from `X_TOOLS_COOKIES_<LABEL>`
(`X_TOOLS_COOKIES_DEFAULT` for `default`) when it is set, else from the
label's cookie file (mode 600), which the login command writes from standard
input. The value is `auth_token=…; ct0=…`, copied from a browser signed in to
x.com as the reading account. Never pass it as an argument. Codex forwards no
variable whose name depends on a label, so use the file there.

## Setting up

These are commands a person runs, never tools. `x-tools-cli` is the package's
command line (`npx -y -p @craftsamo/x-tools@<version> x-tools-cli …`), and
each takes `--state-dir <path>` when the state root is not the default.

```sh
x-tools-cli engine install             # build the engine's venv with uv
x-tools-cli engine status              # is the engine there, on the pinned versions?
x-tools-cli login [--account <label>]  # store the cookies, read from standard input
x-tools-cli remove --account <label>   # delete a reading account's local state
```

`login` asks for the cookie string without echoing it on a terminal, or reads
it piped, checks that both `auth_token` and `ct0` are there and writes the
label's cookie file; it sends nothing to X, so the first read checks the
cookies. With `X_TOOLS_COOKIES_<LABEL>` set it reads nothing and stores
nothing. `remove` asks you to type the label back, or takes `--yes` where
there is no terminal; the variable, if you set one, stays yours to unset.
