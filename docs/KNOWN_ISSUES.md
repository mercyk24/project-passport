# Known issues and limits

Last updated: 2026-12-23, version 0.1.0. No failing test and no known critical or high defect is open.

## Not yet verified

| Area | State | Until then |
|---|---|---|
| Docker | Build, start, add, scan and ZIP export pass in CI. Daily use not tried | Prefer the install described in the README |
| Ollama | Tried on Windows with one small model, `gemma3:1b`. It ran, but the summaries contained wrong statements | Check every AI summary against the handover; try a larger model if memory allows |
| macOS and Linux | Backend tests pass in CI on both, browser tests on Linux only. Nobody has used the app there | Expect small problems |
| PostgreSQL | Never run | Use SQLite |

## Security limits

| Limit | What to do |
|---|---|
| Secret detection uses file names and patterns, so it will miss some secrets. | Read the preview before sharing a package. |
| There is no sign-in. Any program running on your computer can use the local API. | Do not open the app to other computers. |
| The database is not encrypted. | Use disk encryption if the project is confidential. |
| A repository's Git config that includes a second local file, which then names a network path, is not detected. On Windows, reading it could contact that server and send your credentials. | Do not add repositories you do not trust. |
| Repository text in a package may contain instructions aimed at an AI assistant. The package warns about this but cannot prevent it. | Check what an assistant does with a package from an unknown project. |

## Functional limits

**Repositories**
- Uncommitted changes are not shown ([D-008](DECISIONS.md)).
- Network folders and bare repositories cannot be added.
- One project has one repository.
- There is no folder picker. Paths are typed or pasted.

**Scanning**
- A scan stops at 50,000 files or 60 seconds, and says so. `PASSPORT_MAX_FILES` changes the first limit.
- At most 60 manifest files are read, starting with those nearest the root. A scan warning gives the number left out.
- Maven and Gradle dependencies are recognised only for Spring Boot and JUnit.
- Files are read as UTF-8, or as UTF-16 if they start with a byte order mark. UTF-16 without one is skipped with a warning.
- In a project with both C and C++ sources, `.h` files count as C.
- Documents outside a `docs` folder are listed only if they have a usual name, such as `README` or `CHANGELOG`.
- Workspace packages are listed, but links between them are not analysed.

**Git activity**
- Statistics cover the latest 20,000 commits. File changes cover 500 commits and do not follow renames.
- Contributors are grouped by email address, so a person who commits with two addresses is counted twice.

**Records and documents**
- Lists show the newest 200 records and say when there are more. Exports include all of them.
- Earlier document versions are available only through the API.
