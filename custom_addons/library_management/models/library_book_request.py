# -*- coding: utf-8 -*-
from datetime import timedelta
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class LibraryBookRequest(models.Model):
    _name = 'library.book.request'
    _description = 'Library Book Reservation Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'requested_date asc, id asc'

    member_id = fields.Many2one('library.membership', string='Member', required=True, tracking=True, ondelete='cascade')
    member_type = fields.Selection(related='member_id.member_type', string='Member Type', store=True, readonly=True)
    book_id = fields.Many2one('library.book', string='Book', required=True, tracking=True, ondelete='restrict')
    requested_date = fields.Date(string='Requested Date', default=fields.Date.today, required=True, tracking=True)
    
    status = fields.Selection([
        ('requested', 'Requested'),
        ('approved', 'Approved'),
        ('reserved', 'Reserved (Ready for Pickup)'),
        ('issued', 'Issued'),
        ('cancelled', 'Cancelled'),
        ('rejected', 'Rejected')
    ], string='Status', default='requested', required=True, tracking=True)

    _sql_constraints = [
        ('check_requested_date', 'CHECK(requested_date IS NOT NULL)', 'Request date must be provided.')
    ]

    @api.constrains('member_id', 'book_id', 'status')
    def _check_duplicate_active_request(self):
        for rec in self:
            if rec.status in ['requested', 'approved', 'reserved']:
                duplicate = self.search([
                    ('id', '!=', rec.id),
                    ('member_id', '=', rec.member_id.id),
                    ('book_id', '=', rec.book_id.id),
                    ('status', 'in', ['requested', 'approved', 'reserved'])
                ])
                if duplicate:
                    raise ValidationError(_("You have already requested this book (%s). Duplicate active requests are not allowed.") % rec.book_id.name)

    def _check_manager_permission(self):
        if not self.env.user.has_group('library_management.group_library_manager'):
            raise UserError(_("Security Error: Only a Library Manager has the permission to approve or reject book requests."))

    def action_approve(self):
        self._check_manager_permission()
        for rec in self:
            if rec.status != 'requested':
                raise UserError(_("Only requests in 'Requested' status can be approved."))
            rec.status = 'approved'
            # If copies are available right now, automatically reserve
            if rec.book_id.available_copies > 0:
                rec.status = 'reserved'

    def action_reserve(self):
        for rec in self:
            if rec.status not in ['approved', 'requested']:
                raise UserError(_("Only requested or approved items can be reserved."))
            if rec.book_id.available_copies <= 0 and rec.status != 'reserved':
                raise ValidationError(_("No available copy to reserve for '%s'.") % rec.book_id.name)
            rec.status = 'reserved'

    def action_issue_reserved_book(self):
        """Convert reserved request into an issued circulation history."""
        for rec in self:
            if rec.status != 'reserved':
                raise UserError(_("Only reserved requests can be issued directly."))
            
            borrow_days = int(self.env['ir.config_parameter'].sudo().get_param('library_management.default_borrow_days', 14))
            due_date = fields.Date.today() + timedelta(days=borrow_days)
            
            # Create circulation history
            self.env['library.book.history'].create({
                'member_id': rec.member_id.id,
                'book_id': rec.book_id.id,
                'issued_date': fields.Date.today(),
                'due_date': due_date,
                'status': 'issued'
            })
            rec.status = 'issued'

    def action_cancel(self):
        for rec in self:
            if rec.status == 'issued':
                raise UserError(_("Cannot cancel an already issued request."))
            rec.status = 'cancelled'
            # If was reserved, check next waiting queue
            if rec.status == 'reserved':
                rec.book_id._check_and_reserve_next_request()

    def action_reject(self):
        self._check_manager_permission()
        for rec in self:
            if rec.status not in ['requested', 'approved']:
                raise UserError(_("Only requested or approved items can be rejected."))
            rec.status = 'rejected'
