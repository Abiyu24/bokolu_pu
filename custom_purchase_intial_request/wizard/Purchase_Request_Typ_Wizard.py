from odoo import models, fields, api, _
from odoo.exceptions import UserError


class PurchaseRequestTypeWizard(models.TransientModel):
    _name = 'purchase.request.type.wizard'
    _description = 'Purchase Request Type Selection Wizard'

    purchase_request_type = fields.Selection([
        ('local', 'Local Purchase Request'),
        ('foreign', 'Foreign Purchase Request'),
        ('direct', 'Direct Purchase Request')
    ], string='Purchase Request Type', required=True, default='local')

    market_analysis_id = fields.Many2one('custom.market.analysis', string='Market Analysis')
    vendor_id = fields.Many2one('res.partner', string='Vendor')

    def _create_local_purchase_request(self, market_analysis, winning_lines):
        """Create local purchase request"""
        local_pr_vals = {
            'requested_by': self.env.user.id,
            'request_date': fields.Date.today(),
            'purchase_type': 'local',
            'purpose': f'Created from Market Analysis: {market_analysis.marketing_reference}',
            'market_analysis_id': market_analysis.id,  # ADD THIS LINE
            'line_ids': [(0, 0, {
                'product_id': line.product_id.id,
                'quantity': line.quantity,
                'price_unit': line.price_unit,
                'uom_id': line.product_id.uom_id.id,
            }) for line in winning_lines]
        }

        # Add vendor if provided and model supports it
        if self.vendor_id and hasattr(self.env['local.purchase.request'], 'vendor_id'):
            local_pr_vals['vendor_id'] = self.vendor_id.id

        local_pr = self.env['local.purchase.request'].create(local_pr_vals)

        return {
            'type': 'ir.actions.act_window',
            'name': _('Local Purchase Request'),
            'res_model': 'local.purchase.request',
            'view_mode': 'form',
            'res_id': local_pr.id,
            'target': 'current',
        }

    @api.onchange('market_analysis_id')
    def _onchange_market_analysis_id(self):
        if self.market_analysis_id and self.market_analysis_id.vendor_id:
            self.vendor_id = self.market_analysis_id.vendor_id

    def action_create_purchase_request(self):
        self.ensure_one()

        # Validate vendor selection for foreign and direct types
       # if self.purchase_request_type in ['foreign', 'direct'] and not self.vendor_id:
           # raise UserError(_("Please select a vendor for %s purchase request.") % self.purchase_request_type)

        # Get winning products from market analysis
        winning_lines = self.market_analysis_id.line_ids.filtered(lambda line: line.winner == 'win')

        if not winning_lines:
            raise UserError(_("No winning products found. Please mark products as winners first."))

        # Call appropriate method based on selection
        if self.purchase_request_type == 'local':
            return self._create_local_purchase_request(self.market_analysis_id, winning_lines)
        elif self.purchase_request_type == 'foreign':
            return self._create_foreign_purchase_request(self.market_analysis_id, winning_lines)
        elif self.purchase_request_type == 'direct':
            return self._create_direct_purchase_request(self.market_analysis_id, winning_lines)

   
    def _create_foreign_purchase_request(self, market_analysis, winning_lines):
        """Create foreign purchase request"""
        foreign_pr_vals = {
            'requested_by': self.env.user.id,
            'request_date': fields.Date.today(),
            'purchase_type': 'foreign',
            'vendor_id': self.vendor_id.id,
            'purpose': f'Created from Market Analysis: {market_analysis.marketing_reference}',
            'market_analysis_id': market_analysis.id,  # ADD THIS LINE
            'line_ids': [(0, 0, {
                'product_id': line.product_id.id,
                'quantity': line.quantity,
                'price_unit': line.price_unit,
                'uom_id': line.product_id.uom_id.id,
            }) for line in winning_lines]
        }
        # Add vendor if provided and model supports it
        if self.vendor_id and hasattr(self.env['foreign.purchase.request'], 'vendor_id'):
           foreign_pr_vals['vendor_id'] = self.vendor_id.id

        foreign_pr = self.env['foreign.purchase.request'].create(foreign_pr_vals)

        return {
            'type': 'ir.actions.act_window',
            'name': _('Foreign Purchase Request'),
            'res_model': 'foreign.purchase.request',
            'view_mode': 'form',
            'res_id': foreign_pr.id,
            'target': 'current',
        }


    def _create_direct_purchase_request(self, market_analysis, winning_lines):
        """Create direct purchase request"""
        direct_pr_vals = {
            'requested_by': self.env.user.id,
            'request_date': fields.Date.today(),
            'vendor_id': self.vendor_id.id,
            'purchase_type': 'direct',
            'purpose': f'Created from Market Analysis: {market_analysis.marketing_reference}',
            'market_analysis_id': market_analysis.id,  # ADD THIS LINE
            'line_ids': [(0, 0, {
                'product_id': line.product_id.id,
                'quantity': line.quantity,
                'price_unit': line.price_unit,
                'uom_id': line.product_id.uom_id.id,
            }) for line in winning_lines]
        }

        direct_pr = self.env['without.rfq.local.purchase'].create(direct_pr_vals)

        return {
            'type': 'ir.actions.act_window',
            'name': _('Direct Purchase Request'),
            'res_model': 'without.rfq.local.purchase',
            'view_mode': 'form',
            'res_id': direct_pr.id,
            'target': 'current',
        }

    #