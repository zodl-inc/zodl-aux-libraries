# Zodl app config

Tiny package, published for both platforms from one CI run, that carries build-time configuration for the Zodl apps:
today two groups: `ohttp`, with 13 required values (gateway host, relay URL, keys DNS name, signing public key, relay
list and relay weights public key, for mainnet and testnet, and one list of independent relays for both networks) and
14 optional ones (the post-quantum values, 7 per network, see "Post-quantum values"), and `near`, with 1 value
(`FEE_RECIPIENT`, required). There is no runtime code besides
the Swift decoder. The repository holds code and names only; the values exist only in the published artifacts.

- Android: Maven artifact `com.zodl.android:app-config` on Maven Central, so public F-Droid (which only accepts
  allowlisted repositories) can resolve it. Kotlin object `com.zodl.appconfig.AppConfig.Ohttp`, one `const val` per
  key, for example `AppConfig.Ohttp.GATEWAY_HOST_MAINNET` and `AppConfig.Near.FEE_RECIPIENT`.
- iOS and macOS: Swift package `ZodlAppConfig`, a binary XCFramework attached to the GitHub release of each version.

The libraries the apps use stay free of configuration: the apps depend on this package and pass the values to them at
startup.

## Design notes
- One published dependency carries the values for every build of the apps (store, FOSS and F-Droid builds alike), so
  there is one source of values and no per-workflow secret handling, and F-Droid builds get the same configuration.
- Anything published here is public and permanent, like any value that ships inside an app. Access control for any
  service belongs on the server side, never in this package.

## Android artifact
`config/schema.json` lists the groups and keys, names only. `scripts/appconfig.py kotlin`, run by the Gradle task
`generateConfig`, writes `AppConfig.kt` into the build directory from the environment variables
`APP_CONFIG_<GROUP>_<KEY>`; the generated source is never committed. A group marked `required` needs every key except
those it lists under `optional`, which may be empty (absent). Values
are printable ASCII without quotes, backslashes or `$`, and the `ohttp` and `near` values must also pass the
rules of `scripts/swift_values.py` that the Swift release applies, so both platforms accept the same values. The
`near` value is a NEAR account ID: 2 to 64 characters, lower-case letters and digits separated by single `-`, `_` or
`.` (implicit 64-hex accounts and named accounts both pass). Errors name the
variable, never the value.

```kotlin
import com.zodl.appconfig.AppConfig

AppConfig.Ohttp.GATEWAY_HOST_MAINNET // also RELAY_URL_, KEYS_DNS_NAME_, SIGNING_PUBKEY_, RELAY_URLS_, RELAY_WEIGHTS_PUBKEY_ for _MAINNET and _TESTNET
AppConfig.Ohttp.INDEPENDENT_RELAY_URL_SHA256
AppConfig.Near.FEE_RECIPIENT
AppConfig.Ohttp.SIGNING_PUBKEY_V2_ED25519_MAINNET // optional, "" when absent; see "Post-quantum values"
```

`RELAY_URLS_<NETWORK>` lists the relays of a network, relay URLs separated by `,` (each after the first starting
`https://`; at most 8, no relay twice), `RELAY_URL_<NETWORK>` first and no relay shared with the other network. It is
the relay URL value for SDKs on `zodl-ohttp-client` 2.2.0 or later, which split the requests between the relays
equally and fail over to another while one fails; `RELAY_URL_<NETWORK>` stays the single relay for older SDKs (a list
is a configuration error there). The order is significant: the first relay is the stable one and the source of the
signed key configuration, and relays fail over in list order.

`RELAY_WEIGHTS_PUBKEY_<NETWORK>` is the raw Ed25519 public key (64 hex digits, either case) that signs the network's
relay weights block. On `zodl-ohttp-client` 2.5.0 or later the gateway's signed key configuration may carry that block,
signed separately, which sets the share of each relay of `RELAY_URLS_<NETWORK>` instead of equal shares (it names no
relay and only applies to exactly the configured list; see `docs/relay-weights.md` of `zodl-ohttp`). Pass the value to
`OhttpConfig::with_relay_weights_key`. An empty key means the SDK reads no block and the shares stay equal; a release
of this package carries a key for both networks. The key must differ from `SIGNING_PUBKEY_<NETWORK>` and from the other
network's signing and relay weights keys.

