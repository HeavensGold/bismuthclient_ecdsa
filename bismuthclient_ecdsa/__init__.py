"""BismuthClient ECDSA - ECDSA-enabled Bismuth client with Bis1 address support."""

__version__ = '0.1.0'
__author__ = 'EggdraSyl Bismuth Foundation'
__email__ = 'dev@eggpool.net'

from .bismuth_ecdsa_client import BismuthClientECDSA
from .bismuth_ecdsa_wallet import BismuthECDSAWallet
from .bismuth_address import BismuthAddress

__all__ = ['BismuthClientECDSA', 'BismuthECDSAWallet', 'BismuthAddress']