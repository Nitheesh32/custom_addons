# -*- coding: utf-8 -*-
from datetime import date
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryBookHistory(models.Model):
    _name = 'library.book.history'
    _description = 'Library Circulation History'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'issued_date desc, id desc'

    member_id = fields.Many2one('library.membership', string='Member', required=True, tracking=True, ondelete='cascade')
    member_type = fields.Selection(related='member_id.member_type', string='Member Type', store=True, readonly=True)
    book_id = fields.Many2one('library.book', string='Book', required=True, tracking=True, ondelete='restrict')
    
    issued_date = fields.Date(string='Issue Date', default=fields.Date.today, required=True, tracking=True)
    due_date = fields.Date(string='Due Date', required=True, tracking=True)
    returned_date = fields.Date(string='Return Date', tracking=True)
    
    status = fields.Selection([
        ('issued', 'Issued'),
        ('returned', 'Returned'),
        ('lost', 'Lost'),
        ('damaged', 'Damaged')
    ], string='Status', default='issued', required=True, tracking=True)

    late_days = fields.Integer(string='Late Days', compute='_compute_late_days_and_fine', store=True)
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True
    )
    fine_amount = fields.Monetary(string='Fine Amount', compute='_compute_late_days_and_fine', store=True, currency_field='currency_id')
    last_reminder_date = fields.Date(string='Last Overdue Reminder Date', help='Date when the last overdue reminder email was sent to prevent daily spam')

    @api.depends('issued_date', 'due_date', 'returned_date', 'status')
    def _compute_late_days_and_fine(self):
        # Fetch configured fine rate per day
        fine_rate = float(self.env['ir.config_parameter'].sudo().get_param('library_management.fine_per_day', 5.0))
        today = fields.Date.today()
        for rec in self:
            days = 0
            if rec.due_date:
                if rec.status == 'returned' and rec.returned_date and rec.returned_date > rec.due_date:
                    days = (rec.returned_date - rec.due_date).days
                elif rec.status == 'issued' and today > rec.due_date:
                    days = (today - rec.due_date).days
            
            rec.late_days = max(0, days)
            rec.fine_amount = rec.late_days * fine_rate

    @api.constrains('issued_date', 'due_date', 'returned_date')
    def _check_dates(self):
        for rec in self:
            if rec.due_date and rec.issued_date and rec.due_date < rec.issued_date:
                raise ValidationError(_("Due Date (%s) cannot be earlier than Issue Date (%s).") % (rec.due_date, rec.issued_date))
            if rec.returned_date and rec.issued_date and rec.returned_date < rec.issued_date:
                raise ValidationError(_("Return Date (%s) cannot be earlier than Issue Date (%s).") % (rec.returned_date, rec.issued_date))

    @api.constrains('member_id', 'book_id', 'status')
    def _check_duplicate_active_issue(self):
        for rec in self:
            if rec.status == 'issued':
                duplicate = self.search([
                    ('id', '!=', rec.id),
                    ('member_id', '=', rec.member_id.id),
                    ('book_id', '=', rec.book_id.id),
                    ('status', '=', 'issued')
                ])
                if duplicate:
                    raise ValidationError(
                        _("This member (%s) has already issued '%s' and has not returned it yet.")
                        % (rec.member_id.name, rec.book_id.name)
                    )

    def action_return_book(self):
        for rec in self:
            if rec.status == 'issued':
                rec.write({
                    'returned_date': fields.Date.today(),
                    'status': 'returned'
                })
                # Re-check pending requests to auto-reserve for next waiting member
                rec.book_id._check_and_reserve_next_request()

    def action_mark_lost(self):
        for rec in self:
            rec.write({'status': 'lost'})

    def action_mark_damaged(self):
        for rec in self:
            rec.write({'status': 'damaged'})

    @api.model
    def _process_overdue_books(self):
        """Cron / Server action method to recalculate fines and send automated reminder emails."""
        today = fields.Date.today()
        overdue_records = self.search([
            ('status', '=', 'issued'),
            ('due_date', '<', today)
        ])
        
        # Trigger fine recomputation
        overdue_records._compute_late_days_and_fine()
        
        template = self.env.ref('library_management.mail_template_library_overdue_reminder', raise_if_not_found=False)
        for history in overdue_records:
            # Send email only if never sent or not sent today
            if template and history.member_id.email:
                if not history.last_reminder_date or history.last_reminder_date < today:
                    template.send_mail(history.id, force_send=True)
                    history.write({'last_reminder_date': today})
        
        return True
