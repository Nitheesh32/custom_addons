# -*- coding: utf-8 -*-
from datetime import timedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

class LibraryIssueBookWizard(models.TransientModel):
    _name = 'library.issue.book.wizard'
    _description = 'Issue Book Wizard'

    membership_id = fields.Many2one('library.membership', string='Member', required=True)
    book_ids = fields.Many2many(
        'library.book',
        'issue_book_wizard_book_rel',
        'wizard_id',
        'book_id',
        string='Books to Issue',
        required=True
    )
    issue_date = fields.Date(string='Issue Date', default=fields.Date.today, required=True)
    due_date = fields.Date(string='Due Date', required=True, default=lambda self: self._default_due_date())

    @api.model
    def _default_due_date(self):
        borrow_days = int(self.env['ir.config_parameter'].sudo().get_param('library_management.default_borrow_days', 14))
        return fields.Date.today() + timedelta(days=borrow_days)

    @api.constrains('issue_date', 'due_date')
    def _check_dates(self):
        for rec in self:
            if rec.due_date and rec.issue_date and rec.due_date < rec.issue_date:
                raise ValidationError(_("Due Date cannot be earlier than Issue Date."))

    def action_issue_books(self):
        self.ensure_one()
        if not self.book_ids:
            raise UserError(_("Please select at least one book to issue."))

        history_obj = self.env['library.book.history']
        
        for book in self.book_ids:
            # 1. Validation: Duplicate active issue
            active_issue = history_obj.search([
                ('member_id', '=', self.membership_id.id),
                ('book_id', '=', book.id),
                ('status', '=', 'issued')
            ], limit=1)
            if active_issue:
                raise ValidationError(
                    _("This member (%s) has already issued this book ('%s') and has not returned it yet.")
                    % (self.membership_id.name, book.name)
                )

            # 2. Validation: Available copies
            if book.available_copies <= 0:
                raise ValidationError(
                    _("No available copies are currently available for this book: '%s'.")
                    % book.name
                )

            # 3. Create Circulation Record
            history_obj.create({
                'member_id': self.membership_id.id,
                'book_id': book.id,
                'issued_date': self.issue_date,
                'due_date': self.due_date,
                'status': 'issued',
            })

            # Check if this member had a reserved request for this book and mark it issued
            reserved_req = self.env['library.book.request'].search([
                ('member_id', '=', self.membership_id.id),
                ('book_id', '=', book.id),
                ('status', 'in', ['reserved', 'approved', 'requested'])
            ], limit=1)
            if reserved_req:
                reserved_req.write({'status': 'issued'})

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Successfully issued %s book(s) to %s.') % (len(self.book_ids), self.membership_id.name),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
