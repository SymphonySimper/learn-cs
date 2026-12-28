# Schema design and normal forms

Programs can be rewritten. Data stays. A clumsy schema follows you for ten years. This chapter shows how to find a good one, and the theory behind it.

## The disease: the same fact twice

```text
order | customer | city   | item | price
------+----------+--------+------+------
1     | Ada      | London | tea  | 4
2     | Ada      | London | cup  | 9
3     | Bob      | Paris  | tea  | 4
```

Three **anomalies**:

- **Update**: Ada moves. Forget one row, and she lives in two cities.
- **Insert**: a new item without an order cannot be stored.
- **Delete**: if Bob's only order is deleted, we no longer know that he exists.

The cause is always the same: a fact is stored in more than one place. The cure is **every fact in exactly one place.**

## Functional dependencies

\\( A \to B \\): if you know A, you know B. Here we have: customer → city, item → price, order → customer, item.

A **key** determines all columns. Now the rule is short:

> Every column depends on **the key, the whole key, and nothing but the key.**

- **1NF**: there is one value per field. So no `"tea,cup"`, and no columns `phone1, phone2, phone3`.
- **2NF**: each column depends on the *whole* key. In `(order, item) → quantity, item_name`, the name depends only on the item.
- **3NF**: each column depends on *nothing but* the key. `order → customer → city`: the city depends on the customer.
- **BCNF**: the strict version: the left side of each dependency is a key.

(4NF and 5NF concern independent lists in one table. They come rarely.)

The result here is `customers(id, name, city)`, `items(id, name, price)`, `orders(id, customer_id, item_id)`.

The program finds the closure: what follows from a set of columns?

```python
def closure(columns, rules):
    known = set(columns)
    while True:
        new = {b for a, bs in rules if set(a) <= known for b in bs} - known
        if not new: return known
        known |= new

rules = [(["order"], ["customer", "item"]), (["customer"], ["city"]), (["item"], ["price"])]
everything = {"order", "customer", "city", "item", "price"}
print(closure(["order"], rules) == everything)         # so order is a key
for left, right in rules:
    if closure(left, rules) != everything:
        print("own table for", left + right)
```

```output
True
own table for ['customer', 'city']
own table for ['item', 'price']
```

## History is not duplication

An order shows a price of 4. Next year tea costs 5. Must the old invoice change? No! "Price today" and "price at the time of the order" are **two different facts**. So `order_lines` gets its own `price`. The same goes for the delivery address.

Ask of each value: should it change if the original changes?

## Denormalising

Storing twice on purpose, to read faster: a counter `comment_count` on a post, for example. The price: now *you* are responsible for keeping both the same.

In this order: normalise, measure, add indexes, and only then denormalise in single places. If possible, let the database do it (materialised view, generated column).

## Practical decisions

**Keys.** `BIGINT` numbered in sequence: small, fast, but reveals quantities, and needs one central place. **UUID**: can be generated anywhere. Random ones (v4) scatter across the index and slow down inserting. **UUIDv7** starts with the time and avoids that. Never 32-bit numbers for something that grows: 2.1 billion is reached sooner than you think.

**Kinds of things** (subtypes). Card payments and bank transfers have common and separate fields. Either one table with NULLs and a `CHECK`, or a common one plus one for each kind. Never "a table for everything", with `entity, attribute, value` (**EAV**): no types, no rules, terrible queries.

**JSON columns**: good for data whose form others determine. Bad for what you search and join by.

**Trees**: `parent_id` plus a recursive query is usually enough. For many reads, store the path (`/1/7/12/`).

**Deleting.** `deleted_at` instead of `DELETE` (**soft delete**) seems handy, but every query has to remember it, and `UNIQUE` no longer fits. An archive table is often better.

**Status**: a column with a fixed set of values, not five booleans. `is_paid, is_shipped, is_cancelled` permits 8 combinations, of which 4 are nonsense.

## Migrations

The schema changes, while the old and the new version of the program run at the same time. So never change it in one step. The method is called **expand and contract**:

1. Add a new column (may be NULL).
2. Program writes to both, reads the old.
3. Fill in old rows, in small portions.
4. Program reads the new.
5. Program stops writing the old one.
6. Delete the old column.

Each step can be undone. Migrations are files in the repository, numbered, and run automatically.

Watch out for locks: some changes block the whole table. In PostgreSQL, use `CREATE INDEX CONCURRENTLY`, and set a `lock_timeout`.

## A method

1. Write down which *questions* the system must answer.
2. Underline the nouns (tables) and relationships (1:n, n:m).
3. For each fact: on which key does it depend?
4. Write down all rules as constraints.
5. Write the five most important queries, and see whether they are natural.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Normalisation | Every fact in one place |
| Anomaly | Contradiction by duplication |
| Functional dependency | Knowing A determines B |
| ER diagram | Drawing of tables and relationships |
| Junction table | Table for n:m |
| Denormalisation | Deliberate duplication |
| Expand/contract | Changing in small compatible steps |
| Backfill | Filling in old rows later |
| Soft delete | Marking as deleted |

## Exercises

1. Normalise: `(student, course, teacher, teacher_office, grade)`, where each course has one teacher.
2. Design a schema for a library: books, copies, members, loans. How do you prevent a copy from being lent twice at the same time?
3. Why is a column `age` a mistake?

<details><summary>Answers</summary>

1. `teachers(teacher, office)`, `courses(course, teacher)`, `grades(student, course, grade)`.
2. Book ≠ copy! `loans(copy_id, member_id, from, returned_at)`, and a unique index on `copy_id WHERE returned_at IS NULL`.
3. It is wrong a year later. Store the date of birth and compute.

</details>

## Going deeper

- *Database Design for Mere Mortals*, Michael Hernandez.
- *Designing Data-Intensive Applications*, Martin Kleppmann, chapter 2 (the most important book for this part and the next).
