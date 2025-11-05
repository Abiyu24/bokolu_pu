from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

class PurchaseRequestInitial(models.Model):
    _name = 'purchase.request.initial'
    _description = 'Purchase Request Initial'
    _inherit = ["mail.thread", "mail.activity.mixin", "analytic.mixin"]
    _rec_name = 'reference'

    name = fields.Char(string='PR Name')
    market_analysis_ids = fields.One2many('custom.market.analysis', 'purchase_request_id', string='MRAs') 
    reference = fields.Char(string='REFERENCE', required=True, copy=False, readonly=True, default=lambda self: _("New"))
    requested_by = fields.Many2one('res.users', string='Requested By', default=lambda self: self.env.user , tracking=True)
    approved_by = fields.Many2one('res.users', string='Approved By' , tracking=True)
    request_date = fields.Date(string='Request Date', default=fields.Date.today , tracking=True)
    line_ids = fields.One2many('purchase.request.initial.line', 'request_id', string='Products')
    purpose = fields.Char(string="Purpose")
    reason_for_cancel = fields.Char(string="Reason For Cancel")
    market_analysis_created = fields.Boolean(string="Market Analysis Created", default=False)
    market_analysis_count = fields.Integer(string="Market Analysis Count", compute="_compute_market_analysis_count", store=True)
    show_create_market_analysis_button = fields.Boolean(compute="_compute_show_create_market_analysis_button", string="Show Create MRA Button")
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('verify', 'Verified'),
        ('cancelled', 'Cancelled'),
    ], default='draft', string='Status', tracking=True)

          
    def schedule_activity_for_group(self, group_xml_id, summary, note):
        """Schedule an activity for all users in the specified group."""
        group = self.env.ref(group_xml_id)
        for user in group.users:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id,
                summary=summary,
                note=note,
            )
    
    
    
    def action_request(self):
        self.state = 'request'
        self.schedule_activity_for_group(
            'custom_purchase_order.group_local_purchase_request_pm_manager',
            summary="Local Purchase Request Submitted",
            note="A local purchase request has been submitted and requires review."
        )

    def action_verify(self):
        self.state = 'verify'

    def action_cancel(self):
        self.state = 'cancelled'

    def action_reset_to_draft(self):
        self.state = 'draft'

    @api.model
    def create(self, vals):
        if vals.get('reference', _("New")) == _("New"):
            vals['reference'] = self.env['ir.sequence'].next_by_code('purchase.request.initial') or _("New")
        return super(PurchaseRequestInitial, self).create(vals)

        
    def schedule_activity_for_group(self, group_xml_id, summary, note):
        """Schedule an activity for all users in the specified group."""
        group = self.env.ref(group_xml_id)
        for user in group.users:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id,
                summary=summary,
                note=note,
            )
    
    
    @api.depends('state')
    def _compute_show_create_market_analysis_button(self):
        for record in self:
            record.show_create_market_analysis_button = (record.state == 'verify') and not record.market_analysis_created

    def create_market_analysis(self):
        self.ensure_one()
        if self.state != 'verify':
            raise ValidationError(_("You cannot create a Market Analysis unless the request is Verified."))
        
        market_analysis = self.env['custom.market.analysis'].create({
            
            'request_date': self.request_date,
            'requested_by': self.requested_by.id,
            'approved_by': self.approved_by.id,
            'purchase_request_id': self.id,
        })
        
        for line in self.line_ids:
            
            if not line.product_id or not line.uom_id:
                raise ValidationError(_("Product or UOM is missing for product line %s" % line.product_id.name))
            
            self.env['custom.market.analysis.line'].create({
                'request_id': market_analysis.id,
                'product_id': line.product_id.id,
                'uom_id': line.uom_id.id,
            })
        
        self.market_analysis_created = True
        return True

    def return_list(self):
        self.ensure_one()
        market_analysis_count = self.env['custom.market.analysis'].search_count([('purchase_request_id', '=', self.id)])
        if market_analysis_count == 0:
            raise UserError(_("There are no Market Analysis created yet."))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Related Market Analysis',
            'res_model': 'custom.market.analysis',
            'view_mode': 'tree,form',
            'domain': [('purchase_request_id', '=', self.id)],
            'target': 'current',
        }

    @api.depends('market_analysis_ids')
    def _compute_market_analysis_count(self):
        for record in self:
            record.market_analysis_count = len(record.market_analysis_ids)


class PurchaseRequestInitialLine(models.Model):
    _name = 'purchase.request.initial.line'
    _description = 'Purchase Request Initial Line'

    request_id = fields.Many2one('purchase.request.initial', string='Request Reference', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True, readonly=True)

    @api.depends('product_id')
    def _compute_uom_id(self):
        for rec in self:
            rec.uom_id = rec.product_id.uom_id if rec.product_id else False