"""
ECDSA-Enabled Bismuth Client

A standalone Bismuth client that supports ECDSA cryptography with Bis1 addresses.
This is a complete, independent implementation that can be used without the legacy bismuthclient.
"""

import base64
import json
import logging
import os
import time
from typing import Optional, List, Union, Any, Dict

from .bismuth_ecdsa_wallet import BismuthECDSAWallet
from .bismuth_ecdsa_crypto import BismuthECDSACrypto
from .bismuth_address import BismuthAddress
from .rpc_connection import ConnectionPool
from .bismuth_format import TxFormatter, AmountFormatter


__version__ = '0.1.0'

# Default Bismuth servers
DEFAULT_SERVERS = [
    "127.0.0.1:5658",  # Local node
    "bismuth.world:5658",  # Community server
]

# Hardcoded list of addresses that need a message, like exchanges
REJECT_EMPTY_MESSAGE_FOR = [
    'f6c0363ca1c5aa28cc584252e65a63998493ff0a5ec1bb16beda9bac',  # qtrade
    '49ca873779b36c4a503562ebf5697fca331685d79fd3deef64a46888',  # tradesatoshi
    'edf2d63cdf0b6275ead22c9e6d66aa8ea31dc0ccb367fad2e7c08a25',  # old cryptopia
    '14c1b5851634f0fa8145ceea1a52cabe2443dc10350e3febf651bd3a'   # graviex
]


