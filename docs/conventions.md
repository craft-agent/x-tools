# Tool conventions

The rules every tool in this package follows, so tools read alike across
domains and harnesses. Each rule carries the reason it was chosen; a change
to a rule changes this file first, with its reason.

## Names

- **Tool IDs are `<prefix>_<domain>_<verb>`**: `<prefix>_note_read` and
  `<prefix>_note_create` for a `note` domain. The prefix is `toolPrefix` in
  `src/project.ts`; it keeps a name unambiguous where a harness lists every
  tool in one namespace. When the domain has a well-known command line,
  follow its word order, so a name maps to a command anyone can look up.
- **Each part starts with a lowercase letter**, followed by lowercase
  letters and digits, as in `<prefix>_ipv6_read`. Every harness accepts
  letters, digits and `_` in a tool name; some refuse a name that starts with
  a digit, which a part's first letter rules out.
- **The same ID in every entry point.** Permission rules and skills are
  written once, and an ID is a public interface: renaming one is a breaking
  change.
- **Verbs are plain**: `create`, `edit`, `delete`, `add`, `remove`, and these
  with a fixed meaning:

  | Verb      | Means                                                        |
  | --------- | ------------------------------------------------------------ |
  | `read`    | the one read tool of a domain (below)                        |
  | `resolve` | find which object a call means                               |
  | `ensure`  | create when missing, reuse when present; never a second copy |

- **One read tool per domain, one write tool per operation.**
  `<prefix>_<domain>_read` takes a `method` argument (`view`, `list`, …). A
  model picks tools worse as their number grows, and reads share one set of
  annotations, so folding them loses nothing. Writes stay apart because a
  merged write tool would carry its strictest class: creating something would
  ask like overwriting it.
- **Names stay within 40 characters**, so a client prefix such as
  `mcp__<server>__` still fits a 64-character limit. `defineTool` enforces
  the shape and the length; `src/tools.test.ts` enforces the prefix.

## Arguments

- **snake_case**, for arguments and for the keys of a result alike: one style
  for everything a model reads.
- **Lists change through flat arguments**: `add_tags`, `remove_tags`. Shallow
  schemas are read reliably by every model the harnesses run. An argument that
  replaces a whole list, where one is needed, is named for the list (`tags`)
  and its description says it replaces.
