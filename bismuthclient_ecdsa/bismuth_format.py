"""
Formatting helpers and converters for Bismuth ECDSA client.

Adapted from original bismuthclient bismuthformat module.
"""

import datetime

__version__ = '0.1.0'


class TxFormatter:
    """Formats a Bismuth Transaction"""

    __slots__ = ['tx', 'txid']
    _tx_keys = ["block_height", "timestamp", "address", "recipient", "amount", "signature", "public_key", "block_hash",
                "fee", "reward", "operation", "openfield"]

    def __init__(self, tx):
        """
        Initialize transaction formatter.

        Args:
            tx: Transaction tuple/list with Bismuth transaction data
        """
        self.tx = tx
        self.txid = tx[5][:56] if len(tx) > 5 else ""

    def to_string(self):
        """Convert transaction to string representation."""
        return str(self.tx)

    def to_json(self, for_display=False):
        """
        Convert transaction to JSON format.

        Args:
            for_display: Whether to format for display (readable dates/amounts)

        Returns:
            dict: Transaction as dictionary
        """
        json_tx = dict(zip(self._tx_keys, self.tx))
        json_tx['txid'] = self.txid

        if json_tx.get('fee') == '':
            json_tx['fee'] = 0

        if for_display:
            json_tx['datetime'] = datetime.datetime.utcfromtimestamp(
                float(json_tx['timestamp'])
            ).strftime('%Y-%m-%d %H:%M:%S')
            json_tx['amount'] = AmountFormatter(float(json_tx['amount'])).to_string()
            json_tx['fee'] = AmountFormatter(float(json_tx['fee'])).to_string(leading=1)
            if json_tx['operation'] == '0':
                json_tx['operation'] = ''

        return json_tx


class AmountFormatter:
    """Format a BIS amount to string"""

    __slots__ = ['amount']

    def __init__(self, amount):
        """
        Initialize amount formatter.

        Args:
            amount: Amount value to format
        """
        self.amount = float(amount)

    def to_string(self, decimals=3, leading=0):
        """
        Convert amount to formatted string.

        Args:
            decimals: Number of decimal places
            leading: Minimum width for integer part

        Returns:
            str: Formatted amount string
        """
        try:
            if self.amount < 0.01:
                return "N/A"

            temp = round(self.amount, decimals)
            int_part, decimal_part = str(temp).split('.')

            # Pad decimal part to required length
            while len(decimal_part) < decimals:
                decimal_part += '0'

            # Format with leading spaces if needed
            formatted = "{integer: >{fill}}.{decimal}".format(
                integer=int_part,
                decimal=decimal_part,
                fill=leading
            )
            return formatted

        except Exception:
            return '0.000'


def format_timestamp(timestamp):
    """
    Format a Unix timestamp to readable date string.

    Args:
        timestamp: Unix timestamp (float or int)

    Returns:
        str: Formatted date string
    """
    try:
        return datetime.datetime.utcfromtimestamp(float(timestamp)).strftime('%Y-%m-%d %H:%M:%S UTC')
    except Exception:
        return str(timestamp)


def format_bis_amount(amount, decimals=8):
    """
    Format a BIS amount with proper decimal places.

    Args:
        amount: Amount value
        decimals: Number of decimal places (default 8 for full precision)

    Returns:
        str: Formatted amount
    """
    try:
        return f"{float(amount):.{decimals}f}".rstrip('0').rstrip('.')
    except Exception:
        return str(amount)


def validate_address_format(address):
    """
    Basic validation of address format.

    Args:
        address: Address string to validate

    Returns:
        bool: True if format looks valid
    """
    if not isinstance(address, str):
        return False

    if len(address) < 20:
        return False

    # Bis1 addresses start with 'Bis1'
    if address.startswith('Bis1'):
        return len(address) >= 25  # Minimum length for Bis1 addresses

    # Legacy addresses are typically longer
    return len(address) >= 50


if __name__ == "__main__":
    # Example usage
    print("Bismuth Format utilities example")

    # Test amount formatting
    amount = 123.456789
    formatter = AmountFormatter(amount)
    print(f"Amount {amount} formatted: {formatter.to_string()}")
    print(f"BIS amount: {format_bis_amount(amount)}")

    # Test timestamp formatting
    import time
    timestamp = time.time()
    print(f"Timestamp {timestamp} formatted: {format_timestamp(timestamp)}")

    # Test address validation
    test_addresses = [
        "Bis1TestAddress123456789",
        "invalidaddress",
        "f6c0363ca1c5aa28cc584252e65a63998493ff0a5ec1bb16beda9bac"  # Legacy format
    ]

    for addr in test_addresses:
        print(f"Address '{addr}' valid: {validate_address_format(addr)}")