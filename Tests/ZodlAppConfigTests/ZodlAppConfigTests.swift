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
        relayWeightsPublicKey: "e2225dda526b89922a0eef7a928d3d7aa2d2e7ad7f325408d3d08c70f016a8c0"
    )

    func encoded(_ values: AppConfig.Ohttp.NetworkValues) -> [[UInt8]] {
        [
            values.gatewayHost, values.relayURL, values.keysDNSName, values.signingPublicKey, values.relayURLs,
            values.relayWeightsPublicKey
        ].map { value in
            value.utf8.enumerated().map { index, byte in byte ^ key[index % key.count] }
        }
    }

    @Test func decodeRoundTripsSixValuesInFieldOrder() {
        #expect(AppConfig.Ohttp.decode(key: key, network: encoded(example)) == example)
    }

    @Test func decodeReturnsNilForAnAbsentNetwork() {
        #expect(AppConfig.Ohttp.decode(key: key, network: nil) == nil)
    }

    @Test func decodeReturnsNilForTheWrongNumberOfValues() {
        let six = encoded(example)
        #expect(AppConfig.Ohttp.decode(key: key, network: Array(six.prefix(5))) == nil)
        #expect(AppConfig.Ohttp.decode(key: key, network: six + [six[0]]) == nil)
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

    @Test func decodeReturnsNilWithoutAKey() {
        #expect(AppConfig.Ohttp.decode(key: [], network: encoded(example)) == nil)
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
