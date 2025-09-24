# Bismuth ECDSA Implementation Guide

A comprehensive guide to working with Bismuth ECDSA key-pairs, address generation, and transaction signing based on practical implementation and testing.

## Table of Contents

1. [Creating Bismuth ECDSA Key-pairs](#1-creating-bismuth-ecdsa-key-pairs)
2. [Generating Bis1 Addresses from Private Keys](#2-generating-bis1-addresses-from-private-keys)
3. [Creating and Signing Transactions](#3-creating-and-signing-transactions)
4. [Using BismuthClient for Transaction Submission](#4-using-bismuthclient-for-transaction-submission)
5. [Complete Working Example](#5-complete-working-example)
6. [Common Issues and Solutions](#6-common-issues-and-solutions)

## 1. Creating Bismuth ECDSA Key-pairs

### Method 1: Using Python ecdsa library

```python
import ecdsa
import hashlib
import base58

def generate_bismuth_keypair():
    """Generate a Bismuth ECDSA key-pair using secp256k1 curve"""

    # Generate private key using secp256k1 curve (same as Bitcoin)
    private_key = ecdsa.SigningKey.generate(curve=ecdsa.SECP256k1)

    # Get public key
    public_key = private_key.get_verifying_key()

    return {
        'private_key': private_key.to_string().hex(),  # 64-character hex
        'public_key': public_key.to_string().hex(),    # 128-character hex (compressed=False)
        'curve': 'secp256k1'
    }
```

### Method 2: Using polysign library (recommended for Bismuth integration)

```python
from polysign.signer_ecdsa import SignerECDSA

def generate_with_polysign():
    """Generate using polysign library (used by bismuthclient)"""

    signer = SignerECDSA()
    signer.from_seed('')  # Empty seed generates random key

    return signer.to_dict()
```

**CRITICAL NOTE**: Always use `SignerECDSA()` directly, NOT `SignerFactory.from_private_key()`. The direct instantiation ensures proper key handling and signature validation.

## 2. Generating Bis1 Addresses from Private Keys

### Standard Algorithm (compressed=True by default)

The Bismuth Bis1 address generation follows this exact algorithm:

```python
import hashlib
import base58
import ecdsa

def generate_bis1_address(private_key_hex, compressed=True):
    """
    Generate Bis1 address from private key

    Args:
        private_key_hex (str): 64-character hex private key
        compressed (bool): Use compressed public key format (True=standard)

    Returns:
        dict: Contains address, private_key, public_key, and metadata
    """

    # 1. Create ECDSA private key from hex
    private_key_bytes = bytes.fromhex(private_key_hex)
    private_key = ecdsa.SigningKey.from_string(private_key_bytes, curve=ecdsa.SECP256k1)

    # 2. Get public key
    public_key = private_key.get_verifying_key()

    # 3. Format public key (compressed or uncompressed)
    if compressed:
        # Compressed: 33 bytes (0x02/0x03 + x coordinate)
        public_key_bytes = public_key.to_string("compressed")
    else:
        # Uncompressed: 65 bytes (0x04 + x + y coordinates)
        public_key_bytes = b'\x04' + public_key.to_string()

    # 4. SHA-256 hash of public key
    sha256_hash = hashlib.sha256(public_key_bytes).digest()

    # 5. RIPEMD-160 hash of SHA-256 result
    ripemd160_hash = hashlib.new('ripemd160', sha256_hash).digest()

    # 6. Add Bismuth network prefix bytes
    network_prefix = b'\x4f\x54\x5b'  # Bismuth mainnet prefix
    prefixed_hash = network_prefix + ripemd160_hash

    # 7. Base58Check encode (includes checksum)
    bis_address = base58.b58encode_check(prefixed_hash).decode('utf-8')

    return {
        'address': bis_address,
        'private_key': private_key_hex,
        'public_key': public_key_bytes.hex(),
        'compressed': compressed,
        'curve': 'secp256k1',
        'network_prefix': '4f545b'
    }

# Example usage
private_key = "e525ced6dac69bf678aa0c8680e4b8cfade1777902c4a7f2625b28a0caea731f"
result = generate_bis1_address(private_key, compressed=True)
print(f"Address: {result['address']}")
# Output: Bis1WGxwV7txdXYh4K1z82r3PX1KP54CfZy9J (compressed)
```
### Network Prefixes

```python
NETWORK_PREFIXES = {
    'mainnet_regular': b'\x4f\x54\x5b',      # Standard Bis1 addresses
    'mainnet_multisig': b'\x4f\x54\xc8',     # Multi-signature addresses
    'testnet_regular': b'\x01\x7a\xb6\x85', # Testnet addresses
    'testnet_multisig': b'\x01\x46\xeb\xa5'  # Testnet multi-sig
}
```

## 3. Creating and Signing Transactions

### Transaction Message Format

Bismuth uses a very specific message format for signing. **Every character matters!**

```python
import time

def create_transaction_message(timestamp, sender, recipient, amount, operation="", data=""):
    """
    Create the exact message format that Bismuth expects for signing

    CRITICAL: Must use tuple, not list, and exact decimal formatting
    """

    # Format numbers exactly as bismuthclient does
    timestamp_str = '%.2f' % timestamp    # 2 decimal places
    amount_str = '%.8f' % amount         # 8 decimal places

    # Create tuple (not list!) - this is critical
    transaction_tuple = (
        timestamp_str,
        sender,
        recipient,
        amount_str,
        operation,
        data
    )

    # Convert tuple to string and encode as UTF-8
    message = str(transaction_tuple).encode('utf-8')

    return message, transaction_tuple
```

### ECDSA Signing Process

```python
from polysign.signer_ecdsa import SignerECDSA
import base64

def sign_transaction_ecdsa(private_key_hex, timestamp, sender, recipient, amount, operation="", data=""):
    """
    Sign a Bismuth transaction using ECDSA

    Returns:
        dict: Contains signature, public_key, and transaction data
    """

    # Create message in exact bismuthclient format
    message, transaction_tuple = create_transaction_message(
        timestamp, sender, recipient, amount, operation, data
    )

    # Create ECDSA signer (CRITICAL: use SignerECDSA directly)
    signer = SignerECDSA()
    signer.from_seed(private_key_hex)

    # Sign the message (returns base64-encoded signature)
    signature_b64 = signer.sign_buffer_for_bis(message)

    # Get public key in the format Bismuth expects
    # CRITICAL: Use compressed format to match address generation
    public_key_bytes = signer._key.public_key.format(compressed=True)
    public_key_b64 = base64.b64encode(public_key_bytes).decode('utf-8')

    return {
        'signature': signature_b64,
        'public_key': public_key_b64,
        'message': message.decode('utf-8'),
        'transaction_tuple': transaction_tuple
    }
```

## 4. Using BismuthClient for Transaction Submission

### Installation

```bash
# Install the unofficial branch that supports ECDSA
pip install 'git+https://github.com/HeavensGold/BismuthClient.git@unofficial#subdirectory=bismuthclient'
```

### Basic Usage

```python
from bismuthclient.bismuthclient import BismuthClient

# Connect to local Bismuth node
client = BismuthClient()  # Don't pass IP/port parameters

# Check connection
status = client.command('statusjson')
print(f"Node version: {status.get('server_version', 'unknown')}")

# Check balance
balance = client.command('balanceget', ['Bis1YourAddressHere'])
print(f"Balance: {balance} BIS")
```

### Transaction Submission Format

```python
def submit_transaction(client, private_key_hex, sender, recipient, amount, operation="", data=""):
    """
    Submit a complete ECDSA-signed transaction to the Bismuth network

    Returns:
        Result from the network
    """

    # Get current timestamp
    timestamp = time.time()

    # Sign the transaction
    signed_tx = sign_transaction_ecdsa(
        private_key_hex, timestamp, sender, recipient, amount, operation, data
    )

    # Create transaction tuple in exact bismuthclient format
    tx_submit = (
        '%.2f' % timestamp,           # timestamp with 2 decimals
        sender,                       # sender address
        recipient,                    # recipient address
        '%.8f' % amount,             # amount with 8 decimals
        signed_tx['signature'],       # base64 ECDSA signature
        signed_tx['public_key'],      # base64 uncompressed public key
        operation,                    # operation (empty string for standard transfer)
        data                          # data (empty string for standard transfer)
    )

    # Submit via mpinsert command
    result = client.command("mpinsert", [tx_submit])

    return result

# Example usage
result = submit_transaction(
    client,
    private_key_hex="your_64_char_private_key_here",
    sender="Bis1YourSenderAddress",
    recipient="Bis1RecipientAddress",
    amount=1.5
)

print(f"Transaction result: {result}")
# Expected success: ['Mempool merging started...', 'Success']
```

## 5. Complete Working Example

Here's a complete example that generates a key-pair, creates an address, and sends a transaction:

```python
#!/usr/bin/env python3
"""
Complete Bismuth ECDSA transaction example
"""

import time
import ecdsa
import hashlib
import base58
import base64
from polysign.signer_ecdsa import SignerECDSA
from bismuthclient.bismuthclient import BismuthClient

def complete_bismuth_example():
    """Complete example of Bismuth ECDSA operations"""

    # 1. Generate key-pair
    private_key = ecdsa.SigningKey.generate(curve=ecdsa.SECP256k1)
    private_key_hex = private_key.to_string().hex()

    print(f"Private Key: {private_key_hex}")

    # 2. Generate Bis1 address (compressed)
    address_info = generate_bis1_address(private_key_hex, compressed=True)
    print(f"Address: {address_info['address']}")

    # 3. Connect to Bismuth node
    client = BismuthClient()

    # 4. Send a transaction (example)
    try:
        result = submit_transaction(
            client,
            private_key_hex=private_key_hex,
            sender=address_info['address'],
            recipient="Bis1RecipientAddressHere",
            amount=0.1
        )
        print(f"Transaction result: {result}")

    except Exception as e:
        print(f"Transaction error: {e}")

if __name__ == "__main__":
    complete_bismuth_example()
```

## 6. Common Issues and Solutions

### Issue 1: "Invalid address 7"
**Problem**: Wrong transaction format or public key encoding
**Solution**: Ensure you're using tuple format, not list, and base64-encoded public key

### Issue 2: "Invalid signature from address"
**Problem**: Signing wrong message format
**Solution**: Use exact tuple format: `str((timestamp_str, sender, recipient, amount_str, operation, data))`

### Issue 3: Address mismatch
**Problem**: Using compressed vs uncompressed public keys inconsistently
**Solution**: CRITICAL - Use compressed public keys for BOTH address generation AND transaction submission

### Issue 4: "The public key could not be parsed"
**Problem**: Wrong public key encoding format
**Solution**: Use `base64.b64encode(public_key_bytes).decode('utf-8')`, not hex

### Issue 5: Decimal formatting errors
**Problem**: Wrong decimal places in timestamp or amount
**Solution**: Use `'%.2f' % timestamp` and `'%.8f' % amount`

### Issue 6: "Signature did not match for address (Attempt to spend from a wrong address)"
**Problem**: Most common - using uncompressed public key in transactions with compressed address
**Solution**: CRITICAL - Always use compressed public key format for transaction submission to match compressed address derivation

### Issue 7: Wrong signer instantiation
**Problem**: Using `SignerFactory.from_private_key()` instead of direct `SignerECDSA()`
**Solution**: Always use `SignerECDSA()` directly: `signer = SignerECDSA(); signer.from_seed(private_key)`

## Key Takeaways

1. **Consistency is Critical**: Use the exact same formats as bismuthclient
2. **Tuple vs List**: Always use tuple `()` for transaction data, never list `[]`
3. **Public Key Format**: CRITICAL - Use compressed (33 bytes) for BOTH addresses AND transactions
4. **Encoding**: Base64 for network submission, hex for storage/display
5. **Decimal Precision**: Exactly 2 decimals for timestamp, 8 for amount
6. **Message Signing**: Sign `str(tuple).encode('utf-8')`, not individual fields
7. **Signer Creation**: Always use `SignerECDSA()` directly, never `SignerFactory.from_private_key()`

## Testing Your Implementation

```python
def test_implementation():
    """Test your Bismuth ECDSA implementation"""

    # Test key generation
    private_key_hex = "d483207969a99ae3fa5f92becd302f4b6eba2ee2e2bb16ec238292e999738680"

    # Test address generation
    result = generate_bis1_address(private_key_hex, compressed=True)
    expected_address = "Bis1NzphWumz96t3Et6wVyJejzipTC9nhd1Zm"

    assert result['address'] == expected_address, f"Address mismatch: {result['address']}"
    print("✅ Address generation test passed")

    # Test message format
    timestamp = 1695648000.12
    message, _ = create_transaction_message(timestamp, "Bis1Sender", "Bis1Recipient", 1.5)
    expected = "('1695648000.12', 'Bis1Sender', 'Bis1Recipient', '1.50000000', '', '')"

    assert message.decode('utf-8') == expected, f"Message format error: {message.decode('utf-8')}"
    print("✅ Message format test passed")

    print("✅ All tests passed!")

# Run tests
test_implementation()
```

## Correct Implementation Pattern (Validated)

Based on successful transaction testing, here's the validated pattern:

```python
from polysign.signer_ecdsa import SignerECDSA
import base64
import time

def create_and_send_transaction(private_key_hex, sender_address, recipient_address, amount):
    """Validated pattern for ECDSA transaction creation"""

    # 1. Create transaction data (exact format required)
    timestamp = time.time()
    transaction_tuple = (
        f'{timestamp:.2f}',
        sender_address,
        recipient_address,
        f'{amount:.8f}',
        '',  # operation (empty for standard transfer)
        ''   # data (empty for standard transfer)
    )

    # 2. Create message for signing
    message = str(transaction_tuple).encode('utf-8')

    # 3. Create signer (CRITICAL: use SignerECDSA directly)
    signer = SignerECDSA()
    signer.from_seed(private_key_hex)

    # 4. Sign the message
    signature = signer.sign_buffer_for_bis(message)

    # 5. Get compressed public key (CRITICAL: compressed format)
    public_key_bytes = signer._key.public_key.format(compressed=True)
    public_key_b64 = base64.b64encode(public_key_bytes).decode('utf-8')

    # 6. Create final transaction tuple
    tx_submit = (
        f'{timestamp:.2f}',
        sender_address,
        recipient_address,
        f'{amount:.8f}',
        signature,
        public_key_b64,
        '',  # operation
        ''   # data
    )

    return tx_submit

# This pattern has been validated to work with Bismuth network
```

## Critical Success Factors

1. **SignerECDSA Direct Usage**: Must use `SignerECDSA()` directly
2. **Compressed Consistency**: Compressed public keys for both addresses and transactions
3. **Exact Message Format**: String representation of tuple, UTF-8 encoded
4. **Proper Base64 Encoding**: Public key bytes to base64, not hex

This guide provides everything needed to implement Bismuth ECDSA operations correctly. The key is following the exact formats used by the official bismuthclient implementation.
