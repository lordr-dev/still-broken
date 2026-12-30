# Still broken?

A few bugs in the [Blood](https://github.com/anomalyco/blood) programming language, retested on every release.

**[See the results](https://rajprasad19.github.io/still-broken/)**

Blood is early pre-alpha and ships almost every day, so a bug report can be out of date within hours. This answers one question for a short, hand-picked list: does it still happen?

## How it works

Once a day, GitHub Actions looks for a new Blood release. If there is one, it installs it with Blood's own installer, runs every test program on Linux x86-64 and updates the page.

Each case has two patterns: one for the broken result and one for the correct one. If the output matches neither, or both, the page says "Couldn't run". A crash, a timeout or a program that no longer compiles is never counted as a fix.

It never posts to Blood's repository. The team asks people not to file reports in bulk, so a person decides whether a result is worth a comment.

## Add a case

Make a folder in `cases/` named after the issue number, with:

- the smallest program that shows the bug
- `run.sh`, which builds and runs it
- `case.json`, with the title, the two patterns and an example output for each

Then run `python3 -m unittest`. Pushing the case tests it on the last ten releases.

## Limits

- Linux x86-64 only.
- Seven cases, picked because they are small and give a clear answer. They say nothing about Blood's overall quality.
- The programs for #4415, #4424, #9382, #12971 and #13023 come from the original reports, some shortened. The programs for #8515 and #12461 were written from the reports' descriptions.

## Licence

MIT for the code here. The font has its own [licence](docs/schibsted-grotesk-LICENSE.txt). Unofficial, and not connected to Anomaly. Made with Claude, which wrote the code; I directed it.
