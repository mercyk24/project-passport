# Known issues and limits

## Not yet verified

- **Docker:** the image and Compose file were written but never built. The CI workflow has never run either.
- **Ollama:** tested only against a fake server.
- **macOS, Linux and PostgreSQL:** never run.

## Security limits

- Secret detection uses file names and patterns. It will miss some secrets.
- There is no sign-in. Anyone who can use your account, or any program running on your computer, can use the local API.
- The database is not encrypted.
- Network paths in a repository's Git config are refused for known settings. A config that includes a second local file, which then names a network path, is not detected. On Windows this could contact that server.
- Text quoted from a repository could contain instructions aimed at an AI assistant. The package warns about this but cannot prevent it.

## Functional limits

- Uncommitted changes are not shown ([D-008](DECISIONS.md)).
- Network folders and bare repositories cannot be added. One project has one repository.
- A scan stops at 50,000 files or 60 seconds, and says so.
- A scan reads at most 60 manifest files, starting with those nearest the root. A scan warning gives the number left out.
- Git statistics cover the latest 20,000 commits; file changes cover 500 commits, without following renames.
- Lists of tasks and other records show the newest 200. The interface says when there are more.
- Dependencies of Maven and Gradle projects are recognised only for Spring Boot and JUnit.
- Workspace packages are listed but their links to each other are not analysed.
- There is no screen for earlier document versions. They are available through the API.
- There is no folder picker. Paths are typed or pasted.
