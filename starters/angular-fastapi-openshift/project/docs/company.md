# From your laptop to OpenShift

Follow the parts in order, once. Parts 1 and 2 need nobody else. Everything
that belongs to your company goes in two files and the pipeline's settings;
the code does not change.

| Ask | For | Part |
|---|---|---|
| Whoever runs the package mirror | its addresses for npm and Python | 1 |
| Whoever approves images | the base images allowed, and the registry to push to | 1, 5 |
| Security | the scans that are mandatory, as commands or as a Jenkins library | 1, 5 |
| Database team | a PostgreSQL database per environment | 4 |
| Whoever runs Jenkins | a machine with Podman, uv, Node.js and `oc`; the mandatory library | 5 |
| Whoever runs deployments | what their tool expects, and which environments it serves | 6 |

## 1. The company's settings

`deploy/company.json`. An empty value means the public source, or nothing.

| Setting | Meaning |
|---|---|
| `images` | the base images: `node` to build the screens, `python` to run, `postgres` for the databases on a laptop and in the tests |
| `packages` | the mirrors, such as `https://packages.example.com/npm/` and `https://packages.example.com/pypi/simple` |
| `certificates` | the path of the company's certificate file, lent to the build and left out of the image |
| `registry` | where images go, such as `registry.example.com/team` |
| `scan` | commands to run on each image, such as `["scanner image {image}"]`; one that fails stops the pipeline |
| `audit` | `false` when your scans already look for vulnerable packages and the public databases cannot be reached |

No password goes there. For a mirror that wants one, use the settings of npm
and uv on your machine. Keep a filled copy of the file in your company's own
Lintel folder, under `files/deploy/`: every new project then starts with it.

Check it: `python3 tools/install.py`, then `python3 tools/deploy.py up dev`.

## 2. Accept it on your laptop

[README.md](../README.md) has the commands: `dev`, then `uat`, then
`rehearse`. Do it once now, with the application as it came.

## 3. Bitbucket

1. Create an empty private repository in your project, without a README.
2. `git remote add origin <its address>`, commit, then `git push -u origin main`.
3. In the repository's settings, under branch permissions, protect `main`: no
   direct change, no deletion, no rewriting of history.
4. After part 5, make the Jenkins build a required one for `main`, or set the
   minimum of successful builds to 1. The names of the pages vary with the
   version; see
   [Atlassian's page on merge checks](https://confluence.atlassian.com/bitbucketserver/checks-for-merging-pull-requests-776640039.html).

## 4. A test project on OpenShift

Start with a test project, never with production.

1. Get `oc` from the question mark at the top of the web console, under
   command line tools. Your name at the top right has "Copy login command".
2. Create the project: `oc new-project <name>`. Write its name in
   `deploy/environments.json` under `test`, `project`. Leave `host` empty: the
   platform gives an address.
3. The database. Two roles, so that the application can never change the
   schema. Send this to whoever creates it, or run it yourself as an
   administrator:

   ```
   CREATE ROLE owner LOGIN PASSWORD '...';
   CREATE ROLE app LOGIN PASSWORD '...';
   CREATE DATABASE app OWNER owner;
   ```

   The migrations give `app` its rights, by that name.
4. Give the project the two addresses. You are asked for them; nothing is
   written on your machine. The access code is printed once:

   ```
   python3 tools/deploy.py secrets test
   ```

5. Let the project read your registry, if that needs a password:

   ```
   oc create secret docker-registry registry --docker-server=... --docker-username=... --docker-password=...
   oc secrets link default registry --for=pull
   ```

6. Put a version in service, open it, then go back once there is a second one:

   ```
   podman login <registry>
   python3 tools/image.py build && python3 tools/image.py push
   python3 tools/deploy.py up test
   oc get route
   python3 tools/deploy.py rollback test
   ```

If something fails, the command says why and the version before stays. Look
further with `oc get pods`, `oc describe pod <name>` and `oc logs <name>`.

| What you see | Usual reason |
|---|---|
| `ImagePullBackOff` | step 5 is missing, or the image was not pushed |
| `CreateContainerConfigError` | step 4 is missing |
| `the migration failed` with a connection error | the project may not reach the database: ask for the opening |
| pods never ready, health answers 503 | `DATABASE_URL` is wrong, or the database is closed to the project |

## 5. Jenkins

1. The machine needs Python 3.10 or later, uv, Node.js, Podman and `oc`. Name
   it in the line `agent` of `Jenkinsfile`.
2. If a library is mandatory, load it at the top of `Jenkinsfile`, and replace
   a stage by its step where it must. Keep `tools/check.py --full`: it is what
   proves the application.
3. Create an account for the pipeline in the test project, and a file that
   signs in as it:

   ```
   oc create serviceaccount pipeline-ci
   oc policy add-role-to-user edit -z pipeline-ci
   oc login --server=$(oc whoami --show-server) --token=$(oc create token pipeline-ci --duration=2160h) --kubeconfig=ci.kubeconfig
   ```

   The platform may shorten the 90 days. Put a reminder to renew it.
4. In Jenkins, add two credentials: `registry`, a user name and password that
   may push; `openshift-test`, a secret file with `ci.kubeconfig`. Then delete
   the file.
5. Create a multibranch pipeline on the repository. The
   [Bitbucket Server Integration](https://plugins.jenkins.io/atlassian-bitbucket-server-integration)
   plugin starts it on each push and shows its result in Bitbucket.
6. Open a pull request with a small change, and see the result appear on it.
   Then do step 4 of part 3.

On `main`, the pipeline also pushes the image, puts it on the test project and
keeps the package for production.

## 6. Production

`python3 tools/deploy.py package production` writes, in `var/package/`:

- `1-migrate.yaml`: a job that changes the schema. It must succeed first.
- `2-application.yaml`: the service, its address and the application.

They are ordinary OpenShift files with every value filled in, so a deployment
tool such as XL Deploy can apply them, in that order. Before the first time,
fill `production` in `deploy/environments.json`, and do steps 3 to 5 of part 4
in the production project.

To go back, apply the package of the version before without its
`1-migrate.yaml`. The database stays as it is, which works because each
migration keeps the version before working.

Where no such tool is imposed, `python3 tools/deploy.py up production` does it
from your machine, with your own rights.

Before real users: the company's sign-in, a backup of the database that was
restored once, and its monitoring. The application gives its figures in
Prometheus format on port 9100, at `/metrics`, inside the project only.
