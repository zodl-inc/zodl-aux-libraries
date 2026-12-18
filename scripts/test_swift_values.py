# Copyright © 2026 Znewco, Inc. (d/b/a Zcash Open Development Lab)
# SPDX-License-Identifier: AGPL-3.0-only
#
# This file is part of ZODL Aux Libraries.
#
# ZODL Aux Libraries is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License,
# version 3 only, as published by the Free Software Foundation.
#
# ZODL Aux Libraries is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# Affero General Public License for more details.
#
# Commercial licensing: see COMMERCIAL-LICENSE.md.

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(SCRIPTS, "swift_values.py")
sys.path.insert(0, SCRIPTS)

import swift_values  # noqa: E402

EXAMPLE = swift_values.EXAMPLE_VALUES
NAMES = swift_values.NAMES
OHTTP_NAMES = swift_values.OHTTP_NAMES
INDEPENDENT = "APP_CONFIG_OHTTP_INDEPENDENT_RELAY_URL_SHA256"
ALL_NAMES = swift_values.ALL_NAMES
OPTIONAL = swift_values.OPTIONAL_NAMES
REQUIRED = [name for name in OHTTP_NAMES if name not in OPTIONAL]
NEAR = "APP_CONFIG_NEAR_FEE_RECIPIENT"
FLAGS, FLAGS_PROBLEM = swift_values.load_flags()
ON = {"MAINNET": True, "TESTNET": True}


def pq(field, network="MAINNET"):
    return "APP_CONFIG_OHTTP_%s_%s" % (field, network)


def without_pq(network):
    """The example values without the post-quantum values of one network."""
    return {n: v for n, v in EXAMPLE.items() if not (n in OPTIONAL and n.endswith("_" + network))}


def run(args, env):
    return subprocess.run(
        [sys.executable, "-B", SCRIPT, *args],
        env={"PATH": os.environ["PATH"], **env},
        capture_output=True,
        text=True,
    )


