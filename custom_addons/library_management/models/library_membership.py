# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryMembership(models.Model):
    _name = 'library.membership'
    _description = 'Library Member'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'reference_number desc, name'

    name = fields.Char(string='Member Name', required=True, tracking=True, help='Full name of the library member')
    reference_number = fields.Char(
        string='Reference Number',
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        help='Auto-generated unique membership ID'
    )
    member_type = fields.Selection([
        ('student', 'Student'),
        ('staff', 'Staff'),
        ('teacher', 'Teacher')
    ], string='Member Type', required=True, default='student', tracking=True)
    
    email = fields.Char(string='Email Address', tracking=True, help='Contact email for notices and overdue reminders')
    phone = fields.Char(string='Phone Number', tracking=True, help='Contact phone number')
    photo = fields.Binary(string='Member Photo', attachment=True, help='Profile image of the member')

    # Student-specific fields
    standard = fields.Char(string='Class / Standard', help='Grade/Standard (e.g. 10th Standard, Year 2)')
    division = fields.Char(string='Division / Section', help='Section (e.g. A, B, C)')

    # Staff-specific fields
    job_position = fields.Char(string='Job Position', help='Job position or role within the institution')

    # Teacher-specific fields
    department = fields.Char(string='Department', help='Academic department (e.g. Computer Science, Mathematics)')
    designation = fields.Char(string='Designation', help='Academic title (e.g. Assistant Professor, Lecturer, HOD)')

    book_history_ids = fields.One2many('library.book.history', 'member_id', string='Borrowing History')
    book_request_ids = fields.One2many('library.book.request', 'member_id', string='Book Requests')
    
    active_issued_count = fields.Integer(string='Active Borrowed Books', compute='_compute_active_issued_count')
    total_fines_due = fields.Monetary(string='Total Unpaid Fines', compute='_compute_total_fines_due', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)

    _sql_constraints = [
        ('reference_uniq', 'unique(reference_number)', 'Membership Reference Number must be unique!')
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference_number', _('New')) == _('New'):
                vals['reference_number'] = self.env['ir.sequence'].next_by_code('library.membership.seq') or _('New')
        return super().create(vals_list)

    @api.depends('book_history_ids.status')
    def _compute_active_issued_count(self):
        for member in self:
            member.active_issued_count = len(member.book_history_ids.filtered(lambda h: h.status == 'issued'))

    @api.depends('book_history_ids.fine_amount', 'book_history_ids.status')
    def _compute_total_fines_due(self):
        for member in self:
            member.total_fines_due = sum(member.book_history_ids.mapped('fine_amount'))

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if not rec.name or not rec.name.strip():
                raise ValidationError(_("Member name cannot be empty."))

    @api.constrains('email')
    def _check_email_format(self):
        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        for rec in self:
            if rec.email and not re.match(email_regex, rec.email.strip()):
                raise ValidationError(_("Please enter a valid email address for %s.") % rec.name)

    @api.constrains('phone')
    def _check_phone_format(self):
        phone_regex = r'^[+]?[\d\s\-\(\)]{7,20}$'
        for rec in self:
            if rec.phone and not re.match(phone_regex, rec.phone.strip()):
                raise ValidationError(_("Please enter a valid phone number for %s.") % rec.name)

    def name_get(self):
        result = []
        for rec in self:
            name = f"[{rec.reference_number}] {rec.name}" if rec.reference_number and rec.reference_number != _('New') else rec.name
            result.append((rec.id, name))
        return result

    def action_issue_book_wizard(self):
        self.ensure_one()
        return {
            'name': _('Issue Book to %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'library.issue.book.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_membership_id': self.id,
            }
        }

    def action_return_book_wizard(self):
        self.ensure_one()
        return {
            'name': _('Return Book from %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'library.return.book.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_membership_id': self.id,
            }
        }

    def action_request_book_wizard(self):
        self.ensure_one()
        return {
            'name': _('Request Book for %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'library.book.request.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_membership_id': self.id,
            }
        }
