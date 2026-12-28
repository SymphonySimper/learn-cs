# NoSQL and when to use it

Around 2009, web companies had more data than one computer could hold. The relational databases of the time could not be distributed well. So they built other ones that gave up a part of the abilities: joins, transactions, a fixed schema. This movement was called **NoSQL**. The hype is over, and useful tools have remained.

## What changes

In the relational model, you store facts, and any question is possible. In most NoSQL systems you begin with the **questions**, and store the data so that each question is *one* access.

The database gets simpler, and the application more complicated. Everything you had for free (uniqueness, consistency between tables, new questions) is now your own work.

## The families

**Key–value.** This is a huge hash table with `get(key)` and `put(key, value)`. It is very fast and easy to distribute, but you cannot search inside the values. Examples are Redis/Valkey (in memory, with lists, sets and sorted sets), DynamoDB, and etcd (small and strongly consistent, for configuration). Use it for sessions, caches, counters and rate limits.

**Documents.** The value is JSON, and the database can look inside. Examples are MongoDB, Firestore and CouchDB. Things that are read together are stored together.

```text
{ "_id": 17, "customer": {"name": "Ada", "city": "London"},
  "lines": [ {"item": "tea", "count": 2, "price": 4} ] }
```

Embed or refer? Embed what belongs to it and stays bounded (lines of an order). Refer to what is shared or grows without limit (all comments of a user).

**Wide column.** Examples are Cassandra, ScyllaDB, HBase and Bigtable. A key has two parts. The **partition key** decides which machine holds the row, and the **clustering key** decides the order of the rows there. This is ideal for "the last 50 messages of chat X". These databases are built on LSM-trees, so they can take in a very large number of writes.

**Graph.** An example is Neo4j. It stores nodes and edges, for questions over many steps: "friends of friends who know somebody at company X". For two or three steps, SQL with recursion is enough.

**Time series.** InfluxDB, Prometheus, TimescaleDB. Values with a time: compressing strongly, summarising old ones, deleting whole periods.

**Vector.** Pgvector, Qdrant and others: nearest neighbours of embeddings.

**Search.** Elasticsearch and OpenSearch have a chapter of their own.

## Modelling by questions

A chat in a wide-column store. Question: "the newest messages in a room".

```python
import bisect

class WideColumn:
    def __init__(self, nodes): self.nodes = [{} for _ in range(nodes)]
    def _node(self, partition): return self.nodes[sum(partition.encode()) % len(self.nodes)]
    def put(self, partition, cluster, value):
        bisect.insort(self._node(partition).setdefault(partition, []), (cluster, value))
    def last(self, partition, n):                     # one node, one contiguous piece
        return self._node(partition).get(partition, [])[-n:][::-1]
    def everywhere(self, test):                       # any other question: ask all
        return [v for node in self.nodes for rows in node.values() for _, v in rows if test(v)]

db = WideColumn(nodes=3)
for t, (room, who, text) in enumerate([("rust", "ada", "hi"), ("rust", "bob", "hello"),
                                       ("tea", "ada", "milk?"), ("rust", "ada", "bye")]):
    db.put(room, t, (who, text))
print(db.last("rust", 2))
print(db.everywhere(lambda v: v[0] == "ada"))
```

```output
[(3, ('ada', 'bye')), (1, ('bob', 'hello'))]
[('ada', 'hi'), ('ada', 'bye'), ('ada', 'milk?')]
```

The second question, "everything by Ada", needs all machines. If you ask it often, you store each message *a second time*, by user. The double writing, and what happens if one of them fails, is your job.

**Hot partition**: a celebrity's room receives a thousand times as much as others, and all of it lands on one machine. The remedy is to split the key (`room#2026-01-14`, or `room#0…9`).

## "Schemaless"

There is always a schema. If not in the database, it is scattered over the code: `if "city" in doc`, `if isinstance(address, str)`. **Schema on read** instead of **schema on write**. That is flexible for a prototype, and after five years there are seven forms of the same document.

## BASE

Set against ACID, half as a joke: *basically available, soft state, eventually consistent*. If nobody writes any more, all copies *sometime* agree. Until then you may read outdated values. What that means exactly is the subject of the next part.

## Meanwhile

Both sides have moved towards each other. PostgreSQL has JSON with indexes. MongoDB has transactions and joins. And **distributed SQL** (Spanner, CockroachDB, YugabyteDB, TiDB) offers both: SQL with real transactions over many machines, at the price of higher latency per write.

## Two more specialists

**Time-series databases** (InfluxDB, TimescaleDB, Prometheus, VictoriaMetrics): measured values with a time. Three things are special: only appended, almost always read by period, and old data may become coarser. So they store in blocks by time (deleting = throwing away a block), and compress enormously: the time differs from the last one by the same step, so store the *difference of the difference*, usually 0. Values: XOR with the previous one. From 16 bytes per point, about 1.4 are left (Facebook's *Gorilla*). **Downsampling**: seconds for a week, minutes for a year. The trap is **cardinality**: every combination of labels is a series of its own. A label `user_id` with a million values brings the system down.

**Memcached**: only key → bytes, only in memory, several threads. Redis can do more (structures, persistence, scripts). For a mere cache, both are fine.

## How to choose

1. Begin with PostgreSQL. One machine today manages terabytes and tens of thousands of transactions per second. That is enough for almost every company.
2. Add a cache (Redis) if reading becomes tight, and an object store (S3) for files.
3. A special database if a *measured* problem demands it, and the questions are known and stable.

Each additional database is one more thing that needs backups, updates, monitoring and knowledge, and must be kept in agreement with the rest. "One Postgres for everything" is a surprisingly good answer for a long time.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Access pattern | The questions that must be fast |
| Partition key, sort key | On which machine; in which order |
| Single-table design | Everything in one DynamoDB table, by clever keys |
| Scatter-gather | Ask all, collect |
| Hot partition | One part gets most of the load |
| Eventually consistent | Equal sometime |
| TTL | Deleted automatically after a time |
| Polyglot persistence | Several kinds of databases side by side |
| NewSQL, distributed SQL | SQL and transactions over many machines |
| Time-series database | For measured values over time |
| Cardinality | Number of different series or values |
| Downsampling | Making old data coarser |

## Exercises

1. Which kind: (a) shopping cart, (b) bank accounts, (c) temperature of 10,000 sensors per second, (d) login sessions?
2. Model a blog for a document database. Where do the comments go?
3. A colleague wants MongoDB "because our data has no fixed schema". What do you ask?

<details><summary>Answers</summary>

1. (a) key–value or relational. (b) relational. (c) time series. (d) key–value with TTL, or simply a table.
2. If there are few, in the post. If there may be thousands, in their own collection with `post_id`, and perhaps the newest three copied into the post.
3. Which questions will you ask of the data? What does the program do if a field is missing? And do you know `JSONB` in PostgreSQL?

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapters 2 and 6.
- "Dynamo: Amazon's Highly Available Key-value Store" and "Bigtable" (papers).
- *Seven Databases in Seven Weeks*, Perkins, Redmond and Wilson.
