# Architecture

## System

```mermaid
flowchart LR
    dev[Team member] -->|git push, pull request| repo[GitHub repository]

    repo -->|push event| gha[GitHub Actions<br/>hosted runner]
    repo -->|checked every 2 minutes| ctl

    subgraph jenkins [Jenkins, in Docker]
        ctl[Controller] -->|SSH| agent[Agent]
    end

    gha -->|push image| hub[(Docker Hub)]
    agent -->|push image| hub

    subgraph azure [Azure resource group]
        app[App Service<br/>Linux container]
        monitor[Log Analytics and<br/>Application Insights]
        app -->|logs, requests, errors| monitor
    end

    gha -->|OIDC sign-in, set image| app
    agent -->|service principal, set image| app
    hub -->|pull image| app
    user[Visitor] -->|HTTPS| app
```

Both pipelines deploy the same way. They publish an image with a unique tag, tell the web app to run that tag, then read `/version` on the public site until it reports the same tag. A deployment counts as successful only when the new build is really live.

## Jenkins pipeline

```mermaid
flowchart TD
    trigger[Branch changed on GitHub] --> checkout[Source Code Checkout]
    checkout --> deps[Dependency Installation]
    deps --> build[Build<br/>compile and lint]
    build --> test[Testing<br/>pytest]
    test --> docker[Docker Build<br/>and smoke test]
    docker --> main{main branch?}
    main -->|no| done[Finished: checks only]
    main -->|yes| publish[Image Publishing<br/>Docker Hub]
    publish --> deploy[Deployment<br/>Azure App Service]
    deploy --> verify[Verification<br/>/version and /health]
    rollback[Run with ROLLBACK_TAG] -.->|skips build and test| deploy
```

If any stage fails, the pipeline stops there and the later stages do not run.

## GitHub Actions pipeline

```mermaid
flowchart TD
    pr[Push to a branch<br/>or pull request] --> ci
    push[Push to main] --> ci

    subgraph ci [ci.yml]
        test[Lint and test] --> image[Build image<br/>and smoke test]
    end

    image --> main{Called by deploy.yml?}
    main -->|no| done[Result shown on the pull request]
    main -->|yes| publish[Publish to Docker Hub]

    subgraph cd [deploy.yml, production environment]
        login[OIDC sign-in to Azure] --> deploy[Set image on App Service]
        deploy --> verify[Verify /version and /health]
    end

    publish --> cd
    manual[Run manually with an image tag] -.->|recovery| cd
```

If any job fails, the jobs that depend on it do not run.

## Key concepts

**Virtual machines and containers.** A virtual machine includes a full guest operating system, so it takes gigabytes and boots in minutes. A container shares the host's kernel and holds only the application and its libraries, so it is much smaller and starts in seconds. A virtual machine isolates more strongly.

**Docker.** The Docker client sends commands to the Docker daemon. The daemon builds an *image* from a Dockerfile, stores it in layers, and runs it as a *container*. A registry such as Docker Hub shares images between computers.

**Jenkins controller and agent.** The controller serves the web page, stores credentials and schedules work. Agents run the work. Here the controller has no executors, so build code never runs next to the stored credentials.

**Freestyle and Pipeline projects.** A Freestyle project is configured by clicking in the web page. A Pipeline is code (`Jenkinsfile`) that lives in Git, so changes to it are reviewed and versioned like the application. This project uses a multibranch Pipeline, which runs the Jenkinsfile of every branch.

**GitHub Actions.** An event starts a *workflow* (a YAML file). A workflow has *jobs*, which run on separate *runners*. A job has *steps*, which run commands or reuse published *actions*.

## Hosting choice

| Option | Decision |
|---|---|
| **App Service** | **Chosen.** Runs a container with HTTPS, logs and a public address, and has a free plan. No server to maintain. |
| Virtual machine | Full control, but we would have to patch the system and set up HTTPS and restarts ourselves. |
| Container Apps | Scales to zero and suits many small services. More than one web app needs, and not one of the two services the brief allows. |
| Kubernetes (AKS) | Built for large systems. Too complex and costly here. |

## Security

- **No secrets in Git.** `.gitignore` excludes them, and `.dockerignore` lets only application files into the image.
- **GitHub Actions stores no Azure password.** GitHub issues a short-lived token for each run, and Azure accepts it only from the `production` environment of this repository. Only `main` can use that environment.
- **Jenkins uses a client secret,** because Azure can trust OIDC tokens only from a server it can reach, and this Jenkins runs on `localhost`. The secret lives in the Jenkins credential store.
- **Least privilege.** Both identities have the *Website Contributor* role on this one web app and nothing else.
- **The container runs as an unprivileged user,** and the app refuses to start in production without its secrets.

## Jenkins compared with GitHub Actions

| | Jenkins | GitHub Actions |
|---|---|---|
| Hosting | We run and update the server | GitHub runs it |
| Setup | Controller, agent, plugins, credentials | Add a YAML file |
| Pipeline language | Groovy (`Jenkinsfile`) | YAML |
| Trigger in this project | Checks GitHub every 2 minutes | Starts at once on a GitHub event |
| Azure sign-in | Service principal with a stored secret | OIDC, no stored secret |
| Results | Jenkins page | On the pull request itself |
| Extending it | Plugins | Actions from the Marketplace |
| Cost | Free software, but you pay for the server | Free for public repositories |
| Best when | You need full control, private networks or special hardware | The code is on GitHub and you want little upkeep |
