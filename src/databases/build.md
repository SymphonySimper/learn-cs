# Build a database

You now know all the parts: pages, indexes, a log, an executor, transactions. In this chapter you put them together in Rust. The result is a small database that survives crashes and understands a little SQL, in under 150 lines. The aim is not that you use it. After this, PostgreSQL is no longer magic.

## The plan

```text
"SELECT * FROM users WHERE id = 2"
      |
   [parser]    -> Statement
      |
   [executor]  -> uses tables: BTreeMap<key, row>
      |
   [log]       -> each change first to disk
```

We take the design "log + tree in memory": all data in memory, durable through the log. Redis works like this (AOF mode).

## The code

```rust
use std::collections::BTreeMap;
use std::fs::{File, OpenOptions};
use std::io::{BufRead, BufReader, Write};
use std::path::Path;

type Row = Vec<String>;

#[derive(Debug, PartialEq)]
enum Statement {
    Create { table: String, columns: Vec<String> },
    Insert { table: String, row: Row },
    Select { table: String, filter: Option<(String, String)> },
    Delete { table: String, key: String },
}

/// Splits into words, with commas and brackets as separators, and '...' kept together.
fn tokens(sql: &str) -> Vec<String> {
    let (mut out, mut word, mut quoted) = (vec![], String::new(), false);
    for c in sql.chars() {
        match c {
            '\'' => {
                if quoted { out.push(std::mem::take(&mut word)); }
                quoted = !quoted;
            }
            c if quoted => word.push(c),
            ' ' | ',' | '(' | ')' | '=' | ';' | '\n' => {
                if !word.is_empty() { out.push(std::mem::take(&mut word)); }
            }
            c => word.push(c),
        }
    }
    if !word.is_empty() { out.push(word); }
    out
}

fn parse(sql: &str) -> Result<Statement, String> {
    let t = tokens(sql);
    let words: Vec<&str> = t.iter().map(String::as_str).collect();
    let own = |w: &[&str]| w.iter().map(|s| s.to_string()).collect::<Vec<_>>();
    match words.as_slice() {
        ["CREATE", "TABLE", name, columns @ ..] if !columns.is_empty() =>
            Ok(Statement::Create { table: name.to_string(), columns: own(columns) }),
        ["INSERT", "INTO", name, "VALUES", values @ ..] if !values.is_empty() =>
            Ok(Statement::Insert { table: name.to_string(), row: own(values) }),
        ["SELECT", "*", "FROM", name] =>
            Ok(Statement::Select { table: name.to_string(), filter: None }),
        ["SELECT", "*", "FROM", name, "WHERE", column, value] =>
            Ok(Statement::Select { table: name.to_string(),
                                   filter: Some((column.to_string(), value.to_string())) }),
        ["DELETE", "FROM", name, "KEY", key] =>
            Ok(Statement::Delete { table: name.to_string(), key: key.to_string() }),
        _ => Err(format!("cannot understand: {sql}")),
    }
}

struct Table { columns: Vec<String>, rows: BTreeMap<String, Row> }   // key: first column

struct Database { tables: BTreeMap<String, Table>, log: File }

impl Database {
    fn open(path: &Path) -> Result<Self, String> {
        let log = OpenOptions::new().create(true).append(true).open(path).map_err(|e| e.to_string())?;
        let mut db = Database { tables: BTreeMap::new(), log };
        let old = File::open(path).map_err(|e| e.to_string())?;
        for line in BufReader::new(old).lines() {                    // recovery: do it all again
            db.apply(parse(&line.map_err(|e| e.to_string())?)?)?;
        }
        Ok(db)
    }

    fn run(&mut self, sql: &str) -> Result<Vec<Row>, String> {
        let statement = parse(sql)?;
        self.check(&statement)?;                                     // errors before logging
        if !matches!(statement, Statement::Select { .. }) {
            writeln!(self.log, "{}", sql.replace('\n', " ")).map_err(|e| e.to_string())?;
            self.log.sync_data().map_err(|e| e.to_string())?;        // durable from here on
        }
        self.apply(statement)
    }

    fn check(&self, s: &Statement) -> Result<(), String> {
        let find = |name: &String| self.tables.get(name).ok_or(format!("no table {name}"));
        match s {
            Statement::Create { table, .. } if self.tables.contains_key(table) =>
                Err(format!("table {table} exists")),
            Statement::Create { .. } => Ok(()),
            Statement::Insert { table, row } => {
                let t = find(table)?;
                if row.len() != t.columns.len() { return Err("wrong number of values".into()); }
                if t.rows.contains_key(&row[0]) { return Err(format!("key {} exists", row[0])); }
                Ok(())
            }
            Statement::Select { table, .. } | Statement::Delete { table, .. } => find(table).map(|_| ()),
        }
    }

    fn apply(&mut self, s: Statement) -> Result<Vec<Row>, String> {
        self.check(&s)?;
        match s {
            Statement::Create { table, columns } => {
                self.tables.insert(table, Table { columns, rows: BTreeMap::new() });
            }
            Statement::Insert { table, row } => {
                self.tables.get_mut(&table).unwrap().rows.insert(row[0].clone(), row);
            }
            Statement::Delete { table, key } => {
                self.tables.get_mut(&table).unwrap().rows.remove(&key);
            }
            Statement::Select { table, filter } => {
                let t = &self.tables[&table];
                let Some((column, value)) = filter else { return Ok(t.rows.values().cloned().collect()) };
                let at = t.columns.iter().position(|c| *c == column).ok_or(format!("no column {column}"))?;
                return Ok(if at == 0 { t.rows.get(&value).cloned().into_iter().collect() }  // index
                          else { t.rows.values().filter(|r| r[at] == value).cloned().collect() }); // scan
            }
        }
        Ok(vec![])
    }
}

fn main() -> Result<(), String> {
    let path = std::env::temp_dir().join(format!("tiny-{}.db", std::process::id()));
    {
        let mut db = Database::open(&path)?;
        db.run("CREATE TABLE users (id, name, city)")?;
        db.run("INSERT INTO users VALUES (1, 'Ada', 'London')")?;
        db.run("INSERT INTO users VALUES (2, 'Bob B.', 'Paris')")?;
        db.run("INSERT INTO users VALUES (3, 'Cleo', 'Paris')")?;
        db.run("DELETE FROM users KEY 3")?;
        println!("{:?}", db.run("INSERT INTO users VALUES (1, 'Eve', 'Rome')"));
    }                                                                // the program "ends"
    let mut db = Database::open(&path)?;                             // and starts again
    println!("{:?}", db.run("SELECT * FROM users WHERE id = 2")?);
    println!("{:?}", db.run("SELECT * FROM users WHERE city = 'London'")?);
    println!("{:?}", db.run("SELECT * FROM cars"));
    std::fs::remove_file(&path).map_err(|e| e.to_string())
}
```

