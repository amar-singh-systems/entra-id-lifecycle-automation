# Entra ID Lifecycle Automation Lab

Using a Python script to access Microsoft's Graph API endpoints to affect Entra ID, specifically to create users with fake HR data.

## What it does

Reads `employees.csv` (a stand-in for an HR system export such as Workday) and syncs it to Entra ID using Microsoft Graph.

- **Joiner:** creates an account for each `active` employee who doesn't already exist
- **Leaver:** disables the account of each `terminated` employee (disabled, never deleted)
- **Redundancy Protection:** looks up each person in Entra by `employeeId` before acting so running it twice doesn't create dupes
- **Unique usernames:** builds `first initial + last name` with a numerical on redundant names (`jdoe1`) to keep usernames unique
- **Passwords:** random 16-character passwords from Python's `secrets`, `string`, and `random` module, safely kept internal
- **Secrets:** credentials and tokens are loaded from an environment variable and kept out of code
- **Failure handling:** if the lookup fails the user data is skipped instead of risking a duplicate user along with a "skipped" count at the end to indicate

## How it works

1. Authenticates to Microsoft Entra using the OAuth 2.0 client credentials flow (an app registration with application permissions)
2. For each CSV row, queries Graph with `$filter=employeeId eq '<id>'`
3. Creates a user (`POST /users`) or disables one (`PATCH /users/{id}` with `accountEnabled: false`) depending on the row's status

## Requirements

- Python 3.9 or higher
- A personal or test Azure account (none of this requires money)
- An app registration with these Microsoft Graph **application** permissions: 
  - `User.Read.All`
  - `User.Create` 
  - A narrowly scoped permission that can update users (needed to disable accounts)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install requests python-dotenv
cp .env.example .env     # use this environment var for auth tokens and similar secrets, I chose to put my domain here as well
```


## Usage

```bash
python sync_users.py
```

`employees.csv` format:

Model a similar CSV, only the first row matters here
```csv
id,first_name,last_name,role,status
```

`status` values: `active`, `terminated` (anything else, such as `leave`, is ignored). The `role` column is stored as the Entra `department` property and leave will be further progressed later on to simulate an LoA

## Safety first 

- Use **fake data and a test tenant** only!
- Never commit `.env` 
- Don't buy licenses or create paid Azure resources for this lab at all
- Delete your client secret when finished whenever possible

## Not built yet

- Updating existing users when HR data changes
- `--dry-run` mode
- Loading HR data directly from a PostgreSQL

## Important Lessons Learned

- Affordable domains exist such as .xyz and email forwarding can be done without additional add-ons price wise
- Python `secrets` doesn't have a "shuffle" method so you'd keep the password letters in a list such as ['p','w'] and use the `random` shuffle before joining it to a string
- Carefully checking the Microsoft docs yields unnecessary properties of `user` such as `onPremisesImmutableId` which is only for federated domains using the UPN property (haven't seen this in practice yet and it's outside of the lab scope)
