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

import Testing
@testable import ZodlAppConfig

@Suite struct ZodlAppConfigTests {
    let key: [UInt8] = (0..<32).map { UInt8(0xA0 + $0) }

    let example = AppConfig.Ohttp.NetworkValues(
        gatewayHost: "ohttp-gateway.example",
        relayURL: "https://relay-mainnet.example/relay",
        keysDNSName: "mainnet.ohttp-keys.example",
        signingPublicKey: "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        relayURLs: "https://relay-mainnet.example/relay,https://relay-b-mainnet.example/gateway",
        relayWeightsPublicKey: "e2225dda526b89922a0eef7a928d3d7aa2d2e7ad7f325408d3d08c70f016a8c0",
        signingPublicKeyV2Ed25519: "ed25519:1:3b5573cec3ef8a49b573f9c0138ccb021df05b1419540c9a0a48296e9ccfed52",
        signingPublicKeyPQ: "slh-dsa-sha2-256s:1:" + String(repeating: "ab", count: 64),
        signingPublicKeyV2Ed25519Next: "ed25519:2:efae019a82a4fa372b3d476f51cc8bedb2122d6c29eac9781cbe5f0287435b5b",
        signingPublicKeyPQNext: "slh-dsa-sha2-256s:2:" + String(repeating: "cd", count: 64),
        minSigningGeneration: "1",
        pqFloor: "pq1",
        relayWeightsPublicKeyPQ: "ml-dsa-87:1:" + String(repeating: "ef", count: 2592)
    )

    func encoded(_ values: AppConfig.Ohttp.NetworkValues) -> [[UInt8]] {
        [
            values.gatewayHost, values.relayURL, values.keysDNSName, values.signingPublicKey, values.relayURLs,
            values.relayWeightsPublicKey, values.signingPublicKeyV2Ed25519, values.signingPublicKeyPQ,
            values.signingPublicKeyV2Ed25519Next, values.signingPublicKeyPQNext, values.minSigningGeneration,
            values.pqFloor, values.relayWeightsPublicKeyPQ
        ].map { value in
            value.utf8.enumerated().map { index, byte in byte ^ key[index % key.count] }
        }
    }

    @Test func decodeRoundTripsThirteenValuesInFieldOrder() {
        #expect(AppConfig.Ohttp.decode(key: key, network: encoded(example)) == example)
    }

    @Test func absentPostQuantumValuesDecodeEmpty() {
        let without = AppConfig.Ohttp.NetworkValues(
            gatewayHost: example.gatewayHost,
            relayURL: example.relayURL,
            keysDNSName: example.keysDNSName,
            signingPublicKey: example.signingPublicKey,
            relayURLs: example.relayURLs,
            relayWeightsPublicKey: example.relayWeightsPublicKey
        )
        let decoded = AppConfig.Ohttp.decode(key: key, network: encoded(without))
        #expect(decoded == without)
        #expect(decoded?.signingPublicKeyV2Ed25519 == "")
        #expect(decoded?.pqFloor == "")
        #expect(decoded?.relayWeightsPublicKeyPQ == "")
    }

    @Test func decodeReturnsNilForAnAbsentNetwork() {
        #expect(AppConfig.Ohttp.decode(key: key, network: nil) == nil)
    }

    @Test func decodeReturnsNilForTheWrongNumberOfValues() {
        let thirteen = encoded(example)
        #expect(AppConfig.Ohttp.decode(key: key, network: Array(thirteen.prefix(6))) == nil)
        #expect(AppConfig.Ohttp.decode(key: key, network: Array(thirteen.prefix(12))) == nil)
        #expect(AppConfig.Ohttp.decode(key: key, network: thirteen + [thirteen[0]]) == nil)
        #expect(AppConfig.Ohttp.decode(key: key, network: []) == nil)
    }

    @Test func decodeReturnsNilForAValueThatIsNotUTF8() {
        var network = encoded(example)
        network[2] = [0xFF ^ key[0]]
        #expect(AppConfig.Ohttp.decode(key: key, network: network) == nil)
    }

    @Test func theRelayListDefaultsToTheRelayURL() {
        let single = AppConfig.Ohttp.NetworkValues(
            gatewayHost: "g.example", relayURL: "https://r.example/relay", keysDNSName: "k.example", signingPublicKey: "00"
        )
        #expect(single.relayURLs == "https://r.example/relay")
    }

    @Test func theRelayWeightsKeyDefaultsToEmpty() {
        let single = AppConfig.Ohttp.NetworkValues(
            gatewayHost: "g.example", relayURL: "https://r.example/relay", keysDNSName: "k.example", signingPublicKey: "00"
        )
        #expect(single.relayWeightsPublicKey == "")
    }

    @Test func thePostQuantumValuesDefaultToEmpty() {
        let single = AppConfig.Ohttp.NetworkValues(
            gatewayHost: "g.example", relayURL: "https://r.example/relay", keysDNSName: "k.example", signingPublicKey: "00"
        )
        #expect(single.signingPublicKeyV2Ed25519 == "")
        #expect(single.signingPublicKeyPQ == "")
        #expect(single.signingPublicKeyV2Ed25519Next == "")
        #expect(single.signingPublicKeyPQNext == "")
        #expect(single.minSigningGeneration == "")
        #expect(single.pqFloor == "")
        #expect(single.relayWeightsPublicKeyPQ == "")
    }

    @Test func decodeReturnsNilWithoutAKey() {
        #expect(AppConfig.Ohttp.decode(key: [], network: encoded(example)) == nil)
    }

    @Test func thePostQuantumSwitchIsOffByDefault() {
        let single = AppConfig.Ohttp.NetworkValues(
            gatewayHost: "g.example", relayURL: "https://r.example/relay", keysDNSName: "k.example", signingPublicKey: "00"
        )
        #expect(single.postQuantumEnabled == false)
        #expect(AppConfig.Ohttp.decode(key: key, network: encoded(example))?.postQuantumEnabled == false)
    }

