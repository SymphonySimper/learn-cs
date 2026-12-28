# Recovery and logging

"Durability: what is confirmed survives a crash." How is that supposed to work, when a crash can come between any two instructions, and a disk writes only single blocks atomically? The answer, the **write-ahead log**, is one of the most influential ideas in the field. You will meet it again in file systems, message queues and distributed databases.

## The problem

A transaction changes pages 7, 19 and 300. If you write all three to disk at commit:

- It is slow: three random places.
- If the power fails after the second one, the database is broken.

If you only change them in memory and write later, the crash loses confirmed data.

## The write-ahead log

**Before you change something, write down what you are about to do.**

1. Describe each change in a log that only ever grows at the end.
2. At commit: write the log to disk (**`fsync`**). Only *then* confirm.
3. The changed pages get to the disk sometime later.

One sequential write instead of many random ones, so it is *faster and* safer. After a crash, repeat what is in the log.

```python
import json, os, tempfile, zlib

class Store:
    def __init__(self, path):
        self.data, self.path = {}, path
        self.recover()
        self.log = open(path, "ab")

    def recover(self):
        if not os.path.exists(self.path): return
        pending = {}
        for line in open(self.path, "rb"):
            check, _, body = line.rstrip(b"\n").partition(b" ")
            if not check or int(check, 16) != zlib.crc32(body): break     # torn write: the end
            tx, key, value = json.loads(body)
            if key is None: self.data.update(pending.pop(tx, {}))         # commit record
            else: pending.setdefault(tx, {})[key] = value

    def append(self, record):
        body = json.dumps(record).encode()
        self.log.write(b"%08x %s\n" % (zlib.crc32(body), body))

    def transaction(self, tx, changes, crash=False):
        for k, v in changes.items(): self.append([tx, k, v])
        if crash: self.log.flush(); return "crashed before commit"
        self.append([tx, None, None])
        self.log.flush(); os.fsync(self.log.fileno())     # from here on it is durable
        self.data.update(changes)
        return "ok"

path = os.path.join(tempfile.mkdtemp(), "wal")
s = Store(path)
print(s.transaction(1, {"A": 50, "B": 50}))
print(s.transaction(2, {"A": 0, "B": 100}, crash=True))
with open(path, "ab") as f: f.write(b"1234abcd [3, \"A\", 9")   # power fails in mid-write
print("after restart:", Store(path).data)
```

```output
ok
crashed before commit
after restart: {'A': 50, 'B': 50}
```

Transaction 2 has no commit record, and so it never happened. The checksum detects the half-written line.

## Undo and redo

Large transactions do not fit into memory. So databases may write changed pages *before* commit. After a crash, there may be things on the disk that must go away again.

| | Pages only after commit | Pages also before |
|---|---|---|
| **Pages at commit at the latest** | nothing to do (but slow) | undo |
| **Pages whenever** | redo | **undo and redo** |

The most flexible, bottom right ("steal, no-force"), is what most do. The method is called **ARIES** (IBM, 1992):

1. **Analysis**: go through the log. Which transactions were open, which pages dirty?
2. **Redo**: repeat *everything*, including the unfinished. Now the state is exactly that of the crash.
3. **Undo**: undo the unfinished ones, backwards. This is logged as well, in case it crashes *again*.

Each page carries the number of the last log record that changed it (**LSN**). So you can tell whether a record has already been applied. So repeating is idempotent (doing it twice changes nothing).

PostgreSQL needs no undo: the old versions are still in the table (MVCC), and uncommitted ones are simply invisible.

## Checkpoints

Without an end, the log would grow for ever, and recovery would take days. A **checkpoint** writes all dirty pages. Recovery can start from there, and older log can be deleted. If you do this often, recovery is fast, but there is more to write. If you do it seldom, it is the reverse.

## `fsync`, the hard truth

`write` puts the data only into the kernel's cache. `fsync` forces it to disk, and takes 0.1–10 ms. That limits the number of commits per second.

- **Group commit**: collect the commits of several transactions and make *one* `fsync` for all. At high load, this gives a factor of ten or more.
- **Asynchronous commit**: confirm before `fsync`. In a crash, the last few milliseconds are missing, but nothing is broken. Fine for page views, not for payments.
- **Torn pages**: a page of 8 KB may be written half. Remedy: put the entire page into the log at its first change after a checkpoint.
- In 2018 it emerged that Linux discarded data after a *failed* `fsync` and reported success at the next one ("fsyncgate"). PostgreSQL now crashes deliberately in this case and recovers from the log.

To replace a file safely: write a new one, `fsync` it, `rename`, then `fsync` the folder.

## The log is the database

If the log contains everything, then the tables are only a *cache* of its current state. This view opens up a lot:

- **Replication**: send the log to a second server, which applies it too.
- **Point-in-time recovery**: old backup + log up to 14:03, just before somebody forgot the `WHERE`.
- **Change data capture** (CDC): other systems (search, analytics, cache) read along. Debezium does this.

## Backups

- Replication is **not** a backup: `DROP TABLE` is replicated in milliseconds.
- **RPO**: how much data may you lose (in time)? **RTO**: how long may recovery take?
- `pg_dump` (logical) for small ones, base backup + log (physical) for large ones.
- Test the restore, automatically, every week.

## Jargon you can now read

| Term | Meaning |
|---|---|
| WAL, redo log, journal | Write-ahead log |
| fsync, flush | Force it onto the disk |
| Checkpoint | Point from which recovery starts |
| LSN | Position in the log |
| Steal / no-force | Pages may go before commit / need not go at commit |
| Torn write | Half-written block |
| PITR | Recovery to a point in time |
| RPO, RTO | Tolerable loss; tolerable duration |
| CDC | Passing on changes to others |

## Exercises

1. Why must the log go to disk before the page, never after it?
2. An `fsync` takes 2 ms. How many commits per second are possible with one connection? How many with group commit and 50 connections?
3. The store above has a log that grows for ever. Build in a checkpoint.

<details><summary>Answers</summary>

1. Otherwise there could be a change on disk of which nobody knows that it belongs to an unfinished transaction.
2. 500. In the best case about 50 × 500 = 25,000.
3. Write `data` to a new file, `fsync`, `rename`, then begin an empty log. At the start: read the file, then the log. If it crashes between `rename` and emptying the log, records are applied twice. That is harmless, because "set A to 50" is idempotent.

</details>

## Going deeper

- "The Log: What every software engineer should know", Jay Kreps. Read this.
- "Files are hard", Dan Luu.
- *Database Internals*, chapter 5.
