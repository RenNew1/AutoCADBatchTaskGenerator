## Summary

<!-- What does this PR change, and why? Link related issues. -->

## Type of change

- [ ] Bug fix
- [ ] New module / feature
- [ ] Documentation
- [ ] Build / CI / packaging

## Test evidence

<!-- Required: paste pytest output, or name the manual module test (module id + AutoCAD version). -->

- [ ] `pytest` passes locally
- [ ] `ruff check .` and `ruff format --check .` pass
- [ ] If LISP or `-PLOT`/`SAVEAS` flows changed: manual module test done (see docs/TESTING.md)

## Checklist

- [ ] Followed CONTRIBUTING.md (no COM/`vla-*`, no unsafe path concatenation)
- [ ] Chinese layer names / attribute tags / customer column names in configs left untranslated
- [ ] CHANGELOG.md updated under **Unreleased** for user-visible changes
- [ ] No customer DWGs, credentials, or `config/.gui_state.json` committed
