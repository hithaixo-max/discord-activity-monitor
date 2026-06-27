# Contributing to Discord Activity Monitor

Thanks for wanting to contribute! Please read these guidelines before submitting
a pull request or opening an issue.

---

## Ground Rules

### No malicious code — ever

Every contribution must be free of malicious, harmful, or deceptive code.
This includes but is not limited to:

- Malware, spyware, ransomware, keyloggers, or backdoors
- Code that steals, transmits, or logs user data without explicit consent
- Code that abuses Discord's API in ways that could harm other users
- Obfuscated code designed to hide what it does
- Unauthorised tracking or analytics

**Pull requests containing malicious code will be rejected and reported.**

### Malware scan before submitting

Run your changes through a malware scanner before submitting a pull request.
Free options include [VirusTotal](https://www.virustotal.com) (upload your
changed files) or your local antivirus. Include a note in your PR description
confirming you have done this.

### No unauthorised external scripts or dependencies

- Do not add new pip dependencies without discussing them in an issue first
- Do not add inline scripts that download and execute remote code at runtime
- Do not add CDN-loaded JavaScript or external fetch calls to the Python source
- Any new dependency must be well-maintained, open source, and not introduce
  security risks

---

## How to Contribute

### Reporting bugs

Open a GitHub Issue with:
- What you expected to happen
- What actually happened
- Your OS and Python version
- The relevant section of `activity.log` (remove any personal info first)

### Suggesting features

Open an Issue tagged `enhancement` before writing code. This avoids duplicate
work and lets us discuss whether the feature fits the project's scope.

### Submitting code

1. Fork the repository
2. Create a branch: `git checkout -b feature/my-feature`
3. Make your changes
4. Test on at least the platform you are targeting (Windows/Linux/macOS)
5. Scan for malware (see above)
6. Open a pull request with a clear description of what changed and why

---

## What We Welcome

- New app/process category detection in `activity_detector.py`
- New browser site detection in `_parse_browser_activity()`
- Bug fixes for any platform
- Performance improvements
- Better cross-platform compatibility
- Documentation improvements

## What We Will Not Merge

- Code that harvests, transmits, or stores any user data externally
- Code that introduces obfuscation
- New hard dependencies that are not widely trusted
- Features that violate Discord's Terms of Service
- Anything that contradicts the Terms of Service in `TERMS_OF_SERVICE.md`

---

## Code Style

- Python 3.10+, type hints where practical
- Follow the existing module structure (one concern per file)
- Keep the main loop non-blocking — no synchronous network calls on the hot path
- Add a docstring to any new module or public function

---

## License

By contributing you agree that your code will be distributed under the
[MIT License](LICENSE) that covers this project.

---

*Discord Activity Monitor is an independent project and is not affiliated with Discord Inc.*