class ValidateTest(unittest.TestCase):
    def test_example_values_are_valid(self):
        self.assertEqual(swift_values.validate(EXAMPLE), [])
        self.assertEqual(swift_values.validate_near(EXAMPLE), [])
        self.assertEqual(swift_values.validate_release(EXAMPLE), [])

    def test_ohttp_validate_ignores_the_near_value(self):
        self.assertEqual(swift_values.validate({n: EXAMPLE[n] for n in OHTTP_NAMES}), [])

    def test_each_missing_value_is_named(self):
        for name in REQUIRED:
            values = {n: v for n, v in EXAMPLE.items() if n != name}
            problems = swift_values.validate(values)
            self.assertEqual(len(problems), 1, name)
            self.assertEqual(problems[0][0], name)
            self.assertIn("missing", problems[0][1])

    def test_malformed_values_are_rejected_by_rule(self):
        cases = {
            "APP_CONFIG_OHTTP_GATEWAY_HOST_MAINNET": ["Gateway.example", "https://gateway.example", "gateway.example:443",
                                                "gateway.example/path", "gateway.example.", "gateway .example",
                                                "gateway.example\n", " gateway.example", "-gateway.example"],
            "APP_CONFIG_OHTTP_KEYS_DNS_NAME_TESTNET": ["keys.example\n", "keys.example\r\n", "keys.example ", "keys\n.example"],
            "APP_CONFIG_OHTTP_RELAY_URL_MAINNET": ["http://relay.example/relay", "relay.example", "https:///relay", "https://user@relay.example",
                                             "https://relay.example/relay?query", "https://relay.example/relay#fragment",
                                             "https://relay.example/a b", "https://relay.example:0/relay",
                                             "https://relay.example:65536/relay", "https://relay.example/relay\n"],
            "APP_CONFIG_OHTTP_SIGNING_PUBKEY_TESTNET": ["abcd1234", "g" * 64, EXAMPLE["APP_CONFIG_OHTTP_SIGNING_PUBKEY_TESTNET"] + "\n",
                                                  "0100000000000000000000000000000000000000000000000000000000000000",
                                                  "02" + "00" * 31],
            "APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_MAINNET": ["abcd1234", "g" * 64, " " + EXAMPLE["APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_MAINNET"],
                                                         "0100000000000000000000000000000000000000000000000000000000000000",
                                                         "02" + "00" * 31],
        }
        for name, bad_values in cases.items():
            for value in bad_values:
                problems = swift_values.validate({**EXAMPLE, name: value})
                self.assertEqual(len(problems), 1, (name, value))
                self.assertEqual(problems[0][0], name)
                self.assertNotIn(value.strip(), problems[0][1])

    def test_valid_relay_forms_are_accepted(self):
        for value in ["https://relay.example", "https://relay.example:8443/relay", "https://192.0.2.1/relay",
                      "https://[2001:db8::1]:8443/relay", "https://Relay.Example/relay"]:
            problems = swift_values.validate({**EXAMPLE, "APP_CONFIG_OHTTP_RELAY_URL_MAINNET": value,
                                              "APP_CONFIG_OHTTP_RELAY_URLS_MAINNET": value})
            self.assertEqual(problems, [], value)

    def test_relay_lists_follow_the_client_rules(self):
        name = "APP_CONFIG_OHTTP_RELAY_URLS_MAINNET"
        first = EXAMPLE["APP_CONFIG_OHTTP_RELAY_URL_MAINNET"]
        for good in [first, first + ",https://b.example/x", first + "/,https://b.example:8443/x",
                     ",".join([first] + ["https://r%d.example/relay" % i for i in range(7)])]:
            self.assertEqual(swift_values.validate({**EXAMPLE, name: good}), [], good)
        for bad in [first + ",,https://b.example/x", first + ",https://",
                    first + ",https://RELAY-MAINNET.example:443/relay/", first + ",https://b.example/a b",
                    ",".join([first] + ["https://r%d.example/relay" % i for i in range(8)])]:
            problems = swift_values.validate({**EXAMPLE, name: bad})
            self.assertEqual([p[0] for p in problems], [name], bad)
            self.assertNotIn("example", problems[0][1])

    def test_a_relay_list_starts_with_the_relay_url_and_shares_no_relay_across_networks(self):
        name = "APP_CONFIG_OHTTP_RELAY_URLS_MAINNET"
        problems = swift_values.validate({**EXAMPLE, name: "https://b.example/x,%s"
                                          % EXAMPLE["APP_CONFIG_OHTTP_RELAY_URL_MAINNET"]})
        self.assertEqual(problems, [(name, "must list RELAY_URL_MAINNET first")])
        shared = EXAMPLE["APP_CONFIG_OHTTP_RELAY_URL_TESTNET"] + ",https://relay-b-mainnet.example/gateway"
        problems = swift_values.validate({**EXAMPLE, "APP_CONFIG_OHTTP_RELAY_URLS_TESTNET": shared})
        self.assertEqual(problems, [("APP_CONFIG_OHTTP_RELAY_URLS_TESTNET", "must share no relay with RELAY_URLS_MAINNET")])

    def test_a_relay_weights_key_in_either_case_is_accepted(self):
        name = "APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_TESTNET"
        self.assertEqual(swift_values.validate({**EXAMPLE, name: EXAMPLE[name].upper()}), [])

    def test_a_relay_weights_key_differs_from_every_signing_and_weights_key(self):
        def check(name, other, rule):
            for value in (EXAMPLE[other], EXAMPLE[other].upper()):
                problems = swift_values.validate({**EXAMPLE, name: value})
                self.assertEqual(len(problems), 1, (name, other))
                self.assertEqual(problems[0][0], name)
                self.assertIn(rule, problems[0][1])
                self.assertNotIn(value.lower(), problems[0][1].lower())
        for network in ("MAINNET", "TESTNET"):
            check("APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_%s" % network, "APP_CONFIG_OHTTP_SIGNING_PUBKEY_%s" % network,
                  "must differ from SIGNING_PUBKEY_%s" % network)
        testnet = "APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_TESTNET"
        for other in ("APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_MAINNET", "APP_CONFIG_OHTTP_SIGNING_PUBKEY_MAINNET"):
            check(testnet, other, other)
        check("APP_CONFIG_OHTTP_SIGNING_PUBKEY_TESTNET", "APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_MAINNET",
              "APP_CONFIG_OHTTP_RELAY_WEIGHTS_PUBKEY_MAINNET")

    def test_a_testnet_value_equal_to_a_mainnet_value_is_rejected(self):
        values = {**EXAMPLE, "APP_CONFIG_OHTTP_GATEWAY_HOST_TESTNET": EXAMPLE["APP_CONFIG_OHTTP_GATEWAY_HOST_MAINNET"]}
        problems = swift_values.validate(values)
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0][0], "APP_CONFIG_OHTTP_GATEWAY_HOST_TESTNET")
        self.assertIn("APP_CONFIG_OHTTP_GATEWAY_HOST_MAINNET", problems[0][1])
        relay = EXAMPLE["APP_CONFIG_OHTTP_RELAY_URL_MAINNET"].replace("relay-mainnet", "Relay-Mainnet")
        problems = swift_values.validate({**EXAMPLE, "APP_CONFIG_OHTTP_RELAY_URL_TESTNET": relay,
                                          "APP_CONFIG_OHTTP_RELAY_URLS_TESTNET": "https://relay-testnet.example/relay"})
        self.assertEqual(problems[0][0], "APP_CONFIG_OHTTP_RELAY_URL_TESTNET")
        self.assertIn("APP_CONFIG_OHTTP_RELAY_URL_MAINNET", problems[0][1])


