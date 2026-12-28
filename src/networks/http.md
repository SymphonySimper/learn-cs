# HTTP

HTTP is the language of the web, and of nearly every API. A client asks, and a server answers. At its core it is so simple that you can type it by hand.

## A request and its response

```text
GET /books/42?lang=en HTTP/1.1          method, path, version
Host: shop.example                      headers
Accept: application/json
                                        empty line
```

```text
HTTP/1.1 200 OK                         status
Content-Type: application/json
Content-Length: 27
Cache-Control: max-age=60

{"id":42,"title":"Networks"}
```

Text, lines, an empty line, and then the **body**. `curl -v https://example.org` shows both sides.

HTTP is **stateless**: each request stands alone, and the server need not remember the previous one. So any server of a group can answer any request. That is the foundation of scaling on the web.

## Methods

| Method | Meaning | Safe | Idempotent |
|---|---|---|---|
| GET | read | yes | yes |
| HEAD | like GET, headers only | yes | yes |
| PUT | put this here, replacing the old | no | yes |
| DELETE | delete | no | yes |
| POST | process this (create, trigger) | no | **no** |
| PATCH | change a part | no | not necessarily |
| OPTIONS | what is allowed? | yes | yes |

**Safe**: changes nothing. **Idempotent**: twice has the same effect as once. This is not pedantry. Browsers, proxies and libraries repeat GETs on their own, and crawlers follow every link. If you delete things with a GET link, you will one day find everything deleted.

If the answer to a POST gets lost, you do not know whether the order was placed. The solution: the client sends an **idempotency key**, and the server recognises repeats.

## Status codes

- **2xx** worked: 200 OK, 201 Created, 202 Accepted (will be done later), 204 No Content.
- **3xx** elsewhere: 301/308 permanently, 302/307 for now, 304 Not Modified. (Browsers turn POST into GET at 301/302. 307 and 308 keep the method.)
- **4xx** your fault: 400 malformed, 401 *who are you?*, 403 *you may not*, 404, 409 conflict, 422 understood but invalid, 429 too many requests.
- **5xx** our fault: 500, 502 (the server behind me answered nonsense), 503 overloaded, 504 (the server behind me did not answer in time).

502 and 504 come from the proxy in front of the application. So look at the application *behind* it.

Clients may retry 5xx and 429, with backoff. Retrying a 4xx is pointless.

## Headers worth knowing

- `Host`: many sites can share one address.
- `Content-Type`: what the body is. `Accept`: what kind of answer I want.
- `Content-Encoding: gzip` or `br`, `zstd`: compressed.
- `Authorization: Bearer ...`: identity.
- `Set-Cookie`, `Cookie`: the server gives the client a small piece of data, and the browser returns it with each request. This is how sessions arise on a stateless protocol.
- `Location`: where to, for redirects.
- `Range: bytes=1000-`: used to resume a download, or to jump in a video.

## Caching

The fastest request is one that is never sent.

- `Cache-Control: max-age=3600`: use the copy for an hour without asking.
- `no-cache`: may be stored, but ask before each use. `no-store`: do not store. (Yes, the names are bad.)
- `private`: only the browser, no shared cache. Forgetting it for personal pages has shown customers the accounts of others.
- **Validation**: the server gives an `ETag`, a fingerprint. The client asks later with `If-None-Match`, and gets a **304** without a body if nothing has changed.

The usual recipe: files with a hash in the name (`app.3f9a1c.js`) may be cached for a year, `immutable`, as a new version has a new name. The HTML page that refers to them gets `no-cache`.

## Versions

**HTTP/1.1** (1997). On each connection, one request follows another. If the first is slow, the rest wait. Browsers open six connections as a workaround.

**HTTP/2** (2015). Binary frames. Many **streams** share one connection (**multiplexing**), and headers are compressed. But below there is still TCP: one lost packet halts all streams.

