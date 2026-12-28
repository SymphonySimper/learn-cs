# Object orientation

Object-oriented programming (OOP) dominated the industry for thirty years. It is over-praised by some and over-hated by others. Let us separate its ideas, since they are independent of each other.

## Four ideas

**Encapsulation.** Data and the functions that work on it belong together, and outsiders cannot touch the data directly. The point is to protect *invariants*. If only three methods can change the balance, only three places can break it. Getters and setters for each field protect nothing.

**Abstraction.** Users see what an object can do, not how.

**Polymorphism.** One piece of code works with objects of different kinds: `shape.area()` runs the right version. New kinds can be added without touching the caller.

**Inheritance.** A class takes over the fields and methods of another, and changes or extends them.

The first three are good ideas under any name. The fourth is where most trouble comes from.

## How dynamic dispatch works

How does the machine know which `area` to call? Each object has a hidden pointer to a table of function addresses for its class, the **vtable**. In C you can build it by hand:

```c
#include <stdio.h>

typedef struct Shape Shape;
typedef struct {                       /* one table per class */
    double (*area)(const Shape *);
    const char *name;
} VTable;
struct Shape { const VTable *vt; };    /* every object starts with this */

typedef struct { Shape base; double r; } Circle;
typedef struct { Shape base; double w, h; } Rect;

static double circle_area(const Shape *s) {
    const Circle *c = (const Circle *)s;
    return 3.14159 * c->r * c->r;
}
static double rect_area(const Shape *s) {
    const Rect *r = (const Rect *)s;
    return r->w * r->h;
}
static const VTable circle_vt = {circle_area, "circle"};
static const VTable rect_vt = {rect_area, "rect"};

int main(void) {
    Circle c = {{&circle_vt}, 2};
    Rect r = {{&rect_vt}, 3, 4};
    const Shape *shapes[] = {&c.base, &r.base};
    for (int i = 0; i < 2; i++)
        printf("%s %.2f\n", shapes[i]->vt->name, shapes[i]->vt->area(shapes[i]));
}
```

```output
circle 12.57
rect 12.00
```

So a **virtual call** costs two loads and a jump through a pointer: some nanoseconds. Usually more important is that the compiler cannot inline it. If the class is known when compiling, the call is direct (**static dispatch**). JIT compilers guess the class from what they have seen, and inline with a check.

Rust's `dyn Trait` keeps the table pointer next to the *reference* instead of in the object. Go's interfaces do the same.

## Inheritance and its trouble

`class Dog extends Animal` says two different things at once: "a Dog can be used wherever an Animal can" (**subtyping**), and "take over the code" (**reuse**). These often do not go together.

**The Liskov substitution principle:** if S is a subtype of T, anything that works with a T must also work with an S. Is a square a rectangle? In mathematics, yes. But if Rectangle has `set_width`, which leaves the height alone, a Square cannot keep that promise. It is not a subtype.

Further problems:

- **Fragile base class**: a change in the parent breaks children that relied on its inner workings.
- **Deep hierarchies**: to understand one method, you read six files.
- **The diamond**: if B and C inherit from A, and D from both, does D have one A or two?
- **The world is not a tree.** A flying, swimming robot duck does not fit anywhere.

This is the reason for the advice **prefer composition over inheritance**: *have* an engine rather than *be* one. Newer languages (Go, Rust) have no inheritance of classes at all, only interfaces.

## SOLID, with some salt

A set of principles that is quoted constantly:

- **S**ingle responsibility: a class has only one reason to change.
- **O**pen–closed: extend without modifying.
- **L**iskov substitution: see above.
- **I**nterface segregation: several small interfaces rather than a large one.
- **D**ependency inversion: depend on interfaces, not on concrete classes. Important code should not depend on details like the database.

They are useful as questions, and harmful as laws. A program with one interface per class and five layers of indirection is not better for it.

**Dependency injection** is a big name for a small thing: pass an object what it needs instead of letting it create it. Then a test can pass a fake.

## Design patterns

Named solutions to recurring problems, from a book of 1994 by four authors (the "Gang of Four"). Many are workarounds for things missing in the languages of the time. Knowing the names helps in reading code:

| Pattern | Idea | Often simply |
|---|---|---|
| Strategy | exchangeable algorithm | pass a function |
| Observer | tell subscribers about changes | events, signals |
| Factory | a method that creates objects | a function |
| Decorator | wrap to add behaviour | function composition, middleware |
| Adapter | make one interface look like another | a thin wrapper |
| Iterator | step through a collection | built into the language |
| Singleton | exactly one instance | a global variable in disguise; hard to test |
| Visitor | new operations on fixed classes | pattern matching |
| Command | an action as an object | a closure; the basis of undo |
| Builder | construct step by step | named arguments |

## The expression problem

You have kinds of things (circle, rectangle) and operations (area, draw).

- With **classes**, adding a *kind* is easy (write a class), and adding an *operation* touches all classes.
- With **enums and pattern matching**, adding an *operation* is easy (write a function), and adding a *kind* touches all functions.

Neither is better. Ask what will grow. Shapes in a plug-in system: classes. Nodes of a syntax tree, with ever more passes: an enum.

## The original idea

Alan Kay, who coined the term, meant something else: small computers that send each other messages and hide everything within. "I'm sorry that I long ago coined the term 'objects' […] The big idea is 'messaging'", he wrote in 1998. By that definition, Erlang's actors and microservices are more object-oriented than Java.

**Prototypes** are an alternative to classes: an object points to another object, and what it does not have itself is looked up there. JavaScript works this way, and its `class` keyword is only sugar.

## Jargon you can now read

| Term | Meaning |
|---|---|
| vtable | The table of a class's methods |
| Dynamic / static dispatch | Chosen while running / when compiling |
| Virtual method | One that subclasses can replace |
| Duck typing | If it has the method, it fits; nobody checks the class |
| Mixin, trait | A piece of behaviour that can be added |
| LSP | Liskov substitution principle (also: language server protocol) |
| DI, IoC | Dependency injection, inversion of control |
| God object | A class that does everything |
| POJO, DTO | A plain object; one that only carries data |

## Exercises

1. A `Stack` inherits from `ArrayList`. What goes wrong?
2. Add an operation "perimeter" to the C program. How many places change? And if you add a triangle?
3. When is a class with a single method better written as a function?
4. Replace this with polymorphism, and say when you would not: `if (type == "pdf") … else if (type == "csv") …`

<details><summary>Answers</summary>

1. It inherits `add(index, x)` and `remove(index)`, so anyone can break the stack's order. Java's own `Stack` has this flaw. It should *have* a list.
2. The table, and one function for each shape. The triangle: only new code.
3. If it holds no state between calls. If it does, a closure may be enough.
4. An interface `Exporter` with one implementation per format. For two formats that never change, the `if` is clearer.

</details>

## Going deeper

- *Design Patterns*, Gamma, Helm, Johnson and Vlissides. As a dictionary.
- *A Philosophy of Software Design*, John Ousterhout. Better advice than most books on OOP.
- *Smalltalk Best Practice Patterns*, Kent Beck.
