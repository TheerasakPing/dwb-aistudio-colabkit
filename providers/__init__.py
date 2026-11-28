"""Generation provider registry. Providers prepare immutable, auditable job snapshots."""
from .h3_colab import H3ColabProvider


def get_provider(provider_id):
    providers = {"h3-colab": H3ColabProvider}
    try:
        return providers[provider_id]()
    except KeyError as exc:
        raise ValueError("ไม่รู้จัก Generation Provider") from exc


def available_providers():
    provider = H3ColabProvider()
    return [provider.public_descriptor()]
