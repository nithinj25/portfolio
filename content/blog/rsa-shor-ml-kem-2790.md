---
title: "2790: How a Recorded Secret Gets Broken, and What ML-KEM Changes"
description: "Break a real RSA key by hand with Shor's period trick, then re-send the same message with lattice crypto. Every number checked, with code to try."
date: 2026-12-05
tags: [cryptography, post-quantum, security, system-design]
cover: /blog/rsa-shor-ml-kem-2790/01-cover.png
coverAlt: "The number 2790 on a dark background with the article title"
---

Here is a secret message, encrypted with RSA:

**2790**

Say someone sent it today and an eavesdropper copied it off the wire. Along with it they grabbed the public key it was locked with: n = 3233, e = 17. That is everything a real attacker gets from a real HTTPS session, just with much smaller numbers.

Right now the copy is useless. By the end of this article you will have read it anyway, using the same trick a quantum computer will one day use on real RSA. Then you will re-send the same message with a lock that trick cannot open. That second lock is ML-KEM, and it is probably already protecting the connection you are reading this on.

## Why a recording is already a threat

A copied ciphertext is a time bomb, because disks are cheap and math gets solved eventually. Security people call this **harvest now, decrypt later**: store today's encrypted traffic and wait for a computer that can open it.

Quantum researcher Michele Mosca turned this into a one-line test. Let x be how many years the data must stay secret, y how many years it takes to migrate, and z how many years until a quantum computer can break RSA. If x + y > z, the data is already exposed.

![Bars showing 25 years of secrecy plus 5 years of migration exceed 30 years](/blog/rsa-shor-ml-kem-2790/02-mosca.png)

A hospital whose records must stay private for 25 years, and which needs 5 years to migrate, is only safe if that machine is more than 30 years away. Nobody controls z. The only number you can shrink is y.

