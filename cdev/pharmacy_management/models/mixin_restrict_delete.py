"""
RestrictDeleteMixin
───────────────────
A reusable ORM mixin that enforces delete restrictions based on group membership.
Provides a two-layer guard:
  1. A declarative `_delete_group_xmlid` attribute per inheriting model.
  2. An optional pre-delete hook `_before_unlink_check()` for custom business rules.

Usage:
    class SaleOrder(models.Model, RestrictDeleteMixin):
        _name = 'sale.order'
        _inherit = ['sale.order', 'restricted.delete.mixin']
        _delete_group_xmlid = 'restricted_delete.group_restricted_delete_manager'
"""

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError
import logging

_logger = logging.getLogger(__name__)


class RestrictDeleteMixin(models.AbstractModel):
    """
    Abstract mixin — inherit this in any model that needs delete restriction.

    Class-level attributes
    ──────────────────────
    _delete_group_xmlid : str
        Full XML ID of the group that is allowed to delete.
        Defaults to the module's built-in manager group.
    _delete_audit_log : bool
        When True, every successful delete by a manager is logged at INFO level.
        Defaults to True.
    """

    _name = "restricted.delete.mixin"
    _description = "Delete Restriction Mixin"

    # ── Configurable per inheriting model ──────────────────────────────
    _delete_group_xmlid: str = (
        "pharmacy_management.group_restricted_delete_manager"
    )
    _delete_audit_log: bool = True

    # ── Internal helpers ───────────────────────────────────────────────

    def _user_can_delete(self) -> bool:
        """Return True if the current user belongs to the allowed delete group."""
        try:
            # has_group() resolves the full implied-group hierarchy correctly.
            return self.env.user.has_group(self._delete_group_xmlid)
        except ValueError:
            # XML ID not found — fail closed (deny by default).
            _logger.error(
                "RestrictDeleteMixin: XML ID '%s' not found. "
                "Delete denied for safety.",
                self._delete_group_xmlid,
            )
            return False

    def _before_unlink_check(self):
        """
        Hook for custom pre-delete business rules.
        Override in the inheriting model — raise UserError to abort deletion.

        Example:
            def _before_unlink_check(self):
                if any(r.state == 'done' for r in self):
                    raise UserError(_("Cannot delete confirmed records."))
        """

    # ── ORM override ───────────────────────────────────────────────────

    def unlink(self):
        """
        Override unlink to enforce group-based delete restriction.

        Raises
        ──────
        AccessError
            When the current user is not in the allowed manager group.
        UserError
            When a custom business rule in `_before_unlink_check` fails.
        """
        if not self._user_can_delete():
            raise AccessError(
                _(
                    "You do not have permission to delete records.\n"
                    "Please contact your manager to perform this action."
                )
            )

        # Run optional business-rule checks before deletion.
        self._before_unlink_check()

        if self._delete_audit_log:
            _logger.info(
                "AUDIT | Model=%s | User=%s (id=%s) | Deleting IDs=%s",
                self._name,
                self.env.user.name,
                self.env.user.id,
                self.ids,
            )

        return super().unlink()