**HTTP/3** (2022). Runs over **QUIC**, which builds on UDP. Streams are independent also in case of loss, encryption is built in, connection and encryption take one RTT together, or none for known servers. A connection has an ID, so it survives the change from Wi-Fi to mobile. Why does it use UDP? Middleboxes let nothing else through but TCP and UDP, and new TCP features take a decade to arrive in operating systems.

The meaning (methods, status, headers) is the same in all versions.

## A server by hand

```rust
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

fn handle(stream: TcpStream) -> std::io::Result<()> {
    let mut reader = BufReader::new(&stream);
    let mut line = String::new();
    reader.read_line(&mut line)?;                      // GET /path HTTP/1.1
    let path = line.split(' ').nth(1).unwrap_or("/").to_string();
    loop {                                             // skip headers up to the empty line
        let mut h = String::new();
        if reader.read_line(&mut h)? == 0 || h == "\r\n" { break; }
    }
    let (status, body) = match path.as_str() {
        "/" => ("200 OK", "hello\n".to_string()),
        p if p.starts_with("/hi/") => ("200 OK", format!("hi, {}\n", &p[4..])),
        _ => ("404 Not Found", "nothing here\n".to_string()),
    };
    write!(&stream, "HTTP/1.1 {status}\r\nContent-Type: text/plain\r\n\
                     Content-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len())
}

fn get(addr: &str, path: &str) -> std::io::Result<String> {
    let mut s = TcpStream::connect(addr)?;
    write!(s, "GET {path} HTTP/1.1\r\nHost: localhost\r\n\r\n")?;
    let mut answer = String::new();
    s.read_to_string(&mut answer)?;
    Ok(answer)
}

fn main() -> std::io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:0")?;  // port 0: any free one
    let addr = listener.local_addr()?.to_string();
    thread::spawn(move || {
        for s in listener.incoming().flatten() { thread::spawn(|| handle(s)); }
    });
    for path in ["/hi/ada", "/nope"] {
        let answer = get(&addr, path)?;
        println!("{} | {}", answer.lines().next().unwrap(), answer.lines().last().unwrap());
    }
    Ok(())
}
```

```output
HTTP/1.1 200 OK | hi, ada
HTTP/1.1 404 Not Found | nothing here
```

What a real server has in addition: limits for the length of lines and headers, timeouts (otherwise 1000 clients that send one byte per minute block everything, an attack called **Slowloris**), `keep-alive`, chunked bodies, decoding of `%20`, and protection against `../` in paths. For production, use a tested library.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Stateless | Each request can be understood on its own |
| Idempotent | Repeating does no harm |
| Header, body, payload | Data about the message; its contents |
| Keep-alive | Reusing the connection |
| Multiplexing | Several streams on one connection |
| QUIC | Transport over UDP with encryption, base of HTTP/3 |
| ETag, conditional request | Fingerprint; "only if it changed" |
| Chunked, streaming | A body whose length is not known in advance |
| 0-RTT | Data with the very first packet (can be replayed by attackers) |

## Exercises

1. 401 or 403: a logged-in user opens somebody else's invoice? What speaks for 404?
2. Which headers do you send for (a) a logo with a hash in its name, (b) an account balance, (c) a news front page?
3. Add `keep-alive` to the server above. What do you need `Content-Length` for now?
4. Users report 504 for one report. What is happening, and what are the solutions?

<details><summary>Answers</summary>

1. 403. A 404 does not reveal that the invoice exists.
2. (a) `max-age=31536000, immutable`. (b) `private, no-store`. (c) `max-age=30`, perhaps with `stale-while-revalidate`.
3. Loop in `handle` until the client closes. Without the length, the receiver would not know where one response ends and the next begins.
4. The application takes longer than the proxy is willing to wait. Make it faster, or do the work in the background: 202 with a link where the result will be.

</details>

## Going deeper

- MDN Web Docs on HTTP: the best reference.
- *High Performance Browser Networking*, for the versions.
- RFC 9110 (semantics) and RFC 9111 (caching), surprisingly readable.
