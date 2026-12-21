"""Real connector backend: OAuth+PKCE, encrypted tokens, provider clients."""
from .oauth import NotConfigured, OAuthError, OAuthFlow
from .registry import REGISTRY, get_spec
from .service import ApprovalRequired, ConnectorService
from .vault import TokenVault, VaultError, generate_master_key

__all__ = ["REGISTRY", "get_spec", "OAuthFlow", "OAuthError",
           "NotConfigured", "TokenVault", "VaultError",
           "generate_master_key", "ConnectorService", "ApprovalRequired"]
