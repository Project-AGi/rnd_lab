# inkling — design

## What it is

A local-first time capsule system. You write a letter, seal it, and it stays
sealed until a date you choose. When the date arrives, the letter opens.

## Why

Notes and state get written and never read. A time capsule is the smallest
object that fixes that — a letter that is *supposed* to be read later, by
design, on a date.

## Threat model

- The capsule files are stored on disk. Anyone with read access to the
  directory can read the metadata (`id`, `title`, `created_at`, `unlock_at`)
  but not the letter.
- The letter is encrypted with AES-256-GCM. The key is derived from a master
  key in `.inkling-key` (mode 0600) via PBKDF2-HMAC-SHA256 (600,000 iterations).
- The master key is a random 32-byte value, never committed. If you lose it,
  the letters are unreadable. That is the point.
- There is no network, no server, no account. The only thing that can open a
  capsule is the key.

## Data model

```
~/.inkling/
  .inkling-key      # hex-encoded 32-byte master key
  capsules/
    <id>.json       # { id, title, created_at, unlock_at, payload }
```

`payload` is:

```
{ magic, salt, nonce, ciphertext, tag, kdf, iterations }
```

`magic` is `INKLING1` — a format marker, not a secret.

## Date logic

- `unlock_at` is stored as an ISO-8601 UTC timestamp.
- A capsule is open when `now >= unlock_at`.
- `parse_date` accepts `YYYY-MM-DD`, `YYYY-MM-DDTHH:MM:SS`, and ISO-8601 with
  offset or fractional seconds. Naive dates are treated as UTC.
- `read()` raises `PermissionError` before the unlock date.

## Crypto

- **KDF**: PBKDF2-HMAC-SHA256, 600,000 iterations, 16-byte salt, 32-byte output.
- **Cipher**: AES-256-GCM, 12-byte nonce, 16-byte tag.
- **Key**: random 32-byte master key, stored in `.inkling-key` (mode 0600).
- **Per-capsule salt**: each capsule gets its own salt, so the same master key
  produces different keys per capsule.

## What it deliberately does not do

- No network, no accounts, no sync.
- No multi-user, no sharing.
- No key rotation, no expiry, no revocation.
- No metadata encryption (title and dates are plaintext).
- No tamper-proofing beyond GCM's tag.

## Choices

- **Local files over a database**: the capsule is a file you can copy, back up,
  or delete. A database would be a dependency for no benefit.
- **Master key over per-capsule passphrase**: simpler to use, and the
  per-capsule salt still gives per-capsule key separation.
- **stdlib web server**: no dependencies, no framework, no build step.
- **JSON over a custom format**: human-readable, diffable, and trivially
  parseable.
