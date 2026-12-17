// Copyright © 2026 Znewco, Inc. (d/b/a Zcash Open Development Lab)
// SPDX-License-Identifier: AGPL-3.0-only
//
// This file is part of ZODL Aux Libraries.
//
// ZODL Aux Libraries is free software: you can redistribute it and/or modify
// it under the terms of the GNU Affero General Public License,
// version 3 only, as published by the Free Software Foundation.
//
// ZODL Aux Libraries is distributed in the hope that it will be useful, but
// WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
// Affero General Public License for more details.
//
// Commercial licensing: see COMMERCIAL-LICENSE.md.

import Foundation

/// The build-time configuration this build of the package carries.
public enum AppConfig {
    /// The ohttp group. A release carries both networks; a build of `main` carries none.
    public enum Ohttp {
        /// The values of one network.
        public struct NetworkValues: Sendable, Equatable {
            public let gatewayHost: String
            /// One relay URL, for SDKs that take a single relay.
            public let relayURL: String
            public let keysDNSName: String
            public let signingPublicKey: String
            /// The relays, relay URLs separated by `,`, `relayURL` first: the relay URL value of SDKs on
            /// zodl-ohttp-client 2.2.0 or later, which split the requests between the relays equally.
            public let relayURLs: String
            /// The raw Ed25519 public key, 64 hex digits, of the network's relay weights block: pass it to
            /// `OhttpConfig::with_relay_weights_key` (zodl-ohttp-client 2.5.0 or later). Empty means the SDK reads no
            /// block and the relays keep equal shares.
            public let relayWeightsPublicKey: String
            /// The optional values of the post-quantum path; each is empty when the release has none. When one is set,
            /// the current pair is too (the release checks it). The Ed25519 key of the version 2 signed key
            /// configuration, `ed25519:<generation>:<64 hex digits>`.
            public let signingPublicKeyV2Ed25519: String
            /// The SLH-DSA-SHA2-256s key of the version 2 signed key configuration,
            /// `slh-dsa-sha2-256s:<generation>:<128 hex digits>`, same generation as `signingPublicKeyV2Ed25519`.
            public let signingPublicKeyPQ: String
            /// The successor pair, same formats and one generation of its own: both keys or neither.
            public let signingPublicKeyV2Ed25519Next: String
            public let signingPublicKeyPQNext: String
            /// The lowest signing generation still accepted, decimal; empty means 0.
            public let minSigningGeneration: String
            /// The post-quantum floor, `none` or `pq1`; empty means `none`.
            public let pqFloor: String
            /// The ML-DSA-87 key of the network's relay weights block, `ml-dsa-87:<generation>:<5184 hex digits>`.
            public let relayWeightsPublicKeyPQ: String
            /// The switch of the post-quantum path for this network: true only when the release turned it on and carries
            /// the version 2 signed key configuration values (`signingPublicKeyV2Ed25519`, `signingPublicKeyPQ`,
            /// `minSigningGeneration`, `pqFloor`). False in a build without it, so an older or empty configuration keeps
            /// the path off.
            public let postQuantumEnabled: Bool

            /// `relayURLs` defaults to `relayURL` alone, `relayWeightsPublicKey` and the post-quantum values to empty,
            /// `postQuantumEnabled` to false.
            public init(
                gatewayHost: String,
                relayURL: String,
                keysDNSName: String,
                signingPublicKey: String,
                relayURLs: String? = nil,
                relayWeightsPublicKey: String = "",
                signingPublicKeyV2Ed25519: String = "",
                signingPublicKeyPQ: String = "",
                signingPublicKeyV2Ed25519Next: String = "",
                signingPublicKeyPQNext: String = "",
                minSigningGeneration: String = "",
                pqFloor: String = "",
                relayWeightsPublicKeyPQ: String = "",
                postQuantumEnabled: Bool = false
            ) {
                self.gatewayHost = gatewayHost
                self.relayURL = relayURL
                self.keysDNSName = keysDNSName
                self.signingPublicKey = signingPublicKey
                self.relayURLs = relayURLs ?? relayURL
                self.relayWeightsPublicKey = relayWeightsPublicKey
                self.signingPublicKeyV2Ed25519 = signingPublicKeyV2Ed25519
                self.signingPublicKeyPQ = signingPublicKeyPQ
                self.signingPublicKeyV2Ed25519Next = signingPublicKeyV2Ed25519Next
                self.signingPublicKeyPQNext = signingPublicKeyPQNext
                self.minSigningGeneration = minSigningGeneration
                self.pqFloor = pqFloor
                self.relayWeightsPublicKeyPQ = relayWeightsPublicKeyPQ
                self.postQuantumEnabled = postQuantumEnabled
            }
        }

