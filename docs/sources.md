# Sources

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
[setting](settings.md) keeps every read on the reading account.
