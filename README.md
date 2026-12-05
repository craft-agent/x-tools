# x-tools

Unofficial X tools for coding agents: read posts and profiles, save post media, never write to X.

> [!WARNING]
> These tools do not use the X API. They read through FxTwitter, a
> third-party service, and through a reading account that calls X's web app
> endpoints, signed in with a browser session's cookies. X's terms forbid
> scraping and its automation rules can end in suspension, read-only use
> included. Sign in with a separate reading account whose loss you accept,
> never your main one. The cookies are the account: whoever holds them is
> signed in as it until X ends the session. Nothing here posts, replies,
> likes, follows or sends.

It runs in OpenCode, Claude Code, Codex, Grok Build, Antigravity, Hermes Agent
and any other MCP host. The tools need [Node.js](https://nodejs.org/) 24 or
later.

## Install

Install from a release, never from the default branch: only a release tag
carries the built `dist/`. In the commands below, `<version>` is a release's
version (`1.2.3`).

OpenCode takes the package in `opencode.json`:

```json
{
  "plugins": [{ "package": "@craftsamo/x-tools@<version>" }],
  "permissions": [{ "action": "x_*", "resource": "*", "effect": "ask" }]
}
```

The other harnesses install it as a plugin:

```sh
# Claude Code
claude plugin marketplace add craft-agent/plugins
claude plugin install x-tools@craft-agent

# Codex
codex plugin marketplace add craft-agent/plugins
codex plugin add x-tools@craft-agent

# Grok Build
grok plugin install craft-agent/x-tools@v<version> --trust

# Antigravity
agy plugin install https://github.com/craft-agent/x-tools/tree/v<version>

# Hermes Agent installs a commit: <sha> is the one the release tag names
gh api repos/craft-agent/x-tools/commits/v<version> --jq .sha
hermes plugins install craft-agent/x-tools --ref <sha>
hermes plugins enable x-tools
```

[`docs/install.md`](docs/install.md) covers OpenCode V1, pinning Claude Code and
Codex to a release, any other MCP host, and what each harness needs to know
after installing.

## Tools and skills

Each toolset comes with a skill that tells an agent how to use its tools.

| Toolset       | Covers                                                                        |
| ------------- | ----------------------------------------------------------------------------- |
| `account`     | what a reading account needs, from local state only                           |
| `posts`       | reading and searching posts, quotes, mentions, conversations and threads      |
| `users`       | an account's profile, user search, followers, following and reposters         |
| `lists`       | a list's latest posts and its members                                         |
| `communities` | a community, its posts and its members                                        |
| `trends`      | what X's Explore lists                                                        |
| `media`       | saving a post's photos, videos and GIFs to the machine                        |
| `grants`      | delegating bounded writes for jobs where no person can answer; off by default |

[`docs/tools.md`](docs/tools.md) lists every tool with what it does and its
write class.

## Sources

Every read tries [FxTwitter's public API](https://docs.fxembed.com/api/introduction)
first, which needs no account, and falls to your reading account only when
FxTwitter is down, is limiting the package, does not offer that read, or the
post or account is protected. A post FxTwitter reports as not found is not
asked again through the reading account. Without a reading account, you can
read whatever FxTwitter answers.

A call can name its source with `source`: `fxtwitter` reads only there,
`account` only through the reading account. Every result says which source
answered it. What a read asks for (a search's words, the handles read)
reaches FxTwitter's operator; the `account_only`
[setting](docs/settings.md) keeps every read on the reading account.

## Reading accounts

A label names one reading account, `default` unless you name another; a call
picks one with its `account` argument, which may be left out while there is
only one. Everything the package keeps lives under the `state_dir`
[setting](docs/settings.md), by default `$XDG_STATE_HOME/x-tools`, else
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

### Setting up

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

## Documentation

| Document                           | What it covers                                                                |
| ---------------------------------- | ----------------------------------------------------------------------------- |
| [Install](docs/install.md)         | every harness's install steps and what to know after installing               |
| [Tools](docs/tools.md)             | every tool, by toolset, with what it does and its write class                 |
| [Settings](docs/settings.md)       | the settings, their flags and variables, and where each harness reads them    |
| [Permissions](docs/permissions.md) | which calls each harness asks about, and grants for writes no one can approve |
| [Development](docs/development.md) | adding a tool, declaring its options, and the repository's layout             |
| [Conventions](docs/conventions.md) | how the tools are named and how they behave                                   |
| [Releasing](RELEASING.md)          | how a release is made                                                         |
| [Contributing](CONTRIBUTING.md)    | how to propose a change and get it merged                                     |

## License

[AGPL-3.0 with Commons Clause](LICENSE)
