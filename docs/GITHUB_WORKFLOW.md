# Contixver — GitHub workflow for our group

Hey guys! Para hindi tayo nag-o-overwrite ng work sa isa't isa, let's keep our GitHub steps consistent. We can still help each other, but we'll use **one repository**, **one branch per task**, and **pull requests** before merging.

**As of this starter version, we haven't created or pushed a GitHub repository yet.** The commands below are for us to follow **after** we create it. They don't push anything by themselves just because they're written here.

## 1. Clone the project (first time only)

Get the real URL from the GitHub **Code → HTTPS** menu when Nathan shares it:

```bash
git clone YOUR_REAL_GITHUB_REPOSITORY_URL
cd Contixver
code .
```

Each of us clones the repo to our own computer. That's different from downloading a ZIP every time someone makes a change.

## 2. Make an Issue for the task

Before changing something big, let's create a GitHub **Issue**:

**Example issue:** `Backend: Add a test for cancelled tickets`

- **Assigned:** Nathan (backend) + Mhykee (QA review)
- **Expected:** `EVT-110-00002` passes DFA format but fails registry admission.
- **Files likely involved:** `service.py`, `tests/test_service.py`

Simple Issues are enough. They help us track who is doing what without scrolling through our group chat.

## 3. Start a branch, not `main`

Get the latest version first:

```bash
git switch main
git pull origin main
git switch -c feature/cancelled-ticket-test
```

Our suggested naming:

| Member | Example branch |
|---|---|
| Nathan | `feature/backend-ticket-rules` |
| Mhykee | `test/reentry-scenarios` |
| Louise | `design/verification-layout` |
| Iyuh | `feature/frontend-results` |

The branch is your working area. Please don't directly edit and push `main`.

## 4. Check your work, then commit

Test first (Windows):

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Then check and save your changes to Git:

```bash
git status
git add YOUR_CHANGED_FILES
git commit -m "Test cancelled ticket verification"
git push -u origin feature/cancelled-ticket-test
```

Replace `YOUR_CHANGED_FILES` with the names you actually edited, for example `service.py tests/test_service.py`. It's okay to use `git add .` *after* checking `git status`, but don't accidentally commit `.venv`, passwords, or personal files. Our `.gitignore` helps with that.

## 5. Open a Pull Request (PR)

Go to GitHub, create a pull request from your branch into `main`, and write:

- **What changed:** which feature or fix is included;
- **How to test:** commands and a sample ticket/day;
- **What to review:** any changed transition, API field, or screen behavior.

At least one teammate should review it before merging. GitHub Actions will also run our pytest suite. A green test result helps, but we should still manually check the interface and understand the change.

## 6. Keep your local copy updated

After your PR is merged, run:

```bash
git switch main
git pull origin main
```

Then create a new branch for the next task. Don't keep building new features on an old branch that already got merged.

## 7. Avoid conflicts

- **Nathan:** mainly edits Python backend/automata files.
- **Mhykee:** mainly edits `tests/` and the QA checklist.
- **Louise:** owns Figma designs and reviews interface changes.
- **Iyuh:** mainly edits `static/`.
- **Everyone:** can improve docs, but let the owner know if you're changing their files.

If two people need the same file, let's coordinate first. If Git reports a conflict, resolve the actual changes together and rerun the tests. Don't force-push someone else's branch.

### Quick reminder about our ticket data

`tickets.py` contains **fictional sample ticket definitions**, which we *do* commit. But the live usage history isn't saved anywhere—it's in RAM while Python runs. **GitHub doesn't store the current gate or who's Inside.** Each local Flask session starts fresh.

Our README and test plan should always match our actual code. — Nathan
