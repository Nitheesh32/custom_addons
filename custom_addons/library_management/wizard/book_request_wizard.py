# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class LibraryBookRequestWizard(models.TransientModel):
    _name = 'library.book.request.wizard'
    _description = 'Book Request Wizard'

    membership_id = fields.Many2one('library.membership', string='Member', required=True)
    book_ids = fields.Many2many(
        'library.book',
        'request_book_wizard_book_rel',
        'wizard_id',
        'book_id',
        string='Books to Request',
        required=True
    )
    requested_date = fields.Date(string='Request Date', default=fields.Date.today, required=True)

    def action_request_books(self):
        self.ensure_one()
        if not self.book_ids:
            raise UserError(_("Please select at least one book to request."))

        request_obj = self.env['library.book.request']
        created_count = 0

        for book in self.book_ids:
            # Check duplicate active request
            existing = request_obj.search([
                ('member_id', '=', self.membership_id.id),
                ('book_id', '=', book.id),
                ('status', 'in', ['requested', 'approved', 'reserved'])
            ], limit=1)
            if existing:
                raise ValidationError(
                    _("You have already requested this book ('%s'). Duplicate active requests are not allowed.")
                    % book.name
                )

            request_obj.create({
                'member_id': self.membership_id.id,
                'book_id': book.id,
                'requested_date': self.requested_date,
                'status': 'requested',
            })
            created_count += 1

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Request Submitted'),
                'message': _('Successfully submitted request for %s book(s).') % created_count,
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
