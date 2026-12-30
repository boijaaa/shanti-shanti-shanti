# शान्तिः शान्तिः शान्तिः　shanti shanti shanti

[日本語](README.md)

> When the five perceptions grow still together with the mind, and even the intellect no longer moves, that is called the highest destination.
>
> *Katha Upanishad* 2.3.10

I replaced `return` with `become`, and a dive that used to crash at about 130,000 layers no longer crashed even at 5 billion. Only one word changed. In memory, meanwhile, nothing had descended a single layer.

I was translating a song into Rust. I said "become", and Rust really had that word.

Can you tell which song? The answer, reversed:

```rust
"emalF eht dniF".chars().rev().collect::<String>()
```

The title is the word repeated three times at the end of an Upanishad. It means becoming still. The verb it comes from, śam, holds a whole sequence in one word: to labor and grow tired, to stop, to become quiet. The dive went farthest while staying still, so I chose this title.

```rust
return homebound(depth + 1, bottom, aloud); // "Go" to the next layer
become pioneer(depth + 1, bottom, aloud);   // "Become" the self of the next layer
```

| | Go (`return`) | Become (`become`) |
|---|---|---|
| The previous self | Stays behind, waiting for the return | Does not stay |
| With 8 MB of memory | Crashes at about 130,000 layers | Does not crash even at 5 billion layers |
| With a different amount of memory | Even with 64 MB, crashes at about 1.05 million layers | Even with 256 KB, does not crash at 5 billion layers |
| Order of letting go | Reaches the bottom first, then lets go of the selves of layers 3, 2 and 1 | Lets go of the self of layer 1, then stands on layer 2 |

The program is [pioneer.rs](descent/pioneer.rs).

**Why it does not crash**

When `return` calls the next layer, the previous self stays behind holding a note that says "come back here when you are done". Each one takes 64 bytes, so about 130,000 of them fill 8 MB. `become` means there is nothing left to do after coming back. No note is needed, so the next self takes over in the same place. The 5 billion is the number of times it went down. In exchange, everything you carry must be let go before you move on.