    @Test func thePostQuantumSwitchDecodesOnWithTheVersion2Values() {
        #expect(AppConfig.Ohttp.decode(key: key, network: encoded(example), postQuantumEnabled: true)?.postQuantumEnabled == true)
    }

    @Test func thePostQuantumSwitchStaysOffWithoutTheVersion2Values() {
        let without = AppConfig.Ohttp.NetworkValues(
            gatewayHost: example.gatewayHost,
            relayURL: example.relayURL,
            keysDNSName: example.keysDNSName,
            signingPublicKey: example.signingPublicKey,
            relayURLs: example.relayURLs,
            relayWeightsPublicKey: example.relayWeightsPublicKey
        )
        #expect(AppConfig.Ohttp.decode(key: key, network: encoded(without), postQuantumEnabled: true)?.postQuantumEnabled == false)
    }

    @Test func aBuildWithoutValuesHasBothSwitchesOff() {
        // The committed tree (generate --mode none): no network and every switch off. With generated values this
        // checks nothing, so a plain `swift test` passes on both trees.
        if EncodedValues.mainnet == nil {
            #expect(EncodedValues.mainnetPostQuantumEnabled == false)
            #expect(AppConfig.Ohttp.mainnet == nil)
        }
        if EncodedValues.testnet == nil {
            #expect(EncodedValues.testnetPostQuantumEnabled == false)
            #expect(AppConfig.Ohttp.testnet == nil)
        }
    }

    @Test(.enabled(if: EncodedValues.mainnet != nil && EncodedValues.testnet != nil))
    func aBuildWithValuesCarriesTheSwitchOfItsGenerator() {
        // Runs only on a tree with generated values (swift-tests generates the example ones). The switch the generator
        // wrote decodes unchanged; with the example values and config/flags.json on it is on.
        #expect(AppConfig.Ohttp.mainnet?.postQuantumEnabled == EncodedValues.mainnetPostQuantumEnabled)
        #expect(AppConfig.Ohttp.testnet?.postQuantumEnabled == EncodedValues.testnetPostQuantumEnabled)
    }

    @Test(.enabled(if: EncodedValues.mainnetPostQuantumEnabled || EncodedValues.testnetPostQuantumEnabled))
    func aSwitchWrittenOnDecodesOn() {
        // The generator writes a switch on only with the v2 group, so a network whose switch is on decodes on.
        if EncodedValues.mainnetPostQuantumEnabled {
            #expect(AppConfig.Ohttp.mainnet?.postQuantumEnabled == true)
        }
        if EncodedValues.testnetPostQuantumEnabled {
            #expect(AppConfig.Ohttp.testnet?.postQuantumEnabled == true)
        }
    }
}

@Suite struct IndependentRelaysTests {
    let key: [UInt8] = (0..<32).map { UInt8(0xA0 + $0) }
    let list = "5a5daa0d24d01f5a185ee4ac5481b478c94e57b412750b7a2542f32d5c68f6ac,"
        + "8c952d9c9f8edb3de2bc3bcc03e6d5f4fdfe68a7ea2aceeb78c3b186ccd0b84c"

    func encoded(_ value: String) -> [UInt8] {
        value.utf8.enumerated().map { index, byte in byte ^ key[index % key.count] }
    }

    @Test func decodeRoundTripsTheList() {
        #expect(AppConfig.Ohttp.decodeShared(key: key, value: [encoded(list)]) == list)
    }

    @Test func decodeReturnsNilForAnAbsentValue() {
        #expect(AppConfig.Ohttp.decodeShared(key: key, value: nil) == nil)
    }

    @Test func decodeReturnsNilForTheWrongNumberOfValues() {
        let one = encoded(list)
        #expect(AppConfig.Ohttp.decodeShared(key: key, value: []) == nil)
        #expect(AppConfig.Ohttp.decodeShared(key: key, value: [one, one]) == nil)
    }

    @Test func decodeReturnsNilForAValueThatIsNotUTF8() {
        #expect(AppConfig.Ohttp.decodeShared(key: key, value: [[0xFF ^ key[0]]]) == nil)
    }

    @Test func decodeReturnsNilWithoutAKey() {
        #expect(AppConfig.Ohttp.decodeShared(key: [], value: [encoded(list)]) == nil)
    }
}

@Suite struct NearTests {
    let key: [UInt8] = (0..<32).map { UInt8(0xA0 + $0) }

    func encoded(_ value: String) -> [UInt8] {
        value.utf8.enumerated().map { index, byte in byte ^ key[index % key.count] }
    }

    @Test func decodeRoundTripsTheRecipient() {
        #expect(AppConfig.Near.decode(key: key, value: [encoded("fee-recipient.example")]) == "fee-recipient.example")
    }

    @Test func decodeReturnsNilForAnAbsentValue() {
        #expect(AppConfig.Near.decode(key: key, value: nil) == nil)
    }

    @Test func decodeReturnsNilForTheWrongNumberOfValues() {
        let one = encoded("fee-recipient.example")
        #expect(AppConfig.Near.decode(key: key, value: []) == nil)
        #expect(AppConfig.Near.decode(key: key, value: [one, one]) == nil)
    }

    @Test func decodeReturnsNilForAValueThatIsNotUTF8() {
        #expect(AppConfig.Near.decode(key: key, value: [[0xFF ^ key[0]]]) == nil)
    }

    @Test func decodeReturnsNilWithoutAKey() {
        #expect(AppConfig.Near.decode(key: [], value: [encoded("fee-recipient.example")]) == nil)
    }
}
