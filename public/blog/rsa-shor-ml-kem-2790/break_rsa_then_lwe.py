# Toy crypto for the blog: build RSA, break it the way Shor does, then try LWE.
# Insecure on purpose. Real systems use vetted libraries.
from math import gcd
from itertools import product

# --- 1. Build the RSA lock ---
p, q = 61, 53
n, phi, e = p * q, (p - 1) * (q - 1), 17
c = pow(65, e, n)
print(f"public key (n, e) = ({n}, {e}); ciphertext = {c}")

# --- 2. Pick it like Shor: find the period r of a^x mod n ---
def period(a, n):          # the ONLY step a quantum computer speeds up
    x, v = 1, a % n
    while v != 1:
        x, v = x + 1, (v * a) % n
    return x

a = 3
r = period(a, n)
h = pow(a, r // 2, n)
p2, q2 = gcd(h - 1, n), gcd(h + 1, n)
d2 = pow(e, -1, (p2 - 1) * (q2 - 1))
print(f"period r = {r}, factors = {p2} x {q2}, recovered message = {pow(c, d2, n)}")

# --- 3. Re-send 65 with toy LWE (mod 17) ---
Q = 17
s = (3, 5)                                   # secret
A = [(2, 7), (9, 4), (11, 1), (6, 13)]       # public
err = [1, -1, 0, 1]                          # hidden noise
b = [(x * s[0] + y * s[1] + ei) % Q for (x, y), ei in zip(A, err)]

def enc(bit, rows):
    u = (sum(A[i][0] for i in rows) % Q, sum(A[i][1] for i in rows) % Q)
    v = (sum(b[i] for i in rows) + bit * (Q // 2)) % Q
    return u, v

def dec(u, v, key):
    w = (v - u[0] * key[0] - u[1] * key[1]) % Q
    return 0 if min(w, Q - w) < abs(w - Q // 2) else 1

bits = [int(ch) for ch in format(65, "07b")]
subsets = [[0, 2, 3], [1, 2], [0, 1, 3], [2, 3], [0, 3], [1, 3], [0, 2]]
cts = [enc(bit, rows) for bit, rows in zip(bits, subsets)]
for bit, rows, (u, v) in zip(bits, subsets, cts):
    print(f"bit {bit} rows {[i+1 for i in rows]} -> u={u} v={v} decrypts to {dec(u, v, s)}")
print("decrypted:", int("".join(str(dec(u, v, s)) for u, v in cts), 2))

# --- 4. The noise breaks plain algebra ---
naive = [(x, y) for x, y in product(range(Q), repeat=2)
         if (2 * x + 7 * y) % Q == b[0] and (9 * x + 4 * y) % Q == b[1]]
print("solving rows 1-2 as plain algebra gives", naive, "(true secret is", s, ")")
