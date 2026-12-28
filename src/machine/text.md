# Text and Unicode

Text is numbers plus an agreement about which number means which letter. When the two sides use different agreements, you get `Ã©` in place of `é`.

## ASCII

In the 1960s, American engineers gave 128 characters the numbers 0 to 127, which fit in 7 bits:

| Range | Content |
|---|---|
| 0–31 | Control codes: tab (9), newline (10), carriage return (13), escape (27) |
| 48–57 | Digits `0`–`9` |
| 65–90 | `A`–`Z` |
| 97–122 | `a`–`z` |

The layout is clever. `'7' - '0'` is 7. Upper and lower case differ by exactly one bit (32), so `c ^ 32` switches between them. Pressing Ctrl clears the upper bits, so Ctrl+C is number 3, which means "end of text", and Ctrl+[ is Escape.

A byte has room for 128 more. Each region filled it differently (Latin-1, Windows-1252, KOI8-R, Shift JIS and many others), and a file did not say which it used.

## Unicode

**Unicode** gives every character of every script one number, its **code point**, written `U+` and hex. `A` is U+0041, `é` is U+00E9, `猫` is U+732B, `😀` is U+1F600. There is room for about 1.1 million, and more than 150,000 are assigned.

Unicode says which number, but not how to store it. That is the job of an **encoding**.

## UTF-8

UTF-8 is the encoding to use, everywhere. It takes 1 to 4 bytes per code point:

```text
U+0000  - U+007F     0xxxxxxx
U+0080  - U+07FF     110xxxxx 10xxxxxx
U+0800  - U+FFFF     1110xxxx 10xxxxxx 10xxxxxx
U+10000 - U+10FFFF   11110xxx 10xxxxxx 10xxxxxx 10xxxxxx
```

The design is one of the best in computing:

- ASCII text is already valid UTF-8, byte for byte.
- The first byte tells how long the sequence is.
- Continuation bytes always start with `10`, so you can jump into the middle of a file and find the next character. It is **self-synchronising**.
- Searching works on bytes: no character appears inside another.
- There are no zero bytes, so C strings work.

```c
#include <stdint.h>
#include <stdio.h>

/* Decodes one code point and returns how many bytes it took. It trusts its
   input. Real decoders must check it. */
int decode(const unsigned char *s, uint32_t *out) {
    int len = s[0] < 0x80 ? 1 : s[0] < 0xe0 ? 2 : s[0] < 0xf0 ? 3 : 4;
    *out = len == 1 ? s[0] : s[0] & (0x7f >> len);
    for (int i = 1; i < len; i++) *out = *out << 6 | (s[i] & 0x3f);
    return len;
}

int main(void) {
    const unsigned char *s = (const unsigned char *)"Aé猫😀";
    while (*s) {
        uint32_t cp;
        int len = decode(s, &cp);
        printf("U+%04X:", cp);
        for (int i = 0; i < len; i++) printf(" %02x", s[i]);
        printf("\n");
        s += len;
    }
}
```

```output
U+0041: 41
U+00E9: c3 a9
U+732B: e7 8c ab
U+1F600: f0 9f 98 80
```

**UTF-16** uses 2 or 4 bytes. Windows, Java and JavaScript chose it when Unicode was still expected to fit into 16 bits. Code points above U+FFFF need two units, a **surrogate pair**. So in JavaScript, `"😀".length` is 2. **UTF-32** takes 4 bytes for everything. It is simple and wasteful.

A **BOM** (byte order mark) is an invisible U+FEFF at the start of a file. In UTF-8 it is useless, and it confuses programs that do not expect it.

## What is a character?

The word "length" of a string can mean at least four things:

| Text | UTF-8 bytes | UTF-16 units | Code points | What a person sees |
|---|---|---|---|---|
| `cat` | 3 | 3 | 3 | 3 |
| `é` as one code point | 2 | 1 | 1 | 1 |
| `é` as e + combining accent | 3 | 2 | 2 | 1 |
| 👩‍🚀 (woman + joiner + rocket) | 11 | 5 | 3 | 1 |

What a person sees as one character is a **grapheme cluster**. If you cut a string by bytes, you may get invalid text. If you cut by code points, you may separate a letter from its accent. When you delete with Backspace, the unit is the grapheme.

Which length do you need? For storage, bytes. For a cursor, graphemes. For layout, measure the rendered width: Chinese characters take two columns in a terminal, and combining accents none.

## Normalisation

`é` can be stored in two ways that look identical. Before comparing, bring both into the same **normal form**: **NFC** (composed) or **NFD** (split up). Otherwise a user cannot log in with the name they typed on another device, or two files with the "same" name sit side by side.

Uppercase is not simple either. German `ß` becomes `SS`. In Turkish, the capital of `i` is `İ`, and programs that lowercase protocol keywords by the user's language have broken because of it. Sorting depends on the language too (**collation**).

Similar-looking characters are a security problem. The Cyrillic `а` is not the Latin `a`, so a false domain can look perfect. These are **homograph attacks**.

## Line endings

A typewriter needed two movements for a new line: carriage return (`\r`) and line feed (`\n`). Windows still writes `\r\n`, and Unix writes `\n`. `^M` at the ends of lines in a diff is that `\r`. A shell script with Windows line endings fails with a baffling "bad interpreter: No such file or directory", because the `\r` is taken as part of the name.

## Mojibake

Text decoded with the wrong agreement is called **mojibake**. The usual patterns:

| You see | What happened |
|---|---|
| `Ã©` for `é` | UTF-8 bytes read as Latin-1 |
| `�` | Bytes that are not valid UTF-8 |
| `Ã\u0083Â©` | The first mistake, made twice |
| `?` | The target encoding does not have the character. It is lost |

The rule that avoids it: **decode bytes to text at the entrance, work with text inside, and encode at the exit.** Always name the encoding, and let it be UTF-8.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Code point | A character's number in Unicode |
| Encoding | How numbers become bytes |
| Grapheme cluster | What a person calls one character |
| Surrogate pair | Two UTF-16 units for one code point |
| Normalisation | Choosing one form among equal ones |
| Collation | Rules for sorting text |
| BOM | Byte order mark |
| Glyph | The drawn shape in a font, as opposed to the character |

## Exercises

1. Encode `ß` (U+00DF) in UTF-8 by hand.
2. A database column holds 255 bytes. How many emoji fit at least?
3. Why is it safe to split UTF-8 text at the byte `,`, although characters can have several bytes?
4. A name is limited to 20 "characters". Which unit would you choose?

<details><summary>Answers</summary>

1. 0xDF = 1101 1111, filled up to 11 bits: 00011 011111. With the prefixes: 110**00011** 10**011111** = `c3 9f`.
2. A simple emoji takes 4 bytes, so 63. Some, such as family emoji, take 25 bytes, so only 10.
3. All bytes of a multi-byte character are ≥ 0x80, so a comma byte is always a real comma.
4. Graphemes for the rule that users see, plus a limit in bytes for storage, since one grapheme can be arbitrarily long.

</details>

## Going deeper

- "The Absolute Minimum Every Software Developer Must Know About Unicode", Joel Spolsky.
- "UTF-8 Everywhere", a manifesto (website).
- "Falsehoods Programmers Believe About Names", Patrick McKenzie.
