# Building mobile apps

[The chapter on apps](apps.md) said what's different about phones. This one goes inside: what happens between tapping the icon and the first picture, why your state disappears, why lists stutter, and why publishing takes longer than programming. The examples are in Kotlin (Android) and Swift (iOS). The ideas are the same, only the names differ.

## You don't own the process

On a server, your program runs until you stop it. On a phone, the *system* owns it. It starts, freezes and kills it as it needs memory, and the user should notice nothing.

```text
            tap                      home button               memory needed
not running ───→ active ⇄ inactive ───→ background ───→ frozen ───→ killed, without asking
                          (call, dialog)   (a few seconds)      │
                                 ↑                              │ user comes back
                                 └────────── restore ←──────────┘
```

Three sorts of state therefore have three lifetimes:

| State | Must survive | Goes into |
|---|---|---|
| Is the menu open? | nothing | the component (`remember`, `@State`) |
| Half-typed text, scroll position | rotating the screen *and* being killed | saved state (`rememberSaveable`, `@SceneStorage`) |
| Orders, messages | everything | database on the device |

**Process death** is the most-overlooked error on Android: the app was killed in the background, and the user comes back to the *third* screen, with all variables empty. In development you never see it. Test it on purpose: put the app in the background, run `adb shell am kill <package>`, and open it again from the list of recent apps. (The developer option "Don't keep activities" tests something weaker: only the screen is rebuilt, while the process and its variables live on.)

On Android, an **Activity** (a screen with a life of its own) is also destroyed and rebuilt when the phone is rotated. A **ViewModel** outlives the rotation, but not the killing. On iOS, a **view controller** or a SwiftUI scene has the corresponding moments.

## The interface: a function of state

Both platforms have arrived at the same place as the web ([frameworks](../web/frameworks.md)): describe how it looks for a given state, and the system works out the changes. In Compose this is called **recomposition**.

```kotlin
@Composable
fun Counter(count: Int, onAdd: () -> Unit) {      // gets state, reports events
    Button(onClick = onAdd) { Text("Tapped $count times") }
}

@Composable
fun Screen(model: CounterModel) {
    val count by model.count.collectAsState()
    Counter(count, onAdd = model::add)
}
```

Moving state upwards, so that the component below only shows it, is called **state hoisting**. Data flow down and events flow up. `Counter` can thus be tested and previewed without the rest.

The traps: a recomposition can happen at any time, and often. So no network calls and no slow work in it. And if every small change redraws everything, something is reading state too far up.

## Lists

A list of 10,000 rows can't be 10,000 views. Only the ~12 visible ones exist, and whoever leaves at the top is reused at the bottom (**recycling**, *virtual scrolling*):

```python
class List:
    def __init__(self, n, height, screen): self.n, self.h, self.screen, self.views, self.free, self.made, self.bound = n, height, screen, {}, [], 0, 0
    def scroll(self, y):
        want = range(y // self.h, min(self.n, (y + self.screen - 1) // self.h + 1))
        self.free += [self.views.pop(i) for i in list(self.views) if i not in want]      # left the screen
        for i in want:
            if i not in self.views:
                if self.free: v = self.free.pop()
                else: self.made += 1; v = f"view{self.made}"
                self.views[i] = v; self.bound += 1                                   # fill it with row i
rows = List(10_000, 80, 800)
for y in range(0, 800_000 - 800, 25): rows.scroll(y)
print(f"scrolled past {rows.n} rows: {rows.made} views created, filled {rows.bound} times")
```

```output
scrolled past 10000 rows: 11 views created, filled 10000 times
```

Recycled means *still filled with the old contents*. The classic error: row 3 starts loading a picture, is recycled for row 15, and then the picture arrives. The wrong face appears beside the name. Remedy: cancel upon recycling, or check on arrival whether the row still wants it. Give rows stable **keys**.

At 120 Hz you have 8 ms per picture. Decoding images, reading files and parsing JSON don't belong on the **main thread**. If it's blocked for about 5 seconds, Android shows "App isn't responding" (**ANR**), and iOS kills it.

## Working in the background

You'd like to synchronise every minute. The system won't let you, and it's right: 100 apps with that wish would empty the battery by noon.