```output
Err("key 1 exists")
[["2", "Bob B.", "Paris"]]
[["1", "Ada", "London"]]
Err("no table cars")
```

## What you can see in it

- **`check` before the log.** What is in the log must be repeatable without error. A statement that fails must not get there.
- **`open` and `run` use the same `apply`.** Recovery is not special code that runs once a year and is broken at that moment.
- **Index or scan**: the entire optimiser is the `if at == 0`.
- **`&mut self`** means one statement at a time. Isolation by queueing, as in Redis, and as in SQLite for writes. It is less of a limit than one thinks.

## What is missing

In a sensible order, each one a project for a weekend:

1. **Checksums** in the log and tolerance for a torn last line (from the recovery chapter).
2. **Checkpoint**: write the state to a file and empty the log.
3. **Transactions**: `BEGIN`/`COMMIT`, with a commit record.
4. **Types** and a real parser (Pratt, from the languages part).
5. **Secondary indexes**: `BTreeMap<(value, key), ()>`, updated with each change.
6. **Joins**, as iterators.
7. **Pages and a B+ tree on disk**, for more data than memory. This is the largest step.
8. **MVCC**, so that readers and writers run at the same time.
9. **A server** with the protocol of PostgreSQL, so that `psql` can connect.
10. **Replication**: send the log to a second one. For that, read on in the next part.

## How real ones are tested

SQLite has 590 times as much test code as program code. Among other things, it simulates a power failure after *each single* disk write. **Jepsen** cuts network connections in distributed databases and checks whether promises were broken. It has found errors in almost all of them. **Deterministic simulation** (FoundationDB, TigerBeetle) lets a whole cluster run in one thread with simulated time and errors, so that each failure can be repeated exactly.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Embedded database | A library within your program |
| AOF | Append-only file: Redis' log |
| REPL | Input loop, like `psql` |
| Wire protocol | Language between client and database |
| Crash testing, fault injection | Causing errors on purpose |

## Exercises

1. What happens if the disk is full while the log is being written? What should happen?
2. Do step 1 and test it: cut the log off after each possible byte, and open it. It must always work.
3. Add `UPDATE users SET city = 'Oslo' KEY 1`.

<details><summary>Answers</summary>

1. `writeln!` fails, `run` returns an error, and memory remains unchanged. But half a line may be in the log, and the next statement would be attached to it. So after an error, cut the log back to its old length, or accept nothing more.
2. After cutting, all complete statements must be there, and nothing else. This test, a loop over all lengths, is worth more than twenty single ones.

</details>

## Going deeper

- *Build Your Own Database From Scratch*, James Smith.
- "Let's Build a Simple Database" (cstack): SQLite in C, step by step.
- "Architecture of SQLite" and "How SQLite Is Tested" on sqlite.org.
- CMU's BusTub: the exercises from the course, in C++.
