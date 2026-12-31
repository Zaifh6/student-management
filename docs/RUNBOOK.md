# Runbook

How to demonstrate each deployment scenario, recover from a failure and monitor the live app. Take a screenshot wherever you see 📷; the final submission needs them.

`$URL` below is the public address: `URL=$(gh variable get AZURE_WEBAPP_URL)`

## Before a demonstration

A push to `main` starts **both** pipelines, and they deploy to the same web app. Whichever deploys last is live. If one overtakes the other, the first one's verification fails and says so. To show one pipeline at a time, pause the other:

```bash
gh workflow disable "Deploy to Azure"    # show Jenkins alone
gh workflow enable  "Deploy to Azure"
docker compose -p student-management-jenkins stop    # show GitHub Actions alone
docker compose -p student-management-jenkins start
```

## Scenario A: successful deployment

1. Create a branch, change visible text (for example the heading in `app/templates/dashboard.html`), commit and push.
2. Open a pull request. CI tests it. 📷
3. Merge it. Watch both pipelines run. 📷 📷
4. Open the site and compare the version in the footer with the image tag. 📷

## Scenario B: failed build

Do this on a branch, so `main` stays healthy.

1. Create the branch and break one test:

   ```bash
   git switch -c demo/failing-test
   ```

   In `tests/test_operations.py`, change `assert response.status_code == 200` to `== 500`.
2. Commit, push and open a pull request.
3. Both pipelines stop at the tests. The Docker build, publishing and deployment do not run. 📷 📷
4. Read the log. pytest prints `assert 200 == 500` and names the test and line. 📷
5. Undo the change, commit and push. Both turn green. 📷

What to explain: a failed test blocks everything after it, so the broken version never reaches users. The live site did not change.

## Scenario C: new feature

Build one of the features in the [team guide](TEAM-GUIDE.md) on a branch, with a test. Merge it, then use it on the live site. 📷

## Scenario D: recovery

**Find the problem.** The deployment is red, or this fails:

```bash
curl -i "$URL/health"
curl -s "$URL/version"
```

**Choose a known-good image.** Tags are listed on Docker Hub. The last green pipeline run shows its tag.

**Redeploy it.** Nothing is rebuilt, so the exact image that worked before goes live again.

- GitHub Actions: **Actions > Deploy to Azure > Run workflow**, and enter the tag. Or:

  ```bash
  gh workflow run "Deploy to Azure" -f image_tag=gha-12-a1b2c3d
  ```

- Jenkins: open **main > Build with Parameters** and enter the tag in `ROLLBACK_TAG`.

**Confirm it.** The pipeline checks `/version` and `/health` itself. Check the site too. 📷

**Then fix the cause.** Revert the bad commit with `git revert <commit>` through a pull request. Otherwise the next push to `main` deploys it again.

## Monitoring

**Live container log.** In the portal: web app > **Log stream**. Or:

```bash
az webapp log tail --resource-group student-management-rg --name "$(gh variable get AZURE_WEBAPP_NAME)"
```

**Deployment log.** Web app > **Deployment Center > Logs** shows image pulls and container starts. 📷

**Availability check.** Azure requests `/health` every minute: web app > **Monitoring > Health check**. 📷

**Performance.** Application Insights > **Performance** shows response times, and **Failures** shows errors. 📷

**Queries.** Web app > **Logs**. New data can take a few minutes to appear.

```kusto
// Requests that failed
AppServiceHTTPLogs
| where ScStatus >= 500
| project TimeGenerated, CsMethod, CsUriStem, ScStatus, TimeTaken
| order by TimeGenerated desc

// What the application printed
AppServiceConsoleLogs
| project TimeGenerated, ResultDescription
| order by TimeGenerated desc

// Container starts, stops and image pull errors
AppServicePlatformLogs
| project TimeGenerated, Level, Message
| order by TimeGenerated desc
```

**Why monitor?** A pipeline proves the app worked at the moment of deployment. Monitoring shows whether it still works afterwards, and what happened when it stops.

## Common errors

| What you see | Cause | Fix |
|---|---|---|
| Site shows *Application Error* and the log says `Missing required settings` | `SECRET_KEY` or `ADMIN_PASSWORD` is not set | Run `infra/provision.sh` again |
| `exec format error` in the log | The image was built for ARM on an Apple computer | Build with `--platform linux/amd64`, as the pipelines do |
| The container starts but the site times out | Azure is calling the wrong port | `WEBSITES_PORT` must be `8000` |
| `manifest unknown`, or an image pull error | The tag is not on Docker Hub, or the repository is private | Check the tag, and make the repository public |
| `AADSTS700213` or *No matching federated identity record* | The OIDC subject does not match | Run `infra/provision.sh` again. It asks GitHub for the exact subject, which has included numeric IDs since July 2026 |
| `AuthorizationFailed` | The identity lacks its role, or the role is a few minutes old | Wait five minutes and retry, then run `infra/provision.sh` again |
| Verification fails but the site works | The other pipeline deployed at the same time | See *Before a demonstration* |
| Site returns 403 *Site Disabled* | The free plan's 60 CPU minutes for today are used up | Wait until tomorrow, or run `SKU=B1 infra/provision.sh` |
| New students disappeared | A deployment or restart resets the demo database | Expected. See *Known limitation* in the README |