`INDEPENDENT_RELAY_URL_SHA256` lists the relays that are operated independently of the gateway, for both networks:
the SHA-256 digests (64 lower-case hex digits) of the exact relay URL strings, separated by `,` (at least one, at most
32, no digest twice). An app shows its connection as private only when every relay it uses for the gateway has its
digest in this list; an unlisted relay, or an empty or malformed list in a build, means not private. The list holds
digests, not URLs, so it names no relay. It has its own source value, set apart from the relay lists on purpose: a
test build whose relay list holds another relay (a relay simulator, say) still gets the production list, and the app
then shows that relay as not independent. Changing a relay list does not change this list; add a relay's digest here
only once that relay is known to be independent.

### Post-quantum values
Optional, per network (`<NET>` = `MAINNET` or `TESTNET`); an empty value is absent. They feed the post-quantum path of
`zodl-ohttp-client` (the hybrid suite and the version 2 signed key configuration):

| key | format |
|---|---|
| `SIGNING_PUBKEY_V2_ED25519_<NET>` | `ed25519:<generation>:<64 hex digits>`, the Ed25519 key of the version 2 signed key configuration |
| `SIGNING_PUBKEY_PQ_<NET>` | `slh-dsa-sha2-256s:<generation>:<128 hex digits>`, its SLH-DSA-SHA2-256s key |
| `SIGNING_PUBKEY_V2_ED25519_NEXT_<NET>`, `SIGNING_PUBKEY_PQ_NEXT_<NET>` | the successor pair, same formats |
| `MIN_SIGNING_GENERATION_<NET>` | decimal, the lowest signing generation still accepted |
| `PQ_FLOOR_<NET>` | `none` or `pq1` |
| `RELAY_WEIGHTS_PUBKEY_PQ_<NET>` | `ml-dsa-87:<generation>:<5184 hex digits>`, the ML-DSA-87 key of the relay weights block |

Hex is lower case; a generation is a decimal number without leading zeros, at most 2^64 - 1. The generators check, per
network, three groups:

- the v2 group, `SIGNING_PUBKEY_V2_ED25519_<NET>`, `SIGNING_PUBKEY_PQ_<NET>`, `MIN_SIGNING_GENERATION_<NET>` and
  `PQ_FLOOR_<NET>`: all four or none (so `PQ_FLOOR_<NET>=pq1` needs the v2 keys); the two keys have one generation;
- the successor pair, `SIGNING_PUBKEY_V2_ED25519_NEXT_<NET>` and `SIGNING_PUBKEY_PQ_NEXT_<NET>`: both keys or
  neither, with one generation other than the current pair's;
- `RELAY_WEIGHTS_PUBKEY_PQ_<NET>`: optional, its format checked when set.

The successor pair and the ML-DSA-87 key need the v2 group. Further: `MIN_SIGNING_GENERATION_<NET>` does not exceed the current pair's
generation; the Ed25519 key is a valid point that is not of small order; the generation of the ML-DSA-87 key is 1 or
more (the client refuses 0). No key may equal a key of the other network
(the generations and floors may). The apps treat the seven as one set: an invalid set is ignored as a whole.

### Post-quantum switches
`config/flags.json` holds one committed switch per network, `ohttp.PQ_ENABLED_<NET>` (`true` or `false`). They are not
secrets and are not read from AWS. The generators expose them as `AppConfig.Ohttp.PQ_ENABLED_<NET>` (Kotlin, `Boolean`)
and `AppConfig.Ohttp.NetworkValues.postQuantumEnabled` (Swift). A switch comes out `true` only when it is `true` in the
file and the release carries the network's v2 group; a missing file or key, or absent v2 values, gives `false`, and a
build without values (`main`) is `false` on both networks. Any other value, a top-level key other than `ohttp` and
`_comment`, or an `ohttp` key other than the two switches (a misspelled group or an unknown network) fails the
generators. `scripts/verify_release_package.sh` checks the packaged switches against the file and that rule.
`optional-summary` prints the resulting state per network. The apps still validate the values and keep the path off
when they are invalid. Changing a switch is a new version, like a value.

## Swift package
Product `ZodlAppConfig`, for iOS 16 and macOS 14, arm64 only (devices, the simulator on Apple silicon, and Mac).

