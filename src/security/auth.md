# Authentication and authorisation

Two words that are constantly mixed up:

- **Authentication** (AuthN): *who* are you?
- **Authorisation** (AuthZ): *what* may you do?

The first is mostly a solved problem, if you take a finished solution. The second is where today's applications most often go wrong.

## Proving who you are

Something you **know** (password), **have** (phone, key), or **are** (fingerprint). **MFA** (multi-factor authentication) combines at least two kinds.

**Passwords.** People use the same one everywhere. So attackers take leaked lists from one site and try them on others (**credential stuffing**). What helps:

- Length rather than special characters. No forced change every 90 days (that yields `Summer2026!`).
- Check against lists of leaked passwords.
- Limit attempts per account *and* per address.
- Store with Argon2id.
- Same message and same duration for "user unknown" and "password wrong".

**One-time codes** (TOTP): your app and the server share a secret, and both compute a code from it and the time.

```python
import hmac, hashlib, struct

def totp(secret: bytes, now: int) -> str:
    digest = hmac.new(secret, struct.pack(">Q", now // 30), hashlib.sha1).digest()
    at = digest[-1] & 15
    number = struct.unpack(">I", digest[at:at + 4])[0] & 0x7FFFFFFF
    return f"{number % 10**6:06}"

print(totp(b"12345678901234567890", 59))          # test value from RFC 6238
print(totp(b"12345678901234567890", 60))
```

```output
287082
359152
```

Better than nothing, but a false site can ask for the code too, and pass it on at once. SMS is weaker still, since phone numbers can be hijacked (**SIM swapping**).

**Passkeys** (WebAuthn, FIDO2) are the real step forward. Your device creates a key pair for each site. To log in, it signs a random number (**challenge**) from the server. Three advantages:

- The server has only the public key. There is nothing worth stealing.
- The browser binds it to the *domain*. On `bank-login.example` there simply is no key. **Phishing is impossible**, not just harder.
- Nothing to remember.

The weak link is then the *recovery*. An account is only as safe as "I have forgotten my password".

## Staying logged in

HTTP has no memory. There are two approaches:

**Session**: the server stores "session 8f3a… = Ada" and gives the browser only the random number as a cookie. To log out, the server deletes the entry.

**Token**, usually a **JWT**: the server signs the data itself and hands it over:

```python
import base64, hashlib, hmac, json

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=")
def unb64(s): return base64.urlsafe_b64decode(s + b"=" * (-len(s) % 4))
KEY = b"only the server knows this"

def sign(claims):
    body = b64(json.dumps({"alg": "HS256"}).encode()) + b"." + b64(json.dumps(claims).encode())
    return body + b"." + b64(hmac.new(KEY, body, hashlib.sha256).digest())

def verify(token, now):
    body, _, tag = token.rpartition(b".")
    if not hmac.compare_digest(unb64(tag), hmac.new(KEY, body, hashlib.sha256).digest()):
        return "forged"
    claims = json.loads(unb64(body.split(b".")[1]))
    return claims if claims["exp"] > now else "expired"

t = sign({"sub": "ada", "exp": 1000})
print(verify(t, now=900))
print(verify(t, now=1100))
forged = t.split(b"."); forged[1] = b64(json.dumps({"sub": "admin", "exp": 9999}).encode())
print(verify(b".".join(forged), now=900))
```

```output
{'sub': 'ada', 'exp': 1000}
expired
forged
```

| | Session | JWT |
|---|---|---|
| Server needs a lookup | yes | no |
| Revoke at once | easy | hard: valid until it expires |
| Contents | hidden | readable by everyone (only signed!) |

For an ordinary web application, take **sessions**. JWTs are for communication between services, with short lifetimes (minutes) and a **refresh token** to get new ones. A well-known hole: libraries that let the *token* dictate the algorithm, and accept `"alg": "none"`. So fix the algorithm on the server.

