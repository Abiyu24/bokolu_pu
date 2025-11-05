from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError

class MarketAnalysis(models.Model):
    _name = 'custom.market.analysis'
    _description = 'Market Analysis'
    _inherit = ["mail.thread", "mail.activity.mixin", "analytic.mixin"]
    _rec_name = 'marketing_reference'

    name = fields.Char(string="Market Analysis Name")
    marketing_reference = fields.Char(string='REFERENCE', required=True, copy=False, readonly=True, default=lambda self: _("New"))
    purchase_request_id = fields.Many2one('purchase.request.initial', string="Purchase Request", readonly=True)
    requested_by = fields.Many2one('res.users', string='Requested By', default=lambda self: self.env.user , tracking=True)
    approved_by = fields.Many2one('res.users', string='Approved By' , tracking=True)
    request_date = fields.Date(string='Request Date', default=fields.Date.today , tracking=True)
    line_ids = fields.One2many('custom.market.analysis.line', 'request_id', string='Products')
    order_id = fields.Many2one('purchase.order', string='Order Reference', ondelete='cascade')
    #pr_request_count = fields.Integer(string=".", compute='_compute_pr_count')
    purchase_request_count = fields.Integer(string="Purchase Request Count", compute='_compute_purchase_request_count')
    local_request_count = fields.Integer(string="Local Purchase Requests", compute="_compute_purchase_request_count")
    foreign_request_count = fields.Integer(string="Foreign Purchase Requests", compute="_compute_purchase_request_count")
    direct_request_count = fields.Integer(string="Direct Purchase Requests", compute="_compute_purchase_request_count")
    show_create_po_button = fields.Boolean(string="Show Create PO Button", default=True)
    # total_amount = fields.Float(string='Total Amount', compute='_compute_total_amount', store=True)
    winner_detail_ids = fields.One2many(
        'market_analysis.winner.detail', 'purchase_request_id', string="Winner Details", compute="_compute_winner_details", store=True
    )
    
    po_ids = fields.One2many('purchase.order', 'market_analysis_request_id', string='POs')
    market_analysis_po_created = fields.Boolean(string="PO Created", default=False)

    supplier_id = fields.Many2one('res.partner', string='Supplier')
    # marketing_reference = fields.Char(string='Marketing Reference')
    user_id = fields.Many2one('res.users', string='Prepared By', default=lambda self: self.env.user)
    create_date = fields.Datetime(string='Creation Date', default=fields.Datetime.now)


    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('verify', 'Verified'),
        ('cancelled', 'Cancelled'),
    ], default='draft', string='Status', tracking=True)

    def action_request(self):
        self.state = 'request'

    def action_verify(self):
        self.state = 'verify'

    def action_cancel(self):
        self.state = 'cancelled'

    def action_reset_to_draft(self):
        """ Resets the Market Analysis back to draft state and clears the winners. """
        self.ensure_one()
        
        # Reset the state to 'draft'
        self.write({'state': 'draft'})

        # Clear all winner selections in the market analysis lines
        self.line_ids.write({'winner': False})

        # Remove all winner details
        self.winner_detail_ids.unlink()

    @api.depends()
    def _compute_purchase_request_count(self):
        """Compute the count of each request type."""
        for record in self:
            record.local_request_count = self.env['local.purchase.request'].search_count(
                [('market_analysis_id', '=', record.id)])
            record.foreign_request_count = self.env['foreign.purchase.request'].search_count(
                [('market_analysis_id', '=', record.id)])
            record.direct_request_count = self.env['without.rfq.local.purchase'].search_count(
                [('market_analysis_id', '=', record.id)])
            record.purchase_request_count = record.local_request_count + record.foreign_request_count + record.direct_request_count

    def action_view_local_requests(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Local Purchase Requests'),
            'res_model': 'local.purchase.request',
            'view_mode': 'tree,form',
            'domain': [('market_analysis_id', '=', self.id)],
        }

    def action_view_foreign_requests(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Foreign Purchase Requests'),
            'res_model': 'foreign.purchase.request',
            'view_mode': 'tree,form',
            'domain': [('market_analysis_id', '=', self.id)],
        }

    def action_view_direct_requests(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Direct Purchase Requests'),
            'res_model': 'without.rfq.local.purchase',
            'view_mode': 'tree,form',
            'domain': [('market_analysis_id', '=', self.id)],
        }
   
   
    
    @api.model
    def create(self, vals):
        if vals.get('marketing_reference', _("New")) == _("New"):
            vals['marketing_reference'] = self.env['ir.sequence'].next_by_code('custom.market.analysis') or _("New")
        return super(MarketAnalysis, self).create(vals)
    

    @api.depends()
    def _compute_winner_details(self):
        for rfq in self:
            rfq.winner_detail_ids = [(5, 0, 0)]  
            for detail in self.env['market_analysis.winner.detail'].search([('purchase_request_id', '=', rfq.id)]):
                rfq.winner_detail_ids += [(4, detail.id)]

    def action_open_pr_wizard(self):
        """Open the purchase request type selection wizard"""
        self.ensure_one()

        # Verify the record is in the correct state
        if self.state != 'verify':
            raise UserError(_("You can only create purchase requests from verified market analysis."))

        # Verify there are winning products
        winning_lines = self.line_ids.filtered(lambda line: line.winner == 'win')
        if not winning_lines:
            raise UserError(_("No winning products found. Please mark products as winners first."))

        # Use the reference-based wizard
        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Purchase Request',
            'res_model': 'purchase.request.type.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_market_analysis_id': self.id,
            }
        }
                    
    def action_view_purchase_requests(self):
        """Open a dashboard view of all related Purchase Requests"""
        self.ensure_one()

        # Get counts for each type
        local_count = self.env['local.purchase.request'].search_count([('market_analysis_id', '=', self.id)])
        foreign_count = self.env['foreign.purchase.request'].search_count([('market_analysis_id', '=', self.id)])
        direct_count = self.env['without.rfq.local.purchase'].search_count([('market_analysis_id', '=', self.id)])

        total_count = local_count + foreign_count + direct_count

        if total_count == 0:
            raise UserError(_("There are no Purchase Requests created yet."))

        # Create action to show purchase requests
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Requests from Market Analysis'),
            'res_model': 'local.purchase.request',
            'view_mode': 'tree,form',
            'domain': [('market_analysis_id', '=', self.id)],
            'context': {
                'create': False,  # Disable creation from this view
                'search_default_market_analysis_id': self.id
            },
            'target': 'current',
        }
    
    
    def action_compute_winner(self):
        """Automatically mark the line with the lowest unit price as the winner for each product."""
        for record in self:
            # Validate that all lines have a vendor and a valid unit price
            for line in record.line_ids:
                if not line.vendor_id:
                    raise UserError("Please enter a Supplier for each line before Mark Products.")
                if line.price_unit <= 0:
                    raise UserError("Please enter a valid unit price for each line before computing the winner.")

            product_winner_map = {}  # Dictionary to track the lowest price per product

            # Determine the lowest price per product
            for line in record.line_ids:
                product = line.product_id
                if product not in product_winner_map or line.price_unit < product_winner_map[product].price_unit:
                    product_winner_map[product] = line

            # Mark the winner lines and others as 'lost'
            for product, winning_line in product_winner_map.items():
                winning_line.action_accept()  # Mark this line as the winner
                
                # Mark all other lines for the same product as 'lost'
                record.line_ids.filtered(lambda l: l.product_id == product and l != winning_line).action_refuse()

                 # Create winner details
            self.env['market_analysis.winner.detail'].create({
                'purchase_request_id': record.id,
                'vendor_id': winning_line.vendor_id.id,  # Ensure it's a valid Many2one field
                'product_id': winning_line.product_id.id,
                'quantity': winning_line.quantity,  # Ensure this field exists in winner.detail
            })

        return True

   
          

   
    
    
   
   


