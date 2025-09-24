#!/usr/bin/env python3
"""
Tests for Bismuth address generation and validation.
"""

import unittest
import os
import sys

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bismuthclient_ecdsa.bismuth_address import BismuthAddress, generate_new_address


class TestAddressGeneration(unittest.TestCase):
    """Test cases for Bismuth address generation and validation."""

    def test_keypair_generation(self):
        """Test ECDSA keypair generation."""
        private_key, public_key, address = BismuthAddress.generate_keypair()

        # Test private key format
        self.assertIsInstance(private_key, str)
        self.assertEqual(len(private_key), 64)  # 32 bytes = 64 hex chars
        self.assertTrue(all(c in '0123456789abcdef' for c in private_key.lower()))

        # Test public key format
        self.assertIsInstance(public_key, str)
        self.assertIn(len(public_key), [66, 130])  # Compressed or uncompressed
        self.assertTrue(all(c in '0123456789abcdef' for c in public_key.lower()))

        # Test address format
        self.assertIsInstance(address, str)
        self.assertTrue(address.startswith('Bis1'))
        self.assertGreaterEqual(len(address), 25)

    def test_private_key_to_public_key(self):
        """Test private key to public key conversion."""
        private_key, expected_public_key, _ = BismuthAddress.generate_keypair()
        derived_public_key = BismuthAddress.private_key_to_public_key(private_key)

        self.assertEqual(derived_public_key, expected_public_key)

    def test_private_key_to_address(self):
        """Test private key to address conversion."""
        private_key, _, expected_address = BismuthAddress.generate_keypair()
        derived_address = BismuthAddress.private_key_to_bis1(private_key)

        self.assertEqual(derived_address, expected_address)

    def test_public_key_to_address(self):
        """Test public key to address conversion."""
        _, public_key, expected_address = BismuthAddress.generate_keypair()
        derived_address = BismuthAddress.public_key_to_bis1(public_key)

        self.assertEqual(derived_address, expected_address)

    def test_address_validation(self):
        """Test Bis1 address validation."""
        # Generate a valid address
        _, _, valid_address = BismuthAddress.generate_keypair()

        # Test valid address
        self.assertTrue(BismuthAddress.validate_bis1_address(valid_address))
        self.assertTrue(BismuthAddress.is_bis1_address(valid_address))

        # Test invalid addresses
        invalid_addresses = [
            "",
            "invalid",
            "Bis1",  # Too short
            "NotBis1Address",  # Wrong prefix
            "Bis1" + "0" * 100,  # Too long with wrong checksum
        ]

        for invalid_addr in invalid_addresses:
            self.assertFalse(BismuthAddress.validate_bis1_address(invalid_addr))
            self.assertFalse(BismuthAddress.is_bis1_address(invalid_addr))

    def test_address_type_detection(self):
        """Test address type detection."""
        # Generate ECDSA address
        _, _, ecdsa_address = BismuthAddress.generate_keypair()
        self.assertEqual(BismuthAddress.get_address_type(ecdsa_address), 'bis1')

        # Test legacy address format (mock)
        legacy_address = "f6c0363ca1c5aa28cc584252e65a63998493ff0a5ec1bb16beda9bac"
        self.assertEqual(BismuthAddress.get_address_type(legacy_address), 'legacy')

        # Test invalid address
        invalid_address = "invalid_address"
        self.assertEqual(BismuthAddress.get_address_type(invalid_address), 'invalid')

    def test_legacy_address_detection(self):
        """Test legacy RSA address detection."""
        # Test known legacy format
        legacy_addresses = [
            "f6c0363ca1c5aa28cc584252e65a63998493ff0a5ec1bb16beda9bac",
            "49ca873779b36c4a503562ebf5697fca331685d79fd3deef64a46888",
        ]

        for legacy_addr in legacy_addresses:
            self.assertTrue(BismuthAddress.is_legacy_address(legacy_addr))
            self.assertFalse(BismuthAddress.is_bis1_address(legacy_addr))

        # Test Bis1 address is not legacy
        _, _, bis1_address = BismuthAddress.generate_keypair()
        self.assertFalse(BismuthAddress.is_legacy_address(bis1_address))

    def test_convenience_function(self):
        """Test generate_new_address convenience function."""
        addr_data = generate_new_address()

        # Test structure
        expected_keys = ['type', 'curve', 'private_key', 'public_key', 'address', 'compressed', 'network']
        for key in expected_keys:
            self.assertIn(key, addr_data)

        # Test values
        self.assertEqual(addr_data['type'], 'ECDSA')
        self.assertEqual(addr_data['curve'], 'secp256k1')
        self.assertTrue(addr_data['compressed'])
        self.assertEqual(addr_data['network'], 'mainnet')

        # Test consistency
        self.assertTrue(BismuthAddress.is_bis1_address(addr_data['address']))
        derived_address = BismuthAddress.private_key_to_bis1(addr_data['private_key'])
        self.assertEqual(derived_address, addr_data['address'])

    def test_deterministic_generation(self):
        """Test that same private key produces same public key and address."""
        # Generate first keypair
        private_key1, public_key1, address1 = BismuthAddress.generate_keypair()

        # Derive from the private key
        public_key2 = BismuthAddress.private_key_to_public_key(private_key1)
        address2 = BismuthAddress.private_key_to_bis1(private_key1)

        # Should be identical
        self.assertEqual(public_key1, public_key2)
        self.assertEqual(address1, address2)

    def test_multiple_generations(self):
        """Test that multiple generations produce different results."""
        addresses = set()
        private_keys = set()

        for _ in range(10):
            private_key, _, address = BismuthAddress.generate_keypair()
            addresses.add(address)
            private_keys.add(private_key)

        # All should be unique
        self.assertEqual(len(addresses), 10)
        self.assertEqual(len(private_keys), 10)

    def test_network_prefix(self):
        """Test different network prefixes."""
        _, public_key, _ = BismuthAddress.generate_keypair()

        # Test mainnet prefix (default)
        mainnet_address = BismuthAddress.public_key_to_bis1(public_key)
        self.assertTrue(mainnet_address.startswith('Bis1'))

        # Test testnet prefix
        testnet_address = BismuthAddress.public_key_to_bis1(public_key, BismuthAddress.TESTNET_PREFIX)
        self.assertNotEqual(mainnet_address, testnet_address)
        self.assertFalse(testnet_address.startswith('Bis1'))  # Different prefix


if __name__ == '__main__':
    unittest.main()