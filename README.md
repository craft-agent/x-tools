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

## Documentation

| Document                             | What it covers                                                                |
| ------------------------------------ | ----------------------------------------------------------------------------- |
| [Install](docs/install.md)           | every harness's install steps and what to know after installing               |
| [Tools](docs/tools.md)               | every tool, by toolset, with what it does and its write class                 |
| [Settings](docs/settings.md)         | the settings, their flags and variables, and where each harness reads them    |
| [Permissions](docs/permissions.md)   | which calls each harness asks about, and grants for writes no one can approve |
| [Sources](docs/sources.md)           | how reads try FxTwitter first and fall to the reading account                 |
| [Reading accounts](docs/accounts.md) | reading account labels, where state is kept, and the setup commands           |
| [Development](docs/development.md)   | adding a tool, declaring its options, and the repository's layout             |
| [Conventions](docs/conventions.md)   | how the tools are named and how they behave                                   |
| [Releasing](RELEASING.md)            | how a release is made                                                         |
| [Contributing](CONTRIBUTING.md)      | how to propose a change and get it merged                                     |

## License

[AGPL-3.0 with Commons Clause](LICENSE)
