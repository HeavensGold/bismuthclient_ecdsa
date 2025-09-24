#!/usr/bin/env python3
"""
Tests for ECDSA signature operations.
"""

import unittest
import time
import os
import sys

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bismuthclient_ecdsa.bismuth_ecdsa_crypto import BismuthECDSACrypto
from bismuthclient_ecdsa.bismuth_address import BismuthAddress


class TestSignatureOperations(unittest.TestCase):
    """Test cases for ECDSA signature operations."""

    def setUp(self):
        """Set up test fixtures."""
        self.private_key, self.public_key, self.address = BismuthECDSACrypto.generate_keypair()
        self.test_message = "Hello Bismuth ECDSA!"

    def test_keypair_generation(self):
        """Test ECDSA keypair generation through crypto module."""
        private_key, public_key, address = BismuthECDSACrypto.generate_keypair()

        self.assertIsInstance(private_key, str)
        self.assertIsInstance(public_key, str)
        self.assertIsInstance(address, str)
        self.assertTrue(BismuthAddress.is_bis1_address(address))

    def test_private_key_to_signer(self):
        """Test signer creation from private key."""
        signer = BismuthECDSACrypto.private_key_to_signer(self.private_key)
        self.assertIsNotNone(signer)

        # Test that signer has the expected attributes
        self.assertEqual(signer.private_key, self.private_key)
        self.assertEqual(signer.public_key, self.public_key)

    def test_transaction_formatting(self):
        """Test transaction formatting for signing."""
        timestamp = time.time()
        recipient = "Bis1TestRecipientAddress123456789"
        amount = 1.5
        operation = "test"
        openfield = "test data"

        # Test format_transaction
        tx_tuple = BismuthECDSACrypto.format_transaction(
            timestamp, self.address, recipient, amount, operation, openfield
        )

        self.assertIsInstance(tx_tuple, tuple)
        self.assertEqual(len(tx_tuple), 6)

        # Verify timestamp formatting (2 decimal places)
        self.assertEqual(tx_tuple[0], f'{timestamp:.2f}')
        self.assertEqual(tx_tuple[1], self.address)
        self.assertEqual(tx_tuple[2], recipient)
        # Verify amount formatting (8 decimal places)
        self.assertEqual(tx_tuple[3], f'{amount:.8f}')
        self.assertEqual(tx_tuple[4], operation)
        self.assertEqual(tx_tuple[5], openfield)

        # Test stringify_transaction
        tx_bytes = BismuthECDSACrypto.stringify_transaction(
            timestamp, self.address, recipient, amount, operation, openfield
        )

        self.assertIsInstance(tx_bytes, bytes)
        self.assertEqual(tx_bytes, str(tx_tuple).encode('utf-8'))

    def test_transaction_signing(self):
        """Test transaction signing."""
        timestamp = time.time()
        recipient = "Bis1TestRecipientAddress123456789"
        amount = 1.5
        operation = "test"
        openfield = "test data"

        signature = BismuthECDSACrypto.sign_transaction(
            timestamp, self.address, recipient, amount, operation, openfield, self.private_key
        )

        self.assertIsInstance(signature, str)
        self.assertGreater(len(signature), 0)

        # Test that signature is consistent
        signature2 = BismuthECDSACrypto.sign_transaction(
            timestamp, self.address, recipient, amount, operation, openfield, self.private_key
        )
        self.assertEqual(signature, signature2)

    def test_message_signing(self):
        """Test message signing."""
        signature = BismuthECDSACrypto.sign_message(self.test_message, self.private_key)

        self.assertIsInstance(signature, str)
        self.assertGreater(len(signature), 0)

        # Test consistency
        signature2 = BismuthECDSACrypto.sign_message(self.test_message, self.private_key)
        self.assertEqual(signature, signature2)

    def test_key_validation(self):
        """Test key validation functions."""
        # Test valid private key
        self.assertTrue(BismuthECDSACrypto.validate_private_key(self.private_key))

        # Test valid public key
        self.assertTrue(BismuthECDSACrypto.validate_public_key(self.public_key))

        # Test invalid private keys
        invalid_private_keys = [
            "",
            "invalid",
            "0" * 63,  # Too short
            "0" * 65,  # Too long
            "g" * 64,  # Invalid hex
            None,
            123,
        ]

        for invalid_key in invalid_private_keys:
            self.assertFalse(BismuthECDSACrypto.validate_private_key(invalid_key))

        # Test invalid public keys
        invalid_public_keys = [
            "",
            "invalid",
            "0" * 65,  # Wrong length
            "g" * 66,  # Invalid hex
            None,
            123,
        ]

        for invalid_key in invalid_public_keys:
            self.assertFalse(BismuthECDSACrypto.validate_public_key(invalid_key))

    def test_create_key_dict(self):
        """Test key dictionary creation."""
        label = "Test Key"
        timestamp = time.time()

        key_dict = BismuthECDSACrypto.create_key_dict(
            self.private_key, label=label, timestamp=timestamp
        )

        # Test structure
        expected_keys = ['type', 'curve', 'private_key', 'public_key', 'address',
                        'label', 'timestamp', 'compressed', 'encrypted', 'network']
        for key in expected_keys:
            self.assertIn(key, key_dict)

        # Test values
        self.assertEqual(key_dict['type'], 'ECDSA')
        self.assertEqual(key_dict['curve'], 'secp256k1')
        self.assertEqual(key_dict['private_key'], self.private_key)
        self.assertEqual(key_dict['public_key'], self.public_key)
        self.assertEqual(key_dict['address'], self.address)
        self.assertEqual(key_dict['label'], label)
        self.assertEqual(key_dict['timestamp'], int(timestamp))
        self.assertTrue(key_dict['compressed'])
        self.assertFalse(key_dict['encrypted'])
        self.assertEqual(key_dict['network'], 'mainnet')

    def test_backward_compatibility_functions(self):
        """Test backward compatibility functions."""
        # Test ecdsa_pk_to_signer
        from bismuthclient_ecdsa.bismuth_ecdsa_crypto import ecdsa_pk_to_signer
        signer = ecdsa_pk_to_signer(self.private_key)
        self.assertIsNotNone(signer)
        self.assertEqual(signer.private_key, self.private_key)

        # Test sign_with_ecdsa_key
        from bismuthclient_ecdsa.bismuth_ecdsa_crypto import sign_with_ecdsa_key

        timestamp = time.time()
        recipient = "Bis1TestRecipientAddress123456789"
        amount = 1.5
        operation = "test"
        openfield = "test data"

        signature = sign_with_ecdsa_key(
            timestamp, self.address, recipient, amount, operation, openfield, self.private_key
        )

        self.assertIsInstance(signature, str)
        self.assertGreater(len(signature), 0)

    def test_different_transactions_different_signatures(self):
        """Test that different transactions produce different signatures."""
        timestamp = time.time()
        recipient = "Bis1TestRecipientAddress123456789"
        operation = "test"
        openfield = "test data"

        # Sign transaction with amount 1.0
        signature1 = BismuthECDSACrypto.sign_transaction(
            timestamp, self.address, recipient, 1.0, operation, openfield, self.private_key
        )

        # Sign transaction with amount 2.0
        signature2 = BismuthECDSACrypto.sign_transaction(
            timestamp, self.address, recipient, 2.0, operation, openfield, self.private_key
        )

        # Signatures should be different
        self.assertNotEqual(signature1, signature2)

    def test_same_message_different_keys_different_signatures(self):
        """Test that same message with different keys produces different signatures."""
        # Generate second keypair
        private_key2, _, _ = BismuthECDSACrypto.generate_keypair()

        # Sign same message with both keys
        signature1 = BismuthECDSACrypto.sign_message(self.test_message, self.private_key)
        signature2 = BismuthECDSACrypto.sign_message(self.test_message, private_key2)

        # Signatures should be different
        self.assertNotEqual(signature1, signature2)

    def test_edge_cases(self):
        """Test edge cases and error handling."""
        # Test with very small amount
        signature = BismuthECDSACrypto.sign_transaction(
            time.time(), self.address, "Bis1TestRecipient", 0.00000001,
            "", "", self.private_key
        )
        self.assertIsInstance(signature, str)

        # Test with empty strings
        signature = BismuthECDSACrypto.sign_transaction(
            time.time(), self.address, "Bis1TestRecipient", 1.0,
            "", "", self.private_key
        )
        self.assertIsInstance(signature, str)

        # Test with empty message
        signature = BismuthECDSACrypto.sign_message("", self.private_key)
        self.assertIsInstance(signature, str)


if __name__ == '__main__':
    unittest.main()