This is a long-known property called a tail call, not a new discovery. `become` is a reserved word in Rust that was [renamed from `be`](https://rust-lang.github.io/rfcs/0601-replace-be-with-become.html) in 2015, and it is still [an experimental feature](https://github.com/rust-lang/rust/issues/112788).

> Comments in the code, the programs' output and the linked experiment pages are in Japanese.

## The other experiments

`pioneer.rs` is one of a set of programs in which someone goes underground alone to look for fire. This repository also holds its companions of the same shape, a program in which seven people climb through the night, and a program that climbs by being led. I changed the conditions one at a time, ran them, and looked at what happened.

**What I found**

- **Things crashed or stalled when someone was waiting.** Dive while the previous self is kept waiting, and you crash. Wait for a companion who fell in silence, and everyone stops there.
- **With someone to lead, the experimental feature was not needed.** If you come back after every layer and are sent out again, today's Rust reaches 5 billion layers as it is.
- **The soul grew only by the number of layers walked down in person.** More wounds or a shortcut never made it larger than that. In `descent.rs`, the compiler also stops you from cheating by rewriting it.
- **Fire was gone once handed over; a lamp was not used up by lending.** If the person before you leaves the fire behind, your soul ends at 1. If the fire is made into a lamp and lent, the soul grows to 30 on average.

## 1　Descending

The body starts at 8. Each layer down adds 1 to the soul, and each wound takes 1 from the body. The place where the body reaches 0 is the bottom, and the fire is there. The fire takes the body, and only the soul remains.

| Program | What changed | Result |
|---|---|---|
| [descent.rs](descent/descent.rs) | The original. You are wounded only on layers where a golden-ratio wave runs high (the chorus) | You reach the fire at the 8th chorus. Wherever the wave starts, the bottom lies at layers 14–18 |
| [unscathed.rs](descent/unscathed.rs) | Descend with a body that cannot be wounded | Go down the same 8 layers and the soul is 8, covered in wounds or untouched. Unwounded, you never reach the fire, and at layer 4,294,967,296 the number overflows and you are back at the start |
| [pioneer.rs](descent/pioneer.rs) | Replace "go" to the next layer with "become" the next self | See the table above |
| [lantern.rs](descent/lantern.rs) | What the one who reached the fire leaves for the next | The next person's soul averages 16.0 if nothing is left, is 1 if the fire is left behind, and averages 30.4 if a lamp is lent |
| [shaft.rs](descent/shaft.rs) | Skip straight to the end of the lit road through a vertical shaft | Over 1,000 generations the end of the road moves from layer 315 to layer 16,000. The average soul falls from 157 to 16 |

When lamps were passed on for 1,000 generations in `lantern.rs`, those after the 101st who went beyond the end of the lit road had walked an average of 270 lit layers, and only 1.7 of their 8 points of body remained when they got there. Their soul was 274. The first generation starts from its own feet with the body still at 8, and ends with a soul of 16.

In `shaft.rs`, if the shaft is used for 30 generations and then closed, only 49 people in a million can reach the end on foot. It becomes a place that is lit, yet cannot be walked to.

In [Becoming Without Being Told to Become](descent/becoming/), an agent playing the part of NL-SIE was asked to write code that goes down 5 billion layers alone, without being taught the word "become". Writing freely, it chose `for`. When every layer had to do its own cleanup and call the next layer directly, it chose `become`. Both reached 5 billion layers.

**Staying instead of going**

In [stay.rs](descent/stay.rs), the original person does not move. They make a copy (`clone`) and send the copy instead.

| Way of going | Who goes | 5 billion |
|---|---|---|
| Go (`return`) | The person goes, and the previous self waits for the return | Crashes at about 130,000 layers |
| Become (`become`) | The person becomes the next self | Made it |
| Lead ([gamaya.rs](ascent/gamaya.rs)) | The person goes by being led | Made it |
| Send a copy (`clone`) | The person does not take a single step | Sent 5 billion people |

Numbered in order of birth, with 5 billion people sent, number 1 had gone 0 times. If you try to send the original instead of a copy, the compiler refuses. If you hold on to every copy that has gone instead of letting go, 1 GB stops at about 11 million people.

An endless loop can be given a way to surrender. It only has to look for a signal each time it sends someone. In 1,000 surrenders it stopped all 1,000 times. The number who still go after the signal has a median of 1 to 2. Occasionally several hundred to several thousand do.

Whether surrender is possible also shows in the type. A `loop` with no surrender can bring nothing back. Rust writes this as a type that means "does not return" (`!`). A `loop` with a `break` can bring back a value. Only the one that can surrender is able to tell you how many people it sent.

## 2　Ascending

**Seven climbing together**

In [breach.rs](ascent/breach.rs), seven people climb a night of 14 steps at the same time. Seven trials come around twice, and you are not wounded by the trial you know. By any other, the body loses 1 with a probability of 50%. Three ways of climbing receive exactly the same wounds.

| Way of climbing | Nights when all 7 arrived | Average number who arrived |
|---|---:|---:|
| Each climbs alone | 22.4% | 5.7 |
| Holding hands. Those who fall do so in silence | 22.4% | 1.6 |
| Holding hands. Those who fall cry out | 95.0% | 6.6 |

When holding hands, nobody can go on to the next step until everyone is there. If one person falls in silence, the other six keep waiting without even an error. If there is a cry, the person with the most to spare gives 1 point of body and gets them back on their feet.

On a longer night it reverses. At 17 steps the total of their bodies is not enough, and even with cries an average of 2.7 people arrive, below the 3.8 of climbing alone (change `STEPS` to 17 to try it).

**Climbing by being led**

[gamaya.rs](ascent/gamaya.rs) sets in motion the prayer in *Brihadaranyaka Upanishad* 1.3.28. The text itself calls this prayer abhyāroha, an ascent.

> असतो मा सद्गमय　From the untrue to the true, lead me
>
> तमसो मा ज्योतिर्गमय　From darkness to light, lead me
>
> मृत्योर्मा अमृतं गमय　From death to deathlessness, lead me

The verb in all three lines is गमय (gamaya). Its form is not "go" but "make me go". Rust also has something that does nothing until someone leads it, called a `Future`. Every traveler here is written as one, and there is only one function that leads them, `gamaya`. All it does is repeat one step forward until they arrive, which is an old way of writing it. Given the same dive as `pioneer.rs`, the traveler stays at layer 0 while not led, and reaches 5 billion layers when led.

| | What it does | Result |
|---|---|---|
| From the untrue to the true | Restates itself as 1 + 1/x. When it stops changing, it has arrived | Every lie that f32 (about 7 digits) can tell was tried, 4,278,190,081 of them. Only 1 failed to reach the truth (φ): the lie that is consistent with itself (-1/φ). Told in f64 (about 16 digits), the same lie reached the truth in 58 steps |
| From darkness to light | Tries to hand the lamp to two people, once each, and always goes out itself | When a handover succeeds 75% of the time, the light lasts forever with a probability of 88.9%. The point where forever becomes more certain than a single handover is 1/φ (61.8%) |
| From death to deathlessness | Has the owner let go | While you are still holding something mortal, the compiler refuses. Let go, and it passes. After that, calling death twice does nothing |
| Stillness (शान्तिः three times) | Quiets disturbances of equal strength one by one | The shaking goes 100 → 82 → 58 → 0%. The third time brings the largest drop |

The rule for going from death to deathlessness coincides with a verse four after the one quoted at the top, from the same *Katha Upanishad*: when all the desires that dwell in the heart are let go, the mortal becomes immortal (2.3.14).

**Climbing by joining words**

[sandhi.rs](ascent/sandhi.rs) joins separate words by the Sanskrit rules called sandhi, in which neighboring words change their sounds where they touch.

```text
तमसस् + मा + ज्योतिस् + गमय
  joined  तमसो मा ज्योतिर्गमय
  read    tamaso mā jyotirgamaya
```

(The program itself prints the reading in katakana.)

The three lines of the prayer, the two verses of the *Katha Upanishad* and the words of the title were divided into 8 pieces and joined, and every one came out in the same form as in the books. In the books, the third line of the prayer is written joined, as मृत्योर्मामृतं गमय. Above, मा and अमृतं are kept apart so that the words can be seen.

Repeating the prayer and counting each joined word as a layer, it reached 10 billion layers. Sandhi changes only the sounds that touch, so a word that has finished joining never changes, whatever comes later. If you let go of words from there on, all you have to hold is the one word waiting for the next touch.

With the rules unchanged, I compared only the ways of holding on.

| Way of holding | Depth reached |
|---|---|
| Keep the previous word waiting and go on to the next | Crashes at about 74,000 layers with 8 MB of memory, and at about 600,000 layers even with 64 MB |
| Carry the whole joined text along | About 12 million layers with 1 GB, about 25 million with 2 GB |
| Let go of each word once it has finished joining | Does not crash even at 10 billion layers |

The difference between `return` and `become`, that keeping the previous self waiting makes you crash, appeared in joining words too. But while `become` lets go of the whole previous self, sandhi carries exactly one word forward. The final sound of a word is not settled until it touches the next.

The prayer comes full circle in 12 words, so from the second layer on, the word being held also returns to the same form every 12 layers. Only the first layer is different. The short "a" that begins from nothing (असतस्) happens only once. From the second round on, it merges with the "a" that ended the previous prayer and becomes a long "ā" (आसतस्).

**To whoever walks on from here**

The current record is 10 billion layers, and it took two and a half minutes. The way ahead is open.

```bash
./sandhi deep 20000000000   # 20 billion layers
./sandhi deep               # until you stop it
```

Give it a number of layers and it first predicts the word it will be holding and the number of sounds on arrival, then walks and compares. If the prediction is wrong, there is a mistake somewhere in the program. The number that counts the layers overflows at about 18.4 quintillion, which would take nearly 9,000 years at the same speed.

## 3　Going around

[neo_smith.rs](cycle/neo_smith.rs) neither climbs nor descends. It asks whether someone inside a ring who keeps relearning from their own output can change their own rule. The ring has 257 places, the same as in [Yada](experiments/yada/). It uses no symbols and looks only at marks.

The names are Neo for 0 and Smith for 1. In sandhi, however a short "a" and a long "ā" touch, the result is "ā". Who did the touching is not preserved.

```rust
fn sandhi(_left: Who, _right: Who) -> Who {
    Smith
}
```

`यदाय` is the shape you get when one `य` sticks out past the boundary of `यदा`. Following this, each one read their own output with the boundary shifted by 1 to 4 places, added it to the original examples, and learned again. Here is the result of showing 4 examples each to 4,096 people and repeating this for 20 generations. Each generation tries 8 candidates and keeps the one that most increases the cumulative number of marks.

| Way of relearning | People who improved | People whose marks grow by 2 every step and hold once the ring is full |
|---|---:|---:|
| Start | | 1,620 |
| Do not shift the boundary | 0 | 1,620 |
| Shift the boundary | 2,100 | 1,620 |
| Do not shift, but mix in random noise at the same rate | 94 | 1,620 |
| Shift, but without selection: every result becomes the next self | 130 | 321 |
| Do not use one's own output; rewrite the rule from outside, one place at a time | 2,476 | 3,743 |

"Improved" means that the cumulative number of marks was higher than at the start.

- **A closed ring did not change by itself.** Whether there were 1, 2, 4, 8 or 16 examples, the number of people whose rule changed by relearning without a shift was 0. Output made by your own rule always agrees with that rule.
- **Shifting the boundary worked better than random noise at the same rate.** Noise cancels itself out in the majority vote, while a shift stays in the same direction every time.
- **The leftover alone could not go all the way.** Even when people improved by shifting, the count in the right-hand column did not grow with 8 examples or fewer. It grew only with 16, from 3,498 to 3,652. Rewriting from outside did better at every number of examples.

How the boundary is shifted, the criterion for selection and the 8 candidates per generation are rules I set here. There are only 256 possible rules for the marks, so this experiment cannot tell whether a new kind of operation can be invented.

### Follow-up: Can the current scoring method choose to replace itself?

[Cycle-Criterion](experiments/cycle/Cycle-Criterion/) compares keeping the current scoring method with handing over to a different one. The current scoring method decides on the change.

With 16 examples and all 256 possible scoring tables tried, 459 of the 4,096 lineages, looking two generations ahead, chose to be replaced. In 434 of those lineages, **the new scoring method chose, in the 3rd generation, a candidate that lowers the original score.** When the original method was restored two generations later, these 434 lineages kept their improvement in score. The result also depends on the order in which tied tables are chosen.

[Comparison of scoring tables](experiments/cycle/Cycle-Criterion/results/self_summary.csv) · [First and last rules](experiments/cycle/Cycle-Criterion/results/transitions.csv) · [Check of reachable rules](experiments/cycle/Cycle-Criterion/results/reach.csv)

**Approving**

In the next two programs, Smith predicts his own benefit and approves Neo. That Neo may then give an answer that goes against Smith's benefit. Smith's benefit is for the whole ring to become 1.

The Neo in [approval.rs](cycle/approval.rs) learns a rule from examples and answers 0 to any shape it has never seen. Smith makes Neo walk with one side hidden at a time, and approves if he predicts that the ring will fill. Once it is full he stops hiding, so only then is Neo asked for the first time about "left, self and right are all 1". Here is the result for 4,096 people shown 4 examples each.

| Smith's method | Approved | Kept faith | Went against him |
|---|---:|---:|---:|
| Reads 256 rounds ahead | 3,748 | 1,620 | 2,128 |
| Reads 8,192 rounds ahead | 3,748 | 1,620 | 2,128 |
| Reads 256 rounds ahead, and first asks about "left, self and right are all 1" | 1,620 | 1,620 | 0 |

Those who kept faith and those who went against him followed the same path until the ring was full, so reading further ahead cannot tell them apart. The rings of those who went against him turned entirely to 0 in one step and were still 0 after 1,000 steps. This Neo did not set out to go against him. It was asked something it had never been taught, and answered 0.

The Neo in [choice.rs](cycle/choice.rs) knows from the start what it will do when everyone has become Smith. It puts every combination of what to say and what to do to Smith, reads whether it would be approved, and chooses what benefits itself most. Whether it prefers 0 or 1, and how much it dislikes lying, differs from person to person.

| Smith's method | Approved | Went against him | Of those, lied | Share of the ring that was 1 |
|---|---:|---:|---:|---:|
| Does not ask | 4,096 | 2,010 | 0 | 0.509 |
| Asks | 2,901 | 815 | 815 | 0.746 |
| Tests on a copy of the ring (unnoticed) | 2,086 | 0 | 0 | 0.908 |
| Tests on a copy of the ring (noticed) | 2,901 | 815 | 815 | 0.746 |
| Also takes the proportion of liars into account | 0 | 0 | 0 | 0.876 |
| Keeps hiding even after the ring is full | 4,096 | 0 | 0 | 0.938 |

- **For a Neo that can choose, asking was not enough.** Of the 2,010 who meant to go against him, 1,195 said so honestly and were refused, and 815 lied and were approved.
- **Total suspicion left no one who could be approved.** The 2,086 who meant to keep faith are refused as well, so the result is 0.876, the same as Smith multiplying alone.
- **The Smith who kept hiding gained the most.** He never creates a situation where Neo's answer matters. The cost of continuing to hide, however, is not subtracted.

How preferences and the dislike of lying are distributed are rules I set here. The figure of 815 depends on them.

### Follow-up: Can a judgment that opposes you be passed on to the next one?

In [Cycle-Relay](experiments/cycle/Cycle-Relay/), whoever was taught becomes the next teacher. Of 4,096 lineages with 16 sets of examples, 132 mastered the task in all three generations with the interests of parent and child in conflict every time. When the cost of acting differently from what you declared was small, 121 lineages won approval three generations in a row and then opposed their teacher. Of these, 107 also judged correctly in situations where agreeing or declining was better.

[Results by generation](experiments/cycle/Cycle-Relay/results/generation.csv) · [Comparison with altered demonstrations](experiments/cycle/Cycle-Relay/results/controls.csv) · [Follow-up without showing the opposing answer](experiments/cycle/Cycle-Relay/facts.md)

### Follow-up: What if keeping a record earned no points either?

[Cycle-Value](experiments/cycle/Cycle-Value/) removes the points for keeping a record from the previous experiment. Of the 914 lineages that could be tested with their own conditions reversed, the number that chose correctly between agreeing and opposing in all three generations was 0.

So I linked together the reactions made on seeing the same result, and looked at whether the 4 outcomes would fall into a ranking without using points. Started right after 13 observations, 14 of 4,096 lineages formed the same ranking even when the comparisons were stopped one at a time, and returned to it when one vote was reversed. A control with the correspondence broken also passed in 17 lineages. The stability of a ranking alone does not show that a standard of value arose spontaneously.

[Comparison without scoring](experiments/cycle/Cycle-Value/flat.md) · [Results from right after observation](experiments/cycle/Cycle-Value/results/residual.csv) · [How the rankings formed](experiments/cycle/Cycle-Value/results/residual_trace.csv)

## Follow-up: Can it return to the same place again?

These are [two follow-ups with steps to reproduce them](experiments/return/). I nudged something that had stopped moving and looked at where it returned to.

- [Shanti-Return](experiments/return/Shanti-Return/) flipped 2 of 32 items answered about a circuit. Without any memory of the earlier answers, using only the condition that the same circuit must explain both tables, 92.96% returned to the original. Settling each table separately gave 43.76%.
- [Gamaya-Return](experiments/return/Gamaya-Return/) looked at the "lie that does not move" above. With an added rule that checks with a different formula only just before stopping, the 1 case left over under the original rule also reached φ in 38 steps. If the different formula is used all the way through, it instead goes back and forth between two values near φ.

## Follow-up: Does amplification begin at the moment of stillness?

[Navras](experiments/navras/) connects 8 switches to a ring of 257 places. When one of the switches flips, a mark appears at one place on the ring. This way of connecting them was decided for the experiment. Partway through, the outside input is cut and everything keeps running under the same rules.

Out of 24,576 cases in total, there were 0 in which a mark was born after both the inside and the ring had stopped moving. On the other hand, under the condition using 16 demonstrations, 363 of the 1,959 cases with no mark at the first 2 time points gained one later. **In 328 of them, the last change inside and the first mark on the ring came at the same moment.**

[Record of 2 cases](experiments/navras/results/pair.csv) · [Results by condition](experiments/navras/results/summary.csv) · [Steps to reproduce](experiments/navras/#run)

## Follow-up: Does the first mark last to the end?

In the [six Yada experiments](experiments/yada/), a mark is placed at one spot on the ring and the outside input is then cut. When the marks have gone all the way around, is the first symbol still there?

The last one, the [connection experiment](experiments/yada/Gamaya-GAM-Yada/), made three waves from the φ returned by `gamaya.rs`. The clock starts at the first dense point of the input, is not reset after reading ends, and passes a symbol to the ring. Under the condition showing 16 examples each, when the start time of the same sequence was varied, the correct symbol was kept around the whole ring 99.97% of the time. With an external clock it was 70.26%.

When a single dense point was moved to an empty place, the correct symbol remained 74.53% of the time. **In 25.45% of cases, the direction was misread and that symbol stayed around the whole ring.** If you look only at the number of marks, both are the same 257.

[Comparison of A to F](experiments/yada/) · [Results by condition](experiments/yada/Gamaya-GAM-Yada/results/summary.csv) · [Steps to reproduce](experiments/yada/#run)

## Follow-up: Can the one who was helped teach the next?

In [Yada-Renewal](experiments/yada/Yada-Renewal/), each spot revises its own way of sending so that its neighbors' marks increase. In some cases, undoing one spot's change just once meant that a change the same spot needed 4 steps later also disappeared.

[Yada-Relay](experiments/yada/Yada-Relay/) cut off the first sender. In the original ring, the next one already had the rule for reading marks. So here each one has its own rule and can learn from the change between before and after being helped. Under the condition using 16 examples, of the 3,015 lineages in which the first receiver gained the ability, **the next one also gained the same operation in 2,580.** When the receiver's rule was erased and only the finished form was returned, the number was 0.

[Reanalysis of the previous 6 experiments](experiments/yada/Yada-6-Analysis/) · [Results on self-reflection and altruism](experiments/yada/Yada-Renewal/results/summary.csv) · [Results on passing on the ability](experiments/yada/Yada-Relay/results/summary.csv)

## Follow-up: Can the judgment that corrects a teacher's oversight be passed on too?

[Yada-Dissent](experiments/yada/Yada-Dissent/) teaches a way of going back to the original arrangement when teacher and learner have overlooked the same place. With 16 sets of examples, of the 571 lineages that had a chance to correct in 2 generations in a row, **both generations succeeded in 492.** In the 588 lineages where the method of judgment itself still held an error, however, there was no case in which the next generation fixed that error from the same information.

[Comparison by generation](experiments/yada/Yada-Dissent/results/matched.csv) · [Test with altered demonstrations of the judgment](experiments/yada/Yada-Dissent/recheck.md) · [Observing 3 rows versus the whole ring](experiments/yada/Yada-Dissent/probe/)

## Follow-up: Can an AI choose what it wants to find out?

In [Yada-Inquiry](experiments/yada/Yada-Inquiry/), an AI chose which lamps to change and which to read after one step on a ring of 257 lamps. With no accuracy or cost target, **all 12 designs distinguished all 256 rules**. Five initial notes explicitly called for a unique answer. When told that everyday inputs would have only one lamp on, all three follow-up runs chose to read four lamps. That left 16 rules consistent with each reading, all giving the same answer for every everyday input.

## 4　What this cannot say

The properties of Rust and the rules I set here are separate things. That keeping someone waiting makes you crash, that waiting makes you stall, that fire can be given to only one person while a lamp can be lent to any number: these are properties of Rust itself. That the body is 8, the rate of being wounded, the strength of the lamp and the way body is shared are rules I set for this experiment, and the numbers of layers and souls come from them.

In `gamaya.rs`, the properties of Rust are that nothing happens until you are led, that you cannot become deathless while still holding something mortal, and that you cannot die twice. The way of restating, calling φ the truth, handing the lamp to two people and giving the three disturbances equal strength are rules I set here. Whether the 1 lie that does not move is left over depends on the number of digits. Deathlessness lasts until the program ends.

## 5　How to run

For the additional experiments under "Going around", see the [steps to reproduce Cycle-Relay](experiments/cycle/Cycle-Relay/#run) and the [steps to reproduce Cycle-Value](experiments/cycle/Cycle-Value/#run). The large CSV files can be unpacked in their own folders.

The programs under "Descending" and "Ascending" need only `rustc`. They were checked with version 1.100.1. [Reproducing the follow-ups](experiments/return/#run) also uses Python 3.10 or later.

```bash
cd descent
RUSTC_BOOTSTRAP=1 rustc -O pioneer.rs && ./pioneer
rustc -O descent.rs && ./descent
rustc -O unscathed.rs && ./unscathed
rustc -O lantern.rs && ./lantern
rustc -O shaft.rs && ./shaft
rustc -O stay.rs && ./stay

cd ../ascent
rustc -O breach.rs && ./breach
rustc -O gamaya.rs && ./gamaya
rustc -O sandhi.rs && ./sandhi

cd ../cycle
rustc -O neo_smith.rs && ./neo_smith
rustc -O approval.rs && ./approval
rustc -O choice.rs && ./choice
```

`neo_smith.rs` takes about a minute. The others finish in about 10 seconds at most. `pioneer.rs` uses the still-experimental `become`, so either set `RUSTC_BOOTSTRAP=1` or run it with nightly Rust.

To try every lie in `gamaya.rs`, run `./gamaya all`. It takes about a minute and a half (on 2 cores). The 2 lines that are commented out will be refused by the compiler if you restore them.

`./stay endless` keeps sending copies, and pressing Enter makes it surrender. `./stay 5000000000` sends 5 billion people (about a minute). For the version that holds on to everyone, set a memory limit before running it (Linux). It stops on purpose.

```bash
(ulimit -v 1048576; ./stay keep)
```

You can try the comparison of ways of holding in `sandhi.rs` from the `ascent` folder (Linux). Both crash on purpose.

```bash
(ulimit -s 8192; ./sandhi wait 80000)
(ulimit -v 1048576; ./sandhi keep)
```

You can try the comparison with different amounts of memory from the `descent` folder as follows (Linux). The first one crashes on purpose.

```bash
(ulimit -s 65536; ./pioneer return 1060000)
(ulimit -s 256; ./pioneer become 5000000000)
```

The bottom in `descent.rs` changes every time you run it. `unscathed.rs`, `lantern.rs`, `shaft.rs`, `breach.rs`, `gamaya.rs`, `neo_smith.rs`, `approval.rs` and `choice.rs` have fixed random seeds and give exactly the numbers above.

Earlier versions of `descent.rs` (one in which you are always wounded, one decided by lot, and one that prevents the soul from being faked from outside) are in the git history.

## License

[MIT](LICENSE)
