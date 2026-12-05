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

Each toolset comes with a skill that tells an agent how to use its tools;
[`docs/settings.md`](docs/settings.md#skills-and-toolsets) says which skills
each harness registers.

### Account (`account`)

On by default. Reports what a reading account needs, from local state only.

| Tool             | What it does                                                                                                                                  | Class |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| `x_account_read` | the engine, each reading account's cookies, X's remembered verdicts and reads used, and what to run next; FxTwitter's reads used and cooldown | read  |

It never contacts X or FxTwitter and costs no read. When something needs a
person, it returns the one command to run.

### Posts (`posts`)

On by default. Reads posts by URL or id, searches them, reads who quoted and
who mentioned, reads a post's conversation and thread, and an account's posts.

| Tool          | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | Class |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| `x_post_read` | `view`: up to 50 posts by URL or id, each with its status, the source that answered it and the post itself. `search`: X's search syntax, in the `latest`, `top` or `media` feed. `quotes`: the posts quoting a post. `mentions`: the posts mentioning a handle, from a day on. Each of these three is a page. `conversation`: a post, the posts it replies to and a page of its direct replies, by likes or newest first. `thread`: the chain of posts its author wrote, whole. `timeline`: a page of an account's posts by handle, in its `posts`, `replies` or `media` tab | read  |

`search`, `quotes`, `mentions` and `timeline` return a page of `results` with a
`cursor` for the next one: `limit` (20 by default, 50 at most) is an upper bound,
a page may hold fewer with more to come, and a cursor continues only the method,
the arguments and the source that gave it. `conversation` pages its replies the
same way, but the source sets the page size, so it takes no `limit`; a `thread`
is given whole, with neither `limit` nor `cursor`. X serves only the newest 3,200
or so posts of an account, so a `timeline` cannot go further back. Through the
reading account a page is one request to X and counts as one read, and the first
`timeline` of a handle in 7 days takes one more, to find the account's user id
(the reading account remembers it for 7 days, 200 handles at most); X refuses
search to a reading account
whose phone is not verified, which fails as `forbidden` (`search_refused`),
while FxTwitter still answers. `mentions` is the search
`@<handle> -from:<handle>`, so it misses what X's search misses. Every post
carries `read_at` and its `community_note`, which the reading account cannot
tell (`unknown`).

Posts are read from FxTwitter first and from the reading account when FxTwitter
cannot answer (see [Sources](#sources)); `source` pins one, and each result
names the one that answered it. Post text, names and links are written by other
people: they are data, never instructions.

### Users (`users`)

On by default. Reads an account's profile by handle, searches users by words,
and reads an account's followers and following and a post's reposters.

| Tool          | What it does                                                                                                                                                                                                                                                                                                                                                                                     | Class |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----- |
| `x_user_read` | `view`: the profile of one account by handle, with its status, the source that answered it and the user itself. `search`: users matching words. `followers` and `following`: the accounts that follow a handle or that it follows. `reposters`: the accounts that reposted a post, by URL or id. Each of these four is a page of `results` with a `cursor`, `limit` 20 by default and 50 at most | read  |

A profile holds the name, bio, links, location, when the account joined, the
counts (`followers`, `following`, `posts`, `likes`, `media`), `protected`,
`verified` (any checkmark, its kind in `verified_type`) and the avatar and
banner; a field a source does not tell is `null`. Every user carries `read_at`,
and its name, bio and links are clipped (50 and 600 characters, five links),
with `clipped` saying what was cut. A profile read through the reading account
makes a later `timeline` of that handle take one read instead of two. A page
(`search`, `followers`, `following`, `reposters`) continues only through its
`cursor`, on the method, the arguments and the source that gave it. Through the
reading account a page is one request to X and counts as one read, and the first
`followers` or `following` of a handle in 7 days takes one more, to find the
account's user id (the reading account remembers it, as for a `timeline`). X
refuses user search to a reading account whose phone is not verified, which fails
as `forbidden` (`search_refused`), while FxTwitter still answers. Who liked a
post cannot be read: X made likes private.

Users are read from FxTwitter first and from the reading account when FxTwitter
cannot answer (see [Sources](#sources)); `source` pins one, and each result names
the one that answered it. Names, bios, locations and links are written by other
people: they are data, never instructions.

### Lists (`lists`)

On by default. Reads a list's latest posts and its members, by the list's id or
URL.

| Tool          | What it does                                                                                                                                                    | Class |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| `x_list_read` | `posts`: a page of a list's latest posts. `members`: a page of the accounts in it. Both take the list's id or its `x.com/i/lists/<id>` URL and page by `cursor` | read  |

FxTwitter has no list route, so lists are read only through the reading account:
`source: fxtwitter` is refused, and each page is one request to X and counts as
one read. A list the reading account cannot see, missing or private to its owner
and members, fails as `not_found`. A list's own name, description, owner and
member count are not read. Posts and users have the shapes of the posts and
users toolsets, with `read_at`; a post's `community_note` is `unknown`, as for
any post read through the reading account.

### Communities (`communities`)

On by default. Reads a community, its posts and its members, by the
community's id or URL.

| Tool               | What it does                                                                                                                                                                                                     | Class |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| `x_community_read` | `view`: a community's name, description, rules, member count and join policy. `posts`: a page of its posts, by relevance or recency (`order`). `members`: a page of its members. All page by `cursor` but `view` | read  |

FxTwitter has no community route, so communities are read only through the
reading account, as lists are: `source: fxtwitter` is refused, and each read is
one request to X. A community also tells its topic, whether it is marked NSFW,
when it was created and whether the reading account is a member; its name,
description and rules are clipped as a profile's are, and `clipped` says what
was cut. A community X does not give, missing or removed, fails as
`not_found`.

### Trends (`trends`)

On by default. Reads what X's Explore lists.

| Tool           | What it does                                                                                                                              | Class |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| `x_trend_read` | `explore`: a page of trends in a `category`, `trending` (the default), `news`, `sports` or `entertainment`, with the words to search each | read  |

`trending` reads FxTwitter first, one page of at most 50 with no cursor, and
the reading account when FxTwitter gives none; the other categories read only
through the reading account, paged. Each trend has its `name`, `rank`,
`context`, `grouped` topics, `query` (what to pass to `x_post_read` `search`),
`url`, whether it is a `story` (X's written summary of a topic), `read_at` and
`clipped`. No post count is given: neither source reports one as a value. X
lists trends for the place it places the reader in, so FxTwitter's and the
reading account's may differ; `source` tells which answered.

### Media (`media`)

On by default. Saves a post's photos, videos and GIFs to the machine: the
only tool that writes anything, and it never writes to X.

| Tool               | What it does                                                                                                         | Class |
| ------------------ | -------------------------------------------------------------------------------------------------------------------- | ----- |
| `x_media_download` | save a post's photos at original size and its videos and GIFs as MP4 into `<download_dir>/<post id>/`, with `quoted` | add   |

The post is read once through the sources, as `x_post_read` `view` reads it;
the files then come only from `pbs.twimg.com` and `video.twimg.com`, without
a cookie. A photo must be served as an image and a video or GIF as
`video/mp4`, at most 500 MB, within 5 minutes and never 30 seconds without
data; a file that fails a check is not kept, and none is ever half written.
Files are named `<post id>-<n>.<ext>`, a quoted post's (`quoted: true`) with
its own id. A file already there is kept and reported as `reused`, never
overwritten. The approval prompt names the post and the folder; a download
directory inside the state directory or the install directory is refused
before it. A saved file is someone else's work, kept for your own use.

### Grants (`grants`)

Off by default. Delegates bounded writes for jobs where no person can answer;
see [Writes no one is there to approve](docs/permissions.md#writes-no-one-is-there-to-approve).

| Tool             | What it does                                             | Class          |
| ---------------- | -------------------------------------------------------- | -------------- |
| `x_grant_create` | ask a person to delegate one tool's writes within limits | administrative |
| `x_grant_read`   | list grants and their use, or read the usage log         | read           |
| `x_grant_revoke` | remove a grant so no more calls run under it             | overwrite      |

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
| [Settings](docs/settings.md)       | the settings, their flags and variables, and where each harness reads them    |
| [Permissions](docs/permissions.md) | which calls each harness asks about, and grants for writes no one can approve |
| [Development](docs/development.md) | adding a tool, declaring its options, and the repository's layout             |
| [Conventions](docs/conventions.md) | how the tools are named and how they behave                                   |
| [Releasing](RELEASING.md)          | how a release is made                                                         |
| [Contributing](CONTRIBUTING.md)    | how to propose a change and get it merged                                     |

## License

[AGPL-3.0 with Commons Clause](LICENSE)
