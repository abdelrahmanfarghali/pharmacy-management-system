# models/res_partner.py

from odoo import models, _
from odoo.exceptions import UserError


class ResPartner(models.Model):
    """
    Extend res.partner with delete restriction.
    Only managers (group_restricted_delete_manager) may delete partners.
    """

    _name = "res.partner"
    _inherit = ["res.partner", "restricted.delete.mixin"]

    def _before_unlink_check(self):
        """Extra business rule: never delete partners with active sale orders."""
        if self.env["sale.order"].search_count(
            [("partner_id", "in", self.ids), ("state", "not in", ["cancel", "draft"])]
        ):
            raise UserError(
                _(
                    "Cannot delete a partner with active sale orders. "
                    "Archive the partner instead."
                )
            )