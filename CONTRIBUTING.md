# Contributing to image-to-editable-pptx

Thanks for using image-to-editable-pptx and for taking the time to improve it.

## How to contribute

- **Bugs**: open an Issue with the command/prompt, expected vs actual behavior, OS, runtime version, and the skill version.
- **Ideas / documentation fixes / new examples**: open an Issue describing the problem and, optionally, a proposed direction.
- This repository is **issues-first**: please open an Issue to report a bug, suggest an improvement, or ask a question. Unsolicited pull requests may be closed; open an Issue first so we can agree on scope.
- **Security issues**: do not open a public Issue; follow [SECURITY.md](SECURITY.md).

## Ground rules

- Keep the skill generic. Do **not** include unpublished manuscripts, private data,
  local absolute paths, credentials, or third-party copyrighted figures/text without permission.
- Examples must use synthetic or clearly public material, and must cite the source.
- Preserve license headers and attribution; see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) (or `THIRD_PARTY_NOTICES.md`).
- Keep changes small and focused; update docs and tests in the same change when behavior changes.

## Local checks

```bash
npm test  # if a JS harness exists; otherwise run the relevant scripts in scripts/ and docs examples
```

By contributing, you agree that your contribution is licensed under the same
licenses as the files you modify.
