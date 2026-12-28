# Storage engines: pages, B-trees and LSM-trees

Beneath SQL, somebody has to put bytes on a disk so that they can be found again. That is the **storage engine**. There are two great families, and which one you have determines what your database does well.

## The starting point

You remember from the machine part: a disk reads *blocks*. One byte costs as much as 4096. A random access on an SSD takes about 100 µs, a thousand times longer than memory. So the currency is **the number of blocks touched**.

The simplest engine: append each change to the end of a file. Writing is as fast as it can be. Reading requires going through everything. Every engine is a compromise between these two.

## Pages

A database divides its file into **pages** of 4 to 16 KB. A row's address is (page, slot).

```text
+--------+-----------------+            +-------+-------+-------+
| header | slot1 slot2 ... | free space | row 3 | row 2 | row 1 |
+--------+-----------------+            +-------+-------+-------+
            grows ->                               <- grows
```

In this **slotted page**, the slots point to the rows. Rows may be moved around within the page without their address changing.

Pages in memory are held by the **buffer pool**. It evicts like the operating system's page cache, but knows more: that a complete scan should not push out everything else, and which page must not be written yet. That is why many databases bypass the kernel's cache.

## Family 1: B-tree

From the algorithms part: a flat, wide tree. Each node is a page with hundreds of keys. With 400 children per node, three levels reach 64 million entries, and the upper two are in memory. So you need only **one disk access per search**.

A **B+ tree** holds the data only in the leaves, and links these in sequence, so that range queries (`BETWEEN`) just walk along.

Writing: find the leaf, change it *in place*. If it is full, split it. The price: for a row of 100 bytes, a page of 8 KB is written (**write amplification**), at random places.

Used by: PostgreSQL, MySQL/InnoDB, SQLite, Oracle, SQL Server.

## Family 2: LSM-tree

The idea: never change anything in place.

1. Write into a sorted table *in memory* (**memtable**), and into a log for safety.
2. When it is full, write it to disk in one go, sorted: an **SSTable**, never changed again.
3. To read: look in the memtable, then in the files, from the newest to the oldest.
4. In the background, merge files and throw away what is outdated: **compaction**. That is merge sort.

Deleting means writing a marker (**tombstone**).

```python
import bisect

class LSM:
    def __init__(self, limit=3): self.mem, self.tables, self.limit = {}, [], limit

    def put(self, key, value):
        self.mem[key] = value
        if len(self.mem) >= self.limit:
            self.tables.insert(0, sorted(self.mem.items()))     # newest first
            self.mem = {}

    def get(self, key):
        if key in self.mem: return self.mem[key], 0
        for looked, table in enumerate(self.tables, 1):
            i = bisect.bisect_left(table, (key,))
            if i < len(table) and table[i][0] == key: return table[i][1], looked
        return None, len(self.tables)

    def compact(self):
        merged = {}
        for table in reversed(self.tables): merged.update(table)  # newer ones win
        self.tables = [sorted((k, v) for k, v in merged.items() if v is not None)]

db = LSM()
for i, k in enumerate("abcadeafgbh"): db.put(k, i)
db.put("c", None)                                    # delete: a tombstone
print(db.tables)
print("b ->", db.get("b"), " c ->", db.get("c"), " z ->", db.get("z"))
db.compact()
print(db.tables, db.get("z"))
```

```output
[[('b', 9), ('c', None), ('h', 10)], [('a', 6), ('f', 7), ('g', 8)], [('a', 3), ('d', 4), ('e', 5)], [('a', 0), ('b', 1), ('c', 2)]]
b -> (9, 1)  c -> (None, 1)  z -> (None, 4)
[[('a', 6), ('b', 9), ('d', 4), ('e', 5), ('f', 7), ('g', 8), ('h', 10)]] (None, 1)
```

The second number is how many files had to be searched. The worst case is a key that *does not exist*. So each file has a **Bloom filter**, which says "certainly not here" for nearly all.

Used by: RocksDB, LevelDB, Cassandra, ScyllaDB, and many newer distributed databases.

## The comparison

| | B-tree | LSM-tree |
|---|---|---|
| Write | random, in place | sequential, fast |
| Read one key | very fast, predictable | several places, Bloom filter helps |
| Range | very good | good, merging several files |
| Space | pages partly empty | compresses well, but old versions lie around |
| Surprises | page splits | compaction competes for the disk |

**RUM conjecture**: read cost, update cost, memory: you can optimise two, at the expense of the third.

## Row by row, or column by column

Both families store *rows* together. That is good for "show order 17". For "the average of one column over a billion rows", you would read 95% for nothing. **Column stores** keep each column together. This has its own chapter.

## Heap or clustered

- **Heap** (PostgreSQL): rows lie anywhere, and all indexes point to them.
- **Clustered** (InnoDB, SQLite): the table *is* the B-tree of its primary key. Access by primary key is one step shorter, and neighbours in the key are neighbours on disk. All other indexes contain the primary key and need two searches. So keep it small, and don't make it random.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Page, slotted page | Unit of storage; its arrangement |
| Buffer pool | The database's own cache of pages |
| Dirty page | Changed in memory, not yet on disk |
| B+ tree | Data in the leaves, leaves linked |
| Memtable, SSTable | Sorted in memory; sorted file, unchangeable |
| Compaction | Merging files |
| Tombstone | Marker for "deleted" |
| Write/read/space amplification | Really written per byte of data, and so on |
| Fill factor, bloat | How full pages are; dead space |

## Exercises

1. How many levels does a B-tree with 500 children per node need for 10 billion entries?
2. Someone deletes a million old rows from an LSM database, and it does not get smaller, but slower. Why?
3. Which family for: (a) sensor data, 100,000 writes per second, rarely read; (b) an online shop?

<details><summary>Answers</summary>

1. 500³ = 125 million, 500⁴ = 62 billion: four.
2. A million tombstones were *written*. Until compaction, they and the old rows both exist, and a scan has to skip them.
3. (a) LSM. (b) B-tree.

</details>

## Going deeper

- *Database Internals*, Alex Petrov: the entire first half is about this.
- *Designing Data-Intensive Applications*, chapter 3.
- "The Log-Structured Merge-Tree", O'Neil et al. (paper).