        public static let mainnet: NetworkValues? = decode(
            key: EncodedValues.key,
            network: EncodedValues.mainnet,
            postQuantumEnabled: EncodedValues.mainnetPostQuantumEnabled
        )
        public static let testnet: NetworkValues? = decode(
            key: EncodedValues.key,
            network: EncodedValues.testnet,
            postQuantumEnabled: EncodedValues.testnetPostQuantumEnabled
        )

        /// Decodes one network as `scripts/swift_values.py` writes it: thirteen values in the order gateway host, relay
        /// URL, keys DNS name, signing public key, relay list, relay weights public key, then the post-quantum values
        /// (version 2 Ed25519 key, SLH-DSA key, their successors, minimum signing generation, post-quantum floor, ML-DSA
        /// relay weights key; an absent one is empty), each value's UTF-8 bytes XORed with the key, byte `i` with
        /// `key[i % key.count]`. Nil when the network is absent, the key is empty, there are not exactly thirteen values,
        /// or a value does not decode to UTF-8. `postQuantumEnabled` is the release's switch of the network; the decoded
        /// switch is on only when it is and the four version 2 values are not empty.
        static func decode(key: [UInt8], network: [[UInt8]]?, postQuantumEnabled: Bool = false) -> NetworkValues? {
            guard let network, network.count == 13, !key.isEmpty else {
                return nil
            }
            let values = network.compactMap { value in
                String(bytes: value.enumerated().map { index, byte in byte ^ key[index % key.count] }, encoding: .utf8)
            }
            guard values.count == 13 else {
                return nil
            }
            return NetworkValues(
                gatewayHost: values[0],
                relayURL: values[1],
                keysDNSName: values[2],
                signingPublicKey: values[3],
                relayURLs: values[4],
                relayWeightsPublicKey: values[5],
                signingPublicKeyV2Ed25519: values[6],
                signingPublicKeyPQ: values[7],
                signingPublicKeyV2Ed25519Next: values[8],
                signingPublicKeyPQNext: values[9],
                minSigningGeneration: values[10],
                pqFloor: values[11],
                relayWeightsPublicKeyPQ: values[12],
                postQuantumEnabled: postQuantumEnabled && ![values[6], values[7], values[10], values[11]].contains("")
            )
        }

        /// The relays that count as independent of the gateway operator, for both networks: the SHA-256 digests
        /// (64 lower-case hex digits) of the exact relay URLs, separated by `,`. An app shows a connection as private
        /// only when every relay it uses is listed. The list has a source of its own, not derived from the relay lists,
        /// so a build whose relay list holds another relay (a test relay, say) still gets this list and shows that relay
        /// as not independent. Nil in a build of `main`.
        public static let independentRelayURLSHA256: String? = decodeShared(
            key: EncodedValues.key,
            value: EncodedValues.ohttpShared
        )

        /// Decodes the ohttp value of no network as `scripts/swift_values.py` writes it: exactly one value, its UTF-8
        /// bytes XORed with the key, byte `i` with `key[i % key.count]`. Nil when the value is absent, the key is empty,
        /// there is not exactly one value, or the value does not decode to UTF-8.
        static func decodeShared(key: [UInt8], value: [[UInt8]]?) -> String? {
            guard let value, value.count == 1, !key.isEmpty else {
                return nil
            }
            return String(bytes: value[0].enumerated().map { index, byte in byte ^ key[index % key.count] }, encoding: .utf8)
        }
    }

    /// The near group. A release carries the fee recipient; a build of `main` carries none.
    public enum Near {
        public static let feeRecipient: String? = decode(key: EncodedValues.key, value: EncodedValues.near)

        /// Decodes the fee recipient as `scripts/swift_values.py` writes it: exactly one value, its UTF-8 bytes XORed
        /// with the key, byte `i` with `key[i % key.count]`. Nil when the value is absent, the key is empty, there is
        /// not exactly one value, or the value does not decode to UTF-8.
        static func decode(key: [UInt8], value: [[UInt8]]?) -> String? {
            guard let value, value.count == 1, !key.isEmpty else {
                return nil
            }
            return String(bytes: value[0].enumerated().map { index, byte in byte ^ key[index % key.count] }, encoding: .utf8)
        }
    }
}