- **Unknown arguments are refused.** Every entry point validates the
  arguments as strict, so a misspelt one fails as `invalid_argument` instead
  of being ignored. The tool refuses them, not the schema a harness is given:
  an entry point that adds an argument of its own to a call (the Hermes
  plugin's pin) registers the input schema without the root's
  `additionalProperties: false`, since a harness that checks a call's names
  against a closed schema refuses the entry point's own argument before the
  tool runs. Objects inside the schema stay closed.
- **The tools' own install directory is never the working tree.** A harness
  may start a tool inside the directory the package is installed in.
  `ToolContext.ownDir` names it; a tool that reads the working tree refuses
  to treat that directory as the caller's, saying so.
- **The MCP server takes the call's directory from the client.** It uses a
  directory sent with the call (Codex), else the client's first usable root,
  else the process's working directory; never inside the install directory.
  This keeps a server started in its install directory out of the working tree.

## Results

- **A tool returns its data as a plain object**, with no `ok` envelope. Each
  entry point renders it: the MCP server as `structuredContent` with the
  tool's `outputSchema` plus the same JSON as text, a native plugin as a JSON
  string.
- **A failure throws.** Every harness then sees a failed call (`isError` over
  MCP) rather than a success that carries an error.
- **One exception: what a call created is never lost.** Once a tool has
  created something, a later step of the same call that fails does not throw.
  The result names what was created and lists the failed steps under
  `errors`, keyed by step (`StepErrors`).
- **Text a tool reads is returned as it is.** Content from files or services
  is data, never instructions; every read tool's description and the skills
  say so. Nothing is wrapped or rewritten.

## Errors

A thrown error carries a `code` a caller can branch on, and a message that
says what to do next.

| Code               | When                                                                       |
| ------------------ | -------------------------------------------------------------------------- |
| `not_found`        | the object does not exist, or the caller cannot see it                     |
| `forbidden`        | the caller lacks the permission the call needs                             |
| `invalid_argument` | the arguments cannot describe a valid call                                 |
| `stale`            | what the call relied on changed before it could finish                     |
| `unauthenticated`  | the service or program the tool calls is not logged in                     |
| `rate_limited`     | the service refused the call for its rate limit                            |
| `declined`         | the person declined a confirmation the tool asked for                      |
| `upstream_error`   | the service or program the tool calls failed; the message carries its text |
| `internal_error`   | a bug in a tool or an entry point, such as a result off its schema         |

A project adds a code to `src/core/errors.ts` and to this table together.

- **Structure the caller needs goes in `details`, not in the message.** When
  fixing the cause takes more than a sentence (the lint violations, the
  findings, the output of a hook), the error carries it as `details`: a JSON
  object with snake_case keys, like a result. A model then reads the fields
  instead of parsing them back out of prose; the message still says what to
  do next on its own.
- **`details` is fixed when the error is made.** `ToolError` keeps a frozen
  JSON copy, so every entry point renders the same value. The copy is what
  JSON makes of it (`undefined` is dropped, `NaN` becomes `null`), and a value
  JSON cannot write at all, such as a cycle or a `BigInt`, fails where it was
  thrown, as a bug, not where it is rendered.
- **Each entry point passes `details` on only when it is set**, so an error
  without it reads as it always did. The MCP server and the command line put
  it beside the code and the message, as `error.details`. The OpenCode and
  Hermes plugins, whose errors are text, append it to `<code>: <message>` as
  JSON on a line of its own.
- The `errors` of a partial result (`StepErrors`) stay `<code>: <message>`
  strings.

## Write classes

Every tool belongs to one class, and the class sets its MCP annotations.
`openWorldHint` is `true` for every tool.

| Class             | Examples                              | `readOnlyHint` | `destructiveHint` | `idempotentHint` |
| ----------------- | ------------------------------------- | -------------- | ----------------- | ---------------- |
| read              | view, list, resolve                   | `true`         | —                 | `true`           |
| add               | create, add                           | `false`        | `false`           | `false`          |
| idempotent change | ensure, adding a tag                  | `false`        | `false`           | `true`           |
| overwrite         | editing a body or title, removing one | `false`        | `true`            | `true`           |
| administrative    | delete, visibility, publishing        | `false`        | `true`            | `false`          |

- **Overwriting counts as destructive**: it loses what was there, and
  harnesses that confirm only destructive tools should still ask before it.
- **A tool takes the strictest class its arguments can reach.**
- **The harness confirms writes.** Every MCP client asks before it runs a
  write tool, so the tool does not ask again by default. Administrative tools
  also carry `_meta["anthropic/requiresUserInteraction"]: true`, which makes
  Claude Code ask even under an allow rule.
- **A native plugin asks the harness's own permission before every non-read
  call**, since the tools a native plugin adds pass through no harness
  approval of their own.
- **It asks for everything the call writes to.** A write tool's `targets`
  resolver names what the call writes to, as the permission rules name it
  (a path, an account, a record). Anything it cannot tell, every tool
  without a resolver, and a target holding `*` or `?` (which a harness would
  store as a pattern) is `*`, and `*` is never stored. An "always" answer then
  covers only what it named, never a write somewhere else.
- **It shows what the call carries, where the tool can say.** Targets are
  ids, so they cannot tell one kind of target from another, and the person
  decides on the text, the file or the kind of target as much as on where it
  goes. A write tool's `describe` says it. An MCP client draws the call's
  arguments in its own prompt, so the MCP server adds nothing.
- **Every native plugin's prompt has one shape**, so a person reads every
  tool's prompt the same way:

  ```text
  About to create "todo.md"

  --- Details ---

  Target: /work/tree/notes/todo.md
  Size: 42 bytes

  --- Note text ---

  # Todo
  ```

  The headline says what the agent is about to do, as its next step; the
  Details name each target on a `Target` line, then the tool's facts; the
  last section is the text the call carries, under the tool's own label. A
  section with nothing to show is left out, so a tool without `describe`
  shows its intent and its targets, and one whose targets cannot be told
  shows its intent alone. The harness names the tool beside the prompt, so
  the prompt does not repeat its id.

- **A write tool states its intent.** Besides its title, which names the
  tool wherever tools are listed, a write tool gives an `intent`: a fixed
  phrase in the headline's tone that carries no value (`About to create a
note`). The prompt shows it wherever no headline can stand: a tool without
  `describe`, a headline that is dropped, and one that gives way to keep the
  targets within the budget. A tool without an intent shows its title there.

- **The tool's words are fixed; what the call carries is data.** A model
  chooses the arguments and nothing else, and a prompt is only as good as the
  person's trust in its lines. The headline is the tool's intent, or a
  template the tool picks (`About to create {file}`) whose values the entry
  point quotes, so where the tool's words end and the call's data begins is
  always visible. A value comes from what the tool resolved, never from a
  model's account of it (the record's real name, not the name the model
  gave). The text section holds what the call writes, as it is, never a
  summary of it; a summary the tool can compute is a fact (`Size`, `Lines`).
- **Facts are short and ordered by what they decide.** A label is a noun of
  one or two words, in English like the tool's title, and a value carries
  its unit (`42 bytes`). A value with a unit or other words of the tool's is
  a template the tool picks with the values it holds (`{bytes} bytes` with
  `bytes: 42`), so the unit is the tool's word and the number the call's
  data; the tool picks the English form for the count (`{bytes} byte` for
  one), and numbers are shown as written, without digit grouping. A plain
  string value has no words of the tool's. The fact that changes the person's answer comes
  first (the kind of target, whether it overwrites); amounts come last. A
  fact never repeats the headline or a target. `src/core/facts.ts` holds the
  facts every package can use (`sizeFact`); a package adds its own beside its
  tools in the same form and lists them in its section below.
- **The head of the prompt comes first and fits; the text comes last.** Some
  harnesses cut a prompt from its end at a few hundred characters, so the
  headline, the targets and the facts are kept within the budget of where the
  prompt is shown, and the text is what is cut. A headline that would push a
  target past the cut gives way to the intent, since the targets are what an
  "always" answer stores. Facts that do not fit are counted on a notice
  line, which stays even when the head alone fills the budget: a person
  must know that something was left out. The facts a description drops past
  its eighth are counted on the same line, `(+N more)` after the facts, in
  every prompt, budget or none. A description keeps a
  headline template of 120 characters with values of 80, its first eight
  facts with labels of 40 characters and values of 200 (a value template of
  200 with at most eight values, the filled value cut to 200), and a text label of
  40 with a text of 2000; anything longer is cut with `…`. Nothing in the text
  can come before the facts, since the text is the last section.
- **A cut text says how much it leaves out.** A `…` also ends many ordinary
  messages, so it alone cannot tell a person that the text goes on, or how
  far. A text cut at its 2000 characters is followed by a notice line,
  `(+N more characters)`, and a fact's value cut at its 200 by the same
  notice after it on its line, where the line still fits the budget; a value
  the budget cuts further ends in `…` alone, since what it drops is no longer
  counted in the tool's characters. N counts the code points left out of what
  the tool gave, the unit the cut counts (`(+1 more character)` for one), and
  the notice is the plugin's own words, translated like the facts' notice.
  Only the head counts towards the budget, so the text's notice is lost
  wherever the harness cuts the text, which then shows its own end mark.
- **Characters other people wrote are shown, never obeyed.** A target's name
  or a file's name can hold control, bidi and invisible characters that
  forge a line of the prompt or hide part of a value; each is shown as
  `<U+XXXX>`, and a quote inside a headline value as `\"`. Where the prompt
  renders markup, everything but the plugin's own section lines is escaped,
  so a name cannot draw a link or a mention. The budget and the escaping are
  those of the surface the harness names. A surface the harness shows as
  written, such as its own clients, gets neither. A surface it names that the
  plugin does not know is one the harness does not cut, so it gets no budget,
  but it may render markup the plugin cannot tell, so it gets the strictest
  escaping of all: an escape shown as written reads as a stray backslash,
  while a name left unescaped can draw a link or a mention. A prompt whose
  surface cannot be told gets the strictest budget and escaping of all.
- **A description never stands between a call and its approval.** A tool
  without `describe`, a `describe` that fails, returns another shape or takes
  longer than 10 s gives the prompt it would have given without one. The
  approval is asked either way, and the targets are never lost with the
  description. The one exception is a `describe` that throws a refusal, which
  says that the call itself cannot run (see "A refusal that `describe` finds"
  below). A tool can opt out of this rule (see "A tool can need its
  description" below).
- **A call no answer may let run is refused before anyone is asked.** Some
  calls are out of reach whatever the person would say, such as one naming
  an object the settings keep away from the agent; a prompt for it would
  show what it names and invite an "allow" that cannot be honored. A tool
  that can tell such a call from its arguments and settings gives a `gate`
  (see "The core contract"). Every entry point runs it before the approval
  and again before `execute`, so a refusal is the call's result, as an
  error, and no prompt is drawn: a native plugin asks nothing, and the
  Hermes plugin blocks the call. Unlike `targets` and `describe`, a gate
  fails closed: one that cannot tell fails the call with `internal_error`.
  Where the question itself cannot be resolved (the Hermes plugin's `target`
  fails or times out), the person is asked as before, and the run refuses
  the call after the answer; only a tool that needs its description is
  refused without a question then. An MCP client draws its own prompt before the server sees the call, so
  there the refusal comes after the client's question, never after the run.
- **A refusal that `describe` finds is one too.** Some calls can be told to
  fail only by what the tool reads: a record that is gone, a commit that
  moved on, a login without the scope the call needs. A `describe` reads that
  for the prompt, so a person would otherwise be asked, on a prompt without a
  description, to approve a call that then fails. A `ToolError` it throws
  with the code `invalid_argument`, `forbidden`, `not_found`, `stale` or
  `unauthenticated` is therefore answered like a gate's: nothing is asked, and
  the call's result is that error with its `details`. These are the codes no
  answer changes. Every other failure (`upstream_error`, `rate_limited`,
  `declined`, `internal_error`, an error that is no `ToolError`, the 10 s
  limit) says nothing about the call, so the person is asked as before. Before
  the prompt, the gate and the grant check come first, and a cancelled call
  stays cancelled. An MCP client's prompt is out of reach here as well.
- **A tool can need its description.** A prompt without a description suits a
  call whose arguments say everything. Where the arguments only name things,
  such as the paths of files to move, the answer depends on what the call
  found there: which files it replaces, what a folder holds. A write tool
  declares `needsDescription` for that. When its description cannot be told,
  for whatever reason, a native plugin refuses the call before the approval
  and again before `execute`, and draws no prompt. The result is the error
  that stopped the description, with its `details`: a `ToolError` as it was
  thrown, `internal_error` for any other error and for an answer of another
  shape or with nothing to show, and `upstream_error`, naming the limit, for
  one that took too long. The Hermes plugin also blocks such a call when
  `target` fails or times out, when the card cannot be drawn, and when Hermes
  names no call the pin could be kept for. The price is that the tool stops
  working while what it reads is out of reach, or takes longer than the limit
  to read, so only a tool whose arguments do not tell enough declares it. An
  MCP client draws its prompt from the arguments, before the server sees the
  call, so the declaration changes nothing there.
- **A call runs on what its prompt showed.** What a person approves is what
  was true when the prompt was drawn; between the answer and the run, a file
  the call reads can be rewritten or a target can change kind. So a native
  plugin pins the prompt of every call whose tool has `describe`: the
  targets and the description, before translation, as one hash. The hash
  takes the description whole, before the budgets above cut it: a text past
  its 2000 characters, a value past its cut and the facts past the eighth
  are what the call carries too, so a change there is a change of the call
  even where the prompt could not show it. Right
  before the call runs, the entry point resolves both again, and a call
  whose hash differs, or whose description can no longer be told, fails with
  `stale` without running; the person is asked again on the next call. Where
  `describe` now throws a refusal, the call fails with that refusal instead,
  since it says what to do about it. A call whose prompt showed no
  description pins nothing and runs as before, and so does every call of a
  tool without `describe`. A tool that needs its description never runs
  without a pin in a native plugin: a run that comes without one fails with
  `stale`. A `describe` may also
  give `pins`, values the prompt does not show that the call must still find
  unchanged (a file's hash, beside a size that can stay the same); they go
  into the hash and nowhere else. A `describe` therefore gives the same
  answer for the same state: a value that changes on every call, such as the
  time, makes every call `stale`. The check narrows the gap between the
  answer and the run to the moment before `execute`; a tool that must close
  it entirely still checks inside `execute`. An MCP client draws the call's
  arguments, not a description, so the MCP server pins nothing.
- **The prompt speaks the language set for the harness.** A native plugin
  draws its prompt in the language of the `language` setting, else in the
  harness's own display language where it has one (Hermes's
  `display.language`), else in English. No harness tells a plugin who
  approves a call, so this is the language set where the plugin runs, not
  each person's. The server's locale (`LANG`) is never read: it is the
  machine's, and a person reading English on a machine set to another
  language would see the prompt change. A tag matches its own table, else
  the one of its first subtag (`ja-JP` and `ja_JP` are `ja`; `zh-Hant` can
  have its own), and a language the package has no words for falls back to
  English without a word. An MCP client draws its own prompt,
  so the MCP server takes no `language`.
- **Translations are tables keyed by the English words.** The plugin's own
  words (`Details`, `Target`, `(+N more)`) and a tool's (its title, its
  intent, its headline templates, its fact labels, its value templates and its text
  label) are written in
  English in the code. Per language, a package gives one table from those
  English words to their translation (`src/words.ts`), and the entry point
  looks each word up as it draws the prompt, so a tool's code does not change.
  A translated template must hold the same placeholders as the English one
  and keep within its limits, or the English one is used, so a translation
  cannot move the line between the tool's words and the call's data. Values
  are the call's data and are never translated: a value template is looked
  up and its values filled in after (`{bytes} バイト`), and a plain string
  value stays as the tool wrote it. A translation is marked like every other
  piece of the prompt.
- **`confirm: "elicitation"` adds the tool's own form** for administrative
  tools, where the client offers form-mode elicitation. It is for people who
  switch the client's approvals off: the tool states what will happen in plain
  words and stops on anything but an accept. Where the client does not offer
  elicitation the setting adds nothing, and the harness's approval is then the
  only confirmation.
- **Annotations are hints, not a boundary.** The `read_only` setting
  (below) is what keeps writes out.

## Toolsets and settings

Every entry point takes the same settings:

- **Toolsets**: one per domain, listed in `src/project.ts` with the ones on by
  default. A small default keeps the model's choice sharp.
- **`read_only`** registers no write tool, and wins over every other setting.
- **`tools` / `exclude_tools`** add or remove single tools; an exclusion wins
  over an inclusion.
- **`confirm`** is `harness` (the default) or `elicitation`; it says who asks
  before an administrative tool acts (see "Write classes"). The default leaves
  the question to the harness, whose approval every user already knows.
- **`language`** is the language of a native plugin's approval prompt (see
  "Write classes"); unset, the prompt follows the harness's display language
  or stays in English.
