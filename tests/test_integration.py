#!/usr/bin/env python3
"""
Integration tests for Bismuth ECDSA client.

These tests require a running Bismuth node for full functionality.
Some tests may be skipped if network is not available.
"""

import unittest
import tempfile
import os
import sys
import time
import socket

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bismuthclient_ecdsa import BismuthClientECDSA
from bismuthclient_ecdsa.bismuth_address import BismuthAddress
from bismuthclient_ecdsa.rpc_connection import Connection


def is_bismuth_node_available(host='127.0.0.1', port=5658, timeout=3):
    """Check if a Bismuth node is available."""
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


class TestNetworkIntegration(unittest.TestCase):
    """Integration tests requiring network connectivity."""

    @classmethod
    def setUpClass(cls):
        """Set up class-level fixtures."""
        cls.node_available = is_bismuth_node_available()
        if not cls.node_available:
            print("Warning: Bismuth node not available at 127.0.0.1:5658")
            print("Some integration tests will be skipped")

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.wallet_file = os.path.join(self.temp_dir, "integration_test_wallet.json")

    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.wallet_file):
            os.remove(self.wallet_file)
        os.rmdir(self.temp_dir)

    @unittest.skipUnless(is_bismuth_node_available(), "Bismuth node not available")
    def test_connection_to_node(self):
        """Test basic connection to Bismuth node."""
        connection = Connection("127.0.0.1:5658", verbose=False)

        # Test basic command
        try:
            result = connection.command("statusget")
            self.assertIsNotNone(result)
            connection.close()
        except Exception as e:
            self.fail(f"Failed to connect to Bismuth node: {e}")

    @unittest.skipUnless(is_bismuth_node_available(), "Bismuth node not available")
    def test_client_connection(self):
        """Test client connection to network."""
        client = BismuthClientECDSA(verbose=False)

        # Test connection
        self.assertTrue(client.is_connected(), "Client should be able to connect")

        # Test server info
        server_info = client.get_server_info()
        self.assertIsInstance(server_info, dict)

        # Test time sync
        self.assertTrue(client.sync_time(), "Time sync should work")
        self.assertIsInstance(client.time_drift, (int, float))

        client.close()

    @unittest.skipUnless(is_bismuth_node_available(), "Bismuth node not available")
    def test_balance_query(self):
        """Test balance queries."""
        client = BismuthClientECDSA(verbose=False)

        # Create a test wallet
        self.assertTrue(client.new_wallet(self.wallet_file, "Balance Test"))

        # Query balance (should be 0 for new address)
        balance = client.balance()
        self.assertIsInstance(balance, (int, float))
        self.assertGreaterEqual(balance, 0)

        # Query balance for specific address
        test_address = client.address
        balance2 = client.balance(test_address)
        self.assertEqual(balance, balance2)

        client.close()

    @unittest.skipUnless(is_bismuth_node_available(), "Bismuth node not available")
    def test_transaction_history(self):
        """Test transaction history queries."""
        client = BismuthClientECDSA(verbose=False)

        # Create a test wallet
        self.assertTrue(client.new_wallet(self.wallet_file, "History Test"))

        # Query transaction history
        transactions = client.get_transactions(limit=10)
        self.assertIsInstance(transactions, list)

        # Each transaction should be a dictionary
        for tx in transactions:
            self.assertIsInstance(tx, dict)
            if tx:  # If not empty
                self.assertIn('txid', tx)
                self.assertIn('timestamp', tx)
                self.assertIn('amount', tx)

        client.close()

    def test_offline_operations(self):
        """Test operations that don't require network."""
        client = BismuthClientECDSA(verbose=False)

        # Test wallet creation (offline)
        self.assertTrue(client.new_wallet(self.wallet_file, "Offline Test"))
        self.assertIsNotNone(client.address)
        self.assertTrue(BismuthAddress.is_bis1_address(client.address))

        # Test wallet info
        wallet_info = client.get_wallet_info()
        self.assertIsNotNone(wallet_info)
        self.assertTrue(wallet_info['loaded'])

        # Test address validation
        self.assertTrue(client.is_bis1_address(client.address))

        client.close()

    def test_error_handling(self):
        """Test error handling scenarios."""
        client = BismuthClientECDSA(verbose=False)

        # Test operations without loaded wallet
        self.assertIsNone(client.send("Bis1InvalidRecipient", 1.0))

        # Test invalid wallet file
        invalid_wallet = os.path.join(self.temp_dir, "nonexistent.json")
        self.assertFalse(client.load_wallet(invalid_wallet))

        # Test invalid recipient address
        client.new_wallet(self.wallet_file, "Error Test")
        self.assertIsNone(client.send("InvalidAddress", 1.0))

        client.close()

    @unittest.skipUnless(is_bismuth_node_available(), "Bismuth node not available")
    def test_multiple_clients(self):
        """Test multiple client instances."""
        # Create two clients with different wallets
        client1 = BismuthClientECDSA(verbose=False)
        client2 = BismuthClientECDSA(verbose=False)

        wallet1 = os.path.join(self.temp_dir, "wallet1.json")
        wallet2 = os.path.join(self.temp_dir, "wallet2.json")

        self.assertTrue(client1.new_wallet(wallet1, "Client 1"))
        self.assertTrue(client2.new_wallet(wallet2, "Client 2"))

        # Addresses should be different
        self.assertNotEqual(client1.address, client2.address)

        # Both should be able to connect
        self.assertTrue(client1.is_connected())
        self.assertTrue(client2.is_connected())

        # Both should be able to query balances
        balance1 = client1.balance()
        balance2 = client2.balance()
        self.assertIsInstance(balance1, (int, float))
        self.assertIsInstance(balance2, (int, float))

        client1.close()
        client2.close()

        # Cleanup
        for wallet_file in [wallet1, wallet2]:
            if os.path.exists(wallet_file):
                os.remove(wallet_file)

    def test_transaction_creation(self):
        """Test transaction creation (without sending)."""
        client = BismuthClientECDSA(verbose=False)
        client.new_wallet(self.wallet_file, "TX Creation Test")

        # Test that we can create and sign transactions
        # (This tests the signing process without actually sending)
        wallet = client._wallet
        self.assertIsNotNone(wallet)

        timestamp = time.time()
        recipient = "Bis1TestRecipientAddress123456789"
        amount = 0.1
        operation = ""
        data = ""

        signature = wallet.sign_transaction(timestamp, recipient, amount, operation, data)
        self.assertIsNotNone(signature)
        self.assertIsInstance(signature, str)
        self.assertGreater(len(signature), 0)

        client.close()