class BismuthClientECDSA:
    """
    ECDSA-enabled Bismuth client.

    Features:
    - ECDSA wallets with Bis1 addresses
    - Transaction signing and broadcasting
    - Balance queries and transaction history
    - Automatic server failover
    - Comprehensive error handling
    """

    __slots__ = ('servers_list', 'app_log', 'address', 'wallet_file', '_wallet',
                 '_connection_pool', '_cache', 'verbose', 'time_drift', '_alias_cache')

    def __init__(self, servers_list: Optional[List[str]] = None, app_log=None,
                 wallet_file: str = '', verbose: bool = False):
        """
        Initialize the ECDSA Bismuth client.

        Args:
            servers_list: List of "ip:port" server addresses
            app_log: Logger instance
            wallet_file: Path to wallet file
            verbose: Enable verbose logging
        """
        self.verbose = verbose
        self.servers_list = servers_list or DEFAULT_SERVERS.copy()

        # Setup logging
        if app_log:
            self.app_log = app_log
        else:
            self.app_log = logging.getLogger(__name__)
            if verbose:
                self.app_log.setLevel(logging.DEBUG)

        # Initialize state
        self.wallet_file = None
        self._wallet = None
        self.address = None
        self._cache = {}
        self._alias_cache = {}
        self.time_drift = 0

        # Connection pool for server failover
        self._connection_pool = ConnectionPool(self.servers_list, verbose=verbose)

        # Load wallet if provided
        if wallet_file:
            self.load_wallet(wallet_file)

    def load_wallet(self, wallet_file: str) -> bool:
        """
        Load an ECDSA wallet file.

        Args:
            wallet_file: Path to ECDSA wallet file

        Returns:
            bool: True if loaded successfully
        """
        if self.verbose:
            self.app_log.info(f"Loading ECDSA wallet: {wallet_file}")

        # Reset wallet state
        self.wallet_file = None
        self.address = None
        self._wallet = None

        if not wallet_file or not os.path.isfile(wallet_file):
            if self.verbose:
                self.app_log.warning("ECDSA wallet file not found or not specified")
            return False

        try:
            # Load ECDSA wallet
            self._wallet = BismuthECDSAWallet(wallet_file, verbose=self.verbose)
            if self._wallet.is_loaded():
                self.wallet_file = wallet_file
                old_address = self.address
                self.address = self._wallet.get_address()

                # Clear cache if address changed
                if old_address != self.address:
                    self.clear_cache()

                if self.verbose:
                    self.app_log.info(f"Loaded ECDSA wallet: {self.address}")
                return True
            else:
                if self.verbose:
                    self.app_log.error("Failed to load ECDSA wallet")
                return False

        except Exception as e:
            if self.verbose:
                self.app_log.error(f"Error loading wallet: {e}")
            return False

    def new_wallet(self, wallet_file: str = 'wallet_ecdsa.json', label: str = "") -> bool:
        """
        Create a new ECDSA wallet.

        Args:
            wallet_file: Path for the new wallet file
            label: Optional label for the wallet

        Returns:
            bool: True if created successfully
        """
        try:
            wallet = BismuthECDSAWallet(verbose=self.verbose)
            if wallet.new(wallet_file, label):
                return self.load_wallet(wallet_file)
            return False
        except Exception as e:
            if self.verbose:
                self.app_log.error(f"Error creating ECDSA wallet: {e}")
            return False

    def send(self, recipient: str, amount: float, operation: str = '', data: str = '') -> Optional[str]:
        """
        Send a transaction.

        Args:
            recipient: Recipient Bis1 address
            amount: Amount to send (in BIS)
            operation: Operation type (optional)
            data: Additional data (optional)

        Returns:
            str: Transaction ID if successful, None if failed
        """
        if not self._wallet or not self._wallet.is_loaded():
            self.app_log.error("No wallet loaded")
            return None

        if not BismuthAddress.validate_bis1_address(recipient):
            self.app_log.error(f"Invalid recipient address: {recipient}")
            return None

        try:
            # Check for addresses that require messages
            if recipient in REJECT_EMPTY_MESSAGE_FOR and not data:
                self.app_log.error(f"Address {recipient} requires a message")
                return None

            # Get current timestamp, adjusted for server time drift
            timestamp = time.time()
            if self.time_drift > 0:
                timestamp -= (self.time_drift + 0.1)  # Add safety margin

            # Sign the transaction
            signature = self._wallet.sign_transaction(timestamp, recipient, amount, operation, data)
            if not signature:
                self.app_log.error("Failed to sign transaction")
                return None

            # Get public key for transaction submission (compressed format to match address)
            public_key_bytes = self._wallet.get_public_key_bytes()
            if not public_key_bytes:
                self.app_log.error("Failed to get public key bytes from wallet")
                return None

            public_key_encoded = base64.b64encode(public_key_bytes).decode('utf-8')

            # Create transaction ID from signature
            txid = signature[:56]

            # Format transaction for submission
            tx_submit = (
                f'{timestamp:.2f}',
                self.address,
                recipient,
                f'{float(amount):.8f}',
                signature,
                public_key_encoded,
                operation,
                data
            )

            # Submit transaction
            reply = self.command('mpinsert', [tx_submit])

            if self.verbose:
                self.app_log.info(f"Network response: {reply}")

            # Check for success
            if reply and isinstance(reply, list):
                success_indicators = ['Success', 'success', 'Mempool merging started']
                error_indicators = ['Signature did not match', 'wrong address', 'rejected']

                has_success = any(indicator in str(item) for item in reply for indicator in success_indicators)
                has_error = any(indicator in str(item) for item in reply for indicator in error_indicators)

                if has_success and not has_error:
                    if self.verbose:
                        self.app_log.info(f"Transaction sent successfully: {txid}")
                    return txid
                else:
                    self.app_log.error(f"Transaction rejected by network: {reply}")
                    return None
            else:
                self.app_log.error(f"Transaction rejected by network: {reply}")
                return None

        except Exception as e:
            self.app_log.error(f"Send transaction error: {e}")
            return None

    def balance(self, address: Optional[str] = None) -> float:
        """
        Get balance for an address.

        Args:
            address: Address to check (defaults to wallet address)

        Returns:
            float: Balance amount
        """
        if address is None:
            address = self.address

        if not address:
            return 0.0

        try:
            result = self.command('balanceget', [address])
            if result is not None:
                # Handle both list and direct string responses
                if isinstance(result, list) and len(result) > 0:
                    return float(result[0])
                elif isinstance(result, (str, int, float)):
                    return float(result)
            return 0.0
        except Exception as e:
            if self.verbose:
                self.app_log.error(f"Balance query error: {e}")
            return 0.0

    def get_transactions(self, address: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """
        Get transaction history for an address.

        Args:
            address: Address to query (defaults to wallet address)
            limit: Maximum number of transactions to return

        Returns:
            List[Dict]: List of transaction dictionaries
        """
        if address is None:
            address = self.address

        if not address:
            return []

        try:
            # Get transactions from the network
            result = self.command('addlistlim', [address, limit])

            if not result or not isinstance(result, list):
                return []

            # Format transactions
            transactions = []
            for tx_data in result:
                try:
                    tx_formatter = TxFormatter(tx_data)
                    tx_json = tx_formatter.to_json(for_display=True)
                    transactions.append(tx_json)
                except Exception as e:
                    if self.verbose:
                        self.app_log.warning(f"Error formatting transaction: {e}")
                    continue

            return transactions

        except Exception as e:
            if self.verbose:
                self.app_log.error(f"Transaction history error: {e}")
            return []

    def get_server_info(self) -> Dict[str, Any]:
        """
        Get information about the connected server.

        Returns:
            Dict: Server information
        """
        try:
            result = self.command('statusjson')
            return result if isinstance(result, dict) else {}
        except Exception as e:
            if self.verbose:
                self.app_log.error(f"Server info error: {e}")
            return {}

    def sync_time(self) -> bool:
        """
        Synchronize time with the server.

        Returns:
            bool: True if successful
        """
        try:
            server_timestamp = self.command('timeget')
            if server_timestamp:
                server_time = float(server_timestamp)
                local_time = time.time()
                self.time_drift = local_time - server_time

                if self.verbose:
                    self.app_log.info(f"Time drift: {self.time_drift:.2f} seconds")
                return True
        except Exception as e:
            if self.verbose:
                self.app_log.error(f"Time sync error: {e}")

        return False

    def command(self, command: str, options: Optional[List] = None) -> Any:
        """
        Execute a command on the Bismuth network.

        Args:
            command: Command to execute
            options: Optional command parameters

        Returns:
            Command result
        """
        try:
            return self._connection_pool.command(command, options)
        except Exception as e:
            if self.verbose:
                self.app_log.error(f"Command '{command}' error: {e}")
            raise

    def clear_cache(self):
        """Clear internal caches."""
        self._cache.clear()
        self._alias_cache.clear()

    def close(self):
        """Close connections and cleanup."""
        if self._connection_pool:
            self._connection_pool.close()

    def get_wallet_info(self) -> Optional[Dict[str, Any]]:
        """
        Get information about the loaded wallet.

        Returns:
            Dict: Wallet information, or None if no wallet loaded
        """
        if not self._wallet:
            return None

        return self._wallet.info()

    def is_connected(self) -> bool:
        """
        Check if client is connected to network.

        Returns:
            bool: True if connected
        """
        try:
            self.command('statusget')
            return True
        except Exception:
            return False

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def create_client(wallet_file: str = '', servers_list: Optional[List[str]] = None,
                 verbose: bool = False) -> BismuthClientECDSA:
    """
    Convenience function to create an ECDSA client.

    Args:
        wallet_file: Path to wallet file
        servers_list: List of server addresses
        verbose: Enable verbose logging

    Returns:
        BismuthClientECDSA: Configured client instance
    """
    return BismuthClientECDSA(servers_list=servers_list, wallet_file=wallet_file, verbose=verbose)


if __name__ == "__main__":
    # Example usage
    print("Bismuth ECDSA Client Example")
    print("=" * 30)

    # Create a client
    with BismuthClientECDSA(verbose=True) as client:
        # Create a new ECDSA wallet for testing
        test_wallet = "test_ecdsa_wallet.json"

        if not os.path.isfile(test_wallet):
            if client.new_wallet(test_wallet, "Test ECDSA Wallet"):
                print(f"Created new ECDSA wallet: {client.address}")
            else:
                print("Failed to create test wallet")
                exit(1)
        else:
            if client.load_wallet(test_wallet):
                print(f"Loaded existing wallet: {client.address}")
            else:
                print("Failed to load test wallet")
                exit(1)

        # Display wallet info
        wallet_info = client.get_wallet_info()
        if wallet_info:
            print(f"Wallet type: {wallet_info.get('type')}")
            print(f"Address: {wallet_info.get('address')}")
            print(f"Is Bis1: {BismuthAddress.is_bis1_address(wallet_info.get('address', ''))}")

        # Test connection
        if client.is_connected():
            print("Connected to Bismuth network")

            # Sync time
            if client.sync_time():
                print(f"Time synchronized (drift: {client.time_drift:.2f}s)")

            # Check balance
            try:
                balance = client.balance()
                print(f"Balance: {balance} BIS")
            except Exception as e:
                print(f"Could not check balance: {e}")

            # Get server info
            try:
                server_info = client.get_server_info()
                if server_info:
                    print(f"Connected to server: {server_info.get('server_timestamp', 'unknown')}")
            except Exception as e:
                print(f"Could not get server info: {e}")

        else:
            print("Could not connect to Bismuth network")

        # Clean up test file
        if os.path.isfile(test_wallet):
            os.remove(test_wallet)
            print(f"Cleaned up test file: {test_wallet}")

    print("Example completed")