```swift
import ZodlAppConfig

AppConfig.Ohttp.mainnet // AppConfig.Ohttp.NetworkValues?: gatewayHost, relayURL, keysDNSName, signingPublicKey, relayURLs, relayWeightsPublicKey
// and the optional post-quantum values, "" when absent: signingPublicKeyV2Ed25519, signingPublicKeyPQ,
// signingPublicKeyV2Ed25519Next, signingPublicKeyPQNext, minSigningGeneration, pqFloor, relayWeightsPublicKeyPQ
AppConfig.Ohttp.testnet
AppConfig.Ohttp.independentRelayURLSHA256 // String?: INDEPENDENT_RELAY_URL_SHA256; nil in a build of main
AppConfig.Near.feeRecipient // String?: the NEAR account that receives the app fee; nil in a build of main
```

Pin an exact release version, never a branch:

```swift
.package(url: "https://github.com/zodl-inc/zodl-aux-libraries", exact: "X.Y.Z")
```

- A release tag holds one binary target. Its XCFramework carries the values XOR-encoded (an absent optional one empty), so none appears as plain
  text in the binary or in an app. Every release carries both networks.
- `main` holds no values. `Sources/ZodlAppConfig/EncodedValues.generated.swift` is committed in its form without
  values, so a build of `main` returns nil for both networks, the independent relays and the near value. `python3 scripts/swift_values.py generate --mode example`
  writes public example values for local tests, and `--mode none` restores the committed form.
- Xcode rule: a release works with the Xcode that built it and with every newer one. `.xcode-version` names the Xcode
  the workflows build with. Raise it on purpose, and never above the Xcode the apps are built with.

## Release
Manual `Publish` workflow on `main` with the input `version` (`X.Y.Z`). It must equal `VERSION_NAME` in
`gradle.properties`, so bump that file first, in a pull request. The workflow runs in the environment `release`
(limited to `main`, set up in `zodl-inc/github-config`). The 14 required values and the Maven credentials are read from
AWS by `zodl-inc/actions/aws-secrets`; nothing is stored on GitHub. Each job reads the 14 optional values in the same
step, listed under the action's `optional` input: an absent one is exported empty (with a notice naming it), and any
other read failure (access denied, throttling, network, a malformed value) fails the job. The next step,
`python3 scripts/swift_values.py optional-summary`, prints which optional groups are set per network (names only,
never a value) and fails on a partial group or any invalid value. In that environment the values are named
`APP_CONFIG_OHTTP_<KEY>`, for example `APP_CONFIG_OHTTP_RELAY_URL_MAINNET` and
`APP_CONFIG_OHTTP_INDEPENDENT_RELAY_URL_SHA256`, and the near value is
`APP_CONFIG_NEAR_FEE_RECIPIENT`. All values live in the release environment's own container
`/github/zodl-aux-libraries/env/release`. Each is set with github-config's
`scripts/secret-set.py zodl-aux-libraries/env/release NAME` (plain value from stdin, no trailing newline). Three jobs
run in order:

1. `preflight` checks the version (its form, that it equals `VERSION_NAME`, that it is not a tag yet), checks the real
   values against the Android rules too, and rehearses the whole Swift release with them. It publishes nothing.
2. `publish-android` reads the names from `config/schema.json` (`scripts/appconfig.py env-names --required`, then
   `--optional`), uploads
   `com.zodl.android:app-config` to Maven Central and waits up to 60 minutes until Central serves the POM. It pushes no
   tag. `MAVEN_SIGNING_KEY_ASCII` is the SDK release's key: ASCII-armored without a passphrase, then base64-encoded.
3. `publish-ios` builds the XCFramework, pushes the tag `X.Y.Z` on a release-only commit and creates the GitHub release
   with `ZodlAppConfig.xcframework.zip`. The release-only commit is never on a branch: its `Package.swift` names the
   zip, as an asset of the release in the repository the workflow runs in, and its checksum, and it has no sources.
   Before that it checks that its values have the digest that `publish-android` published, so both platforms of a
   version carry the same values.
   The tag and the release are written with a short-lived token of the `zodl-release-bot` app (contents write on this
   repository only), the one non-maintainer the release tag ruleset lets create `X.Y.Z` tags; its id and key come from
   AWS like the values.

The tag is pushed only after Android is published, right before the GitHub release is created. Maven Central versions
are immutable: any change of a value is a new version, then bump `ZODL_APP_CONFIG_VERSION` in the Android app and the
pinned version in the iOS project.

