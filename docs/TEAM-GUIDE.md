# Team guide

The brief requires meaningful contributions from **every** member, and GitHub shows who committed what. Commit from your own account, and never on behalf of someone else.

## Set up your computer

```bash
git config --global user.name  "Your Name"
git config --global user.email "the email on your GitHub account"
git clone https://github.com/<owner>/student-management.git
cd student-management
```

Then follow *Run it locally* in the [README](../README.md).

## The workflow for every change

```bash
git switch main
git pull                               # start from the latest code
git switch -c feature/short-name       # one branch per task
# ...edit, then check your work
ruff check . && pytest
git status                             # what changed?
git add <files>
git commit -m "Add CSV export for students"
git push -u origin feature/short-name
gh pr create                           # link the issue: "Closes #4"
```

Another member reviews it, CI must be green, and then it is merged. To see the history: `git log --oneline --graph --all`.

`git fetch` downloads new commits without changing your files. `git pull` is `git fetch` followed by `git merge`.

## Suggested tasks

Create one GitHub issue for each, assign it, and track it on a GitHub Projects board (**Projects > New project > Board**, with *Todo*, *In progress* and *Done*). Every feature needs a test.

| Task | Where to start |
|---|---|
| Download the student list as CSV | `app/students.py`, a new `/students/export.csv` route |
| Filter students by department | `app/students.py`, `index()` |
| Show students per department on the dashboard | `app/main.py`, `dashboard()` |
| Show the average grade on each course page | `app/courses.py`, `detail()`, with `app/grades.py` |

The features are small on purpose. The pipelines are the point of the project, so share that work as well: one member can lead GitHub Actions, one Jenkins, one Azure and monitoring, and one Docker and the report. Swap and explain your part to each other before the demonstration, because anyone can be asked about any of it.

## Exercise: a merge conflict

Two members do this together.

1. Both start from the same `main`. **Member A** creates `feature/heading-a` and changes `<h1>Dashboard</h1>` in `app/templates/dashboard.html` to `<h1>Overview</h1>`.
2. **Member B** creates `feature/heading-b` and changes the same line to `<h1>Student dashboard</h1>`.
3. Both push and open pull requests. Merge A's first. GitHub now reports a conflict on B's.
4. Member B fixes it:

   ```bash
   git switch feature/heading-b
   git fetch origin
   git merge origin/main
   ```

   Git stops with `CONFLICT` and marks the file:

   ```
   <<<<<<< HEAD
   <h1>Student dashboard</h1>
   =======
   <h1>Overview</h1>
   >>>>>>> origin/main
   ```

5. Keep the version you both agree on, delete the three marker lines, then:

   ```bash
   pytest
   git add app/templates/dashboard.html
   git commit                          # keeps the merge message
   git push
   ```

6. Take screenshots of the conflict, the fix and the merged pull request.

## Contribution record

Fill this in as you go. The final submission needs it.

| Member | GitHub account | Main responsibility | Pull requests | Reviews |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |
| | | | | |