**Cookie attributes** for a session: `HttpOnly` (JavaScript cannot read it), `Secure` (only over HTTPS), `SameSite=Lax` (not sent along with requests from other sites). And after logging in, always issue a **new** session number (**session fixation**).

## Logging in with someone else

"Sign in with Google" is **OAuth 2** with **OpenID Connect** on top. OAuth was made for *delegation*: this app may read my calendar, without knowing my password.

```text
1. App    -> browser: go to Google, with my client_id, scope, a random "state", a challenge
2. You log in at Google and agree
3. Google -> browser -> App: here is a code (valid once, for a short time)
4. App    -> Google directly: code + verifier   =>   access token, ID token
5. App    -> calendar API: Authorization: Bearer <access token>
```

- Why does it take the detour through the *code*? It passes through the browser's address bar, where others could see it. The token goes directly between servers.
- **PKCE**: the app sends the hash of a random value in step 1, and the value itself in step 4. A stolen code is useless without it.
- **OAuth** says what the app may do. **OIDC** adds the **ID token**, which says who you are.
- **SAML** is the older, XML-based counterpart in companies. **SSO** (single sign-on) means one login for everything.

Check the `redirect_uri` exactly against a list. Most OAuth holes are there.

## Authorisation

The most common hole on the web today is embarrassingly simple. `GET /invoices/1041` shows my invoice. What does `/invoices/1042` show? If the server only checks "is logged in" and not "does it belong to them", then it shows someone else's. It is called **IDOR** or **broken object level authorisation**.

The best protection is structural. Not "load, then check", but put the owner in the query: `WHERE id = ? AND owner = ?`. Then you cannot forget the check.

Models:

- **ACL**: a list for each object of who may do what.
- **RBAC** (role-based): users have roles, and roles have rights.
- **ABAC** (attribute-based): rules over properties, "doctors of the same ward, during their shift".
- **ReBAC** (relationship-based): "anyone who may see the folder may see its files", a search in a graph. Google Drive works like this (paper: Zanzibar).

Rules: deny by default. Check on the server, at each access. Keep the rules in one place. Write tests with *two* users, in which B tries to reach the data of A.

**Confused deputy**: a program with many rights is made to use them for somebody with few. Example: your server fetches a URL given by the user, and the user gives an internal address. (This is **SSRF**, explained in the web chapter.)

Two chapters go deeper: [tokens](tokens.md) (JWT, refreshing, revoking) and [access control at work](access.md) (companies, directories, policies).

## Jargon you can now read

| Term | Meaning |
|---|---|
| AuthN, AuthZ | Who; what is allowed |
| MFA, 2FA | Several factors |
| Passkey, WebAuthn, FIDO2 | Login with a key pair, bound to the domain |
| Bearer token | Anyone who holds it is let in, like cash |
| Claim, scope | Statement in a token; range of rights |
| OAuth, OIDC, SAML | Delegation; identity on top; the older one |
| PKCE | Protects the code in OAuth |
| RBAC, ABAC, ReBAC | By roles, attributes, relationships |
| IDOR, BOLA | Access to objects of others through their number |
| Impersonation | Support staff acting as a user (log it!) |

## Exercises

1. Why are random IDs (UUID) instead of 1041, 1042 not sufficient as protection against IDOR?
2. An employee is dismissed. Their JWT is valid for 24 hours. What are the options?
3. Which attack does `SameSite` prevent, and which one `HttpOnly`?

<details><summary>Answers</summary>

1. They make guessing harder, but IDs leak through links, logs and referrers. They are a second layer, not a check.
2. Short lifetimes with refresh tokens; a blocklist (then you have a lookup after all); change the signing key (everyone is logged out). Or sessions.
3. CSRF: another site triggers actions in your name. XSS: injected script steals the session cookie (though it can still act on the page).

</details>

## Going deeper

- OWASP Cheat Sheets: Authentication, Session Management, Authorization.
- "OAuth 2 Simplified", Aaron Parecki.
- "Zanzibar: Google's Consistent, Global Authorization System" (paper).
