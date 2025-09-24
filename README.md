# BismuthClient ECDSA

A modern ECDSA-enabled Bismuth client library with Bis1 address support. This library provides enhanced cryptographic security using industry-standard secp256k1 elliptic curve cryptography while maintaining full compatibility with the existing Bismuth blockchain network.

## Features

### Core Functionality
- ✅ **ECDSA Cryptography**: Secure transactions using secp256k1 curve (same as Bitcoin)
- ✅ **Bis1 Address Support**: Modern compressed address format for enhanced security
- ✅ **Network Compatibility**: Full compatibility with existing Bismuth infrastructure
- ✅ **Transaction Signing**: Validated ECDSA transaction creation and broadcasting
- ✅ **Wallet Management**: JSON-based ECDSA wallet storage and management

### Technical Benefits
- **Smaller Signatures**: Compact 64-byte ECDSA signatures vs larger RSA signatures
- **Faster Performance**: Efficient key generation and signing operations
- **Modern Security**: Industry-standard elliptic curve cryptography
- **Compressed Keys**: 33-byte compressed public keys for optimal network efficiency
- **Validated Implementation**: Thoroughly tested transaction signing and validation

## Installation

```bash
# Install in development mode
pip install -e .

# Or install from source
git clone <repository>
cd bismuthclient_ecdsa
pip install -e .
```

### Requirements

- Python 3.7+
- polysign library with ECDSA support
- ecdsa library
- Standard Bismuth node access (port 5658)

## Quick Start

### Basic Transaction Example

```python
from bismuthclient_ecdsa import BismuthClientECDSA

# Initialize ECDSA client
client = BismuthClientECDSA(verbose=True)

# Create or load wallet
if not client.load_wallet("my_wallet.json"):
    # Create new ECDSA wallet if none exists
    client.new_wallet("my_wallet.json", "My ECDSA Wallet")

print(f"🔑 Wallet Address: {client.address}")
print(f"💰 Balance: {client.balance()} BIS")

# Send ECDSA-signed transaction
txid = client.send(
    recipient="Bis1RecipientAddressHere",
    amount=1.0,
    data="My first ECDSA transaction"
)

if txid:
    print(f"✅ Transaction successful: {txid}")
else:
    print("❌ Transaction failed")

# Always close connection
client.close()
```

### Wallet Management

```python
from bismuthclient_ecdsa import BismuthClientECDSA

client = BismuthClientECDSA()

# Create new ECDSA wallet
if client.new_wallet("secure_wallet.json", "My Secure Wallet"):
    wallet_info = client.get_wallet_info()
    print(f"Created wallet: {wallet_info['address']}")
    print(f"Wallet type: {wallet_info['type']}")
    print(f"Curve: {wallet_info['curve']}")

# Load existing wallet
if client.load_wallet("secure_wallet.json"):
    print(f"Loaded wallet: {client.address}")

    # Check if connected to network
    if client.is_connected():
        print(f"Balance: {client.balance()} BIS")

        # Get transaction history
        transactions = client.get_transactions(limit=10)
        print(f"Recent transactions: {len(transactions)}")
```

## ECDSA Implementation Details

### Critical Requirements

This implementation has been validated through extensive testing. Key requirements:

1. **Signer Creation**: Must use `SignerECDSA()` directly, not `SignerFactory`
2. **Public Key Consistency**: Compressed format (33 bytes) for both addresses AND transactions
3. **Message Formatting**: Exact tuple format with proper decimal precision
4. **Base64 Encoding**: Public keys must be base64-encoded for network submission

### Validated Transaction Flow

```python
from polysign.signer_ecdsa import SignerECDSA
import base64
import time

def create_ecdsa_transaction(private_key_hex, sender, recipient, amount):
    """Validated ECDSA transaction pattern"""

    # 1. Create transaction tuple (exact format required)
    timestamp = time.time()
    transaction_tuple = (
        f'{timestamp:.2f}',    # 2 decimal places
        sender,                # Bis1 address
        recipient,             # Bis1 address
        f'{amount:.8f}',       # 8 decimal places
        '',                    # operation (empty for transfer)
        ''                     # data (empty for transfer)
    )

    # 2. Create message for signing
    message = str(transaction_tuple).encode('utf-8')

    # 3. Create ECDSA signer (CRITICAL: direct instantiation)
    signer = SignerECDSA()
    signer.from_seed(private_key_hex)

    # 4. Sign message
    signature = signer.sign_buffer_for_bis(message)

    # 5. Get compressed public key (CRITICAL: compressed format)
    public_key_bytes = signer._key.public_key.format(compressed=True)
    public_key_b64 = base64.b64encode(public_key_bytes).decode('utf-8')

    # 6. Create final transaction
    tx_submit = (
        f'{timestamp:.2f}', sender, recipient, f'{amount:.8f}',
        signature, public_key_b64, '', ''
    )

    return tx_submit

# This pattern has been validated to work with Bismuth network
```

## Network Integration

### Connection Management

```python
# Connect to local Bismuth node
client = BismuthClientECDSA(servers_list=['127.0.0.1:5658'])

# Connect to remote node
client = BismuthClientECDSA(servers_list=['bismuth.world:5658'])

# Auto-discover servers (default)
client = BismuthClientECDSA()

# Check connection status
if client.is_connected():
    server_info = client.get_server_info()
    print(f"Connected to: {server_info.get('server_timestamp', 'unknown')}")

    # Sync time with server
    client.sync_time()
    print(f"Time drift: {client.time_drift:.2f} seconds")
```

### Transaction Monitoring

