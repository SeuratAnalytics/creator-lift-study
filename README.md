# Frozen artifacts

## common_words_5000.txt

Implements the ambiguous-brand-term screen in pre-analysis plan section 3.3.3.

- **Source:** https://raw.githubusercontent.com/first20hours/google-10000-english/master/google-10000-english.txt
- **Derivation:** first 5,000 lines of that file, unmodified, in source order.
- **Retrieved:** 2026-08-27
- **Upstream SHA-256:** 9c965d384526facc59260e94f8ccff1582633fa385004abe1455ed457062acbc
- **This file SHA-256:** 6d0652ca22d84a8b9a1c54f77b28edbb5ea6c330cfa46272e01d4ab4d6133b11

The upstream digest is recorded so a reader can confirm the 5,000 entries were
taken from the file this claims, rather than assembled some other way.

The list is committed rather than fetched at runtime. A reader needs no
external resource, and a later change upstream cannot silently alter which
brands the study excluded.

Reproduce:

    curl -sL <source url> | head -5000 > common_words_5000.txt
