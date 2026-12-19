# Publish on GitHub

This ZIP is a clean source snapshot of 0.5.1 plus the Canada downloader and repository packaging. It does not contain Git history, credentials, or downloaded country PBF files. It contains six archived real maps, regional fixtures, CI configuration and the original source code.

## 1. Create a repository

In the intended GitHub account, create a **new empty** repository (suggested name: `ContinentalRoadIslands`). Choose Public if you want to share the open-source project, or Private if you want to review first. Do not initialize the repository with a README, license or gitignore; those are already provided.

## 2. Initialize the local project

Run these instructions from the extracted `ContinentalRoadIslands` directory:

```bash
git init -b main
git add .
git status
git commit -m "Initial release of Continental Road Islands 0.5.1"
```

If Git requests your identity, set it for this repository only using `git config user.name "Your Name"` and `git config user.email "your GitHub-verified or noreply email"`. Do not change global Git settings unnecessarily.

## 3. Authenticate and push

Using SSH, check the account that will be used before pushing (`ssh -T git@github.com`; GitHub reports the authenticated login and may exit with status 1). If it does not report your intended account, stop and select the correct SSH identity or use HTTPS with GitHub CLI.

For the owner `olithink` and the suggested repository name:

```bash
git remote add origin git@github.com:olithink/ContinentalRoadIslands.git
git push -u origin main
```

If you prefer HTTPS and already have GitHub CLI (gh), check `gh auth status`. Authenticate with the correct account if needed (`gh auth login --hostname github.com --web --git-protocol https`, using your private browser profile at authorization). If multiple accounts are configured, select the intended one with `gh auth switch --hostname github.com --user olithink`. The current account can be checked with `gh api user --jq .login`.

When authentication is confirmed, use the HTTPS remote instead of the SSH remote:

```bash
git remote add origin https://github.com/olithink/ContinentalRoadIslands.git
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push -u origin main
```

The per-command credential settings avoid changing global Git credential configuration. If `origin` already exists, inspect it with `git remote -v` and use `git remote set-url origin ...` only if you intend to change it. If the remote repository already contains commits, do not force-push; reconcile histories first.

Optional after a successful push: `git tag v0.5.1` and `git push origin v0.5.1` (using your confirmed account). No session cookies or access tokens should appear in source, shell commands, or screenshots. See [GitHub CLI authentication](https://cli.github.com/manual/gh_auth_login) and [account switching](https://cli.github.com/manual/gh_auth_switch).

## Large data

Do not commit downloaded PBF files or generated regional outputs. The supplied .gitignore excludes them. The small, attributed regression fixtures in `tests/fixtures/` and the fixed examples are intentionally tracked. For Canada, run `./download_data.sh canada` locally.