class TestStressOperations(unittest.TestCase):
    """Stress tests for the ECDSA implementation."""

    def test_multiple_address_generation(self):
        """Test generating many addresses."""
        addresses = set()
        for i in range(100):
            _, _, address = BismuthAddress.generate_keypair()
            self.assertTrue(BismuthAddress.is_bis1_address(address))
            addresses.add(address)

        # All addresses should be unique
        self.assertEqual(len(addresses), 100)

    def test_multiple_signatures(self):
        """Test generating many signatures."""
        from bismuthclient_ecdsa.bismuth_ecdsa_crypto import BismuthECDSACrypto

        private_key, _, address = BismuthECDSACrypto.generate_keypair()
        signatures = set()

        for i in range(50):
            timestamp = time.time() + i  # Slight time variation
            signature = BismuthECDSACrypto.sign_transaction(
                timestamp, address, "Bis1TestRecipient", 1.0, "", "", private_key
            )
            signatures.add(signature)

        # All signatures should be unique (different timestamps)
        self.assertEqual(len(signatures), 50)

    def test_wallet_operations_performance(self):
        """Test wallet operations performance."""
        temp_dir = tempfile.mkdtemp()
        wallets = []

        try:
            # Create multiple wallets
            start_time = time.time()
            for i in range(10):
                wallet_file = os.path.join(temp_dir, f"wallet_{i}.json")
                client = BismuthClientECDSA(verbose=False)
                self.assertTrue(client.new_wallet(wallet_file, f"Wallet {i}"))
                wallets.append((client, wallet_file))
            creation_time = time.time() - start_time

            # Should be able to create 10 wallets reasonably quickly
            self.assertLess(creation_time, 10.0, "Wallet creation should be fast")

            # Test signing performance
            client, _ = wallets[0]
            start_time = time.time()
            for i in range(20):
                signature = client._wallet.sign_message(f"Test message {i}")
                self.assertIsNotNone(signature)
            signing_time = time.time() - start_time

            self.assertLess(signing_time, 5.0, "Signing should be fast")

        finally:
            # Cleanup
            for client, wallet_file in wallets:
                client.close()
                if os.path.exists(wallet_file):
                    os.remove(wallet_file)
            os.rmdir(temp_dir)


if __name__ == '__main__':
    # Print information about test environment
    print("Bismuth ECDSA Integration Tests")
    print("=" * 35)
    print(f"Node available: {is_bismuth_node_available()}")
    print()

    unittest.main(verbosity=2)