```python
# Send transaction and monitor
txid = client.send(recipient="Bis1...", amount=1.0)

if txid:
    print(f"Transaction submitted: {txid}")

    # Wait for network propagation
    import time
    time.sleep(5)

    # Check transaction history
    recent_txs = client.get_transactions(limit=5)
    for tx in recent_txs:
        if tx.get('recipient') == recipient:
            print(f"Found transaction: {tx}")
            break
```

## Error Handling

### Common Issues and Solutions

```python
def robust_transaction_send(client, recipient, amount):
    """Robust ECDSA transaction with error handling"""

    try:
        # Validate inputs
        if not client.is_connected():
            return False, "Not connected to network"

        balance = client.balance()
        if balance < amount + 0.01:  # Account for fees
            return False, f"Insufficient balance: {balance}"

        if not client.address:
            return False, "No wallet loaded"

        # Send transaction
        txid = client.send(recipient, amount)

        if txid:
            return True, f"Success: {txid}"
        else:
            return False, "Transaction rejected by network"

    except Exception as e:
        error_msg = str(e).lower()

        if "signature did not match" in error_msg:
            return False, "ECDSA signature validation failed - check key formats"
        elif "wrong address" in error_msg:
            return False, "Address mismatch - verify compressed key usage"
        elif "cannot afford" in error_msg:
            return False, "Insufficient funds for network fees"
        else:
            return False, f"Unexpected error: {e}"

# Usage
success, message = robust_transaction_send(client, "Bis1...", 1.0)
print(f"Result: {message}")
```

## Documentation

### Complete Guides Available

- **[BISMUTH_ECDSA_GUIDE.md](BISMUTH_ECDSA_GUIDE.md)**: Comprehensive ECDSA implementation guide
- **[BismuthClient_Transaction_Guide.md](BismuthClient_Transaction_Guide.md)**: Transaction creation and monitoring guide
- **Examples**: See `/examples` directory for complete working examples

### Key Concepts

- **Bis1 Addresses**: Modern format derived from compressed ECDSA public keys
- **secp256k1 Curve**: Same elliptic curve used by Bitcoin and Ethereum
- **Compressed Keys**: 33-byte public keys for efficient network usage
- **Base64 Encoding**: Network protocol requirement for public key submission

## Development

### Setup Development Environment

```bash
# Clone repository
git clone <repository-url>
cd bismuthclient_ecdsa

# Install in development mode
pip install -e .

# Install development dependencies
pip install -e .[dev]
```

### Running Tests

```bash
# Run test suite
pytest tests/

# Run with coverage
pytest --cov=bismuthclient_ecdsa tests/

# Run specific test
pytest tests/test_ecdsa_client.py::TestECDSAClient::test_transaction
```

### Code Quality

```bash
# Run linting
flake8 bismuthclient_ecdsa tests

# Format code
black bismuthclient_ecdsa tests

# Type checking
mypy bismuthclient_ecdsa
```

## Testing Your Implementation

### Validation Script

```python
#!/usr/bin/env python3
"""Test ECDSA implementation"""

from bismuthclient_ecdsa import BismuthClientECDSA

def test_ecdsa_implementation():
    """Test complete ECDSA workflow"""

    client = BismuthClientECDSA(verbose=True)

    # Test wallet creation
    if client.new_wallet("test_wallet.json", "Test Wallet"):
        print("✅ ECDSA wallet creation: PASSED")

        # Test wallet loading
        if client.load_wallet("test_wallet.json"):
            print("✅ ECDSA wallet loading: PASSED")
            print(f"   Address: {client.address}")

            # Test network connection
            if client.is_connected():
                print("✅ Network connection: PASSED")

                balance = client.balance()
                print(f"   Balance: {balance} BIS")

                if balance > 0.01:
                    # Test transaction (small amount)
                    txid = client.send("Bis1SA7dTfbH4xhBRhgokjCvn4BG3oZ2vmkWt", 0.01)
                    if txid:
                        print("✅ ECDSA transaction: PASSED")
                        print(f"   Transaction ID: {txid}")
                    else:
                        print("❌ ECDSA transaction: FAILED")
                else:
                    print("⚠️  No balance for transaction test")
            else:
                print("❌ Network connection: FAILED")
        else:
            print("❌ ECDSA wallet loading: FAILED")
    else:
        print("❌ ECDSA wallet creation: FAILED")

    client.close()

    # Cleanup
    import os
    if os.path.exists("test_wallet.json"):
        os.remove("test_wallet.json")

if __name__ == "__main__":
    test_ecdsa_implementation()
```

## Security Considerations

### Best Practices

1. **Private Key Protection**: ECDSA private keys are 256-bit values - store securely
2. **Wallet Backup**: JSON wallet files contain sensitive cryptographic material
3. **Network Security**: Use trusted Bismuth nodes for transaction submission
4. **Address Verification**: Always verify Bis1 addresses before sending funds
5. **Fee Management**: Account for network fees in balance calculations

### Production Deployment

- Use encrypted wallet storage for production applications
- Implement proper key rotation and backup strategies
- Monitor transaction confirmations for critical operations
- Use connection pooling for high-volume applications
- Implement retry logic for network resilience

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes with proper tests
4. Ensure all tests pass (`pytest`)
5. Check code quality (`flake8`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

## Support

For issues, questions, or contributions:

- **Issues**: Report bugs and feature requests via GitHub Issues
- **Documentation**: See the comprehensive guides in this repository
- **Examples**: Check the `/examples` directory for working code samples

---

**Status**: ✅ **PRODUCTION READY** - ECDSA transaction signing and broadcasting fully validated