class IndependentRelaysRuleTest(unittest.TestCase):
    def test_the_example_list_holds_the_digests_of_the_example_relays(self):
        relays = []
        for network in ("MAINNET", "TESTNET"):
            relays += swift_values.relay_list(EXAMPLE["APP_CONFIG_OHTTP_RELAY_URLS_%s" % network])
        digests = [hashlib.sha256(url.encode("utf-8")).hexdigest() for url in relays]
        self.assertEqual(EXAMPLE[INDEPENDENT].split(","), digests)

    def test_accepts_one_to_thirty_two_digests(self):
        for value in ["a" * 64, ",".join("%064x" % i for i in range(32)), "0123456789abcdef" * 4]:
            self.assertEqual(swift_values.validate({**EXAMPLE, INDEPENDENT: value}), [], value)

    def test_rejects_malformed_lists_without_printing_them(self):
        digest = "ab" * 32
        for value in [digest.upper(), digest[:-1], digest + "0", digest + ",", "," + digest, digest + ",," + digest,
                      digest + "," + digest, digest + ", " + digest, " " + digest, digest + "\n",
                      ",".join("%064x" % i for i in range(33)), "https://relay-mainnet.example/relay"]:
            problems = swift_values.validate({**EXAMPLE, INDEPENDENT: value})
            self.assertEqual([p[0] for p in problems], [INDEPENDENT], value)
            self.assertNotIn(digest, problems[0][1])
            self.assertNotIn("example", problems[0][1])

    def test_missing_independent_relays_are_named(self):
        problems = swift_values.validate({n: v for n, v in EXAMPLE.items() if n != INDEPENDENT})
        self.assertEqual(problems, [(INDEPENDENT, "missing (a release needs all thirteen required ohttp values)")])


