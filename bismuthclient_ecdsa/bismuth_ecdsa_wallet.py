"""
ECDSA Wallet Management for Bismuth

A class encapsulating a Bismuth ECDSA wallet with Bis1 addresses.
Supports single-wallet management with JSON format storage.
"""

import json
import time
from os import path
from typing import Optional, Dict, Any
from .bismuth_ecdsa_crypto import BismuthECDSACrypto
from .bismuth_address import BismuthAddress


__version__ = '0.1.0'


class BismuthECDSAWallet:
    """
    ECDSA-enabled Bismuth wallet class.

    Supports:
    - ECDSA key management with secp256k1 curve
    - Bis1 address format
    - JSON wallet file format
    - Transaction signing
    - Encrypted wallet storage (future enhancement)
    """

    __slots__ = ('_address', '_wallet_file', 'verbose', '_encrypted', '_infos',
                 '_private_key', '_public_key', '_loaded', '_wallet_data')

    def __init__(self, wallet_file: str = 'wallet_ecdsa.json', verbose: bool = False):
        """
        Initialize the ECDSA wallet.

        Args:
            wallet_file: Path to the wallet file
            verbose: Enable verbose logging
        """
        self._wallet_file = None
        self._address = None
        self._infos = None
        self._private_key = None
        self._public_key = None
        self._loaded = False
        self._wallet_data = None
        self._encrypted = False
        self.verbose = verbose

        if wallet_file:
            self.load(wallet_file)

    def wallet_preview(self, wallet_file: str = 'wallet_ecdsa.json') -> Dict[str, Any]:
        """
        Returns info about a wallet without actually loading it.

        Args:
            wallet_file: Path to the wallet file

        Returns:
            dict: Wallet information
        """
        info = {
            'file': wallet_file,
            'address': '',
            'encrypted': False,
            'type': 'ECDSA',
            'exists': False
        }

        try:
            if path.isfile(wallet_file):
                info['exists'] = True
                with open(wallet_file, 'r') as f:
                    content = json.load(f)

                info['address'] = content.get('address', '')
                info['type'] = content.get('type', 'ECDSA')
                info['encrypted'] = content.get('encrypted', False)
                info['curve'] = content.get('curve', 'secp256k1')
                info['network'] = content.get('network', 'mainnet')
                info['timestamp'] = content.get('timestamp', 0)
                info['label'] = content.get('label', '')

        except Exception as e:
            if self.verbose:
                print(f"Error reading wallet preview: {e}")

        return info

    def info(self) -> Dict[str, Any]:
        """
        Returns a dict with info about the current wallet.

        Returns:
            dict: Current wallet information
        """
        if self._infos is None:
            return {'loaded': False}

        return self._infos.copy()

    def load(self, wallet_file: str = 'wallet_ecdsa.json') -> bool:
        """
        Load a wallet file.

        Args:
            wallet_file: Path to the wallet file

        Returns:
            bool: True if loaded successfully
        """
        if self.verbose:
            print(f"Loading wallet: {wallet_file}")

        # Reset state
        self._wallet_file = None
        self._address = None
        self._private_key = None
        self._public_key = None
        self._loaded = False
        self._wallet_data = None
        self._infos = {
            'address': '',
            'file': wallet_file,
            'encrypted': False,
            'type': 'ECDSA',
            'loaded': False
        }

        if not path.isfile(wallet_file):
            if self.verbose:
                print(f"Wallet file does not exist: {wallet_file}")
            return False

        try:
            with open(wallet_file, 'r') as f:
                content = json.load(f)

            # Validate wallet format
            if not self._validate_wallet_format(content):
                if self.verbose:
                    print("Invalid wallet format")
                return False

            self._wallet_file = wallet_file
            self._wallet_data = content
            self._address = content['address']
            self._encrypted = content.get('encrypted', False)

            # Load keys if not encrypted
            if not self._encrypted:
                self._private_key = content['private_key']
                self._public_key = content['public_key']

                # Validate key consistency
                if not self._validate_key_consistency():
                    if self.verbose:
                        print("Key consistency validation failed")
                    return False

            # Update info
            self._infos.update({
                'address': self._address,
                'encrypted': self._encrypted,
                'type': content.get('type', 'ECDSA'),
                'curve': content.get('curve', 'secp256k1'),
                'network': content.get('network', 'mainnet'),
                'timestamp': content.get('timestamp', 0),
                'label': content.get('label', ''),
                'loaded': True
            })

            self._loaded = True
            if self.verbose:
                print(f"Wallet loaded successfully: {self._address}")

            return True

        except Exception as e:
            if self.verbose:
                print(f"Error loading wallet: {e}")
            return False

    def new(self, wallet_file: str = 'wallet_ecdsa.json', label: str = "") -> bool:
        """
        Create a new ECDSA wallet.

        Args:
            wallet_file: Path for the new wallet file
            label: Optional label for the wallet

        Returns:
            bool: True if created successfully
        """
        if self.verbose:
            print(f"Creating new wallet: {wallet_file}")

        if path.isfile(wallet_file):
            if self.verbose:
                print(f"Wallet file already exists: {wallet_file}")
            return False

        try:
            # Generate new keypair
            private_key, public_key, address = BismuthECDSACrypto.generate_keypair()

            # Create wallet data
            wallet_data = {
                'type': 'ECDSA',
                'curve': 'secp256k1',
                'address': address,
                'private_key': private_key,
                'public_key': public_key,
                'compressed': True,
                'encrypted': False,
                'network': 'mainnet',
                'timestamp': int(time.time()),
                'label': label,
                'version': __version__
            }

            # Save to file
            with open(wallet_file, 'w') as f:
                json.dump(wallet_data, f, indent=2)

            if self.verbose:
                print(f"New wallet created: {address}")

            # Load the new wallet
            return self.load(wallet_file)

        except Exception as e:
            if self.verbose:
                print(f"Error creating wallet: {e}")
            return False

    def sign_transaction(self, timestamp: float, recipient: str, amount: float,
                        operation: str = "", data: str = "") -> Optional[str]:
        """
        Sign a transaction with the wallet's private key.

        Args:
            timestamp: Transaction timestamp
            recipient: Recipient address
            amount: Transaction amount
            operation: Operation type
            data: Additional data

        Returns:
            str: Base64 encoded signature, or None if failed
        """
        if not self._loaded or self._encrypted or not self._private_key:
            if self.verbose:
                print("Wallet not loaded, encrypted, or missing private key")
            return None

        try:
            signature = BismuthECDSACrypto.sign_transaction(
                timestamp, self._address, recipient, amount, operation, data, self._private_key
            )
            return signature

        except Exception as e:
            if self.verbose:
                print(f"Error signing transaction: {e}")
            return None

    def sign_message(self, message: str) -> Optional[str]:
        """
        Sign an arbitrary message with the wallet's private key.

        Args:
            message: Message to sign

        Returns:
            str: Base64 encoded signature, or None if failed
        """
        if not self._loaded or self._encrypted or not self._private_key:
            if self.verbose:
                print("Wallet not loaded, encrypted, or missing private key")
            return None

        try:
            signature = BismuthECDSACrypto.sign_message(message, self._private_key)
            return signature

        except Exception as e:
            if self.verbose:
                print(f"Error signing message: {e}")
            return None

    def get_address(self) -> Optional[str]:
        """
        Get the wallet's Bis1 address.

        Returns:
            str: Bis1 address, or None if not loaded
        """
        return self._address if self._loaded else None

    def get_public_key(self) -> Optional[str]:
        """
        Get the wallet's public key.

        Returns:
            str: Public key in hex format, or None if not loaded or encrypted
        """
        return self._public_key if self._loaded and not self._encrypted else None

    def get_public_key_bytes(self) -> Optional[bytes]:
        """
        Get the wallet's public key in compressed bytes format for transaction submission.

        Returns:
            bytes: Compressed public key bytes (33 bytes), or None if not loaded or encrypted
        """
        if not self._loaded or self._encrypted or not self._private_key:
            return None

        try:
            from polysign.signer_ecdsa import SignerECDSA
            # Create signer using the same method as working code
            signer = SignerECDSA()
            signer.from_seed(self._private_key)
            # Return compressed public key for transaction submission (to match compressed addresses)
            return signer._key.public_key.format(compressed=True)
        except Exception as e:
            if self.verbose:
                print(f"Error getting public key bytes: {e}")
            return None

    def is_loaded(self) -> bool:
        """
        Check if wallet is loaded.

        Returns:
            bool: True if wallet is loaded
        """
        return self._loaded

    def is_encrypted(self) -> bool:
        """
        Check if wallet is encrypted.

        Returns:
            bool: True if wallet is encrypted
        """
        return self._encrypted

    def export_key_dict(self) -> Optional[Dict[str, Any]]:
        """
        Export wallet data as a key dictionary.

        Returns:
            dict: Key dictionary, or None if not loaded
        """
        if not self._loaded or self._encrypted:
            return None

        return BismuthECDSACrypto.create_key_dict(
            self._private_key,
            label=self._infos.get('label', ''),
            timestamp=self._infos.get('timestamp', time.time())
        )

    def _validate_wallet_format(self, content: Dict[str, Any]) -> bool:
        """
        Validate wallet file format.

        Args:
            content: Wallet file content

        Returns:
            bool: True if format is valid
        """
        required_fields = ['type', 'address', 'private_key', 'public_key']

        for field in required_fields:
            if field not in content:
                return False

        # Validate type
        if content['type'] != 'ECDSA':
            return False

        # Validate address format
        if not BismuthAddress.is_bis1_address(content['address']):
            return False

        # Validate key formats
        if not BismuthECDSACrypto.validate_private_key(content['private_key']):
            return False

        if not BismuthECDSACrypto.validate_public_key(content['public_key']):
            return False

        return True

    def _validate_key_consistency(self) -> bool:
        """
        Validate that private key, public key, and address are consistent.

        Returns:
            bool: True if consistent
        """
        try:
            # Derive public key from private key
            derived_public_key = BismuthAddress.private_key_to_public_key(self._private_key)

            # Derive address from private key
            derived_address = BismuthAddress.private_key_to_bis1(self._private_key)

            # Check consistency
            return (derived_public_key == self._public_key and
                    derived_address == self._address)

        except Exception:
            return False


