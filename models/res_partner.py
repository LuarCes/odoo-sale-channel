from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

class ResPartner(models.Model):
    _inherit = "res.partner"

    credit_control = fields.Boolean(string="Control de crédito")
    credit_group_ids = fields.Many2many(
        "sale.credit.group",
        "sale_credit_group_partner_rel",
        "partner_id",
        "group_id",
        string="Grupos de crédito",
    )

    @api.constrains("credit_control", "credit_group_ids")
    def _check_credit_groups(self):
        for partner in self:
            if not partner.credit_control:
                continue
            if not partner.credit_group_ids:
                raise ValidationError(
                    _("Un cliente con control de crédito debe tener al menos un grupo de crédito.")

                )
            channels = partner.credit_group_ids.channel_id
            if len(channels) < len(partner.credit_group_ids):
                raise ValidationError(
                    _("El cliente no puede estar en más de un grupo de crédito del mismo canal.")
                )