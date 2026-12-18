# Changelog

## [Unreleased]

## 1.4.1
- ohttp: `config/flags.json` with an unknown top-level key (a misspelled `ohttp` group) now fails the generators
  instead of turning both switches off (unknown `ohttp` keys, an unknown network included, already failed).
- release: `scripts/verify_release_package.sh` also checks the packaged post-quantum switches against
  `config/flags.json` and the v2 group rule.
- tests: a plain `swift test` on a tree without values passes again; CI runs it before the example-values run.

## 1.4.0
- ohttp: post-quantum switch per network, `AppConfig.Ohttp.PQ_ENABLED_MAINNET` / `PQ_ENABLED_TESTNET` (Kotlin) and
  `AppConfig.Ohttp.NetworkValues.postQuantumEnabled` (Swift), from the committed `config/flags.json`. True only when the
  switch is on and the network carries its v2 signing values; false otherwise, and in a build without values. This
  release turns it on for both networks.

## 1.3.0
- ohttp: seven optional post-quantum values per network.
