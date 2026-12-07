You are working in a checkout of the open-source repository sympy/sympy, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: `RootSum` gives wrong results when a symbol is named `r0` (wrong derivative of an integral)

`integrate(1/(x**3 + x + r0), x).diff(x)` is not the integrand when the parameter is named `r0`, while it is with `r`. The cause is in `RootSum`: the sum of `z**2 + c*z` over the roots of `x**3 + x + 1` is -2 for every `c`, but `RootSum` gives -3 for `c = r0`. Any of `r0`, `r1`, ..., `r(n-1)` is affected, where n is the degree of the polynomial. There is no error or warning.

```python
from sympy import symbols, integrate, RootSum, Lambda
x, y, r, r0 = symbols('x y r r0')

# 1. Derivative of an antiderivative, parameter r or r0
for p in (r, r0):
    f = 1/(x**3 + x + p)
    d = integrate(f, x).diff(x)
    print(p, 'at x=2, parameter=3:', d.subs({x: 2, p: 3}), 'expected', f.subs({x: 2, p: 3}))

# 2. Integration variable r0
f = 1/(r0**3 + r0 + y)
print(integrate(f, r0).diff(r0))

# 3. RootSum directly: the sum of z**2 + c*z over the roots of x**3 + x + 1 is -2 for every c
for c in (y, r0):
    print(c, RootSum(x**3 + x + 1, Lambda(x, x**2 + c*x)))
for c in (y, r0):
    print(c, RootSum(x**3 + x + 1, Lambda(x, 1/(x + c))))
```

Output (SymPy 1.14.0; the same on 1.15.0rc3 and master):

```
r at x=2, parameter=3: 1/13 expected 1/13
r0 at x=2, parameter=3: -35756536335/21956415046277 expected 1/13
9*y*(243*y**3 - 108*y**2 + 36*y + 26)/(2187*y**5 - 1458*y**4 + 324*y**3 - 27*y**2 + 162*y - 8)
y -2
r0 -3
y (3*y**2 + 1)/(y**3 + y - 1)
r0 7/2
```

Expected:

```
r and r0: 1/13.
integrate(1/(r0**3 + r0 + y), r0).diff(r0): 1/(r0**3 + r0 + y).
RootSum: -2 for y and r0; (3*r0**2 + 1)/(r0**3 + r0 - 1) for r0.
```

The documentation of [`RootSum`](https://docs.sympy.org/latest/modules/polys/reference.html#sympy.polys.rootoftools.RootSum) says: "Represents a sum of all roots of a univariate polynomial." The result should not depend on the name of a symbol.

Likely cause: `RootSum._rational_case` ([rootoftools.py#L1204-L1232](https://github.com/sympy/sympy/blob/1.14.0/sympy/polys/rootoftools.py#L1204-L1232)) makes the roots with `symbols('r:%d' % poly.degree())`, which are equal to the user's `r0`, `r1`, .... With `cls=Dummy` in that call, `RootSum` gives -2 and `(3*r0**2 + 1)/(r0**3 + r0 - 1)`. The code is the same on [master](https://github.com/sympy/sympy/blob/0ec0996fccde3aca6339602fe0edfcb9d5708c00/sympy/polys/rootoftools.py#L1238-L1266).

Versions:

```
OS: Debian GNU/Linux 13 (trixie) x86_64
Python: 3.12.16 (main, Nov 24 2026, 05:00:06) [GCC 14.2.0]
SymPy: 1.14.0 (also 1.16.0.dev174+g0ec0996fc)
mpmath: 1.3.0 (also 1.4.1)
gmpy2: not installed
flint: not installed
ground types: python
cache: yes
```

Also 1.12.1 and 1.15.0rc3, and 1.14.0 with python-flint.
