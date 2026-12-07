You are working in a checkout of the open-source repository sympy/sympy, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: Matrix.pinv(method="ED") gives an incorrect pseudoinverse for repeated eigenvalues

```python
>>> from sympy import eye, ones
>>> A = eye(3) + ones(3)
>>> (A * A.pinv(method="ED"))[0, 0]
4/3
```

The expected result is `1`. The matrix is invertible with inverse `eye(3) - ones(3)/4`, which is also its pseudoinverse.

`diagonalize(normalize=True)` returns two unit eigenvectors of `A.H*A` with inner product `1/2`. The `ED` method assumes the eigenvector matrix `P` is unitary when it uses `P.H` as its inverse. [Source](https://github.com/sympy/sympy/blob/bcf9f79d0fa0435b853d98e405810234d3fff2ee/sympy/matrices/inverse.py#L71-L83)

Reproduced on SymPy 1.14.0 and `master` at `bcf9f79`.