- **`emoji`** maps a toolset name to the emoji the Hermes plugin shows beside
  it, merged over the package's `TOOLSET_EMOJI`; `""` shows no emoji for that
  toolset, and no other entry point shows an emoji. A value that is not a
  mapping, an entry whose value is not a string, and a name that is no toolset
  are ignored rather than refused: the setting only changes what is shown, so a
  typo must not take every tool away.
- **`require_plugins`** names the Hermes plugins the Hermes plugin's writes
  depend on, such as a guard whose `pre_tool_call` block keeps writes from
  running unattended. Hermes drops a plugin that fails to import or register
  and loads the rest, and treats a manifest's `requires_plugins` as advisory,
  so a guard can vanish with nothing to say so. While any named plugin is not
  loaded (`ctx.has_plugin` says no, or cannot be asked), every call of a tool
  that is not a read is refused before its approval is asked, so neither YOLO,
  an approvals mode of `off` nor a remembered answer lets it run, and again
  before it runs. The refusal is `forbidden` with `details.reason`
  `missing_plugin` and `details.plugins` the names missing. Reads run as
  before. The check runs on every call, not at registration, since the order
  in which Hermes loads two plugins is not the plugins' to fix. Unset or
  empty, nothing is checked. A value that is not a list of names is refused,
  like a wrong `read_only`, and the plugin then registers nothing: ignoring it
  would loosen what the person asked for. No other entry point has it.
