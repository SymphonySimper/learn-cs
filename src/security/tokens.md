# Tokens in practice: JWT, refresh and API keys

[Authentication and authorisation](auth.md) showed what a session and a JWT are. This chapter is about handling them, since the format is the easy part: where to keep a token, how to renew it, how to withdraw it, and how a key gets from here to there without ending up on GitHub.

## Two words that get mixed up

- **Authentication** (authn): *who are you?* Failure: `401`.
- **Authorisation** (authz): *may you do that?* Failure: `403`.

A token can carry both, and that's where misunderstandings begin. A valid token says "this was issued to Ada". It doesn't say that Ada may delete invoice 1042.

## Opaque or self-contained

- **Opaque**: the token is a random string, and the server looks up what it means. To withdraw it, the server deletes the entry.
- **Self-contained** (JWT): the meaning is inside, signed. Nothing has to be looked up, but you cannot withdraw it either.

Rule of thumb: opaque towards the outside, self-contained between your own services.

## Reading a JWT

Three parts with dots: header, content, signature. The standard **claims**:

| Claim | Question you must ask |
|---|---|
| `iss` | Did *my* issuer issue it? |
| `aud` | Was it meant for *me*? |
| `exp`, `nbf` | Is it valid now? (Allow a minute of clock error) |
| `sub` | About whom? A stable number, not the email address, which changes |
| `jti` | Its own number, for a blocklist |
| `scope` | What was granted? |

The most frequent mistake is forgetting `aud`. Then a token which Ada gave to some *game* also opens your *bank*, since the same issuer signed both.

**HS256 or RS256/ES256?** HMAC: anyone who can check a token can also *forge* one, since it's the same key. As soon as several services check, use a key pair: only the login service signs, and the others fetch the public keys from a **JWKS** address. Each key has a number (`kid`), so you can exchange it: publish new → sign with new → wait until old tokens have expired → remove old.

And a JWT is *readable*. No secrets inside. Never paste a production token into a website that decodes it.

## Short access, long refresh

A dilemma: short lifetimes limit damage, and long ones spare the user from logging in. So two tokens:

- **Access token**: 5–15 minutes, goes along with each request.
- **Refresh token**: days or weeks, opaque, goes *only* to the login service, to fetch a new access token.

With **rotation**: every refresh token is valid *once*, and using it gives a new one. What does this bring? If a thief uses a stolen one, then sooner or later the real user presents the same token again. One used twice = theft detected, and the whole family is withdrawn.

```python
import secrets

class Login:
    def __init__(self): self.tokens, self.families = {}, {}             # token -> [family, used?]
    def _issue(self, family):
        token = secrets.token_urlsafe(16)
        self.tokens[token] = [family, False]
        return token
    def login(self, user):
        family = secrets.token_hex(4)
        self.families[family] = user
        return self._issue(family)
    def refresh(self, token):
        entry = self.tokens.get(token)
        if not entry or entry[0] not in self.families: return "log in again"
        family, used = entry
        if used:                                                         # someone has a copy
            user = self.families.pop(family)
            return f"REUSE: all sessions of this login of {user} are closed"
        entry[1] = True
        return self._issue(family)

server = Login()
first = server.login("ada")
phone, laptop = server.login("ada"), first
stolen = first                                                            # malware copies it
thief = server.refresh(stolen);  print("thief refreshes:  ", "gets a new token")
print("Ada refreshes:    ", server.refresh(laptop))
print("thief again:      ", server.refresh(thief))
print("Ada's other device:", "still works" if len(server.refresh(phone)) == 22 else "closed")
```

```output
thief refreshes:   gets a new token
Ada refreshes:     REUSE: all sessions of this login of ada are closed
thief again:       log in again
Ada's other device: still works
```

In real life there's a trap: two browser tabs refresh at the same time, and look like a thief. So allow a grace period of a few seconds, or let only one tab refresh.

## Where to keep it in a browser

| Place | JavaScript can read it (XSS) | Is sent along by itself (CSRF) |
|---|---|---|
| `localStorage` | **yes** | no |
| Cookie `HttpOnly; Secure; SameSite=Lax` | no | mostly prevented |
| Variable in memory | only while the page lives | no |

The best for web applications: *no* token in the browser at all. Your own server keeps the tokens and gives the browser an `HttpOnly` session cookie (**backend for frontend**). On phones: the system's key store (Keychain, Keystore).

## Withdrawing