class PostQuantumRuleTest(unittest.TestCase):
    def test_the_post_quantum_values_are_optional(self):
        self.assertEqual(swift_values.validate({n: v for n, v in EXAMPLE.items() if n not in OPTIONAL}), [])
        self.assertEqual(swift_values.validate(without_pq("MAINNET")), [])
        self.assertEqual(swift_values.validate(without_pq("TESTNET")), [])

    def test_the_v2_group_is_all_four_values_or_none(self):
        group = ("SIGNING_PUBKEY_V2_ED25519", "SIGNING_PUBKEY_PQ", "MIN_SIGNING_GENERATION", "PQ_FLOOR")
        full = without_pq("MAINNET")
        for field in group:
            full[pq(field)] = EXAMPLE[pq(field)]
        self.assertEqual(swift_values.validate(full), [])
        self.assertEqual(swift_values.validate(dict(full, **{pq("PQ_FLOOR"): "none", pq("MIN_SIGNING_GENERATION"): "0"})), [])
        # Every proper non-empty subset of the group is refused, naming exactly the missing ones.
        for mask in range(1, 15):
            present = [field for i, field in enumerate(group) if mask & (1 << i)]
            values = without_pq("MAINNET")
            for field in present:
                values[pq(field)] = EXAMPLE[pq(field)]
            problems = swift_values.validate(values)
            self.assertEqual(sorted(name for name, _ in problems),
                             sorted(pq(field) for field in group if field not in present), present)
            for _, rule in problems:
                self.assertIn("missing", rule)

    def test_the_pq1_floor_needs_the_v2_keys(self):
        values = without_pq("TESTNET")
        values[pq("PQ_FLOOR", "TESTNET")] = "pq1"
        values[pq("MIN_SIGNING_GENERATION", "TESTNET")] = "1"
        problems = swift_values.validate(values)
        self.assertEqual(sorted(name for name, _ in problems),
                         [pq("SIGNING_PUBKEY_PQ", "TESTNET"), pq("SIGNING_PUBKEY_V2_ED25519", "TESTNET")])
        for _, rule in problems:
            self.assertEqual(rule, "missing (PQ_FLOOR_TESTNET is pq1)")

    def test_the_successor_pair_needs_the_v2_group(self):
        values = without_pq("TESTNET")
        for field in ("SIGNING_PUBKEY_V2_ED25519_NEXT", "SIGNING_PUBKEY_PQ_NEXT"):
            values[pq(field, "TESTNET")] = EXAMPLE[pq(field, "TESTNET")]
        problems = swift_values.validate(values)
        self.assertEqual(sorted(name for name, _ in problems),
                         sorted(pq(field, "TESTNET") for field in
                                ("SIGNING_PUBKEY_V2_ED25519", "SIGNING_PUBKEY_PQ", "MIN_SIGNING_GENERATION", "PQ_FLOOR")))

    def test_the_relay_weights_pq_key_needs_the_v2_group_and_its_format(self):
        group = ("SIGNING_PUBKEY_V2_ED25519", "SIGNING_PUBKEY_PQ", "MIN_SIGNING_GENERATION", "PQ_FLOOR")
        values = without_pq("TESTNET")
        values[pq("RELAY_WEIGHTS_PUBKEY_PQ", "TESTNET")] = EXAMPLE[pq("RELAY_WEIGHTS_PUBKEY_PQ", "TESTNET")]
        problems = swift_values.validate(values)
        self.assertEqual(sorted(name for name, _ in problems), sorted(pq(field, "TESTNET") for field in group))
        for _, rule in problems:
            self.assertEqual(rule, "missing (RELAY_WEIGHTS_PUBKEY_PQ_TESTNET needs the v2 group)")
        for field in group:
            values[pq(field, "TESTNET")] = EXAMPLE[pq(field, "TESTNET")]
        self.assertEqual(swift_values.validate(values), [])
        # Optional, but checked when set; absent with the v2 group set is fine.
        values[pq("RELAY_WEIGHTS_PUBKEY_PQ", "TESTNET")] = EXAMPLE[pq("RELAY_WEIGHTS_PUBKEY_PQ", "TESTNET")][:-2]
        self.assertEqual([name for name, _ in swift_values.validate(values)], [pq("RELAY_WEIGHTS_PUBKEY_PQ", "TESTNET")])
        del values[pq("RELAY_WEIGHTS_PUBKEY_PQ", "TESTNET")]
        self.assertEqual(swift_values.validate(values), [])

    def test_malformed_post_quantum_values_are_rejected_without_printing_them(self):
        ed = EXAMPLE[pq("SIGNING_PUBKEY_V2_ED25519")]
        slh = EXAMPLE[pq("SIGNING_PUBKEY_PQ")]
        mldsa = EXAMPLE[pq("RELAY_WEIGHTS_PUBKEY_PQ")]
        cases = {
            "SIGNING_PUBKEY_V2_ED25519": [ed.split(":", 2)[2], "ed25519::" + ed.split(":", 2)[2], ed.upper(),
                                          ed.replace("ed25519:", "Ed25519:"), ed.replace(":1:", ":01:"),
                                          ed.replace(":1:", ":18446744073709551616:"), ed + "00", ed[:-2],
                                          slh, "ed25519:1:" + "01" + "00" * 31, "ed25519:1:" + "g" * 64],
            "SIGNING_PUBKEY_PQ": [ed, slh[:-2], slh + "00", slh.replace("slh-dsa-sha2-256s", "slh-dsa-sha2-256f"),
                                  slh.replace("slh-dsa-sha2-256s:1", "slh-dsa-sha2-256s:x")],
            "RELAY_WEIGHTS_PUBKEY_PQ": [mldsa[:-2], mldsa + "00", mldsa.replace("ml-dsa-87", "ml-dsa-65"), slh,
                                        mldsa.replace(":1:", ":0:")],
            "MIN_SIGNING_GENERATION": ["-1", "01", "1.0", " 1", "x", "18446744073709551616"],
            "PQ_FLOOR": ["PQ1", "pq2", "None", "0"],
        }
        for field, bads in cases.items():
            for bad in bads:
                values = dict(EXAMPLE, **{pq(field): bad})
                problems = swift_values.validate(values)
                self.assertTrue(problems, (field, bad))
                self.assertEqual(problems[0][0], pq(field), (field, bad))
                if len(bad) >= 8:  # shorter ones can occur in a rule's own words
                    for _, rule in problems:
                        self.assertNotIn(bad, rule)

    def test_the_relay_weights_pq_key_has_a_generation_from_1(self):
        name = pq("RELAY_WEIGHTS_PUBKEY_PQ")
        problems = swift_values.validate(dict(EXAMPLE, **{name: EXAMPLE[name].replace(":1:", ":0:")}))
        self.assertEqual(problems, [(name, "must have a generation of 1 or more")])
        self.assertEqual(swift_values.validate(dict(EXAMPLE, **{name: EXAMPLE[name].replace(":1:", ":2:")})), [])
        # The signing pairs may be of generation 0 (the minimum is then 0 too).
        values = dict(EXAMPLE, **{pq("MIN_SIGNING_GENERATION"): "0"})
        for field in ("SIGNING_PUBKEY_V2_ED25519", "SIGNING_PUBKEY_PQ"):
            values[pq(field)] = values[pq(field)].replace(":1:", ":0:")
        self.assertEqual(swift_values.validate(values), [])

    def test_the_largest_generation_is_accepted(self):
        values = dict(EXAMPLE)
        for field in ("SIGNING_PUBKEY_V2_ED25519_NEXT", "SIGNING_PUBKEY_PQ_NEXT"):
            values[pq(field)] = values[pq(field)].replace(":2:", ":18446744073709551615:")
        self.assertEqual(swift_values.validate(values), [])

    def test_a_pair_has_one_generation(self):
        values = dict(EXAMPLE, **{pq("SIGNING_PUBKEY_PQ"): EXAMPLE[pq("SIGNING_PUBKEY_PQ")].replace(":1:", ":3:")})
        self.assertIn((pq("SIGNING_PUBKEY_PQ"), "must have the generation of SIGNING_PUBKEY_V2_ED25519_MAINNET"),
                      swift_values.validate(values))
        values = dict(EXAMPLE, **{pq("SIGNING_PUBKEY_PQ_NEXT"): EXAMPLE[pq("SIGNING_PUBKEY_PQ_NEXT")].replace(":2:", ":3:")})
        self.assertIn((pq("SIGNING_PUBKEY_PQ_NEXT"), "must have the generation of SIGNING_PUBKEY_V2_ED25519_NEXT_MAINNET"),
                      swift_values.validate(values))

    def test_the_successor_pair_is_both_keys_or_neither(self):
        for present, absent in (("SIGNING_PUBKEY_V2_ED25519_NEXT", "SIGNING_PUBKEY_PQ_NEXT"),
                                ("SIGNING_PUBKEY_PQ_NEXT", "SIGNING_PUBKEY_V2_ED25519_NEXT")):
            values = {n: v for n, v in EXAMPLE.items() if n != pq(absent)}
            problems = swift_values.validate(values)
            self.assertEqual([name for name, _ in problems], [pq(absent)], present)
        values = {n: v for n, v in EXAMPLE.items()
                  if n not in (pq("SIGNING_PUBKEY_V2_ED25519_NEXT"), pq("SIGNING_PUBKEY_PQ_NEXT"))}
        self.assertEqual(swift_values.validate(values), [])

    def test_the_successor_pair_has_another_generation(self):
        values = dict(EXAMPLE)
        for field in ("SIGNING_PUBKEY_V2_ED25519_NEXT", "SIGNING_PUBKEY_PQ_NEXT"):
            values[pq(field)] = values[pq(field)].replace(":2:", ":1:")
        self.assertEqual(swift_values.validate(values),
                         [(pq("SIGNING_PUBKEY_V2_ED25519_NEXT"), "must have another generation than the current pair")])

    def test_the_minimum_generation_does_not_exceed_the_current_pair(self):
        self.assertEqual(swift_values.validate(dict(EXAMPLE, **{pq("MIN_SIGNING_GENERATION"): "1"})), [])
        self.assertEqual(swift_values.validate(dict(EXAMPLE, **{pq("MIN_SIGNING_GENERATION"): "2"})),
                         [(pq("MIN_SIGNING_GENERATION"), "must not exceed the generation of the current pair")])

    def test_both_networks_may_share_a_generation_and_a_floor_but_no_key(self):
        values = dict(EXAMPLE)
        self.assertEqual(values[pq("PQ_FLOOR")], values[pq("PQ_FLOOR", "TESTNET")])
        self.assertEqual(values[pq("MIN_SIGNING_GENERATION")], values[pq("MIN_SIGNING_GENERATION", "TESTNET")])
        self.assertEqual(swift_values.validate(values), [])
        mainnet_key = EXAMPLE[pq("SIGNING_PUBKEY_V2_ED25519")].rsplit(":", 1)[1]
        for field, value in (("SIGNING_PUBKEY_V2_ED25519", "ed25519:1:" + mainnet_key),
                             ("SIGNING_PUBKEY_V2_ED25519_NEXT", "ed25519:2:" + mainnet_key),
                             ("SIGNING_PUBKEY_PQ", EXAMPLE[pq("SIGNING_PUBKEY_PQ")]),
                             ("RELAY_WEIGHTS_PUBKEY_PQ", EXAMPLE[pq("RELAY_WEIGHTS_PUBKEY_PQ")])):
            problems = swift_values.validate(dict(EXAMPLE, **{pq(field, "TESTNET"): value}))
            self.assertIn(pq(field, "TESTNET"), [name for name, _ in problems], field)
            self.assertTrue(any("must differ from every mainnet value" in rule for _, rule in problems), field)

    def test_a_signing_key_may_return_as_the_version_2_ed25519_key(self):
        values = dict(EXAMPLE, **{pq("SIGNING_PUBKEY_V2_ED25519"): "ed25519:1:" + EXAMPLE[pq("SIGNING_PUBKEY")]})
        self.assertEqual(swift_values.validate(values), [])


