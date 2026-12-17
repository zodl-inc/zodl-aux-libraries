# Changelog

## 1.4.0
- ohttp: post-quantum switch per network, `AppConfig.Ohttp.PQ_ENABLED_MAINNET` / `PQ_ENABLED_TESTNET` (Kotlin) and
  `AppConfig.Ohttp.NetworkValues.postQuantumEnabled` (Swift), from the committed `config/flags.json`. True only when the
  switch is on and the network carries its v2 signing values; false otherwise, and in a build without values. This
  release turns it on for both networks.

## 1.3.0
- ohttp: seven optional post-quantum values per network.