That is the real message behind the [joint statement](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography) Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI and Oracle signed on December 2, 2026. It names no algorithm and gives no date; it asks everyone to move to NIST's post-quantum standards as soon as possible. The dates live in NIST's final [IR 8547](https://csrc.nist.gov/pubs/ir/8547/final), published October 27, 2026: RSA and elliptic-curve crypto are deprecated after 2030 and disallowed after 2035, at every key size.

To see why RSA has an expiry date at all, we need to look inside the lock.

## Public key, private key: one padlock, two halves

Before we open the lock, one idea that everything else rests on.

Imagine you want strangers to send you secrets. You buy a thousand padlocks, leave them open on a table outside your door, and keep the only key in your pocket. Anyone can take a padlock, snap it shut on a box and send it. Once it is shut, even the sender can't open it again. Only your key can.

That is public-key cryptography. The open padlock is your **public key**: you hand it to everyone, publish it, put it in your website's HTTPS certificate. The key in your pocket is your **private key**: it never leaves you. The two are made together as a pair, and the math ties them so that what one locks, only the other opens.

![Table of the public and private halves of the RSA, LWE and ML-KEM keys](/blog/rsa-shor-ml-kem-2790/02b-public-private.png)

Three things to keep in mind for the rest of this article:

- **The public half is not a secret.** An attacker always has it. Security means that working out the private half from the public half is too hard to do.
- **Signatures run the pair backwards.** To sign, you use your private key; anyone checks the signature with your public key. Same pair, opposite direction. That is how your browser knows it is really talking to your bank.
- **Modern HTTPS uses throwaway pairs.** Browser and server make a fresh key pair for each connection and delete it afterwards, so stealing a server's long-term key later doesn't open old sessions. It doesn't stop a quantum computer, though: each throwaway public key is still sitting in the recording, and Shor's algorithm can compute its private half.

## Build the lock that made 2790

RSA is a padlock anyone can snap shut but only one person can open. The whole thing rests on one fact about clock arithmetic.

**Clock arithmetic in one line.** "mod 3233" means "keep only the remainder after dividing by 3233". Picture a clock with 3233 hours: go past the top and you wrap around. So 4225 mod 3233 = 992, because 4225 is one full trip round the clock plus 992.

**The one fact: powers go round in laps.** Take 65 and keep multiplying it by itself on the 3233-hour clock. After 3120 multiplications you are back on 1:

65³¹²⁰ mod 3233 = 1

Call 3120 the **lap length** of this clock. It works for every number that shares no factor with 3233. Some come back sooner: 65 first returns to 1 at step 780, and 3120 is exactly 4 of those laps. If one lap brings you back to 1, then one lap plus one more step brings you back to where you started: m³¹²¹ mod 3233 = m.

That is the entire trick of RSA. Split "one lap plus one" into two exponents, e and d, so that e × d = some laps + 1. Raising to e scrambles the message; raising to d finishes the lap and hands it back.

The catch, and the security: the lap length is easy to compute only if you know how 3233 was built. For n = p × q it is (p − 1)(q − 1). Mathematicians call it φ(n), from Euler's theorem.

![Table of the four RSA key steps, marking which values are public or secret](/blog/rsa-shor-ml-kem-2790/03-rsa-key.png)

**Finding d.** We need a number of laps k where k × 3120 + 1 divides evenly by 17. Just try k = 1, 2, 3 and so on. The first hit is k = 15: 46,801 = 17 × 2753, so d = 2753.

![Table trying lap counts until 15 times 3120 plus 1 divides by 17](/blog/rsa-shor-ml-kem-2790/04-find-d.png)

For a real 2048-bit key, trying k one at a time would take forever, so real software uses the extended Euclidean algorithm. Same answer, faster route.

**Why lock-then-unlock gives back the message.** Lock with 17, unlock with 2753, and the exponents multiply:

(m¹⁷)²⁷⁵³ = m⁴⁶⁸⁰¹ = m^(15 × 3120 + 1) = (m³¹²⁰)¹⁵ × m = 1 × m = m

Fifteen full laps, each landing on 1, then one extra step back to the message.

**Locking 65.** The sender computes 65¹⁷ mod 3233. Instead of 17 multiplications, square four times and multiply once, because 17 = 16 + 1:

![Table of repeated squaring that turns 65 into 2790](/blog/rsa-shor-ml-kem-2790/05-square-multiply.png)

That is our recorded number, 2790. The receiver unlocks it with 2790²⁷⁵³ mod 3233, which by the lap argument must give back 65.

**What the eavesdropper is missing.** They hold n = 3233, e = 17 and c = 2790. To unlock they need d. To get d they need the lap length 3120. To get 3120 they need 61 and 53. For 3233 you can find those by trying divisors. For a real 2048-bit n, a number with about 617 digits, the best classical methods would take far longer than the age of the universe.

Keep the lap idea in mind. The next attack works by hearing a lap.

*(Real RSA also adds random padding called OAEP, so the same message never locks to the same number twice. The toy skips it on purpose.)*

## Pick the lock

Now switch sides. You are the eavesdropper holding 2790, and you will factor 3233 without trial division, using the trick Peter Shor published in 1994. It turns factoring into a different question: **when does a sequence start repeating?**

Pick any number that shares no factor with 3233, say a = 3, and list 3ˣ mod 3233 for x = 0, 1, 2, and so on. At x = 260 the sequence comes back to 1 and starts over. Its period is r = 260. Now take half the period and compute two greatest common divisors:

![Powers of 3 mod 3233 returning to 1 at step 260, then the two gcds giving 61 and 53](/blog/rsa-shor-ml-kem-2790/06-shor-sequence.png)

- 3¹³⁰ mod 3233 = 794
- gcd(793, 3233) = **61**
- gcd(795, 3233) = **53**

Those are the receiver's secret primes. From there you rebuild the key exactly as the receiver did: lap length 3120, d = 2753, and 2790²⁷⁵³ mod 3233 = **65**. The recorded message is open.

**Why the period gives away the factors.** If 3²⁶⁰ leaves remainder 1, then 3²⁶⁰ − 1 is a multiple of 3233. Split it like a difference of squares:

a^r − 1 = (a^(r/2) − 1) × (a^(r/2) + 1)

3233 divides the product but, usually, neither bracket alone. So each bracket hides one of its prime factors, and gcd digs it out. If r comes out odd, you pick a different a and go again. Notice that 260 divides 3120 exactly (3120 = 12 × 260): the repeat Shor hears is a piece of the receiver's secret lap.

![Four-step Shor flow where only finding the period needs a quantum computer](/blog/rsa-shor-ml-kem-2790/07-shor-pipeline.png)

**Where the quantum computer comes in.** Every step above runs on a laptop except finding r. For our toy, r = 260 is found by listing values. For a 2048-bit n the period can be astronomically long, so listing is hopeless. A quantum computer evaluates aˣ across a huge range of x at once and applies the quantum Fourier transform, which makes the repeat length stand out, like a tuning fork ringing at one pitch.

How big a machine? In May 2025, Google's Craig Gidney [estimated](https://arxiv.org/abs/2505.15917) that 2048-bit RSA could be factored in under a week with fewer than one million noisy qubits. His 2019 estimate, on the same hardware assumptions, needed 20 million. No machine that size exists yet, but the target keeps moving closer.

(Symmetric ciphers like AES are only dented: Grover's algorithm roughly halves their key strength, so AES-256 stays safe.)

## What a safe lock would need

Shor didn't beat RSA by being clever about primes. He found a hidden repeating pattern and handed it to a machine that is very good at hearing repeats. The same weakness sinks elliptic-curve crypto (X25519, ECDSA), whose hard problem also hides a period. So the replacement needs four things:

1. **A trapdoor.** Easy to lock with public information, easy to unlock with a secret.
2. **No exact pattern.** Nothing in the public data should repeat cleanly, so there is no period to find.
3. **Years of failed attacks.** No one can prove a problem is hard. Trust comes from many smart people trying and failing for a long time.
4. **Practical size and speed.** It has to fit inside a web handshake without making pages slow.

Here is the idea that ticks all four boxes: take a system of equations that would be easy to solve, then **nudge every answer by a small random amount**. The structure is still there for anyone holding the secret. For everyone else, nothing lines up exactly and nothing repeats.

## Re-send 65 with a lock that has no pattern

The nudged-equations idea is called **Learning With Errors (LWE)**. Let's lock the same message, 65, with it.

**The receiver's new key.** All arithmetic is mod 17, so numbers wrap like a 17-hour clock. The secret is s = (3, 5). The receiver publishes four equations, each answer nudged by a small hidden error:

![LWE public key table with hidden errors marked](/blog/rsa-shor-ml-kem-2790/08-lwe-key.png)

**Try the obvious attack.** Solve rows 1 and 2 as school algebra and you get s = (13, 12). Check it against row 3: you get 2, not 4. Row 4 gives 13, not 16. The tiny errors steer elimination to a wrong answer, and combining more rows only piles the errors higher.

**Locking 65.** In binary, 65 is 1000001: seven bits. For each bit the sender picks a random set of rows and adds them up. Call the sum of their a values u, and the sum of their b values v, plus 8 (half of 17) if the bit is 1. The receiver computes v − u·s mod 17. The answer lands near 0 for a 0 bit and near 8 for a 1 bit, because only the small errors are left over.

![Seven ciphertexts that lock the bits of 65 and decode correctly](/blog/rsa-shor-ml-kem-2790/09-lwe-65.png)

The receiver reads 1000001 = 65. Now look at it from the eavesdropper's side. The first and third ciphertexts both end in v = 2 but hide different bits, and so do the fourth and seventh with v = 3. Without s, there is nothing to latch onto.

**Why Shor's trick has nothing to grip.** Shor needed a sequence that comes back exactly to where it started. Here every published value is slightly off from the clean structure underneath, so nothing repeats exactly. Mathematicians picture the clean answers as a regular grid of points in space, a **lattice**, and the published data as points scattered near it. Finding the nearest grid point is easy in 2 dimensions and, as far as anyone knows, hopeless in hundreds. After roughly two decades of study, no known quantum algorithm does much better than classical ones.

This toy has only 17 × 17 = 289 possible secrets, so brute force would crack it. Real ML-KEM-768 has 768 secret numbers, each mod 3329. The fix is size, not a different idea.

One design rule falls out of the table: decryption only works while the summed errors stay under a quarter of the modulus (here 17 / 4, about 4). Too much noise and the receiver misreads bits. Too little and attackers get a foothold. Every lattice scheme is a careful choice of that balance.

## ML-KEM: the toy, grown up

ML-KEM is that toy with three upgrades. NIST standardized it as [FIPS 203](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.203.pdf) on August 13, 2024; you may know it by its old name, Kyber.

- **Polynomials instead of numbers.** Each entry becomes a polynomial with 256 coefficients mod 3329, so one operation carries 256 bits.
- **A small grid of them.** The entries sit in a k × k grid, with k = 2, 3 or 4. That grid is the "module" in Module-LWE.
- **It moves a key, not a message.** Instead of locking 65 bit by bit, it locks a random 32-byte value and turns it into a shared key.

That last point makes ML-KEM a **key-encapsulation mechanism (KEM)**. It has exactly three calls:

![ML-KEM key exchange: KeyGen, Encapsulate, Decapsulate, ending in a shared key](/blog/rsa-shor-ml-kem-2790/10-mlkem-flow.png)

1. **KeyGen (receiver).** Picks a small secret s and small errors e, expands a public grid A from a 32-byte seed, and publishes t = A·s + e. That is our LWE table, grown up.
2. **Encapsulate (sender).** Picks a random 32-byte value m, locks it with fresh noise of its own, and derives the shared key K by hashing m with the receiver's public key.
3. **Decapsulate (receiver).** Strips the noise to recover m, then re-locks m and checks the result matches the ciphertext exactly. If it matches, it derives the same K. If not, it returns a random-looking key, never an error message.

That re-lock-and-compare step is called the **Fujisaki–Okamoto transform**. It stops an attacker from sending thousands of tampered ciphertexts and learning about s from how the receiver reacts.

**Why ML-KEM only replaces half of RSA.** Public-key crypto does two jobs on the web: agreeing on a key, and signing to prove who you are. ML-KEM only does the first. Signatures get their own replacements, ML-DSA (FIPS 204) and SLH-DSA (FIPS 205). Key exchange goes first because a recorded handshake can be broken later, while a forged signature only helps an attacker at the moment they forge it.

**The three sizes.** NIST's final IR 8547 recommends ML-KEM-768 as the default.

![Table of ML-KEM-512, 768 and 1024 key and ciphertext sizes](/blog/rsa-shor-ml-kem-2790/11-mlkem-sizes.png)

**Where 1,184 and 1,088 come from.** A coefficient below 3329 needs 12 bits, so one polynomial takes 256 × 12 / 8 = 384 bytes. The public key holds k = 3 polynomials plus the 32-byte seed: 3 × 384 + 32 = 1,184. The ciphertext is compressed: 768 coefficients at 10 bits (960 bytes) plus 256 at 4 bits (128 bytes) = 1,088.

## Reality check: it is already in your browser

ML-KEM is not future tech. As of September 29, 2026, Cloudflare [reports](https://blog.cloudflare.com/post-quantum-visibility/) that about 70% of browser traffic to its network already uses it. Its [Radar data](https://blog.cloudflare.com/radar-origin-pq-key-transparency-aspa/) shows client support climbing from under 3% at the start of 2024 to over 60% by February 2026.

**It runs as a hybrid.** Browsers use a TLS 1.3 key-exchange group called **X25519MLKEM768**. Classical X25519 and ML-KEM-768 run side by side, and both shared secrets are mixed into one key, so an attacker has to break both. A quantum computer breaks X25519 but not ML-KEM. A hidden flaw in ML-KEM would not help against X25519.

**The price is bytes.** In the hybrid, the browser sends 1,184 + 32 = 1,216 bytes and the server replies with 1,088 + 32 = 1,120. Plain X25519 sends 32 bytes each way. The lattice math is fast; the cost is mostly on the wire.

![Bar chart: hybrid key exchange sends 2,336 bytes versus 64 for X25519](/blog/rsa-shor-ml-kem-2790/12-handshake-bytes.png)

**Measure it yourself.** Connect to a site twice, once forcing plain X25519 and once forcing the hybrid, using OpenSSL 3.5 and curl:

```bash
openssl s_client -connect cloudflare.com:443 -tls1_3 -groups X25519MLKEM768 </dev/null 2>&1 | grep -i group
curl -so /dev/null -w "%{time_appconnect}\n" --curves X25519MLKEM768 https://cloudflare.com
curl -so /dev/null -w "%{time_appconnect}\n" --curves X25519 https://cloudflare.com
```

**Why the safety net exists: the SIKE story.** In July 2022, SIKE was still a candidate in NIST's fourth round. Then Wouter Castryck and Thomas Decru [published an attack](https://eprint.iacr.org/2022/975) that recovered its lowest-level key in about an hour, on one core of an ordinary CPU. No quantum computer involved. Nobody expects that for lattices, which have been studied for about two decades. But "nobody expects" is not a proof, which is why browsers run the hybrid, and why NIST picked HQC in March 2025 as a backup built on different math.

## Back to 2790

We started with a number an eavesdropper copied off the wire. RSA's lock opened the moment we could hear its repeating pattern. The LWE lock gave the same eavesdropper seven ciphertexts where nothing repeats exactly, and two of them share the same v while hiding different bits.

That is the whole migration in one picture. What is left is mostly plumbing, and plumbing is slow.

**Signatures are the harder half.** ML-DSA-44, the smallest post-quantum signature set, uses a 1,312-byte public key and a 2,420-byte signature, against 32 and 64 bytes for Ed25519. A single HTTPS handshake carries several of each through the certificate chain. NIST's final IR 8547 gives U.S. federal high-value systems until the end of 2031 for post-quantum signatures, a year after key exchange.

**The lesson that outlives this migration is crypto agility.** RSA has been the default for almost 50 years, hard-wired into browsers, chips, payment cards and firmware nobody remembers writing. The new math is the easy part. The hard part is finding every place the old math is baked in. Systems that treat the algorithm as a negotiable setting, the way TLS negotiates key-exchange groups, are why browsers could switch to X25519MLKEM768 so fast.

That is what the eight companies are really asking for. Somewhere, a disk is holding today's version of 2790, and Mosca's clock is already running.

## Try it yourself

Every number in this article comes from one short Python script, no libraries needed. It builds the RSA key, recovers 65 from 2790 with the period trick, re-sends 65 with toy LWE, and shows plain algebra failing on the noisy key: [break_rsa_then_lwe.py](/blog/rsa-shor-ml-kem-2790/break_rsa_then_lwe.py)

Two experiments worth running: change a from 3 to 5 or 11 and watch a different period give the same two primes. Then make one LWE error 5 instead of 1 and see which bits start decoding wrong.

## Sources

- [Joint statement on transition to post-quantum cryptography](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography) (Dec 2, 2026)
- [NIST IR 8547 final](https://csrc.nist.gov/pubs/ir/8547/final) (Oct 27, 2026)
- [FIPS 203, the ML-KEM standard](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.203.pdf) (Aug 13, 2024)
- [Gidney, factoring 2048-bit RSA with under a million noisy qubits](https://arxiv.org/abs/2505.15917) (2025)
- [Cloudflare, post-quantum visibility](https://blog.cloudflare.com/post-quantum-visibility/) (Sep 29, 2026)
- [Cloudflare Radar, origin post-quantum support](https://blog.cloudflare.com/radar-origin-pq-key-transparency-aspa/) (Feb 27, 2026)
- [Castryck and Decru, key recovery attack on SIDH](https://eprint.iacr.org/2022/975) (2022)
