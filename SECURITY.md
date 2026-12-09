# CrownOS security policy

## Versions to check

Use the [latest CrownOS ISO release](https://github.com/Crown-OS/crownos-iso/releases/latest)
or the current default branch of the affected
[Crown-OS repository](https://github.com/orgs/Crown-OS/repositories) when you
check a security problem. If you found the issue on an earlier version, include
that version in your report. Installed systems can check for updates under
**Settings → System Updates**.

## Report a vulnerability privately

Open the **Security** tab of the affected repository and select **Report a
vulnerability**. See
[GitHub's private reporting guide](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing/privately-reporting-a-security-vulnerability).
If the option is unavailable, contact a CrownOS maintainer privately through
the community Discord linked on the [CrownOS website](https://crownos.org/).
Keep the report out of public issues, discussions and Discord channels.

Include the affected repository or package, the CrownOS version or commit hash,
the conditions needed to reproduce the issue, and its effect. Attach relevant
logs or configuration with credentials and personal data removed.

## Verify downloads

The ISO release page lists the official download, checksum and detached
signature, with instructions to verify the signature. Installed updates use
signed CrownOS packages and release manifests.

## Disclosure

Maintain the report in the private thread while maintainers investigate and
prepare a fix. Maintainers can publish an advisory after the fix and can credit
you if you wish.