class NearRuleTest(unittest.TestCase):
    def test_accepts_implicit_and_named_accounts(self):
        for value in ["d7" * 32, "a" * 64, "fee-recipient.example", "zodl.near", "a_b-c.d", "ab"]:
            self.assertEqual(swift_values.validate_near({NEAR: value}), [], value)

    def test_rejects_malformed_accounts_without_printing_them(self):
        for value in ["a", "A" * 64, "x" * 65, "fee..example", "-fee.example", "fee-.example", "fee.example.",
                      "fee example", "fee-recipient.example\n", " fee-recipient.example"]:
            problems = swift_values.validate_near({NEAR: value})
            self.assertEqual(len(problems), 1, value)
            self.assertEqual(problems[0][0], NEAR)
            if len(value.strip()) >= 4:
                self.assertNotIn(value.strip(), problems[0][1])

    def test_missing_near_is_named(self):
        problems = swift_values.validate_near({})
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0][0], NEAR)
        self.assertIn("missing", problems[0][1])
        problems = swift_values.validate_release({n: v for n, v in EXAMPLE.items() if n != NEAR})
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0][0], NEAR)
        self.assertIn("missing", problems[0][1])


def parse_arrays(source):
    arrays = []
    for line in source.splitlines():
        if "0x" not in line:
            continue
        inside = line[line.index("[0x") + 1:line.rindex("]")]
        arrays.append([int(part.strip(), 16) for part in inside.split(",")])
    return arrays


