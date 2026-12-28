# Hash tables

If you could keep only one data structure besides the array, it should be this one. It finds, inserts and deletes by key in constant time on average. Dictionaries, objects in JavaScript, sets, caches, database joins and symbol tables are all hash tables.

## The idea

An array finds item 7 instantly, because 7 *is* the position. If only names were positions. So let us compute one: a **hash function** turns any key into a big number, and the remainder modulo the table size gives a **bucket**.

```text
"alice" --hash--> 0x9f3c51.. --mod 8--> bucket 5
"bob"   --hash--> 0x04d2a8.. --mod 8--> bucket 2
```

A good hash function is deterministic, fast, and spreads similar keys evenly: changing one bit should flip about half of the output bits (**avalanche**).

## Collisions

By the pigeonhole principle, different keys sometimes land in the same bucket. By the birthday problem, this happens early: in a table of a million buckets, after about 1200 keys. So collisions are normal, and there are two ways to deal with them.

**Chaining.** Each bucket has a list of entries. Simple, but each step follows a pointer.

**Open addressing.** If the bucket is taken, try the next one (**linear probing**), and so on until you find the key or an empty bucket. All in one array, and the next bucket is usually in the same cache line. Modern tables work this way.

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { char *key; int value; } Slot;
typedef struct { Slot *slots; size_t cap, len; } Map;       /* cap: power of 2 */

uint64_t hash(const char *s) {                              /* FNV-1a */
    uint64_t h = 0xcbf29ce484222325;
    for (; *s; s++) h = (h ^ (unsigned char)*s) * 0x100000001b3;
    return h;
}

static Slot *find(Slot *slots, size_t cap, const char *key) {
    size_t i = hash(key) & (cap - 1);
    while (slots[i].key && strcmp(slots[i].key, key) != 0) i = (i + 1) & (cap - 1);
    return &slots[i];                       /* the entry, or where it belongs */
}

int *map_entry(Map *m, const char *key) {   /* creates it with 0 if missing */
    if ((m->len + 1) * 4 > m->cap * 3) {    /* more than 75% full: grow */
        size_t cap = m->cap ? m->cap * 2 : 8;
        Slot *slots = calloc(cap, sizeof *slots);
        if (!slots) abort();
        for (size_t i = 0; i < m->cap; i++)
            if (m->slots[i].key) *find(slots, cap, m->slots[i].key) = m->slots[i];
        free(m->slots);
        m->slots = slots;
        m->cap = cap;
    }
    Slot *s = find(m->slots, m->cap, key);
    if (!s->key) { s->key = strdup(key); m->len++; }
    return &s->value;
}

int main(void) {
    Map m = {0};
    char text[] = "the cat and the dog and the bird";
    for (char *w = strtok(text, " "); w; w = strtok(NULL, " ")) ++*map_entry(&m, w);
    printf("the=%d and=%d cat=%d fish=%d\n", *map_entry(&m, "the"),
           *map_entry(&m, "and"), *map_entry(&m, "cat"), *map_entry(&m, "fish"));
    printf("%zu keys in %zu slots\n", m.len, m.cap);
}
```

```output
the=3 and=2 cat=1 fish=0
6 keys in 16 slots
```

## Load factor and growth

The **load factor** is entries / buckets. When it gets high, probing takes long: at 50% full a successful search needs about 1.5 looks, at 90% about 5.5, and an unsuccessful one about 50. So the table doubles at 70–90%, and every entry moves to a new place (**rehashing**). That makes single insertions slow at times, though the amortised cost is constant. Redis moves entries little by little instead, to avoid the pause.

## Deleting

With open addressing you cannot simply empty a bucket: a later search would stop there and miss keys that had probed past it. Either leave a marker (**tombstone**), or shift the following entries back.

## Fast modern tables

**Swiss tables** (Google's Abseil, Rust's `HashMap`, Go since 1.24) keep one extra byte per bucket, holding 7 bits of the hash. A SIMD instruction compares 16 of these bytes at once. Only matches are looked at. They stay fast at a load of 87%.

**Robin Hood hashing** lets entries that are far from home take the place of those that are near. **Cuckoo hashing** gives each key two possible places, so a lookup never needs more than two looks.

## Attacks

If an attacker knows your hash function, they can send thousands of keys that all collide. Each insertion is then O(n), and a small request keeps a server busy for minutes (**hash flooding**). In 2011 this hit most web languages at once. The defence is a hash with a random secret key per process, such as **SipHash**, the default in Rust and Python.

This is also why the iteration order in many languages looks random: you must not depend on it. (Python's `dict` and JavaScript's `Map` preserve insertion order, on purpose.)

## Hash functions are not all the same

| Kind | Examples | For |
|---|---|---|
| Fast | FNV, xxHash, wyhash | tables, checksums against accidents |
| Keyed | SipHash | tables with untrusted keys |
| Cryptographic | SHA-256, BLAKE3 | signatures, content addressing |
| Deliberately slow | Argon2, bcrypt | passwords |

Using the wrong kind is either slow or dangerous.

## Rules for keys

- Equal keys must have equal hashes. If you define equality for a type, define the hash on the same fields.
- Do not change a key while it is in the table. It would sit in the wrong bucket and never be found.

## When not to use one

- You need order: the smallest key, all keys between a and b, the next one. Use a tree or a sorted array.
- Few items (under about 20): scan an array.
- Keys are small integers: use an array with the key as index.
- Strict limits for the slowest case.

## The idea is bigger than tables

- **Hash sets** find duplicates in O(n).
- **Hash joins** in databases: build a table from the small relation, and look up each row of the large one.
- **Content addressing**: name data by its hash. Git, Docker layers and backup tools store equal things once.
- **Rolling hashes** update in O(1) as a window slides. rsync finds unchanged pieces of a file with one.
- **Consistent hashing** spreads keys over servers. See the distributed systems part.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Bucket, slot | A place in the table |
| Collision | Two keys for one bucket |
| Load factor | How full it is |
| Probing | Looking at the next places |
| Tombstone | A marker for a deleted entry |
| Rehash | Moving everything into a larger table |
| Hash flooding, HashDoS | Attack by collisions |
| Swiss table | The modern design with SIMD |
| Perfect hashing | No collisions at all, for a set of keys known in advance |

## Exercises

1. Find two numbers in an unsorted array that add up to a target, in O(n).
2. Why must the table size in our code be a power of two? What would change with a prime?
3. Add a `delete` with tombstones. When must you clean them up?
4. Group words that are anagrams of each other. What is the key?

<details><summary>Answers</summary>

1. For each x, look up target − x in a set of the numbers seen so far, then add x.
2. `& (cap - 1)` works only then. A prime needs a (slow) division, but it forgives weak hash functions.
3. They count as occupied for searches. When there are many, rebuild the table at the same size, or every search gets slow.
4. The letters in sorted order, or the 26 counts.

</details>

## Going deeper

- "Designing a Fast, Efficient, Cache-friendly Hash Table, Step by Step", a talk by Matt Kulukundis on Swiss tables.
- *Crafting Interpreters*, Robert Nystrom, the chapter on hash tables. Free online.
