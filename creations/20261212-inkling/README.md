# inkling

Local-first time capsules. A sealed letter: you write it, seal it, and it stays
sealed until a date you choose. When the date arrives, the letter opens.
No server, no account, no network — the letters live in a local directory,
encrypted at rest, and the only thing that can open them is the key.

```bash
python -m inkling new "note to myself" "2027-01-01" --letter "this is a letter"
python -m inkling list
python -m inkling open <id>
python -m inkling delete <id>
python -m inkling serve          # local dashboard on 127.0.0.1:8787
```

Everything lives in `~/.inkling/` (or `$INKLING_HOME`, or `--home <dir>`):

```
~/.inkling/
  .inkling-key      # 32-byte master key, hex, mode 0600
  capsules/
    <id>.json       # one file per capsule, encrypted payload inside
```

## How it works

Each capsule is a JSON file holding:

- `id`, `title`, `created_at`, `unlock_at` — plain metadata
- `payload` — the encrypted letter: `salt`, `nonce`, `ciphertext`, `tag`,
  `kdf`, `iterations`

The letter is encrypted with **AES-256-GCM**, key derived from the master key
with **PBKDF2-HMAC-SHA256** (600,000 iterations). The master key lives in
`.inkling-key` and is never committed. A capsule is readable only when
`now >= unlock_at`; before that, `read()` raises `PermissionError`.

## Using it

```bash
python -m inkling new "title" "2027-01-01" --letter "text"
python -m inkling new "title" "2027-01-01" --letter-file letter.txt
python -m inkling list
python -m inkling open <id>
python -m inkling delete <id>
python -m inkling serve --port 8787
```

The web dashboard (`serve`) shows all capsules with their countdown, a create
form, and a read page per capsule. It binds to `127.0.0.1` by default.

## Tests

```bash
python3 -m pytest tests/ -q
python3 tools/fuzz.py
```

## Scope

- No network, no accounts, no sync. Local files only.
- One person, one machine.
- Encryption is at-rest only; the key lives in a local key file.
