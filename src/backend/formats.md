# Data formats: JSON, YAML, Protobuf and the rest

In memory, an object is a tangle of pointers. A wire or a file only knows a sequence of bytes. Turning one into the other is **serialising** (*marshalling, encoding*), and back is **deserialising** (*parsing*). Everyone does it every day, and few think about it until a number arrives as a different number.

## The map

| | Readable | Schema | For |
|---|---|---|---|
| **JSON** | yes | optional | web APIs, logs |
| **CSV** | yes | no | exchange of tables, Excel |
| **YAML, TOML** | yes | no | configuration by hand |
| **XML** | more or less | optional | documents, older systems, office files |
| **Protobuf, Thrift** | no | required | services among themselves |
| **Avro** | no | travels along | streams, archives |
| **MessagePack, CBOR** | no | no | "JSON, but smaller"; devices |
| **Parquet, Arrow** | no | contained | analysis: columns on disk; in memory |
| **FlatBuffers, Cap'n Proto** | no | required | reading without unpacking: games |

Three questions decide: does a *person* read it? Do both sides know the *schema*? Must old and new versions understand one another?

## JSON's traps

```js
console.log(JSON.parse('{"id": 9007199254740993}').id);                    // an ID from a database
console.log(JSON.stringify({ a: undefined, b: NaN, c: new Date(0), d: 10n === 10n, e: [undefined] }));
console.log(JSON.parse('{"role": "user", "role": "admin"}').role);          // twice the same key
console.log(0.1 + 0.2, JSON.stringify({ price: 0.1 + 0.2 }));
```

```output
9007199254740992
{"b":null,"c":"1970-01-01T00:00:00.000Z","d":true,"e":[null]}
admin
0.30000000000000004 {"price":0.30000000000000004}
```

- **Numbers**: the standard doesn't set a size. JavaScript reads everything as a 64-bit float, exact only up to 2⁵³. Large **IDs belong in strings**. Money as an integer in cents, or as a string.
- **`undefined` disappears and `NaN` becomes `null`**, without an error.
- **No date.** Agree on ISO 8601 with a time zone.
- **No binary data.** Base64 makes them a third larger.
- **`null` ≠ missing.** With `PATCH`: "delete the phone number" or "unchanged"? Define it.
- **Duplicate keys** aren't forbidden, and each parser takes another one. If the checking service reads the first and the executing one the last, that's a security hole.
- No comments, no trailing comma. That is why JSON5 and JSONC exist for configuration.
- **NDJSON / JSON Lines**: one object per line. For logs and streams, since you needn't read everything to the end.

**JSON Schema** describes what's allowed. Check at the *boundary* of your system, and work with proper types inside ("parse, don't validate").

## CSV: not a format, but a family

Is the separator a comma or a semicolon? What if the text contains a comma, or a line break? Which character encoding is it? Is `007` a number? Excel turns the gene name `MARCH1` into a date. In 2020, human genes were renamed because of it (now `MARCHF1`).

So never split the lines by hand:

```python
import csv, io
line = '7,"Tea, green","He said ""hm"""\n'
print(line.strip().split(","))
print(next(csv.reader(io.StringIO(line))))
```

```output
['7', '"Tea', ' green"', '"He said ""hm"""']
['7', 'Tea, green', 'He said "hm"']
```

And if a cell begins with `=`, Excel executes it as a formula. With exports of user input, that's an attack (**CSV injection**).

## YAML's surprises

YAML wants to guess what you mean. This is roughly the rule from version 1.1, which many programs still use:

```python
import re
def yaml11(s):
    if re.fullmatch(r"(?i)y|n|yes|no|on|off|true|false", s): return s.lower() in ("y", "yes", "on", "true")
    if re.fullmatch(r"0[0-7]+", s): return int(s, 8)
    if re.fullmatch(r"[1-9]\d?(:[0-5]\d)+", s):
        n = 0
        for p in s.split(":"): n = n * 60 + int(p)                 # base 60, for times
        return n
    for t in (int, float):
        try: return t(s)
        except ValueError: pass
    return s
for key, value in {"country": "NO", "version": "3.10", "ports": "22:22", "mode": "0644", "time": "1:30:00", "name": "web"}.items():
    print(f"{key}: {value:<6} -> {yaml11(value)!r}")
```

```output
country: NO     -> False
version: 3.10   -> 3.1
ports: 22:22  -> 1342
mode: 0644   -> 420
time: 1:30:00 -> 5400
name: web    -> 'web'
```

Norway is false, version 3.10 becomes 3.1, and a port mapping becomes 1342, because `a:b` was read as a number in base 60. In version 1.2 there's a new one: a commit hash such as `12e4` is the number 120000. So: **put quotation marks around strings**. Version 1.2 repaired much of it, but not all tools follow. Added to that are indentations that change the meaning, and loaders that can create arbitrary objects (always `safe_load`).

Why does everyone use it anyway? Comments, little noise, multi-line texts. **TOML** is the stricter alternative for flat configuration. If the configuration gets loops and conditions, you've invented a bad programming language. Then use a real one (CUE, Dhall, Pkl, or simply Python that prints JSON).

## Binary with a schema

`{"id":150,"item":"tea"}` has 23 bytes. In Protobuf, it looks like this:

