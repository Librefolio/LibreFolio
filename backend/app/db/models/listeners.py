"""Event listeners of the models: ``updated_at`` refreshed on every update.

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

from sqlalchemy import (
    event,
)

from backend.app.db.models.assets import Asset, AssetEnrichers, AssetProviderAssignment
from backend.app.db.models.brokers import Broker, BrokerUserAccess
from backend.app.db.models.market_data import FxConversionRoute
from backend.app.db.models.transactions import Transaction
from backend.app.db.models.users import UserSettings
from backend.app.utils.datetime_utils import utcnow

# ============================================================================
# EVENT LISTENERS
# ============================================================================


@event.listens_for(Broker, "before_update")
@event.listens_for(Asset, "before_update")
@event.listens_for(Transaction, "before_update")
@event.listens_for(AssetProviderAssignment, "before_update")
@event.listens_for(FxConversionRoute, "before_update")
@event.listens_for(UserSettings, "before_update")
@event.listens_for(BrokerUserAccess, "before_update")
@event.listens_for(AssetEnrichers, "before_update")
def receive_before_update(_mapper, _connection, target):
    """Update updated_at timestamp on update."""
    target.updated_at = utcnow()
