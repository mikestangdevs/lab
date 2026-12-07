You are working in a checkout of the open-source repository psf/black, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: A comment before a multiplication line inside a func call makes the line unnecessarily explode

<!--
Please make sure that the bug is not already fixed either in newer versions or the
current development version. To confirm this, you have three options:

1. Update Black's version if a newer release exists: `pip install -U black`
2. Use the online formatter at <https://black.vercel.app/?version=main>, which will use
   the latest main branch.
3. Or run _Black_ on your machine:
   - create a new virtualenv (make sure it's the same Python version);
   - clone this repository;
   - run `pip install -e .[d]`;
   - run `pip install -r test_requirements.txt`
   - make sure it's sane by running `python -m pytest`; and
   - run `black` like you did last time.
-->

The following code:

```python
my_func(
    arg1=1,
    arg2=[
        func_call(
            # Comment.
            [MyClass(arg1, arg2)] * 10000
        ),
    ],
)
```

is formatted to:


```python
my_func(
    arg1=1,
    arg2=[
        func_call(
            # Comment.
            [MyClass(arg1, arg2)]
            * 10000
        ),
    ],
)
```

Expected: The line `[MyClass(arg1, arg2)] * 10000` should stay as as. Looks like this is caused by the `# Comment.` line above.

See [playground](https://black.vercel.app/?version=stable&state=_Td6WFoAAATm1rRGAgAhARYAAAB0L-Wj4AGFAJldAD2IimZxl1N_WmBpTZzyXdYgGAumRPKEXPYfn_4N-HJ7D9C4s2kaZG9hnVBouN7Huj-bzf1jAoN6qnOh6itAXwY7o81gQldLJ22PbtK_fuvm8IsUsAc-Jr6mvZx4pMXftDbGiD2hsrr5KbrQ5LIxrBDEc24klnyxl34fLpH5H0j69JpScUONClVwQsC7MJ8uheLRVxEhaPAkAgAAAAArzywX4S2zQQABtQGGAwAAFShGfrHEZ_sCAAAAAARZWg==).
