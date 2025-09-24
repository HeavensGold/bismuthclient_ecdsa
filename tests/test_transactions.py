#!/usr/bin/env python3
"""
Tests for transaction handling and wallet operations.
"""

import unittest
import tempfile
import os
import sys
import json
import time

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bismuthclient_ecdsa.bismuth_ecdsa_wallet import BismuthECDSAWallet
from bismuthclient_ecdsa.bismuth_ecdsa_client import BismuthClientECDSA
from bismuthclient_ecdsa.bismuth_address import BismuthAddress
from bismuthclient_ecdsa.bismuth_format import TxFormatter, AmountFormatter


class TestWalletOperations(unittest.TestCase):
    """Test cases for wallet operations."""

    def setUp(self):
        """Set up test fixtures."""
        # Create temporary wallet file
        self.temp_dir = tempfile.mkdtemp()
        self.wallet_file = os.path.join(self.temp_dir, "test_wallet.json")

    def tearDown(self):
        """Clean up test fixtures."""
        # Remove temporary files
        if os.path.exists(self.wallet_file):
            os.remove(self.wallet_file)
        os.rmdir(self.temp_dir)

    def test_wallet_creation(self):
        """Test wallet creation and loading."""
        wallet = BismuthECDSAWallet()

        # Test wallet creation
        self.assertTrue(wallet.new(self.wallet_file, "Test Wallet"))
        self.assertTrue(os.path.exists(self.wallet_file))

        # Test wallet loading
        self.assertTrue(wallet.is_loaded())
        address = wallet.get_address()
        self.assertIsNotNone(address)
        self.assertTrue(BismuthAddress.is_bis1_address(address))

        # Test wallet info
        info = wallet.info()
        self.assertTrue(info['loaded'])
        self.assertEqual(info['type'], 'ECDSA')
        self.assertEqual(info['address'], address)
        self.assertEqual(info['label'], "Test Wallet")

    def test_wallet_persistence(self):
        """Test wallet file persistence."""
        # Create wallet
        wallet1 = BismuthECDSAWallet()
        self.assertTrue(wallet1.new(self.wallet_file, "Persistent Wallet"))
        address1 = wallet1.get_address()
        public_key1 = wallet1.get_public_key()

        # Load wallet in new instance
        wallet2 = BismuthECDSAWallet(self.wallet_file)
        address2 = wallet2.get_address()
        public_key2 = wallet2.get_public_key()

        # Should be identical
        self.assertEqual(address1, address2)
        self.assertEqual(public_key1, public_key2)

    def test_wallet_json_format(self):
        """Test wallet JSON file format."""
        wallet = BismuthECDSAWallet()
        self.assertTrue(wallet.new(self.wallet_file, "JSON Format Test"))

        # Read and verify JSON structure
        with open(self.wallet_file, 'r') as f:
            data = json.load(f)

        required_fields = ['type', 'curve', 'address', 'private_key', 'public_key',
                          'compressed', 'encrypted', 'network', 'timestamp', 'label']
        for field in required_fields:
            self.assertIn(field, data)

        self.assertEqual(data['type'], 'ECDSA')
        self.assertEqual(data['curve'], 'secp256k1')
        self.assertTrue(BismuthAddress.is_bis1_address(data['address']))
        self.assertFalse(data['encrypted'])
        self.assertTrue(data['compressed'])

    def test_wallet_signing(self):
        """Test wallet transaction signing."""
        wallet = BismuthECDSAWallet()
        self.assertTrue(wallet.new(self.wallet_file, "Signing Test"))

        timestamp = time.time()
        recipient = "Bis1TestRecipientAddress123456789"
        amount = 1.5
        operation = "test"
        data = "test data"

        # Test transaction signing
        signature = wallet.sign_transaction(timestamp, recipient, amount, operation, data)
        self.assertIsNotNone(signature)
        self.assertIsInstance(signature, str)
        self.assertGreater(len(signature), 0)

        # Test message signing
        message = "Test message"
        msg_signature = wallet.sign_message(message)
        self.assertIsNotNone(msg_signature)
        self.assertIsInstance(msg_signature, str)
        self.assertGreater(len(msg_signature), 0)

    def test_wallet_validation(self):
        """Test wallet format validation."""
        wallet = BismuthECDSAWallet()

        # Create invalid wallet file
        invalid_data = {"type": "RSA", "address": "invalid"}
        with open(self.wallet_file, 'w') as f:
            json.dump(invalid_data, f)

        # Should fail to load
        self.assertFalse(wallet.load(self.wallet_file))

    def test_wallet_preview(self):
        """Test wallet preview functionality."""
        wallet = BismuthECDSAWallet()
        self.assertTrue(wallet.new(self.wallet_file, "Preview Test"))

        # Test preview
        preview = wallet.wallet_preview(self.wallet_file)
        self.assertTrue(preview['exists'])
        self.assertEqual(preview['type'], 'ECDSA')
        self.assertTrue(BismuthAddress.is_bis1_address(preview['address']))
        self.assertFalse(preview['encrypted'])

    def test_key_dict_export(self):
        """Test key dictionary export."""
        wallet = BismuthECDSAWallet()
        self.assertTrue(wallet.new(self.wallet_file, "Export Test"))

        key_dict = wallet.export_key_dict()
        self.assertIsNotNone(key_dict)

        # Verify structure
        required_keys = ['type', 'curve', 'private_key', 'public_key', 'address']
        for key in required_keys:
            self.assertIn(key, key_dict)

        self.assertEqual(key_dict['type'], 'ECDSA')
        self.assertEqual(key_dict['address'], wallet.get_address())