def create_new_wallet(wallet_file: str = 'wallet_ecdsa.json', label: str = "") -> BismuthECDSAWallet:
    """
    Convenience function to create a new ECDSA wallet.

    Args:
        wallet_file: Path for the new wallet file
        label: Optional label for the wallet

    Returns:
        BismuthECDSAWallet: New wallet instance
    """
    wallet = BismuthECDSAWallet()
    if wallet.new(wallet_file, label):
        return wallet
    else:
        raise RuntimeError(f"Failed to create wallet: {wallet_file}")


if __name__ == "__main__":
    # Example usage
    print("ECDSA Wallet Management Example")
    print("=" * 35)

    # Create a new wallet
    wallet_file = "test_ecdsa_wallet.json"

    # Remove test file if it exists
    if path.isfile(wallet_file):
        import os
        os.remove(wallet_file)

    wallet = BismuthECDSAWallet(verbose=True)
    if wallet.new(wallet_file, "Test ECDSA Wallet"):
        print("Wallet created successfully!")

        # Display wallet info
        info = wallet.info()
        print(f"Address: {info['address']}")
        print(f"Type: {info['type']}")
        print(f"Loaded: {info['loaded']}")

        # Sign a transaction
        signature = wallet.sign_transaction(time.time(), "Bis1TestRecipient", 1.5)
        print(f"Transaction signature: {signature}")

        # Sign a message
        msg_signature = wallet.sign_message("Hello ECDSA Wallet!")
        print(f"Message signature: {msg_signature}")

    # Test loading existing wallet
    print("\nLoading existing wallet...")
    wallet2 = BismuthECDSAWallet(wallet_file, verbose=True)
    if wallet2.is_loaded():
        print(f"Loaded wallet address: {wallet2.get_address()}")

    # Clean up test file
    if path.isfile(wallet_file):
        import os
        os.remove(wallet_file)
        print(f"Cleaned up test file: {wallet_file}")