class MarketAnalysisLine(models.Model):
    _name = 'custom.market.analysis.line'
    _description = 'Market Analysis Line'
    _order = 'sequence'

    request_id = fields.Many2one('custom.market.analysis', string='Request Reference', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True, readonly=True)
    quantity = fields.Float(string='Quantity', )
    price_unit = fields.Float(string='Unit Price')
    vendor_id = fields.Many2one('res.partner', string="Supplier")
    country_id = fields.Many2one('res.country', string="Country")
    created_by = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user)
    winner = fields.Selection([('win', 'Win'), ('lost', 'Lost')], string="Winner")

   
    sequence = fields.Integer(string='Sequence', required=True)
    #product_id = fields.Many2one("product.product", string="Product")
    pack_size = fields.Char(string="Pack Size")
    unit_price = fields.Float(string="Unit Price")
    country_of_origin = fields.Char(string="Country of Origin")

    @api.depends('product_id')
    def _compute_uom_id(self):
        for rec in self:
            rec.uom_id = rec.product_id.uom_id if rec.product_id else False
            
    def action_accept(self):
        
        self.ensure_one()
        
        # Check if RFQ state is draft; if so, do not proceed
        if self.request_id.state != 'verify':
            raise ValidationError(_("You cannot accept until approved"))

        # Check for missing fields
        missing_fields = []
        for line in self.request_id.line_ids:
            if not line.vendor_id:
                missing_fields.append(f"Vendor (Product: {line.product_id.name})")
            if not line.price_unit:
                missing_fields.append(f"Unit Price (Product: {line.product_id.name})")
            

        if missing_fields:
            raise ValidationError(_("The following fields are missing for the products:\n%s" % "\n".join(missing_fields)))

        # Set current line as winner and others with same product as lost
        self.winner = 'win'
        self.sudo().search([
            ('request_id', '=', self.request_id.id),
            ('product_id', '=', self.product_id.id),
            ('id', '!=', self.id)
        ]).write({'winner': 'lost'})

    def action_refuse(self):
        """Mark this line as lost."""
        if self.request_id.state == 'draft':
            raise ValidationError(_("You cannot refuse until approved"))
        self.winner = 'lost'
    
    
    @api.constrains('winner')
    def _check_winner(self):
        
        for line in self:
            if line.winner == 'win':
                win_count = self.env['custom.market.analysis.line'].search_count([
                    ('request_id', '=', line.request_id.id),
                    ('product_id', '=', line.product_id.id),
                    ('winner', '=', 'win')
                ])
                if win_count > 1:
                    raise ValidationError(_("You cannot select more than one 'Win' for the same product in this MAR."))
                
    def unlink(self):
        for line in self:
            if line.request_id.state != 'draft':
                raise ValidationError(_("You can only delete lines when the RFQ is in draft state."))
        return super(MarketAnalysisLine, self).unlink()
            


class RFQWinnerDetail(models.Model):
    _name = 'market_analysis.winner.detail'
    _description = 'RFQ Winner Detail'

    purchase_request_id = fields.Many2one('custom.market.analysis', string="MRA", required=True)
    vendor_id = fields.Many2one('res.partner', string="Vendor")
    product_id = fields.Many2one('product.product', string="Product")
    quantity = fields.Float(string="Quantity", required=True)