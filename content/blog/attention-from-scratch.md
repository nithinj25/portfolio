---
title: "Attention, From Scratch: The Explanation I Wish I Had"
description: "Attention builds up one piece at a time on a three-word sentence, with every number checked in code, using YouTube search as the running analogy."
date: 2026-11-27
tags: [ai, transformers]
cover: /blog/attention-from-scratch/00-cover.png
coverAlt: "Cover for Attention, From Scratch"
---

Attention is one idea: every word in a sentence looks at every other word, decides which ones matter to it, and rewrites itself using them. The famous formula, softmax(QKᵀ / √d\_k) · V, is just that sentence written in math.

When I sat down to learn it, most explainers either threw that formula at me in the first paragraph or hid it behind so many analogies that I never saw a single real number move. So this post does what I needed. It builds attention up one piece at a time on a single three-word sentence, **river bank flooded**, and checks every number in code.

**How this post teaches.** It borrows two styles from the people who taught me most:

- **Build it up in code, like Andrej Karpathy.** Start with the dumbest version that runs, look at what's wrong with it, and fix exactly that. The code grows from plain averaging (v1), to a matrix trick (v2), to real scores (v3), to full self-attention (v4), the same progression as his lecture [Let's build GPT: from scratch, in code, spelled out](https://www.youtube.com/watch?v=kCc8FmEb1nY).
- **See it before you compute it, like 3Blue1Brown.** Meanings are directions, matching is the length of a shadow, and attention's output is a nudge that moves a word's arrow. That's the spirit of his chapter [Attention in transformers](https://www.3blue1brown.com/lessons/attention).

**One analogy runs through the whole post: YouTube search.**

You already do attention every time you read. When you see "river bank flooded", you don't look "bank" up in a dictionary. Your eyes flick back to "river", and you just *know* it's the land beside the water. To slow that glance down, imagine every word in the sentence is a YouTube channel that has posted one video:

- **River** posted *"Rivers and floods 101"*
- **Flooded** posted *"Flood news: what happened"*
- **Bank** posted *"Banks, explained"*, and the video is half about riverbanks and half about money, because "bank" can mean either

Bank is confused, so it does what you would do: it **searches**. It types *"anything about water?"* into the search bar, scans the titles that come up, and spends most of its watch time on the best match, River's video. After watching, it's sure: this "bank" is a riverbank.

**That's attention: a word searches the other words, spends its time on the best matches, and updates what it means from what it watched.** Every word runs its own search at the same time, and its own video shows up in its results too. Here's how each part maps onto the math:

| on YouTube | in attention |
| --- | --- |
| each word is a channel with one video | the tokens of the sentence |
| Bank's video is half riverbanks, half money | an ambiguous embedding |
| what you type into the search bar | the query |
| each video's title and tags | the key |
| what's actually in the video | the value |
| one hour of watch time, split between videos | softmax weights that sum to 1 |
| what you understand after watching | the output |
| you can't watch a video that isn't uploaded yet | the causal mask |
| several searches at once | multi-head attention |

**Watch it move.** Every step is animated in [Attention, Animated](https://attention-animated.vercel.app/), and each section below names the short video clip that goes with it.

## 1. Before attention: what is a word to a model?

### A language model does one thing: guess the next token

Strip away the chat interface and a model like GPT does exactly one thing: **given some text, it outputs a probability for every possible next piece of text.** Then it picks one, adds it to the end, and asks again. Karpathy's lecture builds GPT as a model that keeps predicting the next character of Shakespeare, and 3Blue1Brown's Transformers chapters open the same way. Given "river bank", a trained model might say (illustrative numbers):

| next token | probability |
| --- | --- |
| flooded | 0.609 |
| eroded | 0.224 |
| approved | 0.136 |
| loan | 0.030 |

Everything inside the model, attention included, exists to make that table better. If "bank" can't tell it's a riverbank, "approved" gets rated too highly.

### Tokens: text becomes numbers

A network can only do arithmetic, so text is chopped into **tokens**, and each token gets an ID from a fixed **vocabulary**. Karpathy's lecture uses single characters (65 of them). GPT-2 and GPT-3 use 50,257 subword pieces. We'll use whole words and a vocabulary of five:

```python
vocab = ["river", "bank", "flooded", "loan", "approved"]
stoi  = {w: i for i, w in enumerate(vocab)}
ids   = [stoi[w] for w in "river bank flooded".split()]   # [0, 1, 2]
```

![Text becomes tokens, and each token becomes an ID from the vocabulary: river 0, bank 1, flooded 2](/blog/attention-from-scratch/03-fig-tokens.png)

In YouTube terms, the ID is a channel's **handle**: it says who you are, not yet what your video is about.

### Embeddings: one row per token

The model keeps a table called the **embedding matrix**, with one row per vocabulary token. Looking a token up means taking its row:

```python
import numpy as np

#              water money noun verb     (toy labels; real dimensions have no names)
E = np.array([[2,    0,    1,   0],    # 0 river
              [1,    1,    1,   0],    # 1 bank
              [1,    0,    0,   1],    # 2 flooded
              [0,    2,    1,   0],    # 3 loan
              [0,    1,    0,   1]],   # 4 approved
             dtype=float)
X = E[ids]       # one row per token, shape (3, 4)

one_hot = np.eye(len(vocab))[ids]
print(np.allclose(one_hot @ E, X))   # True: the lookup is a matrix multiply
```

![A one-hot vector for bank times the 5 by 4 embedding table picks out bank's row, 1 1 1 0](/blog/attention-from-scratch/04-fig-lookup.png)

As Karpathy points out, the lookup is secretly a one-hot vector times a matrix. So the embedding is just the first layer of the network, **learned** like every other weight: it starts random, and training moves tokens that behave alike towards similar rows. For scale, 3Blue1Brown uses GPT-3's numbers: 12,288 columns and 50,257 tokens, about 617 million numbers in this one table. In YouTube terms, a token's row is its channel's **video**: what it has to offer, and the same video whatever sentence it appears in.

### What the numbers mean: directions

The 3Blue1Brown picture: **a row of numbers is an arrow, and directions carry meaning.** Words used in similar ways point in similar directions, and even the differences between arrows can mean something. The classic example is that king − man + woman lands near queen.

![Idealised sketch: the arrow from man to woman points the same way as the arrow from king to queen](/blog/attention-from-scratch/05-fig-king-queen.png)

We measure "points the same way" with the dot product, divided by both lengths to give the cosine of the angle between the arrows:

cos θ = (a · b) / (|a| |b|)

Run it on our table and "bank" is **exactly as close to "river" as to "loan"**: the cosine is 0.775 for both, while river and loan barely resemble each other (0.200). Bank's arrow sits right between two meanings.

![On the water and money axes, bank at (1, 1) sits 45 degrees from both river (2, 0) and loan (0, 2)](/blog/attention-from-scratch/06-fig-directions.png)

![One word, two meanings](/blog/attention-from-scratch/01-one-word-two-meanings.gif)

### The two blind spots of a lookup table

**It can't see context.** "bank" gets the same row whatever surrounds it:

```python
X_river = E[[stoi[w] for w in "river bank flooded".split()]]
X_loan  = E[[stoi[w] for w in "loan bank approved".split()]]
print(X_river[1], X_loan[1])    # [1. 1. 1. 0.] [1. 1. 1. 0.]   identical
```

![bank gets the identical row (1, 1, 1, 0) in 'river bank flooded' and in 'loan bank approved'](/blog/attention-from-scratch/07-fig-context-blind.png)

Updating each row using its neighbours is attention's job, and it's what the rest of this post builds.

**It can't see order.** "dog bites man" and "man bites dog" get the same three rows, just shuffled. So models add a second table with one row per *position*, X = E\[ids\] + P\[:n\], like stamping each video with when it was uploaded. Karpathy's GPT learns this table. The original paper uses fixed sine and cosine waves (Section 6 shows them). We leave positions out so the numbers stay clean.

### Where attention sits in a Transformer

A GPT-style Transformer tokenizes, embeds, then runs the same block N times. Each block is **communication followed by computation**, in Karpathy's words. In **attention**, tokens talk to each other, and it's the only place information moves between positions. In the **MLP**, each token thinks alone. Neither step replaces a token's vector: each one **adds** to it (x = x + attention(x), then x = x + mlp(x)). This is the residual connection, which is why attention's output is best read as a nudge. At the top, the last vector becomes one score per vocabulary token, and softmax turns those scores into the next-token table we started with. Softmax shows up twice: inside attention, deciding **who to listen to**, and at the end, deciding **which word comes next**.

![a GPT-style Transformer, one pass](/blog/attention-from-scratch/08-diagram-transformer.png)

## 2. The bank problem, and the dumbest fix that almost works

Here's the question for the rest of the post, and it's worth pausing on: **using only the other words in the sentence, how could we swing bank's arrow towards "water"?** River is pointing right at the answer. We need a way for bank to look at it.

![bank's arrow, version by version](/blog/attention-from-scratch/09-diagram-bank-journey.png)

The dashed arrow is bank on its own. Each version below swings it closer to the water axis, and full attention lands it at about 9°.

This is Bank's problem from the opening. On its own it's stuck at 45°, and the answer is one video away. Attention doesn't make it cleverer on its own: it lets it **absorb what its neighbours know**. From here on we only need the water and money columns of each video: River (2, 0), Bank (1, 1), Flooded (1, 0).

> **Predict first.** If every word watches every video for exactly the same time, what happens to River, whose video is pure water? Think about it, then read on.

### Version 1: just average everyone

Forget the search bar for a moment. Each video is just two numbers, (water, money), and "watching" a video means taking in those two numbers. The dumbest version doesn't search at all: every word watches all three videos, its own included, for exactly the same time (a third of the hour each). So every word walks away with the **average** of the three videos.

```python
V = np.array([[2, 0],    # River shares:   water 2, money 0
              [1, 1],    # Bank shares:    water 1, money 1
              [1, 0]],   # Flooded shares: water 1, money 0
             dtype=float)

out = np.zeros_like(V)
for i in range(3):
    out[i] = V.mean(axis=0)
print(out)     # every row: [1.333 0.333]
```

Here is that average worked out by hand:

|  | River's video | Bank's video | Flooded's video | average (÷ 3) |
| --- | --- | --- | --- | --- |
| water | 2 | 1 | 1 | 4 ÷ 3 = **1.33** |
| money | 0 | 1 | 0 | 1 ÷ 3 = **0.33** |

And every word ends up with that same pair:

| word | before | after | what happened |
| --- | --- | --- | --- |
| Bank | (1, 1) | (1.33, 0.33) | ✅ now mostly water: it got the riverbank meaning |
| River | (2, 0) | (1.33, 0.33) | ❌ was pure water, now has money in it |
| Flooded | (1, 0) | (1.33, 0.33) | ❌ changed too, for no reason |

The angle is just a way to read the mix: 45° means equal water and money (Bank's confusion), and 0° means pure water. Bank moved from 45° to 14°, so the good news is real. But two things went wrong:

1. **River caught Bank's confusion.** It was pure water, (2, 0), and now it has money in it.
2. **Everyone is identical.** The whole sentence has collapsed into one blob.

Both bugs have one root cause: every word gives every video **exactly the same watch time**, a third each. Bank *should* spend most of its hour on River's video, and River should mostly stick with its own. Version 1 has no way to choose. Every version after this one fixes exactly that: each word decides how long to watch each video.

### Version 2: write the watch time down as a grid

Here's a useful trick. Write down how each word splits its hour as a grid of numbers called W: **row 1 is River's plan, row 2 is Bank's, row 3 is Flooded's**. Then one line of code, W @ V, does everyone's averaging at once.

We'll also add one rule now (Section 5 explains why GPT needs it): a word can only watch videos uploaded before it, never later ones. So River can only watch itself, Bank can watch River and itself, and Flooded can watch all three. In the grid, that makes the top-right corner all zeros:

```python
T = np.tril(np.ones((3, 3)))
W = T / T.sum(axis=1, keepdims=True)
print(W @ V)
# [[2.    0.   ]   River: only its own video, stays pure water
#  [1.5   0.5  ]   Bank: half River, half its own  (18 degrees)
#  [1.333 0.333]]  Flooded: everyone
```

Now we swap in a function called softmax. For now it gives exactly the same grid:

```python
def softmax(x):
    x = x - x.max(axis=-1, keepdims=True)    # stops e^(big number) overflowing
    e = np.exp(x)
    return e / e.sum(axis=-1, keepdims=True)

scores = np.zeros((3, 3))     # "every video looks equally good"
scores[T == 0] = -np.inf      # ...except videos not uploaded yet
W = softmax(scores)           # identical to the tril weights
```

Why bother? Because softmax works from a list of **scores**. When every score is equal (all zeros here), it splits the hour equally, which is just Version 1 again. And a score of −∞ gives a video 0 minutes, which hides the videos that aren't uploaded yet.

So the scores line is now a dial, and right now it's set to "no preference". The whole trick of attention is to replace those zeros with real scores: how well each video matches what each word is looking for. It's what you do on YouTube too. You don't watch every result for the same time; you pick based on what you searched for and what each title promises.

One more thing to notice: each row of W is one word's own plan, and no row has to wait for another. So every word's averaging can happen at the same time, in one matrix multiply. GPUs are built to do exactly that, which is a big reason Transformers are fast to train.

## 3. The search and the title: queries and keys

Imagine you're Bank and you're about to search. You need two things: **what you type in the search bar** (what you're looking for) and **a title on each video** (what it says it's about). Then you need one number per video for how well the two match.

Attention gives every word exactly those two things: a **query** (its search) and a **key** (its title). Every word searches and gets searched, at the same time. Karpathy puts it this way: how well one word's query matches another word's key decides how much information flows between them. Both come from the same embedding x, multiplied by two different matrices:

q = x · W\_Q      k = x · W\_K

![bank's embedding (1, 1, 1, 0) read through W\_Q, W\_K and W\_V gives its query (1, 0), key (1, 1) and value (1, 1)](/blog/attention-from-scratch/10-fig-three-lenses.png)

So one word doesn't have three meanings. Its one embedding is looked at through three lenses: W\_Q makes its search, W\_K makes its title, and W\_V (coming in Section 4) makes its video's content. In a real model nobody designs these lenses. They start as random numbers, and training slowly adjusts them until the model gets good at predicting the next word. The ones below are set by hand so we can read them.

Here's what our hand-made lenses produce. The nouns (River, Bank) search for "anything about water?". The verb (Flooded) searches for "which of you is the thing?". Each title has two numbers: **slot 1 says how much the video is about water, slot 2 says "I'm a thing (a noun)"**:

| channel | search, q | title, k |
| --- | --- | --- |
| River | (1, 0): "anything about water?" | (2, 1): very watery, and about a thing |
| Bank | (1, 0): "anything about water?" | (1, 1): a bit watery, and about a thing |
| Flooded | (0, 1): "which of you is the thing?" | (1, 0): a bit watery, not a thing |

![Keys: what each word advertises](/blog/attention-from-scratch/02-keys-what-each-word-advertises.gif)

![Bank asks its question](/blog/attention-from-scratch/03-bank-asks-its-question.gif)

### Matching is measuring a shadow

How do we turn a search and a title into one score? Draw both as arrows. Shine a light straight down onto the search arrow and look at the shadow the title casts on it. A long shadow means a good match. That shadow's length (times the search's length) is the **dot product**, and computing it is easy: multiply the numbers slot by slot, then add them up.

q · k = q₁k₁ + q₂k₂ = |q| |k| cos θ

> **Predict first.** Bank's search is (1, 0). What does it score against Flooded's title, (1, 0)? And does River's "about a thing" slot help River at all?

A long shadow means a strong match. No shadow means unrelated. A shadow pointing backwards (a negative score) means "the opposite of what you searched for". Bank's search is (1, 0), so each score is simply the title's water number:

| Bank's search vs | title k | q · k |
| --- | --- | --- |
| River's video | (2, 1) | 1×2 + 0×1 = **2** |
| its own video | (1, 1) | 1×1 + 0×1 = **1** |
| Flooded's video | (1, 0) | 1×1 + 0×0 = **1** |

Notice that River's "I'm a thing" slot made no difference. Bank's search has a 0 in that slot, so it doesn't care about it. **A score only counts the parts of the title the search is asking about.** And all of these scores, for every word at once, come from one matrix multiply: Q Kᵀ.

Flooded shows the same rule from the other side. It's a verb, so its search is (0, 1): "which of you is the thing?". It scores 1 against River's title (2, 1), 1 against Bank's (1, 1), and 0 against its own (1, 0). Its own video is watery, but Flooded isn't searching for water, so that doesn't count.

![The dot product as a shadow](/blog/attention-from-scratch/04-dot-product-as-shadow.gif)

### Why divide by √d\_k: the coin-flip argument

Our titles have 2 slots. The original Transformer's have 64, and that causes a problem.

Imagine a search and a title with 64 random slots each, for a video that has nothing to do with the search. Each slot either agrees (+1) or disagrees (−1), like a coin flip, and the score adds them all up. Most flips cancel out, but not all of them: the total usually lands about √64 = 8 away from zero. **So bigger vectors give bigger scores, even for junk.** I flipped 200,000 sets of coins to check:

| tags (d\_k) | typical size of the total | √d\_k |
| --- | --- | --- |
| 4 | 2.00 | 2 |
| 16 | 4.00 | 4 |
| 64 | 7.99 | 8 |
| 256 | 15.99 | 16 |

Why do big scores matter? In Section 4 we turn scores into watch time using e^(score), which blows big numbers up. Scores of (8, 4, 4) give 96.5%, 1.8% and 1.8%: one video takes almost the whole hour just from coin-flip luck, and the model can barely learn. Divide by √64 = 8 first and the scores become (1, 0.5, 0.5), which gives a sensible 45.2%, 27.4% and 27.4%.

In our toy d\_k = 2, so we divide by √2 ≈ 1.414. Bank's scores (2, 1, 1) become (1.414, 0.707, 0.707).

Think of √d\_k as a volume knob for softmax. Scores that are too big make it pick one winner and ignore the rest. Scores that are too small make it treat every video the same. Dividing by √d\_k keeps it in the middle, whatever the vector size.

> **From the paper.** Attention Is All You Need makes the same argument in a footnote: if each number is random (average 0, variance 1), the score has variance d\_k, and dividing by √d\_k brings it back to 1.

![Scaling scores by the square root of d_k](/blog/attention-from-scratch/05-scale-by-root-dk.gif)

![Why divide by the square root of d_k](/blog/attention-from-scratch/11-why-divide-by-root-dk.gif)

### Version 3: real scores

Now we finally replace the line of zeros with real scores:

```python
X   = np.array([[2, 0, 1, 0], [1, 1, 1, 0], [1, 0, 0, 1]], dtype=float)
W_q = np.array([[0, 0], [0, 0], [1, 0], [0, 1]], dtype=float)   # "write your search"
W_k = np.array([[1, 0], [0, 0], [0, 1], [0, 0]], dtype=float)   # "write your title"

Q, K = X @ W_q, X @ W_k
scores = Q @ K.T / np.sqrt(K.shape[-1])     # used to be np.zeros((3, 3))
print(scores.round(3))
# [[1.414 0.707 0.707]
#  [1.414 0.707 0.707]
#  [0.707 0.707 0.   ]]
```

## 4. One hour of watch time: softmax, values and the nudge

### Softmax splits the watch time

Bank now has three scores, (1.414, 0.707, 0.707), and one hour to spend. We want a rule that:

1. gives every video some time (even with a negative score, since you can't watch for negative minutes),
2. gives better matches a lot more time, and
3. always adds up to exactly 60 minutes.

Softmax does all three. Raise e to each score: the result is always positive, and every extra point of score multiplies the time by about 2.7. Then divide by the total so the shares add up to 1:

share\_i = e^(s\_i) / Σⱼ e^(s\_j)

> **Predict first.** River's score (1.414) is exactly double the others' (0.707). Will River get exactly double the watch time? If so, is it *because* the score doubled?

| video | scaled score | e^(score) | share | minutes |
| --- | --- | --- | --- | --- |
| River's | 1.414 | 4.113 | 0.503 | **30.2** |
| its own | 0.707 | 2.028 | 0.248 | **14.9** |
| Flooded's | 0.707 | 2.028 | 0.248 | **14.9** |
| total |  | 8.169 | 1.000 | 60.0 |

River's score is only 0.707 higher than the others, but e^0.707 ≈ 2.03, so River gets twice the time. **It's the gap between scores that matters, not the scores themselves**: add the same number to every score and the split doesn't change. That's why the softmax code subtracts the biggest score first. The split stays the same, and the numbers stay small enough not to overflow.

![Softmax turns scores into shares](/blog/attention-from-scratch/06-softmax-scores-to-shares.gif)

### The title is not the video

A title helps you decide what to click. But what you actually learn comes from what's **in** the video. That's the third vector, the **value**: v = x W\_V, what a word hands over when someone watches it. A video's title and its content can be different things, and keeping them separate lets the model learn each one on its own.

Karpathy's summary, roughly: the query is what a word is looking for, the key is what it has, and the value is what it will tell you if you're interested. In our toy, the values are the water and money numbers from Section 2: (2, 0), (1, 1), (1, 0).

### After watching: the blend, and the nudge

| video | share × what's in it | what Bank took away |
| --- | --- | --- |
| River's | 0.503 × (2, 0) | (1.007, 0) |
| its own | 0.248 × (1, 1) | (0.248, 0.248) |
| Flooded's | 0.248 × (1, 0) | (0.248, 0) |
| **after watching** | sum | **(1.503, 0.248)** |

Picture it with arrows. Shrink each video's arrow by Bank's share of watch time, then place them tip to tail. The chain ends at (1.50, 0.25). Bank's arrow has swung from 45° to about 9°: it now clearly means a riverbank.

![Blending values tip to tail](/blog/attention-from-scratch/07-blend-values-tip-to-tail.gif)

> **Predict first.** Bank started at (1, 1). After watching, will it gain more water, or lose more money?

Here's the 3Blue1Brown way to see it: **attention gives each word a nudge.** In a real Transformer, the blend isn't used on its own. It's added on top of the word's original arrow (this is called the residual connection). So the real question is: given its neighbours, which way should each word move, and by how much?

For Bank, the change is (1.503, 0.248) − (1, 1) = (+0.50, −0.75): more water, much less money. In a different sentence, the same word gets a different nudge. That's what people mean by a contextual embedding. (A real model also multiplies the blend by one more matrix, W\_O, before adding it.)

### Same word, two sentences

Here's that claim with real numbers. Same embedding table, same W\_Q, W\_K and W\_V; only the sentence changes. In "loan bank approved", no title is watery, so Bank's search for water finds nothing better than its own video. It spends half its hour there (0.50) and a quarter on each neighbour, and ends up at (0.50, 1.25), about 68°: clearly money.

![bank's watch time and final arrow in 'river bank flooded' (9 degrees, water) and in 'loan bank approved' (68 degrees, money)](/blog/attention-from-scratch/16-fig-two-sentences.png)

| sentence | how Bank splits its hour | Bank after watching | nudge |
| --- | --- | --- | --- |
| river bank flooded | river 0.50 · bank 0.25 · flooded 0.25 | (1.50, 0.25), 9° | (+0.50, −0.75): towards water |
| loan bank approved | loan 0.25 · bank 0.50 · approved 0.25 | (0.50, 1.25), 68° | (−0.50, +0.25): towards money |

Bank started with exactly the same embedding in both sentences. Only its neighbours were different, and that alone sent it to two different meanings. **That's the whole point of attention.**

### Version 4: self-attention, complete

```python
def self_attention(X, W_q, W_k, W_v, causal=False):
    Q, K, V = X @ W_q, X @ W_k, X @ W_v       # searches, titles, what's in each video
    scores = Q @ K.T / np.sqrt(K.shape[-1])   # shadows, scaled
    if causal:                                # not uploaded yet (Section 5)
        n = len(X)
        scores = np.where(np.tril(np.ones((n, n))) == 0, -np.inf, scores)
    W = softmax(scores)                       # how each word splits its hour
    return W @ V, W                           # what everyone knows after watching

W_v = np.array([[1, 0], [0, 1], [0, 0], [0, 0]], dtype=float)
out, W = self_attention(X, W_q, W_k, W_v)
# W:   [[0.503 0.248 0.248]      out: [[1.503 0.248]
#       [0.503 0.248 0.248]            [1.503 0.248]
#       [0.401 0.401 0.198]]           [1.401 0.401]]
```

Here's the same thing as one formula. This is Equation 1 of the paper:

Attention(Q, K, V) = softmax(QKᵀ / √d\_k) · V

Read it as the YouTube search, left to right:

- **Q Kᵀ** scores every search against every title.
- **÷ √d\_k** removes the coin-flip inflation.
- **softmax** turns each row into a plan for the hour.
- **× V** watches the videos.

Every row of W adds up to 1. Flooded, the verb searching "which of you is the thing?", gives 40% to each noun and 20% to itself. (River and Bank get identical rows only because my toy gives every noun the same search. A trained model would learn a different search for each word.)

Here's every version of W from this post side by side. Each one is just a different grid of watch time, and each fixes what the version before it got wrong:

![Four 3 by 3 grids of attention weights: v1 all 0.33, v2 lower triangle, full attention rows 0.50/0.25/0.25 and 0.40/0.40/0.20, and the causal-masked version](/blog/attention-from-scratch/19-fig-heatmaps.png)

![Every word at once](/blog/attention-from-scratch/08-every-word-at-once.gif)

![Moving the query](/blog/attention-from-scratch/10-moving-the-query.gif)

## 5. Masks, heads and the bill

### The causal mask: you can't watch what isn't uploaded yet

GPT writes one word at a time, like videos going up one after another. When the third video goes up, it can only refer to the first two, because the fourth doesn't exist yet.

During training we give the model a whole sentence at once (it's faster), so we have to hide the future: **each word may only watch its own video and the ones uploaded before it.** A future video gets a score of −∞, which softmax turns into 0 minutes, and the remaining videos share the full hour:

| whose search ↓ / video → | River | Bank | Flooded | after watching |
| --- | --- | --- | --- | --- |
| River | 1.000 | not up yet | not up yet | (2.00, 0.00) |
| Bank | 0.670 | 0.330 | not up yet | (1.67, 0.33) |
| Flooded | 0.401 | 0.401 | 0.198 | (1.40, 0.40) |

Check Bank's row: 4.113 ÷ (4.113 + 2.028) = 0.670, so 40 minutes on River's video and 20 on its own. Karpathy points out that this one masking line is the only difference between a decoder block (GPT, which writes left to right) and an encoder block (which reads a whole input at once, where seeing ahead is fine).

![The causal mask](/blog/attention-from-scratch/09-causal-mask.gif)

### Attention is a group chat, not a pipeline

Karpathy's most useful way to think about it: **attention is how words talk to each other.** Picture the words as people in a group chat. Each one reads messages from the others it's allowed to see, and decides how much to listen to each one based on what they say. Two facts follow from this:

- **Attention doesn't know word order.** Nothing in the formula looks at where a word sits. Shuffle the words and you get the same outputs, just shuffled. Search results don't know which channel posted first either. That's why we add the position vectors from Section 1.
- **A word can search a different sentence.** In cross-attention, the searches come from one sentence and the titles and videos from another. A model translating English into Kannada searches the English sentence's videos while it writes the Kannada one.

### Multi-head: several searches at once

One search can only ask one question. Bank might also want to know "which word is acting on me?" or "is anyone talking about money?". So attention runs several searches side by side, each with its own W\_Q, W\_K and W\_V. **Each search is called a head.** At the end, the heads' answers are glued together and mixed by one more matrix, W\_O:

head\_i = Attention(X · W\_Q⁽ⁱ⁾, X · W\_K⁽ⁱ⁾, X · W\_V⁽ⁱ⁾)  
MultiHead(X) = concat(head₁, …, head\_h) · W\_O

The original Transformer split each word's 512 numbers across 8 heads of 64 numbers each (the 64 from the coin-flip table). So eight questions cost about the same as one big one.

Here's what three heads could do for Bank in our sentence. Each head has its own W\_K, so each one sees different titles: in the first, titles say how watery a video is; in the second, whether the word is a thing; in the third, whether it's an action.

| head: Bank's search | River | Bank | Flooded |
| --- | --- | --- | --- |
| "anything about water?" | **0.50** | 0.25 | 0.25 |
| "which of you is a thing?" | **0.40** | **0.40** | 0.20 |
| "which of you is the action?" | 0.25 | 0.25 | **0.50** |

Each head listens to a different word. Glue the three answers together and Bank knows its topic (water), what kind of word it is (a thing, like river) and what happened to it (flooded), all at once.

### The bill: every word checks every title

Every word's search is checked against every title. So **n words means n × n scores**, for every head in every layer. Computer scientists write this as O(n² · d\_k).

| tokens (n) | title checks (one head, one layer) |
| --- | --- |
| 3 | 9 |
| 1,000 | 1,000,000 |
| 4,096 | 16,777,216 |
| 128,000 | 16,384,000,000 |

Double the length of the text and you get four times the checks. That's the price of letting every word reach every other word directly, which older models that read one word at a time (RNNs) couldn't do. It's also why very long inputs are expensive.

### Break it to understand it

The best way to see why each piece of the formula is there: take it out and see what breaks.

| remove this | what breaks | in our example |
| --- | --- | --- |
| softmax (use raw scores as weights) | weights no longer add to 1 and can go negative, so vectors inflate or flip | Bank's weights sum to 2.83 and its vector balloons to (4.24, 0.71) |
| ÷ √d\_k | big vectors make softmax winner-take-all, and learning stalls | at d\_k = 64, one video takes 96.5% of the hour from noise alone |
| the causal mask | in training, each word can read the word after it, so the model learns to copy instead of predict, and fails when generating | the masked grid in Section 4 turns back into the full one |
| positions | word order vanishes | "dog bites man" = "man bites dog": shuffling the rows only shuffles the outputs |
| the residual (x + attention(x)) | attention replaces a word instead of nudging it, so its original meaning is lost and deep stacks train badly | Bank would become (1.50, 0.25) and forget it was ever (1, 1) |

## 6. Reading the paper: Attention Is All You Need

Everything above comes from one paper: [*Attention Is All You Need*](https://arxiv.org/abs/1706.03762) (Vaswani, Shazeer, Parmar, Uszkoreit, Jones, Gomez, Kaiser and Polosukhin, 2017). It introduced the Transformer, a model built only from attention, without the older recurrent or convolutional layers. Now that you've built it piece by piece, Section 3 of the paper reads like a summary of things you already know.

| paper section | what it covers | where it is in this post |
| --- | --- | --- |
| 3.1 Encoder and decoder stacks | 6 + 6 layers, residuals, layer norm | Section 1, below |
| 3.2.1 Scaled dot-product attention | Equation 1 and √d\_k | Sections 3 and 4 |
| 3.2.2 Multi-head attention | 8 heads of width 64 | Section 5 |
| 3.2.3 Applications of attention | encoder, masked decoder, cross | Section 5, below |
| 3.3 to 3.5 | feed-forward, embeddings, positions | Section 1, below |
| 4 and Table 1 | why self-attention | Section 5, below |

**Why dot products (3.2.1).** The main alternative back then, additive attention, scored each pair with a small neural network. The paper says both cost about the same in theory, but dot products are much faster in practice, because GPUs are very good at matrix multiplication. The √d\_k footnote from Section 3 is here too.

**Three uses of attention (3.2.3).** The original Transformer was built for translation, so it has two halves: an **encoder** that reads the input sentence and a **decoder** that writes the output. Attention shows up in three places:

- **Encoder self-attention, no mask:** every word sees every word (every video is already up).
- **Masked decoder self-attention:** future words get a score of −∞, so the decoder only uses words it has already written (only videos uploaded so far).
- **Encoder–decoder cross-attention:** the searches come from the decoder, the titles and videos from the encoder (searching another sentence's videos).

GPT keeps only the decoder half, without the cross-attention.

![Encoder self-attention with no mask, decoder masked self-attention plus cross-attention to the encoder, and GPT as a decoder-only stack](/blog/attention-from-scratch/25-fig-attention-uses.png)

**The rest of the block (3.1, 3.3, 3.4).** Each step's output is added back onto its input (the nudge from Section 4), and then each vector is rescaled to a standard size, which is called layer norm: LayerNorm(x + Sublayer(x)). (Karpathy's GPT does the layer norm before each step instead, a small change from the paper.)

The feed-forward part, where each word thinks on its own, is FFN(x) = max(0, xW₁ + b₁)W₂ + b₂: it widens each vector from 512 to 2048 numbers and back. The paper also uses one shared table for the input embeddings and the final layer, and multiplies the embeddings by √d\_model.

**Positions as waves (3.5).** Instead of learning a table of positions, the paper adds fixed waves:

PE(pos, 2i) = sin(pos / 10000^(2i / d\_model))  
PE(pos, 2i+1) = cos(pos / 10000^(2i / d\_model))

The first columns wiggle fast and the later ones barely move, like the second, minute and hour hands of a clock. Together they give every position a unique fingerprint. With d\_model = 4, bank (position 1) gets (0.841, 0.540, 0.010, 1.000). The paper picked waves because they make it easy for the model to work out how far apart two words are, and it reports that learned positions worked about as well.

![Heatmap of sinusoidal positional encodings for 64 positions and 128 dimensions: fast stripes on the left, slow bands on the right](/blog/attention-from-scratch/26-fig-positional-encoding.png)

**Why self-attention won (Section 4, Table 1).** Here n is the number of words and d is the size of each vector:

| layer type | work per layer | steps one after another | longest path between two words |
| --- | --- | --- | --- |
| Self-attention | O(n² · d) | O(1) | O(1) |
| Recurrent (RNN) | O(n · d²) | O(n) | O(n) |
| Convolutional | O(k · n · d²) | O(1) | O(log\_k n) |

With attention, every word's search runs at the same time, and River's video is one step away from every other word. In an RNN, information has to pass through every word in between, one step at a time.

The catch is in the first column: attention is cheaper than an RNN only while the text is shorter than the vector size (n < d). With d = 512, a 3-word sentence costs 4,608 against 786,432. At 4,096 words it's about 8.6 billion against 1.07 billion.

**The results.** On English-to-German translation, the big Transformer scored 28.4 BLEU (a standard translation score), more than 2 points better than the previous best, even beating combinations of several models. On English-to-French it set a single-model record of 41.8. The base model trained in about 12 hours on 8 NVIDIA P100 GPUs; the big one took about 3.5 days.

| symbol | meaning | our toy | paper (base) | GPT-2 small |
| --- | --- | --- | --- | --- |
| N | layers | 1 | 6 + 6 | 12 |
| d\_model | width of each token's vector | 4 | 512 | 768 |
| h | heads | 1 | 8 | 12 |
| d\_k = d\_v | width per head | 2 | 64 | 64 |
| d\_ff | feed-forward inner width | not used | 2048 | 3072 |

Same formula, same operations, just bigger matrices.

## 7. Where the analogy breaks, and what to remember

### Where the analogy breaks

- **Nobody decides anything.** W\_Q, W\_K and W\_V are learned during training. No part of the model "wants" to search.
- **One word plays every role.** The search, the title and the video all come from the same word, each through its own matrix. On real YouTube, the person searching and the person uploading are different people.
- **Nobody actually watches anything.** "30 minutes on River's video" is just a weight of 0.503 in a weighted average, and all the shares are worked out at the same moment.
- **There isn't one search, there are dozens.** Blocks are stacked, and each layer searches again using what the layer below it learned. GPT-3 has 96 layers.

### Common confusions

- **"Q, K and V are three different inputs."** In self-attention they all come from the same X, through three different matrices.
- **"Attention weights show which words are important."** They show how one word split its own hour. Each row adds up to 1; columns don't.
- **"A high attention weight explains the model's decision."** Not reliably. It shows where a word looked, not whether that changed the final answer.
- **"Attention does all the thinking."** It only moves information between words. The MLP does the thinking inside each word, and holds most of the model's numbers.
- **"√d\_k normalises the vectors."** It doesn't touch the vectors. It only shrinks the scores, to cancel the coin-flip inflation.
- **Masking with 0 after softmax.** Wrong, because the row no longer adds up to 1. Hide future videos with −∞ *before* softmax.
- **Forgetting to subtract the max inside softmax.** Fine on toy numbers, NaN (broken numbers) on real ones.

### The whole thing in one paragraph

Every word is an arrow, and its direction is its meaning. The arrow comes from a lookup table that can't see the rest of the sentence, so "bank" starts halfway between "river" and "loan". Attention lets each word swing its arrow using its neighbours.

Each word has a search (query), a title (key) and real content (value). It scores every video by how well the title matches its search, divides by √d\_k so big vectors don't give huge scores, and uses softmax to split one hour of watch time. Then it blends what it watched and adds that to itself as a nudge. In our sentence, that took bank from (1, 1) at 45° to (1.50, 0.25) at 9°: a riverbank.

Hide the videos that aren't up yet and you have GPT's causal attention. Run several searches at once and you have multi-head attention. The price: n² title checks.

### Check yourself

Fill in the blanks without scrolling up:

> Attention lets each word \_\_\_\_\_\_ by \_\_\_\_\_\_. The \_\_\_\_\_\_ decides \_\_\_\_\_\_, and the \_\_\_\_\_\_ decide what it takes away.

Answer: *search the other words* by *matching its query against their keys*. The *softmax* decides *how to split its watch time*, and the *values* decide what it takes away.

**Watch every step:** [Attention, Animated](https://attention-animated.vercel.app/).

**Sources and further watching:**

- Vaswani et al., [Attention Is All You Need](https://arxiv.org/abs/1706.03762) (2017), read from the [arXiv HTML version](https://arxiv.org/html/1706.03762v7)
- Andrej Karpathy, [Let's build GPT: from scratch, in code, spelled out](https://www.youtube.com/watch?v=kCc8FmEb1nY)
- 3Blue1Brown, [Attention in transformers](https://www.3blue1brown.com/lessons/attention)

All figures and animations in this post are my own; every number was checked in code.