Only one `Publish` runs at a time. If `publish-android` gives up waiting and Central publishes later, re-run that job:
on a re-run it skips the upload when the version is already on Central and only waits, then `publish-ios` runs.

If `publish-ios` fails after `publish-android` succeeded:
- A transient failure: re-run only the failed job. If the run got as far as the tag or the GitHub release, a
  maintainer deletes both first.
- A failure that needs a fix on `main`: bump `VERSION_NAME`, merge, and run `Publish` again with the new version. A
  re-run would use the old commit, and a new run of the old version stops at "already on Maven Central". The Maven
  artifact of the failed version stays without a Swift release.

## Adding a value
1. Add the key to `config/schema.json` (or a new group). `publish-android` reads every
   schema name, so each needs its mapping in step 2; `required: false` only lets the Kotlin generator accept an empty
   value. A new `ohttp` or `near` key, or a new group on the Swift side, also needs
   `scripts/swift_values.py` (names and rules; an optional key is also listed under the group's `optional` and in
   `OPTIONAL_NAMES`, and read by the optional steps of `publish.yml`), `scripts/appconfig.py` (a new group's rule needs its own branch in
   `values()`), `scripts/test_workflows.py` (it keeps its own name list), the Swift API in
   `Sources/ZodlAppConfig/AppConfig.swift`, the name lists of `publish.yml` and `scripts/verify_release_package.sh`;
   a new per-network `ohttp` key is also a `FIELDS` entry in `swift_values.py` and, in `AppConfig.swift`, a
   `NetworkValues` property with an init argument that has a default (so existing callers compile) and one more
   decoded value per network; an `ohttp` key of no network is an `OHTTP_SHARED_NAMES` entry, encoded in
   `EncodedValues.ohttpShared`;
   the tests fail while the schema and `swift_values.ALL_NAMES` differ. Then
   `python3 scripts/swift_values.py generate --mode none` keeps the committed Swift file in its form without values.
2. List `APP_CONFIG_<GROUP>_<KEY>` under `repos.zodl-aux-libraries.environments.release` in github-config's
   `secrets/secrets.yaml`, then set its value with `scripts/secret-set.py zodl-aux-libraries/env/release NAME`
   (external mappings are invisible to aws-secrets for this repo). The Swift jobs of `publish.yml` list the fourteen
   required `ohttp` and `near` names and the fourteen optional ones themselves.
3. Bump `VERSION_NAME` in `gradle.properties`, merge, run `Publish`, then bump the version in the apps.

Anything published here is public and permanent. Only put values here that already ship inside the apps; access
control for any service belongs on the server side, never in this artifact.

## Checks (PR)
`android-tests`, `swift-tests`, `xcframework-dry-run`, `python-tests`, `no-committed-values` (see
`.github/workflows/test.yml`); these names are the required checks in `zodl-inc/github-config`. `android-tests`
publishes to Maven local with the public example values and a throwaway signing key. `no-committed-values` fails when
the Swift values file is not its form without values, when a Kotlin source is tracked, or when a workflow reads the
GitHub `secrets` context (a guard against accidents; the repository has no GitHub secrets). `xcframework-dry-run`
builds a release with public example values and keeps its zip as a workflow artifact, so the framework can be checked
with a newer Xcode.

The same dry run on a Mac: `GITHUB_REPOSITORY=zodl-inc/zodl-aux-libraries scripts/build_release.sh 0.0.0 .build-release example`.
`GITHUB_REPOSITORY` names the repository whose release the manifest points at; GitHub Actions sets it.

## License

Copyright © 2026 Znewco, Inc. (d/b/a Zcash Open Development Lab)

ZODL Aux Libraries is free software, licensed under the GNU Affero General Public License, version 3 only
(AGPL-3.0-only). See [LICENSE](LICENSE). The published artifacts (the Maven artifact and the Swift package) carry the
same license. Source files carry the header `SPDX-License-Identifier: AGPL-3.0-only`; generated files do not.

In short: you may use, study, modify, and redistribute ZODL Aux Libraries, but if you incorporate it into an
application, the complete source of that application must be made available under the AGPL to its users, including
users who interact with it over a network.

If those terms don't fit your project, **commercial licenses are available**; see
[COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md). Official ZODL builds distributed through the Apple App Store are
released by Znewco under separate terms; no App Store distribution permission is granted to AGPL licensees; see
[LICENSE-EXCEPTIONS.md](LICENSE-EXCEPTIONS.md).
