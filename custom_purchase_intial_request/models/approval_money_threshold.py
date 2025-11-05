from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ApprovalThreshold(models.Model):
    _name = 'payment_approval.threshold'
    _description = 'Approval Threshold for Amounts'

    name = fields.Char(string="name")
    amount_limit = fields.Float(string="Approval Limit", required=True, help="The maximum amount allowed for automatic approval.")