A user clicks "log out everywhere", an employee is dismissed, or a device is stolen. With JWTs:

1. Give tokens a short lifetime, and block the refresh. A stolen token then works for only a few minutes. This is enough for most applications.
2. Blocklist of `jti`s until they expire. Then you have a lookup again, but a small one.
3. A **version number** for each user: raise it, and all older tokens are invalid.

If you need immediate effect everywhere, you've rebuilt sessions. Then take sessions.

## API keys

For machines. They're passwords that nobody has to remember:

- Generate at least 128 random bits. Never let anyone choose them.
- Give keys a **prefix**: `shop_live_9f3k…`. Then people recognise it, and scanners find it in public code.
- Show it *once*, store only a hash. (A fast hash like SHA-256 is enough here, since a random key can't be guessed. For *passwords* you need a slow one.)
- Rights only as needed, an expiry date, "last used on".
- Allow *two* at the same time, or changing them means downtime.

```python
import hashlib, secrets, zlib

def create(live=True):
    secret = secrets.token_hex(16)
    prefix = f"shop_{'live' if live else 'test'}_"
    return prefix + secret + f"{zlib.crc32((prefix + secret).encode()):08x}"      # checksum, as GitHub does
def looks_real(key): return f"{zlib.crc32(key[:-8].encode()):08x}" == key[-8:]

key = create()
stored = {hashlib.sha256(key.encode()).hexdigest(): {"name": "report job", "scope": {"read"}}}
def who(key): return stored.get(hashlib.sha256(key.encode()).hexdigest())
print(key[:10] + "...", len(key), "characters")
print("found in a public file, is it one of ours?", looks_real(key), looks_real("shop_live_" + "0" * 40))
print("lookup:", who(key)["name"], "| wrong key:", who(create()))
```

```output
shop_live_... 50 characters
found in a public file, is it one of ours? True False
lookup: report job | wrong key: None
```

**Better than keys: no keys.** Cloud machines and CI jobs can prove *who they are* (**workload identity**, OIDC) and exchange it for a token valid for an hour. What doesn't exist can't be stolen.

## Which OAuth flow?

| Who is calling? | Flow |
|---|---|
| A person, in any app | Authorization code + PKCE |
| A server for itself | **Client credentials** |
| A TV or a command line | **Device code**: "enter ABCD-1234 at …" |
| ~~Implicit~~, ~~password~~ | Outdated, don't use |

## If one has leaked

Withdraw the key *first*, and then clean up. Deleting it from the Git history is no solution, because bots read public commits within seconds. Then: what could it do, and what has it done since? If you don't log which key did what, you'll never know.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Authn, authz | Who are you; may you |
| Bearer token | Anyone who has it may use it, as with cash |
| Claim | One statement in a token |
| Access / refresh token | Short, for requests; long, for renewing |
| Rotation, token family | A new one at each use; all from one login |
| JWS, JWE, JWKS | Signed; encrypted; list of public keys |
| Opaque token | Random number without content |
| Introspection | Asking the issuer whether a token is valid |
| BFF | Backend for frontend: server that keeps the tokens |
| DPoP, sender-constrained | Token that works only together with a key |
| Client credentials, device code | Flows for machines; for devices without a keyboard |
| Workload identity | A program proves what it is, without a stored secret |

## Exercises

1. Decode a token of your own with `cut -d. -f2 | tr '_-' '/+' | base64 -d` (JWTs use the URL variant of Base64 without the `=` at the end, so a complaint about the end of the input is harmless). Which claims do you find? Which could be left out?
2. A service checks signature and `exp`, and nothing else. Describe an attack.
3. The signing key has been stolen. What do you do, in which order?
4. Why does a refresh token never go to the ordinary API?

<details><summary>Answers</summary>

2. The attacker runs their own application at the same issuer, has users log in, and presents *their* tokens to your service: `aud` was not checked.
3. New key pair, sign with it, remove the old public key at once (everyone must log in again), then look in the logs for tokens that were never issued.
4. The fewer places it passes, the fewer can lose it. An API that is broken into then only sees tokens that expire in minutes.

</details>

## Going deeper

- "OAuth 2.0 Security Best Current Practice" (RFC 9700).
- "JSON Web Token Best Current Practices" (RFC 8725).
- "API Tokens: A Tedious Survey", Thomas Ptacek (Fly.io). It's funny, and right.
- *OAuth 2 in Action*, Richer and Sanso.
