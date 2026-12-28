# Introduction

You can build software for years and still have gaps. You know that a hash map is fast, but not what makes it slow. You have fixed a race condition by adding a lock, without being sure why it worked. Someone on a forum writes "that's just false sharing, pad it to a cache line", ten people agree, and you close the tab.

Those people are not smarter than you. They have a **model** of what the machine is doing, and the words are labels on parts of that model. If you only learn the words, they do not stick. If you build the model, the words come nearly free.

This book builds the model from the bottom up:

```text
 language models   games   browsers   databases   the internet
        \            |         |          |          /
         algorithms, languages, compilers, distributed systems
                               |
                       operating systems
                               |
                      C, memory, the CPU
                               |
                       logic gates, bits
                               |
                             maths
```

## What it assumes

- You can already program a little in some language: variables, loops, functions.
- You need to know nothing else. The maths starts at algebra. The hardware starts at a switch that is on or off.

## What it promises, and what it does not

If you work through it, including the exercises and projects, you should be able to open a paper, a codebase or a discussion in nearly any part of computing and find your footing. You will know what problem it is about, which older idea it builds on, and where to look next.

It cannot make you an expert in everything. No single book can, because expertise comes from years of building things in one area. What a book can do is remove the walls between the areas, so that you can walk into any of them when you want to. Each chapter ends with the sources that take you further.

Nor does it cover everything that ever existed. Old technology appears when it explains why something today is the way it is, and is left out otherwise.

## The languages in this book

- **C** in the early parts. C hides very little, so you can see memory, addresses and the machine.
- **Rust** once you have felt the problems that Rust solves.
- **Whatever a field really uses** elsewhere: SQL for databases, JavaScript for the web, GLSL for shaders, assembly for the CPU, Python for machine learning.

Every complete program in the book is compiled and run automatically. When a program is followed by its output, that output is what it really printed.

## If you find a mistake

Books have errors, and this one was written with the help of an AI model, which can be wrong while sounding sure. The programs are tested, but the prose is not. When something here disagrees with a standard, a manual or an experiment you ran yourself, believe those. Then use the edit button at the top of the page to fix the book.
