# The relational model

A program ends, and its data is gone. You could write files. But then: two programs write at once, the power fails half-way, somebody wants to search by another field, the format changes. A **database** solves these problems once for everybody. This chapter is about the idea behind the most successful kind.

## The idea

Edgar Codd described this model in 1970. Before that, databases were made of records with pointers to each other, and each program had to know how to move along the pointers. If the structure changed, all programs broke.

Codd's proposal: **show data only as tables, and say *what* you want, not how to find it.** The database itself decides on the way. So indexes can be added, and storage rebuilt, without changing any program (**data independence**).

A **relation** is a set of rows with the same columns. The mathematics is the one from the maths part: sets, tuples, logic.

```text
authors                     books
id | name                   id | title            | author_id | year
---+----------              ---+------------------+-----------+-----
 1 | Le Guin                10 | The Dispossessed |         1 | 1974
 2 | Lem                    11 | Solaris          |         2 | 1961
                            12 | The Cyberiad     |         2 | 1965
```

## Keys

- **Primary key**: identifies a row. It is unique and never empty.
- **Foreign key**: refers to the primary key of another table. `author_id` does. The database *guarantees* that this author exists (**referential integrity**).
- **Natural key**: something from the world (ISBN, e-mail). **Surrogate key**: an artificial number. Take the artificial one: e-mail addresses change, and supposedly unique things often are not. Put a unique constraint on the natural one in addition.

Relationships are values, not pointers. 1:n by a foreign key on the n side. n:m needs a table between them (`book_tags(book_id, tag_id)`).

## Relational algebra

Six operations, each of which takes tables and gives a table:

| Symbol | Operation | In SQL |
|---|---|---|
| \\( \sigma \\) | selection: rows with a property | `WHERE` |
| \\( \pi \\) | projection: certain columns | `SELECT a, b` |
| \\( \times \\) | cross product: each with each | `CROSS JOIN` |
| \\( \cup, - \\) | union, difference | `UNION`, `EXCEPT` |
| \\( \bowtie \\) | join: cross product + selection | `JOIN ... ON` |

They can be written in a few lines:

```python
authors = [{"aid": 1, "name": "Le Guin"}, {"aid": 2, "name": "Lem"}]
books = [{"title": "The Dispossessed", "author": 1, "year": 1974},
         {"title": "Solaris", "author": 2, "year": 1961},
         {"title": "The Cyberiad", "author": 2, "year": 1965}]

def select(rows, test): return [r for r in rows if test(r)]
def project(rows, *cols): return [{c: r[c] for c in cols} for r in rows]
def join(a, b, on): return [{**x, **y} for x in a for y in b if on(x, y)]

result = project(select(join(books, authors, lambda b, a: b["author"] == a["aid"]),
                        lambda r: r["name"] == "Lem"), "title", "year")
print(result)
# the same answer, with the selection first: far fewer pairs to try
lem = select(authors, lambda a: a["name"] == "Lem")
print(project(join(books, lem, lambda b, a: b["author"] == a["aid"]), "title", "year") == result)
```

```output
[{'title': 'Solaris', 'year': 1961}, {'title': 'The Cyberiad', 'year': 1965}]
True
```

That "tables in, tables out" can be nested, and that there are *laws* (select first or later: same result), is the foundation of the **query optimiser**. It rearranges your query as you rearrange a formula.

## NULL

`NULL` means "unknown". So `NULL = NULL` is not true but `NULL`: whether two unknown things are equal is unknown. This gives a logic with three values, and typical errors:

- `WHERE x = NULL` never finds anything. Write `IS NULL`.
- `WHERE x <> 5` does not find rows with NULL.
- `NOT IN (…, NULL)` never finds anything.
- `COUNT(x)` skips NULL, and `COUNT(*)` does not.

Make columns `NOT NULL`, unless there is a reason not to.

## Constraints: the last line of defence

```sql
CREATE TABLE books (
    id        INTEGER PRIMARY KEY,
    title     TEXT    NOT NULL CHECK (title <> ''),
    author_id INTEGER NOT NULL REFERENCES authors(id),
    isbn      TEXT    UNIQUE,
    year      INTEGER CHECK (year BETWEEN 1400 AND 2100)
);
```

"But my application checks that already." Applications have bugs, there are several versions at once, and somebody will run a script at night. And only the database can check a rule such as `UNIQUE` reliably when two requests come at the same time. The data outlives every program that uses it.

## Which database?

**PostgreSQL**, if you need a server and have no reason for another one. **SQLite**, if the data belongs to one program on one machine: a library, one file, no server, and it is on every phone. This book uses it for examples because it comes with Python.

## Jargon you can now read

| Term | Meaning |
|---|---|
| RDBMS | Relational database management system |
| Relation, tuple, attribute | Table, row, column |
| Schema | Structure: tables, columns, types, rules |
| Primary, foreign, composite key | Identifies; refers; made of several columns |
| Referential integrity | No references into the void |
| Cardinality | 1:1, 1:n, n:m; also the number of distinct values |
| Declarative | Say what, not how |
| Impedance mismatch | Objects in the program and tables in the database do not fit |
| ORM | A library that translates between the two |

## Exercises

1. Model: students, courses, enrolments with a grade. Which keys?
2. What does `SELECT * FROM a, b` give if a has 1000 rows and b has 2000?
3. Why is `ON DELETE CASCADE` convenient and dangerous?

<details><summary>Answers</summary>

1. `enrolments(student_id, course_id, grade)`, with the primary key made of both numbers, each also a foreign key.
2. 2 million rows, the cross product. Usually a forgotten `WHERE`.
3. When deleting a customer, all orders vanish silently as well. Good for things that make no sense alone (lines of an order), bad for things with their own value.

</details>

## Going deeper

- "A Relational Model of Data for Large Shared Data Banks", Codd, 1970. Short and readable.
- *Database System Concepts*, Silberschatz, Korth and Sudarshan.
- CMU 15-445, Andy Pavlo's lectures (free videos): the best course on databases.
