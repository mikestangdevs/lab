You are working in a checkout of the open-source repository sympy/sympy, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: crt() silently returns wrong residue and wrong modulus (prod(m) instead of lcm(m)) for non-coprime moduli

### Description

`sympy.ntheory.modular.crt()` silently returns an incorrect residue and an incorrect modulus (`prod(m)` instead of `lcm(m)`) for certain systems with non-coprime moduli, even with the default `check=True`.

In `sympy/ntheory/modular.py`, `crt()` runs `gf_crt(v, m, ZZ)` (which assumes pairwise coprime moduli) and relies solely on checking whether the resulting integer satisfies all input congruences to detect non-coprime moduli:

https://github.com/sympy/sympy/blob/02c63e794d/sympy/ntheory/modular.py#L87-L100

```python
    result = gf_crt(v, m, ZZ)
    mm = prod(m)

    if check:
        if not all(v % m == result % m for v, m in zip(v, m)):
            result = solve_congruence(*list(zip(v, m)),
                    check=False, symmetric=symmetric)
            if result is None:
                return result
            result, mm = result

    if symmetric:
        return int(symmetric_residue(result, mm)), int(mm)
    return int(result), int(mm)
```

The Programmer's note (lines 72-75) assumes that verifying the residuals of `gf_crt` is sufficient to detect non-coprime moduli. That assumption is mathematically false: because `gf_crt` computes `ZZ.gcdex(e, m)[0]` without requiring `gcd(e, m) == 1`, it can still produce a `result` satisfying `result % m_i == v_i % m_i` for every `i` even when moduli share a common factor `g > 1` (for example, whenever the residues on the shared-factor moduli are divisible by `g`, or all zero).

When that happens, the fallback to `solve_congruence()` is bypassed and `crt()` silently returns `(result, prod(m))` instead of `(result % lcm(m), lcm(m))`:

1. **Wrong modulus (`prod(m)` instead of `lcm(m)`):** The returned congruence class omits infinitely many valid solutions (for instance, `x = 4` satisfies `x == 0 (mod 2)`, `x == 0 (mod 4)`, `x == 1 (mod 3)`, yet `crt([2, 4, 3], [0, 0, 1])` claims solutions are `16 (mod 24)`).
2. **Wrong canonical residue:** The returned residue is not reduced modulo `lcm(m)` and is not the least nonnegative solution (`9` instead of `3` for `m = [3, 6], v = [0, 3]`; `16` instead of `4` for `m = [2, 4, 3], v = [0, 0, 1]`).
3. **Broken `symmetric=True` invariant:** `crt([3, 6], [0, 3], symmetric=True)` returns `(9, 18)` where `|9| > lcm(3, 6) = 6`, and `crt([2, 4, 3], [0, 0, 1], symmetric=True)` returns `(-8, 24)` instead of `(4, 12)`.

### Reproducible Example

```python
from sympy.ntheory.modular import crt, solve_congruence

# True solution set: x == 3 (mod 6)
print(crt([3, 6], [0, 3]))                          # (9, 18)  -- expected (3, 6)
print(crt([3, 6], [0, 3], symmetric=True))          # (9, 18)  -- expected (3, 6)
print(solve_congruence((0, 3), (3, 6)))             # (3, 6)

# True solution set: x == 4 (mod 12)
print(crt([2, 4, 3], [0, 0, 1]))                    # (16, 24) -- expected (4, 12)
print(crt([2, 4, 3], [0, 0, 1], symmetric=True))    # (-8, 24) -- expected (4, 12)
print(solve_congruence((0, 2), (0, 4), (1, 3)))     # (4, 12)

# True solution set: x == 0 (mod 12)
print(crt([4, 6], [0, 0]))                          # (0, 24)  -- expected (0, 12)
print(solve_congruence((0, 4), (0, 6)))             # (0, 12)
```

### Actual vs. Expected Behavior

| Input `(m, v)` | `crt(m, v)` (actual) | Expected (`solve_congruence`) |
| --- | --- | --- |
| `([3, 6], [0, 3])` | `(9, 18)` | `(3, 6)` |
| `([3, 6], [0, 3], symmetric=True)` | `(9, 18)` | `(3, 6)` |
| `([2, 4, 3], [0, 0, 1])` | `(16, 24)` | `(4, 12)` |
| `([2, 4, 3], [0, 0, 1], symmetric=True)` | `(-8, 24)` | `(4, 12)` |
| `([4, 6], [0, 0])` | `(0, 24)` | `(0, 12)` |

### Suggested Fix Direction

Contrary to the Programmer's note, testing pairwise coprimality does not require `O(n^2)` pairwise GCDs. Accumulating the running product while checking `gcd(mm, mi) == 1` is `O(n)` in the number of moduli (using the same number of steps as `prod(m)`):

```python
    if check:
        m = list(map(as_int, m))
        v = list(map(as_int, v))
        mm = 1
        coprime = True
        for mi in m:
            if gcd(mm, mi) != 1:
                coprime = False
                break
            mm *= mi
        if not coprime:
            result = solve_congruence(*zip(v, m), check=False, symmetric=symmetric)
            if result is None:
                return None
            return int(result[0]), int(result[1])
```

When `coprime` is `True`, `gf_crt(v, m, ZZ)` is guaranteed to be valid with modulus `mm = prod(m)`, avoiding both the incorrect bypass and the redundant `gf_crt` call on non-coprime inputs.

### Environment

- SymPy: `master` (`02c63e794d`)
- Python: `3.11.9`