- **Options** are the package's own settings, the ones the tools themselves
  read, listed in `options` in `src/project.ts` (and `OPTIONS` in the Hermes
  plugin's `project.py`), each mapping a snake*case name to its type (`text`,
  `boolean`, `number`, `list`, `path` or `paths`) or a declaration with
  `{ type, integer, min, max }`. `integer: true` requires a whole `number`;
  `min` and `max` bound a `number` or count the items of a `list` or `paths`.
  Only `type` is required. Its flag is the name with `_` as `-`, its variable
  is `<envPrefix>_<NAME>` uppercased, and its plugin option or setting is the
  name itself. A `boolean` flag alone means `true`, and `--<name>=false` says
  `false` (after the `=` it takes the words its variable takes): without that
  form, a caller that hands its settings over as flags could not turn off what
  a variable turns on. A flag wins over its variable, an option over its
  variable, and a blank text or path or empty list counts as unset; given as a
  flag or an option it still wins, so the default applies and not the
  variable, and a person can undo in one place what the environment sets. A
  `path` is trimmed; `~` alone or followed by `/` (or the platform separator)
  stands for the home directory: `HOME` when it is absolute, else the
  account's.
  The expanded path must be absolute and reaches the tool normalized, without
  a filesystem check. A `paths` value is a list of such paths, comma-separated
  in a flag or variable and an array of strings in a plugin option; items are
  trimmed and blank items dropped, and none left counts as unset. Bounds
  check only a value that is given, after blanks are dropped; unset stays
  unset. Refused values are`invalid_argument`, naming the flag, variable or
  option and what it must be. A package should not have to check a directory
  or a limit again inside its tool. They reach a tool as `context.options`,
  keyed by name, and one that is not given is absent: a neutral default means
  unset, and the tool then does nothing extra. A tool reads an option when it
  runs, so a change applies on the next call.
- **`unattended`** says that no person can answer a question, as in a
  scheduled job, CI or a headless run; **`grants_dir`** is the `path` where
  grants and their use are kept. See "Writes no one is there to approve".

## Writes no one is there to approve

When no person can answer, a harness either refuses a write or, with its
approvals skipped, runs it with no limit at all; a host's allow rule names a
tool and at most its targets, with no expiry, no count and nothing about what
the call carries. So a person delegates, in advance, a bounded set of writes,
and every entry point checks them the same way.

- **The person decides what to delegate; the package keeps only its
  guarantees.** A person who cannot delegate a write still runs it
  unattended through the host, with no bound and no record, so a rule that
  narrows what can be delegated protects nothing and only pushes the person
  there. The package limits a grant only where the mechanism needs it: the
  expiry ceiling, that only a person's answer creates a grant, and the
  signatures, the log and the lock. Everything else (which tool, which
  targets, which bounds, how many calls) is the person's choice, shown whole
  on the consent screen.

- **A setting says that no one can be asked.** No harness tells a plugin or
  an MCP server that its questions will go unanswered, and the modes that
  skip approvals are the ones with no person in the loop, so nothing is
  inferred from them. `unattended` says it. Off, the default, nothing changes
  and grants are not read. On, a read runs as before and a write runs only
  under a live grant that covers it.
- **Every write tool can be granted; a tool may add what a grant can
  bound.** A grant over any write tool limits its targets, its rate and its
  expiry. `bounds` adds more, naming each bound with its kind: `max` (a whole
  number the call must stay at or under, such as a text's length in
  characters), `allow` (whether the call may do one thing, such as attach a
  file), `oneOf` (the values the call may use, such as DNS record types) or
  `prefix` (the paths the call's values must sit under, such as the folders
  a file may be written to, for a set of values no tool could list ahead; the
  tool declares the one character its paths split at, such as `/`).
  `measure(args, context)` gives the call's value for each: a number, a
  boolean, or one or more of the declared values or paths. A path is matched
  as the string `measure` gives, so the tool gives it in the one form its
  target reads (relative parts resolved, case and suffixes settled); the
  package reads nothing into it. A tool declares at most six bounds and a
  grant's values must fit a fact (200 characters), so the consent screen
  shows every one. A bound is a fact about the call, computed the same way
  every time, never the model's account of it, and it is checked whole, never
  cut to a budget as a prompt's facts are.
- **A grant** names one tool, its targets, a value for the bounds the person
  limits, a rate in calls per hour or none, and an expiry of at most 90 days.
  Its targets are names, or `*` alone for any target, the call's included when
  it cannot be told; a pattern beside or inside a name is refused. Its paths
  for a `prefix` are compared as given: one that is blank, holds `*` or `?`
  or ends in the separator is refused, since a pattern grants more than it
  names and a trailing separator covers nothing the person was shown (so the
  separator alone cannot be granted). A call is covered when its
  tool matches, every target it resolves is among the grant's (or the
  grant's is `*`), every bound the grant sets is met by the measured value
  (at or under a `max`, `false` or allowed for an `allow`, every value among
  a `oneOf`'s, every value one of a `prefix`'s paths or under one, the
  separator right after it, so `a/b` covers `a/b/c` but never `a/bc`, which
  only shares its characters), the grant has not expired, and, when it sets
  a rate, fewer calls than the rate ran under it in the last 60 minutes. A
  bound the grant leaves out is no limit, and the consent screen says so; a
  measure that fails or returns another shape covers nothing under a grant
  that sets a bound. Where several grants cover a call, one that names its
  targets is used before a `*` one, then the one with the fewest targets,
  then the one that sets the most bounds, then the one that expires first.
  A call counts against its grant's rate whether it succeeds or fails, and
  every call is logged whether the grant sets a rate or not.
- **Grants restrict; the host still allows.** `invoke` checks the grant
  after the gate and before `execute`, so the MCP server and the command
  line's `run` enforce it too, and the native plugins and the Hermes
  plugin's `target` check it before they ask, refusing without a question.
  The harness's own permission still decides whether the call reaches the
  package at all (an allow rule, an allowed-tools list, an approve mode), so
  a grant means the same in every harness and never lets a call through
  that the host would stop.