class EncodeTest(unittest.TestCase):
    def test_encode_round_trips_all_twenty_eight_in_order(self):
        source = swift_values.encode(EXAMPLE)
        arrays = parse_arrays(source)
        key, rest = arrays[0], arrays[1:]
        self.assertEqual(len(rest), 28)
        decoded = [bytes(b ^ key[i % len(key)] for i, b in enumerate(array)).decode("utf-8") for array in rest]
        self.assertEqual(decoded, [EXAMPLE[name] for name in ALL_NAMES])
        for value in EXAMPLE.values():
            if len(value) >= 8:  # not a generation or a floor
                self.assertNotIn(value, source)

    def test_key_is_the_digest_of_the_domain_and_the_values(self):
        source = swift_values.encode(EXAMPLE)
        key_line = next(line for line in source.splitlines() if "static let key" in line)
        expected = hashlib.sha256(swift_values.KEY_DOMAIN + "\0".join(EXAMPLE[name] for name in ALL_NAMES).encode()).digest()
        self.assertEqual(bytes(parse_arrays(key_line)[0]), expected)

    def test_output_is_stable(self):
        self.assertEqual(swift_values.encode(EXAMPLE), swift_values.encode(dict(EXAMPLE)))

    def test_form_without_values(self):
        self.assertEqual(swift_values.encode(None), "\n".join([
            "// Generated by scripts/swift_values.py. Never edit it, and never commit a version that holds values.",
            "enum EncodedValues {",
            "    static let key: [UInt8] = []",
            "    static let mainnet: [[UInt8]]? = nil",
            "    static let testnet: [[UInt8]]? = nil",
            "    static let ohttpShared: [[UInt8]]? = nil",
            "    static let near: [[UInt8]]? = nil",
            "    static let mainnetPostQuantumEnabled: Bool = false",
            "    static let testnetPostQuantumEnabled: Bool = false",
            "}",
        ]) + "\n")

    def test_without_switches_the_post_quantum_path_is_off(self):
        source = swift_values.encode(EXAMPLE)
        self.assertIn("    static let mainnetPostQuantumEnabled: Bool = false\n", source)
        self.assertIn("    static let testnetPostQuantumEnabled: Bool = false\n", source)

    def test_a_switch_is_on_only_with_the_v2_group_of_its_network(self):
        source = swift_values.encode(EXAMPLE, ON)
        self.assertIn("    static let mainnetPostQuantumEnabled: Bool = true\n", source)
        self.assertIn("    static let testnetPostQuantumEnabled: Bool = true\n", source)
        source = swift_values.encode({n: without_pq("TESTNET").get(n, "") for n in ALL_NAMES}, ON)
        self.assertIn("    static let mainnetPostQuantumEnabled: Bool = true\n", source)
        self.assertIn("    static let testnetPostQuantumEnabled: Bool = false\n", source)
        source = swift_values.encode(EXAMPLE, {"MAINNET": False, "TESTNET": True})
        self.assertIn("    static let mainnetPostQuantumEnabled: Bool = false\n", source)
        self.assertIn("    static let testnetPostQuantumEnabled: Bool = true\n", source)

    def test_the_switches_do_not_change_the_key_or_the_values(self):
        self.assertEqual(parse_arrays(swift_values.encode(EXAMPLE)), parse_arrays(swift_values.encode(EXAMPLE, ON)))


class FlagsTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "flags.json")

    def load(self, text):
        with open(self.path, "w") as handle:
            handle.write(text)
        return swift_values.load_flags(self.path)

    def test_the_committed_switches_are_valid(self):
        self.assertIsNone(FLAGS_PROBLEM)
        self.assertEqual(set(FLAGS), set(swift_values.NETWORKS))

    def test_a_missing_file_or_key_is_off(self):
        self.assertEqual(swift_values.load_flags(self.path + ".absent"), ({"MAINNET": False, "TESTNET": False}, None))
        self.assertEqual(self.load("{}"), ({"MAINNET": False, "TESTNET": False}, None))
        self.assertEqual(self.load('{"ohttp": {"PQ_ENABLED_TESTNET": true}}'),
                         ({"MAINNET": False, "TESTNET": True}, None))

    def test_anything_but_a_boolean_is_a_problem_and_all_off(self):
        for text in ('{"ohttp": {"PQ_ENABLED_MAINNET": "true"}}', '{"ohttp": {"PQ_ENABLED_MAINNET": 1}}',
                     '{"ohttp": {"PQ_ENABLED_MAINNET": null}}', '{"ohttp": {"PQ_ENABLED": true}}',
                     '{"ohttp": []}', "[]", "{"):
            flags, problem = self.load(text)
            self.assertEqual(flags, {"MAINNET": False, "TESTNET": False}, text)
            self.assertIsNotNone(problem, text)

    def test_an_unknown_key_or_network_is_a_problem_and_all_off(self):
        for text in ('{"OHTTP": {"PQ_ENABLED_MAINNET": true}}', '{"ohttp": {"PQ_ENABLED_MAINNET": true}, "ohtp": {}}',
                     '{"_comments": "x", "ohttp": {"PQ_ENABLED_MAINNET": true}}',
                     '{"ohttp": {"PQ_ENABLED_MAINNET": true, "PQ_ENABLED_DEVNET": true}}',
                     '{"ohttp": {"PQ_ENABLED_mainnet": true}}'):
            flags, problem = self.load(text)
            self.assertEqual(flags, {"MAINNET": False, "TESTNET": False}, text)
            self.assertIsNotNone(problem, text)

    def test_the_comment_is_the_only_other_top_level_key(self):
        self.assertEqual(self.load('{"_comment": "x", "ohttp": {"PQ_ENABLED_MAINNET": true}}'),
                         ({"MAINNET": True, "TESTNET": False}, None))
        self.assertEqual(self.load('{"_comment": "x"}'), ({"MAINNET": False, "TESTNET": False}, None))

    def test_post_quantum_enabled_needs_the_switch_and_the_v2_group(self):
        self.assertEqual(swift_values.post_quantum_enabled(ON, EXAMPLE), ON)
        self.assertEqual(swift_values.post_quantum_enabled(None, EXAMPLE), {"MAINNET": False, "TESTNET": False})
        self.assertEqual(swift_values.post_quantum_enabled(ON, without_pq("MAINNET")),
                         {"MAINNET": False, "TESTNET": True})
        partial = {n: v for n, v in EXAMPLE.items() if n != pq("PQ_FLOOR")}
        self.assertEqual(swift_values.post_quantum_enabled(ON, partial), {"MAINNET": False, "TESTNET": True})


