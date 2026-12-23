# Contributing

Thank you for helping. By contributing, you agree that your work is released under the [MIT licence](LICENSE).

1. For anything larger than a small fix, open an issue first so we can agree on the approach.
2. Set up the project with the [development guide](docs/DEVELOPMENT_GUIDE.md).
3. Add a test that fails without your change. See [testing](docs/TESTING.md).
4. Update the documents your change makes untrue.

## Rules that protect users

- Never write to a scanned repository.
- Start Git only in `git_reader.py`, and read repository files only through `RepoFiles`. Adding a Git command needs a test against a hostile repository.
- The app must work offline and with AI off. Do not load anything from another server.
- Label facts as verified, inferred, recorded or AI-generated.
- Put visible text in both `en.json` and `vi.json`. Tests compare the files.
- Check the licence of new dependencies and update [THIRD_PARTY.md](docs/THIRD_PARTY.md).
- Use made-up data in tests and issues.
