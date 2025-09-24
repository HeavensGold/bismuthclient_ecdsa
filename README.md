# BismuthClient ECDSA

ECDSA-enabled Bismuth client library with Bis1 address support.

## Features

- ECDSA cryptography using secp256k1 curve
- Bis1 address format support
- Compatible with existing Bismuth infrastructure
- Modern Python packaging with pyproject.toml
- Comprehensive test suite

## Installation

```bash
pip install -e .
```

## Usage

```python
from bismuthclient_ecdsa import BismuthClientECDSA

# Initialize client
client = BismuthClientECDSA()

# Create new ECDSA wallet
client.new_ecdsa_wallet("wallet_ecdsa.json")

# Load wallet
client.load_wallet("wallet_ecdsa.json")

# Send transaction
txid = client.send(
    recipient="Bis1RecipientAddress",
    amount=1.5,
    operation="",
    data=""
)
```

## Development

```bash
# Install development dependencies
pip install -e .[dev]

# Run tests
pytest

# Run linting
flake8 bismuthclient_ecdsa tests
```