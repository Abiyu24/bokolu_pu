from odoo import models, fields, api, _
import logging
from odoo.exceptions import UserError
_logger = logging.getLogger(__name__)

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    market_analysis_request_id = fields.Many2one('custom.market.analysis', string="Market Analysis", readonly=True)
    market_analysis_reference = fields.Char(related='market_analysis_request_id.name', string="MA Reference", readonly=True, store=True)

    purchase_type = fields.Selection([
        ('local', 'Local Purchase'),
        ('foreign', 'Foreign Purchase'),
        ('direct', 'Direct Purchase'),

    ], string='Purchase Type', default='market_analysis')
    
    reference = fields.Char(string='REFERENCE', required=True, copy=False, readonly=True, default=lambda self: _("New"))
    custom_count = fields.Integer(string="Payment Request", compute='_compute_custom_count')
    payment_request_id = fields.Many2one('market_analysis.payment.request', string="Payment Request")

    @api.model
    def create(self, vals):
        """Override create method to set unique reference for purchase order and purchase type based on context."""
        if vals.get('reference', _('New')) == _('New'):
            vals['reference'] = self.env['ir.sequence'].next_by_code('purchase.order') or _('New')

        context_purchase_type = self.env.context.get('purchase_type')
        if context_purchase_type == 'market_analysis':
            vals['purchase_type'] = 'market_analysis'
        order = super(PurchaseOrder, self).create(vals) 
        if order.purchase_type == 'market_analysis':
            order.name = self.env['ir.sequence'].next_by_code('custom.market.analysis.sequence') or '/'
        return order
    
    
    def custom_create_function(self):
        """ Create a payment request for the purchase order each time the button is clicked. """
        for rec in self:
           
            if not rec.partner_id:
                raise UserError(_("The partner (Vendor) must be set before creating a payment request."))

           
            total_amount = rec.amount_total

           
            payment_request_details = self.env['market_analysis.payment.request'].create({
                'name': 'Payment Request %s' % rec.name,
                'purchase_order_id': rec.id,  
                'vendor_id': rec.partner_id.id,  
                'partner_id': rec.partner_id.id, 
                'total_amount': total_amount, 
            })
            
           
            rec.payment_request_id = payment_request_details.id
            
            
            rec.custom_count += 1

    def action_view_create_payment(self):
        """ Opens the list of related Payment Requests for the Purchase Order. """
        self.ensure_one()
        
        
        payment_requests = self.env['market_analysis.payment.request'].search([
            ('purchase_order_id', '=', self.id)
            
        ])
        
       
        return {
            'type': 'ir.actions.act_window',
            'name': _('Payment Requests (%d)' % len(payment_requests)),  
            'res_model': 'market_analysis.payment.request',
            'view_mode': 'tree,form',
            'domain': [('purchase_order_id', '=', self.id)],
            'target': 'current',
        }

    
    @api.depends('payment_request_id')  
    def _compute_custom_count(self):
        """ Compute the count of related Payment Requests. """
        for record in self:
            record.custom_count = len(self.env['market_analysis.payment.request'].search([
                ('purchase_order_id', '=', record.id)
            ]))