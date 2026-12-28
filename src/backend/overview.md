# What a back end does

A user presses a button. Somewhere, a program receives this, checks whether it is allowed, changes data, and answers. This program, everything around it, and its operation is the **back end**. This part joins networks, databases and distributed systems into something that works.

## The life of a request

```text
browser -> DNS -> CDN -> load balancer -> [ application ] -> database
                                              |    |-> cache
                                              |-> queue -> workers
```

Within the application, nearly always the same steps:

1. **Accept**: parse HTTP, limit the size.
2. **Middleware**: things for all requests: log, trace ID, rate limit, authentication.
3. **Route**: which function is responsible?
4. **Validate**: does the input have the right form?
5. **Authorise**: may this user do *this* with *this* object?
6. **Do the work**: the business rules.
7. **Store**, in a transaction.
8. **Answer**, and hand slow things to the background.

Here is the whole thing in miniature. Middleware is just functions around functions, from the chapter on functional programming:

```rust
use std::collections::HashMap;

struct Request { method: &'static str, path: &'static str, user: Option<&'static str>, body: &'static str }
#[derive(Debug)]
struct Response { status: u16, body: String }

type Handler = Box<dyn Fn(&Request) -> Response>;

fn reply(status: u16, body: impl Into<String>) -> Response { Response { status, body: body.into() } }

fn with_log(next: Handler) -> Handler {
    Box::new(move |r| {
        let answer = next(r);
        println!("{} {} -> {}", r.method, r.path, answer.status);
        answer
    })
}
fn with_login(next: Handler) -> Handler {
    Box::new(move |r| if r.user.is_some() { next(r) } else { reply(401, "who are you?") })
}

/// Parse, don't validate: afterwards the type guarantees that it is correct.
struct Quantity(u32);
impl TryFrom<&str> for Quantity {
    type Error = String;
    fn try_from(s: &str) -> Result<Self, String> {
        match s.trim().parse() {
            Ok(n) if (1..=100).contains(&n) => Ok(Quantity(n)),
            _ => Err(format!("quantity must be 1 to 100, not {s:?}")),
        }
    }
}

fn order(r: &Request) -> Response {
    match Quantity::try_from(r.body) {
        Ok(Quantity(n)) => reply(201, format!("{} ordered {n}", r.user.unwrap())),
        Err(message) => reply(422, message),
    }
}

fn main() {
    let mut routes: HashMap<(&str, &str), Handler> = HashMap::new();
    routes.insert(("POST", "/orders"), with_login(Box::new(order)));
    routes.insert(("GET", "/health"), Box::new(|_| reply(200, "fine")));
    let app = with_log(Box::new(move |r| match routes.get(&(r.method, r.path)) {
        Some(handler) => handler(r),
        None => reply(404, "no such page"),
    }));
    let send = |user, body| app(&Request { method: "POST", path: "/orders", user, body });
    println!("   {}", send(None, "3").body);
    println!("   {}", send(Some("ada"), "3").body);
    println!("   {}", send(Some("ada"), "-3").body);
}
```

```output
POST /orders -> 401
   who are you?
POST /orders -> 201
   ada ordered 3
POST /orders -> 422
   quantity must be 1 to 100, not "-3"
```

In real life you use a framework (Axum, FastAPI, Express, Rails, Spring, Go's `net/http`). They all contain these parts.

## Stateless

The rule that makes everything else easier: **an application process keeps nothing that would be missed.** Sessions, uploads and counters go to the database, cache or object store. Then you can add, remove, and restart processes at will, and any of them can answer any request.

## Configuration

What differs between development and production (addresses, passwords) comes from outside, usually through environment variables. The same program runs everywhere. Secrets from a secret store, and never in Git. Check everything at the start and *stop* if something is missing, instead of failing at the first customer.

The **twelve-factor app** collects such rules.

## Layers in the code

```text
HTTP handler    knows requests and answers, no rules
service         knows the rules, neither HTTP nor SQL
repository      knows SQL
```

A small application does not need all of this. The part worth protecting is the middle: rules that can be tested without a server and a database.

## Work in the background

Everything the user need not wait for: mails, thumbnails, reports, calls to slow partners. Put a job in a queue and answer with 202. The workers need: repetition with backoff, idempotency, a limit on duration, and a place for hopeless cases.

**Scheduled jobs** (cron): what if two servers both start the nightly run? What if one takes longer than a day? A lock, and an entry "last successful run" that is monitored.

## Shutting down properly

At each update the process gets **SIGTERM**. Then: accept no new requests, finish the running ones, close connections, end. Otherwise each deployment produces a handful of errors.

## Which language?

The bottleneck is nearly always the database, and not the language. Take what the team knows and what has good libraries. Go, Java/Kotlin, C#, TypeScript, Python, Ruby, Elixir: with each of these, large companies have been built. Rust is worthwhile where memory, latency or correctness are especially important.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Endpoint, route, handler | Address and the function behind it |
| Middleware, interceptor | Code around all requests |
| Stateless | Nothing in the process that would be missed |
| DTO | Object only for transfer |
| Business logic, domain logic | The actual rules |
| Dependency injection | Passing in what is needed, instead of fetching it |
| Worker, job, cron | Background process; its task; by timetable |
| Graceful shutdown | Finish what has been begun |
| BFF | Backend for frontend: one server per kind of client |

## Exercises

1. In which order: rate limit, authentication, validation, authorisation? Why?
2. A user uploads a profile picture, and the server saves it in `./uploads`. When does that break?
3. Extend the program: a middleware that limits each user to 2 requests. Where does the counter live, once there are three servers?

<details><summary>Answers</summary>

1. A rough limit by address first (it protects the expensive login), authentication, a limit per user, validation of form, then authorisation (which needs the object's ID). Details vary.
2. With the second server, at the next deployment, with a full disk. Object store.
3. In a shared place such as Redis with an expiry time. Or approximately: each server a third.

</details>

## Going deeper

- 12factor.net.
- *Zero To Production In Rust*, Luca Palmieri: builds a complete back end with tests and deployment.
- *Web Application Security*, and the security part of this book.