class TestTransactionFormatting(unittest.TestCase):
    """Test cases for transaction formatting."""

    def test_amount_formatter(self):
        """Test amount formatting."""
        # Test normal amounts
        formatter = AmountFormatter(123.456789)
        self.assertEqual(formatter.to_string(decimals=3), "123.457")
        self.assertEqual(formatter.to_string(decimals=8), "123.45678900")

        # Test small amounts
        formatter = AmountFormatter(0.005)
        self.assertEqual(formatter.to_string(), "N/A")

        # Test zero
        formatter = AmountFormatter(0)
        self.assertEqual(formatter.to_string(), "N/A")

        # Test with leading spaces
        formatter = AmountFormatter(1.5)
        formatted = formatter.to_string(leading=5)
        self.assertTrue(formatted.startswith(' '))

    def test_tx_formatter(self):
        """Test transaction formatting."""
        # Mock transaction data
        tx_data = [
            123,  # block_height
            time.time(),  # timestamp
            "Bis1SenderAddress123456789",  # address
            "Bis1RecipientAddress123456789",  # recipient
            "1.50000000",  # amount
            "signature123456789012345678901234567890123456789012345678901234567890",  # signature
            "public_key_here",  # public_key
            "block_hash",  # block_hash
            "0.00100000",  # fee
            "0.00000000",  # reward
            "",  # operation
            ""   # openfield
        ]

        formatter = TxFormatter(tx_data)

        # Test basic formatting
        self.assertEqual(formatter.txid, tx_data[5][:56])

        # Test JSON conversion
        json_tx = formatter.to_json()
        self.assertIn('txid', json_tx)
        self.assertIn('timestamp', json_tx)
        self.assertIn('amount', json_tx)

        # Test display formatting
        display_json = formatter.to_json(for_display=True)
        self.assertIn('datetime', display_json)
        self.assertIsInstance(display_json['datetime'], str)


class TestClientOperations(unittest.TestCase):
    """Test cases for client operations (without network)."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.wallet_file = os.path.join(self.temp_dir, "client_test_wallet.json")

    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.wallet_file):
            os.remove(self.wallet_file)
        os.rmdir(self.temp_dir)

    def test_client_creation(self):
        """Test client creation and wallet loading."""
        # Test client creation without wallet
        client = BismuthClientECDSA(verbose=False)
        self.assertIsNone(client.address)
        self.assertIsNone(client._wallet)

        # Test wallet creation through client
        self.assertTrue(client.new_wallet(self.wallet_file, "Client Test Wallet"))
        self.assertIsNotNone(client.address)
        self.assertTrue(BismuthAddress.is_bis1_address(client.address))

    def test_client_wallet_operations(self):
        """Test client wallet operations."""
        client = BismuthClientECDSA(verbose=False)
        self.assertTrue(client.new_wallet(self.wallet_file, "Wallet Ops Test"))

        # Test wallet info
        wallet_info = client.get_wallet_info()
        self.assertIsNotNone(wallet_info)
        self.assertTrue(wallet_info['loaded'])
        self.assertEqual(wallet_info['type'], 'ECDSA')

        # Test address validation
        self.assertTrue(client.is_bis1_address(client.address))

    def test_client_context_manager(self):
        """Test client as context manager."""
        with BismuthClientECDSA(verbose=False) as client:
            self.assertTrue(client.new_wallet(self.wallet_file, "Context Test"))
            self.assertIsNotNone(client.address)

        # Client should be properly closed after context exit
        # (No exception should be raised)


if __name__ == '__main__':
    unittest.main()