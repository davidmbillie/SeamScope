# Hosted device testing

The optional Spawndroid job runs the existing healthy-threshold Appium scenario
on Android 14 in the provider's ARM64 container environment. The stimulus is
the semantic injection deep link. The physical BLE and serial paths are outside
this execution's evidence scope. These are development smoke tests, separate
from the frozen pilot's confirmatory executions.

## Setup

1. Create a Hobby workspace at <https://app.spawndroid.io/>.
2. In Settings → API, create an API key with the `upload` scope.
3. In GitHub, open SeamScope's Settings → Secrets and variables → Actions and
   add a repository secret named `SPAWNDROID_API_KEY` with that key as its value.

The provider's [CI documentation](https://docs.spawndroid.io/docs/ci-tests/)
describes the API key and session lifecycle. No personal runner or GitHub App
installation is required for this workflow.

## Run manually

Open Actions → Hosted CI → Run workflow, select the desired branch, and enable
the `spawndroid` checkbox. The cloud job is opt-in because the Hobby plan has a
limited API/CI allowance. Regular push and pull request validation continues
automatically.

The job builds an ARM64 release-mode APK with the existing development signing
key and embedded JavaScript bundle, so it can start independently of Metro.
`spawndroid.yaml` tells the pinned provider CLI to upload the APK, allocate
Android 14, run `automation`'s existing `test:e2e` script, and report the result
and tear down the allocation.

Each allocation starts with a fresh device and a preinstalled APK. The remote
Appium session first checks native page-source access, then opens the app
through `mobile: activateApp` in the injected rig's setup. The
scenario checks the initial stopped state and zero completed intervals before
issuing a stimulus. Local runs retain their terminate-and-relaunch reset.

The GitHub job records the test result. The provider reports the corresponding
run in its dashboard. Plan restrictions or device provisioning failures fail
the job, preserving the distinction between a successful test and a test that
could not execute. No additional attempts are scheduled automatically.