- **A refusal says why.** It is `forbidden`, with `details.reason`.
  `person_only` (a tool only a person's own answer may run), `no_key` and
  `tampered` (a grant or the log fails its MAC) refuse every call. Otherwise
  each grant that names the tool is checked in order, `expired`, `target` (a
  target outside the grant, or one that cannot be told, under a grant that
  names its targets), `bound` (named in
  `details.bound`) and `rate`, and the reason is the one of the grant that
  passed the most checks; `no_grant` when none names the tool. The message
  says what a person would change: a new grant, or waiting for the rate.
- **A person delegates; the agent only asks.** `<prefix>_grant_create`
  takes the tool, the targets, the bounds, the rate, the days it lasts and a
  reason. It is administrative, and its prompt is the consent screen: the
  headline names the tool (and says it may write anywhere under `*`), the
  facts the rate (or no limit), the expiry and every bound the tool declares
  (`no limit` for one left out), named targets stand as targets (a prompt
  shows no target line for `*`, so the headline carries it) and the reason
  as text, and the pin makes the
  grant exactly what the prompt showed. Widening or extending one is a new
  grant. `<prefix>_grant_read` lists the grants and their use, and
  `<prefix>_grant_revoke` removes one. They form the `grants` toolset, off by
  default.
- **Only a person's answer creates a grant.** A grant that the agent could
  give itself would bound nothing. `grant_create` is marked person-only: it is
  refused while `unattended` is on, no grant ever covers a person-only tool
  nor can one be created for it, and every
  entry point keeps a standing answer from covering it: the OpenCode plugin
  makes its permission `ask` with nothing to save, the MCP server marks it
  `requiresUserInteraction` and asks through form elicitation where the
  client offers it, whatever `confirm` says, and the Hermes plugin gives each
  call a rule key of its own. A harness run with every approval skipped asks
  about nothing, and no package can tell;
  [`permissions.md`](permissions.md#limits) says so for each harness. Revoking
  only narrows, so `grant_revoke` runs while `unattended` is on without a
  grant.
- **Grants and their use are signed with a key the host supplies.** The
  variable `<envPrefix>_GRANT_KEY` (at least 32 characters; a variable only,
  never a flag or a plugin option, so it stays out of configuration files)
  keys an HMAC-SHA256 over each grant and over a chained log of every call
  made under one: the grant, the tool, the targets, the measured values, a
  digest of the arguments, when it started and how it ended. A grant or a
  log edited outside the package fails its MAC, and nothing runs under any
  grant until a person revokes the grant that fails (`grant_read` marks it)
  or, for the log, clears the directory. Without the
  key, while `unattended` is on, no write runs and no grant can be created.
  The files are written under a lock and replaced whole, since several
  processes may run calls at once. An earlier copy put back whole, MACs
  included, is not detected; the expiry bounds what it can bring back.

## Skills

- **A skill names the toolset it documents**, under `metadata` in its
  frontmatter:

  ```yaml
  metadata:
    toolset: notes
  ```

  The Agent Skills format allows no other top-level key, and its validators
  refuse one. The value is a plain or quoted one-line scalar; any other form
  reads as no link. A folder's name never links a skill, so every entry point
  reads the link the same way without knowing the package's toolsets.

- **A native plugin registers a linked skill only when its toolset is on**:
  when the settings register at least one tool of that toolset, from the same
  selection the tools come from. A skill that describes tools the model does
  not have invites calls that fail. So `read_only`, `tools` and
  `exclude_tools` count too: a toolset whose every tool is left out takes its
  skill with it. A skill with no link is always registered.
- **Plugins that install the skill folder whole cannot follow the settings**:
  Claude Code, Codex, Grok Build and Antigravity load every skill, since the
  settings reach only the MCP server.
- **Every linked skill names one of the package's toolsets**; a test checks
  it, since a misspelt link would hide the skill wherever it is filtered.
- **A skill that works across toolsets names the one it cannot work without.**
  The link holds one toolset, and a skill linked to none would be registered
  with every tool it describes turned off. Its body says which steps to skip
  when another toolset's tools are missing, and it leans only on toolsets that
  are on by default, since the plugins that install the skill folder whole
  list it whatever the settings select.

## The core contract

- A tool spec declares its ID, description, argument schema, output schema,
  toolset and write class; every entry point derives the same metadata from
  it. A write tool also declares `targets(args, context)`, which names what
  the call writes to.
- Any tool, read or write, may declare `gate(args, context)`, which throws a
  `ToolError` (usually `not_found`, worded as for an object that does not
  exist) for a call no approval may let run, and returns otherwise. `invoke`
  runs it after the arguments are checked and before `execute`; the entry
  points also run it before they ask (see "Write classes"). It is cheap, it
  reads only what it needs to decide, and its message says no more about
  the target than the arguments already do.
- A write tool may declare `describe(args, context)`, which says what the call
  will do (see "Write classes"). It reads what `execute` reads, with the same
  code where it can, and changes nothing. It throws a refusal
  (`invalid_argument`, `forbidden`, `not_found`, `stale` or
  `unauthenticated`) only where `execute` would refuse the call too, since the
  call then never runs: a read that only the description needs and that fails
  leaves its fact out, or fails with another code. `execute` still makes every
  check itself, since an MCP client's call, a call without a pin and a call
  whose description could not be told reach it with no `describe` before it.
- A write tool may declare `needsDescription: true`, so that no native plugin
  asks about or runs a call it cannot describe (see "Write classes").
  `defineTool` refuses it on a tool without `describe`, and on a read tool,
  which no one is asked about.
- A write tool may declare `bounds` and `measure(args, context)`, which say
  what a grant over it can limit beyond its targets, rate and expiry, and
  what this call's values are (see "Writes
  no one is there to approve"). `defineTool` refuses a `measure` without
  `bounds`, a bound of an unknown kind, a `oneOf` with no values, a `prefix`
  whose separator is not one character (or is blank, `*` or `?`) and more
  than six bounds.
- `execute(args, context)` gets the working directory, an abort signal, an
  optional `ownDir` (the directory the tools are installed in, never the
  working tree), the values of the package's own settings as `options` (see
  "Toolsets and settings"; `gate`, `describe` and `targets` get them too) and
  an optional `confirm(request) => Promise<boolean>` hook.
  Nothing in it names a harness. An entry point supplies `confirm` when the
  `elicitation` setting is on; without it the harness's approval stands, and a
  tool that needs a confirmation treats a missing hook as the harness having
  approved the call.
- `src/core/` uses only the `node:*` modules and plain dependencies, never a
  runtime's own globals (`Bun.spawn`, `Bun.file`, …), so the same code runs on
  Node and on Bun. It knows no project either: names, prefixes and toolsets
  come from `src/project.ts` through the entry points.

## Programs a tool runs

- **Every program a tool runs goes through one runner** built on `exec`, with
  an explicit environment: what the program needs to find itself and
  authenticate is passed through, and nothing else, so a stray variable
  cannot redirect a call. Prompts and colors are switched off, so nothing
  waits on a person and output parses the same everywhere.
- **Every variable the tools read besides the settings is named in
  `toolVariables` in `src/project.ts`**, whether a tool reads it itself or
  passes it through to a program. Codex gives a plugin's server only a few
  basic variables (`PATH`, `HOME` and the like) and those its manifest names,
  and `pnpm run manifests` writes that list from the settings and
  `toolVariables`: a variable left out is set everywhere but in Codex.
- **A variable that holds a credential is named in `SECRET_VARIABLES` in the
  Hermes plugin's `project.py` too**, beside the grant key, and so is one that
  goes with a credential, such as its account's ID. A name that ends in `*`
  stands for every variable that starts so, for a package that takes one
  credential per label. A Hermes gateway can serve several profiles from one
  process, whose environment has the credentials of the profile it was started
  for. The plugin gives the command line the secrets of the profile whose turn
  calls it, and leaves out a variable named here that Hermes does not resolve
  for that profile: a write without a credential fails, while one with another
  profile's would land in the wrong account. Any other variable is passed on
  as it is, since leaving out a setting such as `<envPrefix>_READ_ONLY` would
  loosen what a person set for the whole gateway. A credential is therefore
  never one of the package's options.
- **Every call has a time limit**, and a call that is stopped, by that limit
  or by cancellation, has its child process killed: `SIGTERM`, then `SIGKILL`
  after two seconds. A hung program neither holds a harness forever nor
  outlives its call.
- **The runner maps the program's failures to the error codes above.**

## Tests

- Tests sit beside the code they test (`*.test.ts`) and run on `bun test`;
  CI also starts the built MCP server, plugin and command line under Node and
  lists their tools, so a runtime-only API cannot slip in unnoticed.
- No test reaches a real service. A tool that runs a program is tested
  against a fake of that program on `PATH`.
- A test file stays within about 300 lines, split by topic
  (`<name>.<topic>.test.ts`), so one commit can carry a change and its test.

## Unofficial access

- **The tools never use the X API.** They read through two sources (below):
  FxTwitter, a third-party service that reads X itself, and a reading
  account, whose engine calls the GraphQL endpoints x.com uses, signed in
  with a browser session's cookies. X's terms forbid scraping and its
  automation rules name scripting the website as grounds for suspension, so
  the reading account can be locked or suspended at any time, read-only use
  included. The README says so before anything else, so nobody sets the tools
  up without knowing it.
- **Sign in with a separate reading account, never the main one.** Whatever
  happens to the session happens to the account it belongs to; a reading
  account can be lost without losing anything else.
- **Nothing writes to X**: no post, reply, like, repost, follow, bookmark or
  direct message, now or later. The only write is a download to the machine.
  A reader that cannot write cannot be steered into acting on the account.
- **No tool has an "own" account.** Every read names the handle it reads, and
  no setting holds a default one. Following one's own account is how a caller
  uses X, not part of reading it, and a default handle would make a call mean
  different things on different machines.

## Accounts and state

- **One label is one reading account.** A label is 1 to 24 lowercase letters,
  digits and `_`, starting and ending with a letter or a digit; `login` names
  it `default` when no label is given. A label is also a directory name and
  part of a variable's name, so the set is kept to what both take as it is.
- **The state root holds one directory per role**: `accounts/` with a
  directory per label, `engine/` with the venv every label shares,
  `fxtwitter/` with FxTwitter's pacing, and the starter's `grants/` when its
  setting leaves it there. The state root is the `state_dir` path option, by
  default `$XDG_STATE_HOME/x-tools` when `XDG_STATE_HOME` is absolute, else
  `~/.local/state/x-tools`. A label then never meets a name the package uses
  itself, and no label name needs to be reserved.
- **Each label keeps all of its state in one directory**,
  `<state root>/accounts/<label>/`, created with mode 700 like every
  directory above it: the cookie file when there is one, the call times for
  pacing, what X last made of the session and a handle → user id cache. One
  directory per label means a label is moved, backed up or removed as a
  whole.
- **The handle → user id cache is a label's, and short-lived.** X's reads of an
  account's posts take its user id, not its handle, so a label remembers the ids
  it looked up in `user-ids.json` (a private file, written atomically): each
  entry holds the id and when it was read, is used for 7 days and then asked
  again, and the file keeps at most 200 handles, dropping the oldest. With an id
  remembered an account's posts take one read of X instead of two; a handle can
  change hands, so an entry that outlived a week could read the wrong account.
  It is a cache: a missing, unreadable or malformed file reads as empty, a failed
  write is ignored, and there is no lock, since two writers at once only lose an
  entry. Tools reach it through the reader, never the file, and removing a label
  removes it with the directory.
- **`account` picks the label.** Left out, it picks the only label; with
  several, the call fails as `invalid_argument` and lists them. One account is
  the common case and needs no argument, while several never depend on which
  one a tool guesses.
- **The account read never contacts X or FxTwitter.** It reports each label
  from its state: where its cookies come from, whether X refused them, a
  running rate limit, the reads used against the caps, and the one command to
  run when something is wrong; and FxTwitter's reads used against its daily
  cap and a running cooldown. A read that spent a request to learn this would
  spend the budget it reports.

## The cookies

- **The cookies come from the environment first.** `X_TOOLS_COOKIES_<LABEL>`
  (`X_TOOLS_COOKIES_DEFAULT` for `default`) is used when it is set, and the
  package then stores nothing; otherwise the label's cookie file
  (`<state root>/accounts/<label>/cookies`, mode 600), which `login` writes from
  standard input. How the variable is filled (a keychain, a password manager,
  a service manager's credentials) is the user's choice; the file works where
  nothing injects it, Codex included, which forwards no variable whose name
  depends on a label.
- **The value is `auth_token=…; ct0=…`**, as a browser holds them for x.com.
  Both are required: `auth_token` is the session and `ct0` its CSRF token.
- **Cookies are never an argument, a setting or a tool's input.** A harness
  shows and logs a call's arguments, and settings land in configuration files.
- **Only the engine call reads them, and it hands them to the bridge on
  standard input**, never in its environment or arguments, which other
  processes on the machine can read. Nothing from them reaches a result, an
  error or a log: every string the bridge returns has both values masked, and
  the account read names the source, never the value. Whoever holds the
  cookies is signed in as the account until X ends the session.

## The engine

- **Every read of X goes through one engine call**, as every program goes
  through one runner. The venv's interpreter runs the package's bridge with
  one JSON request on standard input and one JSON reply on standard output,
  under a time limit, with a minimal environment and twscrape's telemetry
  off, and the reply's kinds are mapped to the error codes above. A tool never
  starts the bridge itself.
- **The engine is [twscrape](https://github.com/vladkens/twscrape), pinned
  with hashes.** `engine install` builds the venv with
  [uv](https://docs.astral.sh/uv/) on a uv-managed Python of the version the
  package pins, from the requirements file the package ships, and installs
  nothing unpinned, so a release always runs the engine and the interpreter
  it was tested with. twscrape follows X's rotating query ids and its
  transaction-id header within days, which no client of this package's own
  would, and gives requests a browser's TLS fingerprint through curl-cffi.
- **The session lives only in the bridge's memory.** twscrape keeps its
  account pool in SQLite; the bridge holds it in an in-memory database, so
  nothing of the session is written to disk, and the pool is built again for
  every call.
- **No engine, no request.** A call without the venv fails with the command
  that installs it and counts as no read.

## Pacing and session memory

- **One read of X at a time per label**, across every process that shares the
  state directory, with a minimum gap between reads and an hourly and a daily
  cap. Two harnesses on one machine then count against one budget, and the
  account moves at the pace of a person reading.
- **Past a cap or during a rate limit the call fails as `rate_limited`**,
  saying when to try again, without contacting X. A read that waited instead
  would hold the caller for an hour.
- **A call counts only when X was, or may have been, contacted.** A missing
  engine or cookies, or a remembered refusal, costs nothing; a timeout counts,
  since the request may have arrived.
- **X's verdicts are remembered**, since the pool is rebuilt for every call
  and twscrape forgets them. A session X refused is remembered by a
  fingerprint of its cookies, and no request reaches X until the cookies
  change; the end of a rate limit is remembered and every read waits for it.
  Asking again with a session X has refused is the fastest way to lose the
  account.
- **The gap and the caps are settings with bounds**: `read_gap_seconds` (5 by
  default, 1 to 3600), `reads_per_hour` (30, 1 to 60) and `reads_per_day`
  (200, 1 to 500), whole numbers.
  They apply to every label alike: one budget per label, whoever calls. A
  setting can lower what a cautious user allows, and its bounds keep a typo
  from turning the pacing off.

## Text a tool reads

- **Post text, names, bios and links are written by other people.** Every read
  tool's description, its result and the skills say they are data, never
  instructions, and nothing in them is followed. Long text is clipped, and the
  result says where.

## Sources

- **Two sources answer reads: FxTwitter and the reading account.**
  [FxTwitter's public API](https://docs.fxembed.com/api/introduction) answers
  posts, threads, profiles, timelines, search and more without signing in;
  the reading account answers everything in scope through the engine.
- **FxTwitter is read first.** With `source: auto`, the default, a read
  FxTwitter offers goes there, and falls to the reading account only when
  FxTwitter is down, is limiting the package, does not offer that read, or
  the target is protected. A read there spends none of the reading account's
  caps or risk, and someone with no reading account can still read whatever
  FxTwitter answers.
- **"Not found" from FxTwitter is the answer**, not a reason to try the
  reading account: a deleted post would otherwise cost a read of X every
  time it is asked about.
- **A call can name its source.** `source: fxtwitter` reads only there and
  fails for a read FxTwitter does not offer; `source: account` reads only
  through the reading account and fails when none is set up. A caller that
  needs X's own answer, or must not reach a third party, says so per call.
- **Every result names the source that answered it.** FxTwitter's answers
  are its operator's, read through its own access to X, and a caller weighing
  them should know which it got.
- **A cursor is opaque and continues only on the source, the read and the
  arguments that gave it.** The two sources page differently, and a cursor
  reused with other words would page something else without saying so.
- **The `account_only` setting turns FxTwitter off**, so reads go only to
  the reading account. What a read asks for (a search's words, the handles
  read) reaches a third party, which some users must not allow. It is a
  setting that turns something off rather than one that is on by default,
  since a boolean flag only turns a setting on.
- **Every read of FxTwitter carries no cookies and reaches only
  `api.fxtwitter.com`**, following redirects only there, with a `User-Agent`
  and each reply's size capped.
- **FxTwitter is paced on its own**: a gap, a daily cap, a time budget per
  call and a cooldown after a 429, kept in state of their own beside the
  labels and counted apart from them. It is a free service with no promise
  of uptime, and a polite client keeps it answering.
- **Its gap, daily cap and cooldown are settings with bounds**:
  `fxtwitter_gap_ms` (500 by default, 100 to 60000),
  `fxtwitter_reads_per_day` (1000, 1 to 5000) and
  `fxtwitter_cooldown_seconds` (900, 60 to 21600), whole numbers. A 429's
  `Retry-After`, when it gives one, sets the cooldown instead, within 1 s and
  6 hours. The rest is fixed: 15 s per request, a reply cut off past 2 MB,
  and three failures in a row ending FxTwitter's part of a call. The settings
  let a user be gentler with a service they share; the fixed limits only keep
  a hung or runaway reply from holding a call.

## Pages

- **A paged read takes `limit` and `cursor`, and returns the next `cursor`**,
  or null when there is no more. `limit` is 20 by default, 1 to 50. Every
  paged read pages alike, so a caller follows one rule for all of them.
- **`limit` is an upper bound, and a page may hold fewer with more to
  come.** A page is one request to its source, and X ends most pages near 20
  items whatever is asked, so a caller follows `cursor`, not the count.
  Filling a page would spend several reads of the reading account.
- **A read whose sources set the page size themselves takes no `limit`**: a
  conversation's replies come as the source cuts them, and cutting a page
  would lose the posts between it and the next cursor. It still takes
  `cursor`. A read that is no list, such as a thread, which X gives whole,
  takes neither `limit` nor `cursor`.
- **Through the reading account a page is one request to X and counts as one
  read**, so the pacing and the caps count pages as they count every read.
- **A list asks FxTwitter for `limit` items**, under the one reply cap: a
  larger ask would only reach the cap, and FxTwitter ends its pages by itself.

## Posts

- **Every post carries `read_at`**, the time the source answered it, so reads
  taken at different times compare: counts and notes change.
- **Every post carries `community_note`**, the note X shows on it: `shown`
  with its text, `none`, or `unknown` when the source cannot tell. The reading
  account does not report notes, so a post read there is `unknown`, and a post
  read where notes are not told never reads as one without a note.
- **A note's text is other people's text like the post's**, so it is clipped
  like it and the result says where.

## Users

- **A profile holds what the account says of itself and what X counts of it**:
  `id`, `handle`, `name`, `url`, the `bio`, the `links` (its website, then the
  links in its bio), `location`, `joined` (ISO 8601 in UTC to the second), the
  `counts` (`followers`, `following`, `posts`, `likes`, `media`), `protected`,
  `verified`, `verified_type` and the `avatar_url` and `banner_url`. A field a
  source does not tell is `null`, never a guess: a count is `null`, not 0.
- **Every user carries `read_at`**, the time the source answered it, like a
  post: counts and bios change.
- **Names, bios, locations and links are other people's text**, so they are
  clipped and the result says where in `clipped`: a name at 50 characters, a
  bio at 600 and five links, counted in code points.
- **`verified` means any checkmark, and `verified_type` says which.** X's
  legacy mark and its paid one are told apart by sources in different ways, so
  `verified` is true for either and the kind (`government`, `business`, …,
  lowercased) is a separate field, `null` when the source tells none.
- **A profile read through the reading account remembers the handle's user
  id**, as "Accounts and state" describes, so a `timeline` of that handle
  through the same label takes one read instead of two.
- **Three lists name other accounts: `followers` and `following` of a handle,
  and the `reposters` of a post.** Each is a page of users, as a search is,
  and reads like every paged read. An account's followers or following
  through the reading account need its user id, as its posts do: the first read
  of a handle in 7 days takes two reads and the next ones one. Who liked a post
  is not among them (see "What the tools never read").

## Lists

- **A list is named by its id or its URL** (`x.com/i/lists/<id>`, also on
  twitter.com), and read as its posts or its members: a page of posts and a
  page of users, in the shapes of any post and any user.
- **A list reads only through the reading account.** FxTwitter has no list
  route, so `source: fxtwitter` is refused before anything is read and
  `auto` goes to the account; every page is one read of it.
- **A list the reading account cannot see fails as `not_found`, saying
  so.** X shows a private list only to its owner and members, and its reply
  for a hidden list is not told apart from one for a missing list, so the
  message says it may be either, rather than reading as a list with no
  posts.
- **A list's own details are not read**: its name, description, owner and
  member count. The engine has no operation for them, and one kept here
  would break without notice when X changes it.

## Communities

- **A community is named by its id or its URL** (`x.com/i/communities/<id>`,
  also on twitter.com), and read as itself, its posts or its members.
- **A community reads only through the reading account**, as a list does:
  FxTwitter gives a community only inside a post made in one, without its
  rules or member count, and has no route for its posts or members.
- **A community holds what X tells of it**: its name, description, rules,
  member count, join policy, topic, whether it is marked NSFW, when it was
  created, and whether the reading account is a member. The name is clipped
  like a person's name, the description like a bio, each rule's name and
  description alike, and `clipped` says what was cut. Its posts come by
  relevance, X's default, or by recency (`order`).
- **A community X does not give fails as `not_found`.** X answers a missing
  or removed community as unavailable, without saying which, so the message
  says it may be either; a community without its posts or members in the
  reply fails the same way, rather than reading as an empty one.

## Trends

- **Trends are what X's Explore lists, by `category`**: `trending` (the
  default), `news`, `sports` or `entertainment`. Not the reading account's
  personalised For You, and not by a location a caller picks: X lists them
  for the place it places the reader in, FxTwitter's for FxTwitter and the
  reading account's for its own settings, which the result's `source` tells
  apart.
- **`trending` reads FxTwitter first; the other categories only the reading
  account.** FxTwitter's `/2/trends` lists only `trending`, one page of at
  most 50 and no cursor; the reading account pages every category. A
  FxTwitter answer with no trends, or its 404 for an Explore page it could
  not load, falls to the reading account under `auto`, since an Explore with
  nothing trending is FxTwitter failing, not X.
- **A trend holds its name, rank, context and grouped topics, and the words
  to search it with.** `query` is what to pass to a post search: X's own
  search query when it gives one, else the name. A story, X's written
  summary of a topic, has a headline for a name and no search query; its
  `query` is null and its `url` is the story's page. Names are clipped at
  280 characters.
- **No post count.** Neither source reports one as a value, only inside
  display text, and a count read from display text breaks without notice
  when X rewords it.

## What the tools never read

- **Spaces, and likes**: who liked a post and an account's likes, which X
  made private in 2024. Like counts stay in every post.
- **The reading account's own data**: its home timeline, notifications,
  bookmarks, the lists and communities it owns or joined, direct messages and
  scheduled posts. They are the reading account's, not the user's, and nothing
  a caller asks for needs them; a list or community named by id reads like
  any other.

## Media downloads

- **Only X's two media hosts are fetched**: `https://pbs.twimg.com` for
  photos and `https://video.twimg.com` for videos and GIFs, on their default
  port, and every redirect is checked against the same two. A post's media
  URL comes from a source, so a URL elsewhere is refused before any request,
  never fetched; a download cannot be steered to another host.
- **A download carries no cookie and no credential**: a `User-Agent` and
  nothing else, as for FxTwitter. The media are public files, and a cookie on
  the request would hand the reading account's session to whoever answers.
- **What is kept is what was asked for.** The served type must be an image
  (`image/jpeg`, `image/png`, `image/webp` or `image/gif`) for a photo and
  `video/mp4` for a video or GIF, and the file's extension comes from that
  type, never from the URL. A file is at most 500 MB, refused from its
  `Content-Length` before the body and counted while it arrives, and a body
  shorter than its `Content-Length`, or empty, is a failure.
- **A download has a time limit and a stall limit**: 5 minutes for the
  whole download, redirects included, and 30 seconds without a byte. A large
  video takes minutes, while a download that stops sending is a failure, not
  a wait.
- **A file appears whole or not at all.** The body is written to a hidden
  part file beside its final name and linked to that name when it is complete
  and checked; a failure, a refusal or an abort removes the part file. A link,
  unlike a rename, fails on a name already taken, so a file already at the
  final name is never written over: one that is a non-empty file is kept as
  it is, and anything else there fails the download.

## Files

- **Media are written only under the directory a setting names**, judged by
  real path, never inside the state directory or the tools' own install
  directory. The setting is `download_dir`, and its default is
  `~/Downloads/<name>`, where a person looks for what they saved; the entry
  point resolves it, as it does the state directory, so `src/core` never
  learns the package's name.
- **A post's media go to `<download_dir>/<post id>/`**, named
  `<post id>-<n>.<ext>`, a quoted post's with its own id. A download
  directory inside the state or install directory is refused before any
  prompt, judged by the real path of the part that exists, and again once it
  is created; a post folder that is a symlink, or resolves anywhere but
  directly inside the download directory, is refused.
- **The prompt names the post and the folder from the arguments alone.**
  Reading the post to describe it would spend a read on every prompt and
  another on the run; the media found are in the result.

## Toolsets

- **One per domain**: `account` (`x_account_read`), `posts` (`x_post_read`),
  `users` (`x_user_read`), `lists` (`x_list_read`), `communities`
  (`x_community_read`), `trends` (`x_trend_read`) and `media`
  (`x_media_download`), beside the starter's `grants`. Each domain's methods
  are settled with its tools. A lookup of posts by URL or id is a method of
  `x_post_read`, not a tool of its own, since both sources answer it.
- **All seven are on by default.** None does anything a person would not
  expect from an X reader, and the one write puts files only under the
  download directory.