- **Deferred work** (WorkManager, BGTaskScheduler): "when there's Wi-Fi and power, please". The system decides when, and *whether*.
- **Foreground service** (Android): visible notification, for music and navigation. iOS has special modes for the same.
- **Push** as an alarm clock: the server knows that something is new.
- **Uploads and downloads** are handed over to the system, which continues them when your app is dead.

Plan so that everything is still right if the background work *never* ran.

## Without a network

The reliable construction: the interface reads *only* from the local database. A separate part synchronises it with the server.

```text
screen ←── observes ── local database ←── sync ──→ server
   └── write ──→ local + outbox (what still has to be sent)
```

The **outbox** needs idempotency keys, since after an interruption you don't know if it arrived ([idempotency](../backend/idempotency.md)). Conflicts: last writer wins (simple, loses data), merge by field, or CRDTs ([local-first](../distributed/crdts.md)).

## Getting in: deep links

`https://shop.example/item/42` should open the app at the right place. For this, the app claims the domain, and the domain confirms it in a file on the server (**App Links, Universal Links**). A scheme of one's own such as `shop://` can be claimed by *any* app, so never send secrets that way. If someone enters at screen 3, what does "back" do? Build the path behind it artificially.

Anything arriving through a link comes from outside. Check it.

## To the shop

1. **Signing.** Each app is signed with a key ([public keys](../security/public-key.md)). An update must have the same signature, or it's refused. Lose the key, and you can never update your app (so have the shop look after it).
2. **Provisioning** (iOS): a profile ties together the app, developer, permissions and devices. Most beginners' errors come from this.
3. **Test distribution**: TestFlight, internal tracks.
4. **Review**: hours to days. Common reasons for refusal: crash, no test login, payment outside the shop, unclear permissions, no way to delete the account.
5. **Staged rollout**: 1% → 10% → 100%, watching the crash rate. You can stop, but *not take back*: a phone never goes back to the older version. The fix is a new version. So everything risky behind a feature flag from the server.

**Version support**: publish the smallest version your API still accepts, and build in the "please update" screen before you need it.

## Seeing crashes in the field

A crash report has addresses, or shortened names (**minified**, with R8/ProGuard). To make names out of them you need the mapping file or dSYM of *exactly this build* (**symbolication**). Upload it in CI, or the reports are worthless.

Metrics: crash-free users (over 99.5% is a usual goal), ANR rate, **cold start** (from nothing to the first usable picture; under 2 s on a *cheap* phone, not on yours), size of the app.

Start faster: do nothing in the start routine that isn't needed for the first screen.

## Safety

The app runs on the *attacker's* device. Everything in it can be read, including your API key ([reverse engineering](../security/reversing.md)). Tokens go into the Keychain/Keystore, not into plain files. Decisions about money and rights are made by the server.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Lifecycle, process death | Stages of an app; killed in the background |
| Activity, view controller | Screen unit on Android; on iOS |
| ViewModel | State that outlives rotation |
| Recomposition, state hoisting | Redrawing after change; moving state upwards |
| Recycling, virtual list | Reusing rows; only the visible ones exist |
| ANR, jank | Main thread blocked; visible stutter |
| WorkManager, BGTaskScheduler | Deferred work |
| Outbox | Changes still to be sent |
| Deep link, universal link | Address to a place in the app; confirmed by the domain |
| Provisioning profile, entitlement | Who may run it where; special permission |
| Symbolication, dSYM, R8 | Addresses → names; the file for it; shortens on Android |
| APK, AAB, IPA | Packages: Android; for the shop; iOS |
| Sideloading | Installing without the shop |

## Exercises

1. Change the list program so that three extra rows above and below are kept ready. What does it cost, and what's it good for?
2. A user fills in a long form, answers a call, and comes back. The form is empty. Explain, and repair.
3. You've released a version that crashes at start, for 10% of users. What do you do, in order?

<details><summary>Answers</summary>

1. A few more views (6). In return, a row is already filled when it comes into view, so fast scrolling doesn't show gaps.
2. Process death. Save the input continuously in saved state or a draft in the database.
3. Stop the rollout. Is there a server flag that avoids the crash? Then switch it. Fix with the smallest possible change, ask for an expedited review, roll out in stages. Afterwards: why did the 1% stage not stop it?

</details>

## Going deeper

- Android's "Guide to app architecture", and Apple's "SwiftUI Tutorials": official and good.
- *Kotlin Coroutines: Deep Dive*, Marcin Moskała.
- objc.io: books and articles on the inside of iOS.
