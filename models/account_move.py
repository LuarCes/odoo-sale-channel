from odoo import fields, models 

class AccountMove(models.Model):
    _inherit = "account.move"

    channel_id = fields.Many2one(
        "sale.channel",
        string="Canal de venta",
        readonly=True,
        copy=False,
    )