```python
def varint(n):
    out = b""
    while n > 127: out += bytes([n & 127 | 128]); n >>= 7
    return out + bytes([n])
def encode(fields):                                          # field number, value
    out = b""
    for number, v in fields:
        if isinstance(v, int): out += varint(number << 3 | 0) + varint(v)
        else: out += varint(number << 3 | 2) + varint(len(v.encode())) + v.encode()
    return out
def decode(data, names):
    def read(i):
        n = shift = 0
        while True:
            b = data[i]; n |= (b & 127) << shift; shift += 7; i += 1
            if b < 128: return n, i
    i, known, unknown = 0, {}, []
    while i < len(data):
        tag, i = read(i); value, i = read(i)
        if tag & 7 == 2: value, i = data[i:i + value].decode(), i + value
        if tag >> 3 in names: known[names[tag >> 3]] = value
        else: unknown.append(tag >> 3)
    return known, unknown

new = encode([(1, 150), (2, "tea"), (3, 12)])                 # the new sender also has a field 3
print(new.hex(" "), f"({len(new)} bytes)")
print("old reader:", decode(new, {1: "id", 2: "item"}))
print("new reader, old message:", decode(encode([(1, 7)]), {1: "id", 2: "item", 3: "count"}))
```

```output
08 96 01 12 03 74 65 61 18 0c (10 bytes)
old reader: ({'id': 150, 'item': 'tea'}, [3])
new reader, old message: ({'id': 7}, [])
```

Names aren't sent, only numbers. The type in the last three bits says how much to *skip*, even if you don't know the field. This is what makes change possible.

## Growing without breaking

Sender and receiver are never updated at the same moment. And data in a queue or archive were written by *yesterday's* program.

- **Backward compatible**: new code reads old data. (Almost always needed.)
- **Forward compatible**: old code reads new data. (Needed with gradual rollouts and in going back.)

| Change | Safe? |
|---|---|
| Add an optional field | yes, both ways, if unknown ones are ignored |
| Add a required field | no |
| Remove a field | only if nobody needs it; *never* reuse its number |
| Rename | Protobuf: fine on the wire. JSON: it's remove + add |
| Change a type | usually not. New field, write both, switch over, remove the old |
| New value in an enum | dangerous: what does the old reader do with it? Provide "unknown" |

**Avro** goes another way: no numbers in the data, but the writer's schema is available to the reader, and both are matched by name. With Kafka, a **schema registry** keeps all versions, and refuses incompatible ones.

An old piece of advice, "be liberal in what you accept" (**Postel's law**), is now disputed: if you tolerate mistakes, others will depend on them.

## Without unpacking

Parsing JSON often costs more than the actual work. **FlatBuffers** and **Cap'n Proto** arrange the bytes so that you can read a field directly from the buffer (**zero-copy**). **Arrow** does this for whole columns: Python, Rust and a database can look at the *same* memory without converting.

Price: more bytes, more complicated writing, and care with data from outside: offsets must be checked.

## Signing

A signature covers *bytes*. `{"a":1,"b":2}` and `{ "b": 2, "a": 1 }` mean the same, but have different hashes. Two ways: a **canonical** form (sorted keys, no spaces, fixed number format), which is hard to get exactly right, or the better way: sign the *received bytes*, and don't parse and rewrite before checking. JWTs do it like this ([tokens](../security/tokens.md)).

## Safety

Never deserialise foreign data with formats that create *objects* (Python's `pickle`, Java serialisation, PHP `unserialize`): that's running someone else's code. Limit size and depth: 100,000 opening brackets bring many parsers down. In XML, switch off external entities (**XXE**), and beware of the **billion laughs**: entities that multiply themselves.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Serialise, marshal, encode | Object → bytes |
| Schema, IDL | Description of the form; language for it |
| Varint, zigzag | Small numbers short; the same for negative ones |
| TLV | Type, length, value: the usual binary pattern |
| Self-describing | Contains its own schema or names |
| Backward / forward compatible | New reads old; old reads new |
| Schema registry | Central store of versions |
| Zero-copy | Reading without unpacking |
| Canonical form | Exactly one spelling per value |
| Endianness | Order of the bytes in a number |
| NDJSON | One JSON object per line |
| XXE, billion laughs | XML attacks |

## Exercises

1. Which format would you take for: a public API; a sensor with 50 bytes per message; ten years of archived events; a configuration that customers edit?
2. In the Protobuf program, encode -1 as an unsigned 64-bit number (2⁶⁴ − 1). How many bytes? What does *zigzag* do about it?
3. A field `status` gets the new value "partially refunded". In what order do you deliver what?

<details><summary>Answers</summary>

1. JSON; CBOR or Protobuf; Avro or Parquet (schema included); TOML, or YAML with a schema check.
2. Ten. Zigzag maps 0, −1, 1, −2 … to 0, 1, 2, 3 …, so that small negative numbers stay short.
3. First all *readers* (they must cope with the new value), then the writers. The reverse when removing.

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapter 4.
- "Parsing JSON is a Minefield", Nicolas Seriot.
- "The YAML document from hell", Ruud van Asseldonk.
- The Protobuf documentation, "Encoding".