class FlagsCommandTest(unittest.TestCase):
    """generate, optional-summary and flags-env on a copy of the tree with its own config/flags.json."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = self.folder.name
        os.makedirs(os.path.join(root, "scripts"))
        os.makedirs(os.path.join(root, "config"))
        shutil.copy(SCRIPT, os.path.join(root, "scripts", "swift_values.py"))
        self.script = os.path.join(root, "scripts", "swift_values.py")
        self.flags = os.path.join(root, "config", "flags.json")
        self.output = os.path.join(root, "out", "EncodedValues.generated.swift")

    def run_script(self, args, env=None, flags=None):
        if flags is not None:
            with open(self.flags, "w") as handle:
                handle.write(flags)
        return subprocess.run([sys.executable, "-B", self.script, *args], env={"PATH": os.environ["PATH"], **(env or {})},
                              capture_output=True, text=True)

    def test_a_misspelled_group_fails_every_command(self):
        for args, env in ((["generate", "--mode", "example", "--output", self.output], None),
                          (["generate", "--mode", "release", "--output", self.output], EXAMPLE),
                          (["optional-summary"], EXAMPLE), (["flags-env"], None)):
            result = self.run_script(args, env, '{"OHTTP": {"PQ_ENABLED_MAINNET": true}}')
            self.assertNotEqual(result.returncode, 0, args)
            self.assertIn("unknown top-level key OHTTP", result.stderr, args)
        self.assertFalse(os.path.exists(self.output))

    def test_an_unknown_network_fails_generate(self):
        result = self.run_script(["generate", "--mode", "example", "--output", self.output], None,
                                 '{"ohttp": {"PQ_ENABLED_DEVNET": true}}')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PQ_ENABLED_DEVNET", result.stderr)
        self.assertFalse(os.path.exists(self.output))

    def test_flags_env_prints_the_switches_as_written(self):
        result = self.run_script(["flags-env"], None, '{"ohttp": {"PQ_ENABLED_TESTNET": true}}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "export VERIFY_PQ_ENABLED_MAINNET=false\nexport VERIFY_PQ_ENABLED_TESTNET=true\n")

    def test_flags_env_without_the_file_is_off(self):
        result = self.run_script(["flags-env"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "export VERIFY_PQ_ENABLED_MAINNET=false\nexport VERIFY_PQ_ENABLED_TESTNET=false\n")


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.output = os.path.join(self.folder.name, "out", "EncodedValues.generated.swift")

    def test_release_mode_writes_both_networks(self):
        result = run(["generate", "--mode", "release", "--output", self.output], EXAMPLE)
        self.assertEqual(result.returncode, 0)
        with open(self.output, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), swift_values.encode(EXAMPLE, FLAGS))
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_release_mode_with_a_missing_value_writes_nothing_and_names_it(self):
        env = {n: v for n, v in EXAMPLE.items() if n != "APP_CONFIG_OHTTP_RELAY_URL_TESTNET"}
        result = run(["generate", "--mode", "release", "--output", self.output], env)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(os.path.exists(self.output))
        self.assertIn("error: APP_CONFIG_OHTTP_RELAY_URL_TESTNET: missing", result.stderr)
        for value in EXAMPLE.values():
            self.assertNotIn(value, result.stdout + result.stderr)

    def test_release_mode_with_a_missing_near_value_writes_nothing_and_names_it(self):
        env = {n: v for n, v in EXAMPLE.items() if n != NEAR}
        result = run(["generate", "--mode", "release", "--output", self.output], env)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(os.path.exists(self.output))
        self.assertIn("error: APP_CONFIG_NEAR_FEE_RECIPIENT: missing", result.stderr)
        for value in EXAMPLE.values():
            self.assertNotIn(value, result.stdout + result.stderr)

    def test_release_mode_with_an_invalid_value_never_prints_it(self):
        env = {**EXAMPLE, "APP_CONFIG_OHTTP_GATEWAY_HOST_MAINNET": "Secret-Host.example"}
        result = run(["generate", "--mode", "release", "--output", self.output], env)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(os.path.exists(self.output))
        self.assertIn("error: APP_CONFIG_OHTTP_GATEWAY_HOST_MAINNET: must be lower-case", result.stderr)
        self.assertNotIn("Secret-Host", result.stdout)
        self.assertNotIn("Secret-Host", result.stderr)

    def test_example_and_none_modes_ignore_the_environment(self):
        env = {"APP_CONFIG_OHTTP_GATEWAY_HOST_MAINNET": "other.example"}
        result = run(["generate", "--mode", "example", "--output", self.output], env)
        self.assertEqual(result.returncode, 0)
        with open(self.output, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), swift_values.encode(EXAMPLE, FLAGS))
        result = run(["generate", "--mode", "none", "--output", self.output], env)
        self.assertEqual(result.returncode, 0)
        with open(self.output, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), swift_values.encode(None))

    def test_release_mode_encodes_absent_optional_values_empty(self):
        env = {n: v for n, v in EXAMPLE.items() if n not in OPTIONAL}
        result = run(["generate", "--mode", "release", "--output", self.output], env)
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(self.output, encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(text, swift_values.encode({n: env.get(n, "") for n in ALL_NAMES}, FLAGS))
        self.assertIn("    static let mainnetPostQuantumEnabled: Bool = false\n", text)
        self.assertIn("    static let testnetPostQuantumEnabled: Bool = false\n", text)
        self.assertEqual(sum(line == "        []," for line in text.splitlines()), len(OPTIONAL))

    def test_optional_summary_names_the_groups_per_network(self):
        env = dict(without_pq("TESTNET"))
        for field in ("SIGNING_PUBKEY_V2_ED25519_NEXT", "SIGNING_PUBKEY_PQ_NEXT", "RELAY_WEIGHTS_PUBKEY_PQ"):
            del env[pq(field)]
        for field in ("SIGNING_PUBKEY_V2_ED25519", "SIGNING_PUBKEY_PQ", "MIN_SIGNING_GENERATION", "PQ_FLOOR",
                      "RELAY_WEIGHTS_PUBKEY_PQ"):
            env[pq(field, "TESTNET")] = EXAMPLE[pq(field, "TESTNET")]
        result = run(["optional-summary"], env)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual([line.split(" (", 1)[0] for line in lines], [
            "MAINNET v2 signing group: present",
            "MAINNET successor pair: absent",
            "MAINNET ML-DSA-87 relay weights key: absent",
            "TESTNET v2 signing group: present",
            "TESTNET successor pair: absent",
            "TESTNET ML-DSA-87 relay weights key: present",
            "MAINNET post-quantum path: %s" % ("on" if FLAGS["MAINNET"] else "off"),
            "TESTNET post-quantum path: %s" % ("on" if FLAGS["TESTNET"] else "off"),
        ])
        self.assertIn("(SIGNING_PUBKEY_V2_ED25519_MAINNET, SIGNING_PUBKEY_PQ_MAINNET, MIN_SIGNING_GENERATION_MAINNET, "
                      "PQ_FLOOR_MAINNET)", lines[0])
        self.assertEqual(result.stderr, "")
        for name, value in env.items():
            if len(value) >= 4:
                self.assertNotIn(value, result.stdout, name)

    def test_optional_summary_fails_on_a_partial_group_without_printing_values(self):
        env = {n: v for n, v in EXAMPLE.items() if n != pq("PQ_FLOOR", "TESTNET")}
        result = run(["optional-summary"], env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("TESTNET v2 signing group: partial", result.stdout)
        self.assertIn("error: %s: missing (the v2 group is all four values or none)" % pq("PQ_FLOOR", "TESTNET"),
                      result.stderr)
        for value in EXAMPLE.values():
            if len(value) >= 4:
                self.assertNotIn(value, result.stdout + result.stderr)

    def test_optional_summary_fails_on_a_missing_required_value(self):
        env = {n: v for n, v in EXAMPLE.items() if n != "APP_CONFIG_OHTTP_RELAY_URL_TESTNET"}
        result = run(["optional-summary"], env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("error: APP_CONFIG_OHTTP_RELAY_URL_TESTNET: missing", result.stderr)

    def test_optional_summary_with_every_optional_value_absent(self):
        env = {n: v for n, v in EXAMPLE.items() if n not in OPTIONAL}
        result = run(["optional-summary"], env)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertTrue(all(": absent (" in line for line in lines[:-2]))
        self.assertTrue(all(" post-quantum path: off (" in line for line in lines[-2:]))

    def test_example_env_prints_the_twenty_eight_exports(self):
        result = run(["example-env"], {})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.splitlines(), ["export %s='%s'" % (name, EXAMPLE[name]) for name in ALL_NAMES])


if __name__ == "__main__":
    unittest.main()
