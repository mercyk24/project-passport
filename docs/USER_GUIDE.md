# User guide

## Add a project

1. Choose **Add project** and give it a name.
2. Enter the full path of the repository folder. A folder inside the repository also works.
3. Choose **Create project**. The first scan starts at once.

You can leave the path empty and use the project only for tasks, decisions and notes.

## Read the scan

Each fact carries a label:

| Label | Meaning |
|---|---|
| Verified | Read directly from the file shown, or from Git |
| Inferred | Based on a naming rule, so it may be wrong |
| Recorded | Entered by a person |
| AI-generated | Written by a model; check it first |

The line under the project name shows when the scan was made. If new commits exist, choose **Scan again**. Uncommitted changes to existing files do not trigger this message.

Files ignored by Git, links, and files whose names suggest secrets are left out.

## Record what code cannot show

- **Current focus** (Overview, Edit): what you are doing now.
- **Tasks and issues:** these decide the recommended next actions.
- **Decisions:** what you chose and why.

## Documents

Choose a document and **Generate**. It uses the latest scan and your records, in the current interface language. English and Vietnamese versions are separate.

You can edit the result. Text outside the two marker comments is always kept. If you changed the text between them, the app asks before replacing it. The last 20 versions are kept in the database and are available through the API, but there is no screen for them yet.

Documents are downloaded, never written into your repository.

## Hand over to a person or an AI assistant

1. Open **Handover** and read the preview.
2. Look for anything private. Likely secrets are hidden automatically, but **the app cannot find every secret**.
3. Download the ZIP, or only the Markdown file.

Give `HANDOVER.md` to the assistant. `context.json` has the same information for tools.

## Use AI (optional)

1. Install and start [Ollama](https://ollama.com) and download a model.
2. In **Settings**, turn on AI and choose the model.
3. In **Handover**, choose **Prepare text**, read it, then **Send to model**.

Ollama also offers cloud models. They are blocked unless you allow AI outside this computer.

## Problems

| Message | What to do |
|---|---|
| Not a Git repository | Run `git init` in the folder, or choose another folder |
| Another user account owns this folder | If you trust it, run `git config --global --add safe.directory <path>` |
| The database is damaged | Restore your backup of `.project-passport`, or move the database file away to start again |
| Cannot reach Project Passport | Start the app again |
