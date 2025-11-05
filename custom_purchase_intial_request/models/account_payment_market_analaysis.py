from odoo import models, fields, api
from odoo.exceptions import ValidationError

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    payment_request_reference = fields.Char(string='Payment Request Reference', readonly=True)
    effective_date = fields.Date(string='Request Date', default=fields.Date.today)
    bank_reference = fields.Char(string='Payment Request Reference', readonly=True)
    cheque_reference = fields.Char(string='Payment Request Reference', readonly=True)

