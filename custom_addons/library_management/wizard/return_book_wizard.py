# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class LibraryReturnBookWizard(models.TransientModel):
    _name = 'library.return.book.wizard'
    _description = 'Return Book Wizard'

    membership_id = fields.Many2one('library.membership', string='Member', required=True)
    return_date = fields.Date(string='Return Date', default=fields.Date.today, required=True)
    history_ids = fields.Many2many(
        'library.book.history',
        'return_book_wizard_history_rel',
        'wizard_id',
        'history_id',
        string='Issued Books to Return',
        required=True
    )

    @api.onchange('membership_id')
    def _onchange_membership_id(self):
        if self.membership_id:
            return {'domain': {'history_ids': [('member_id', '=', self.membership_id.id), ('status', '=', 'issued')]}}
        return {'domain': {'history_ids': [('id', '=', False)]}}

    def action_return_books(self):
        self.ensure_one()
        if not self.history_ids:
            raise UserError(_("Please select at least one issued book to return."))

        for history in self.history_ids:
            if history.member_id != self.membership_id:
                raise ValidationError(_("Selected circulation record does not belong to member %s.") % self.membership_id.name)
            
            history.write({
                'returned_date': self.return_date,
                'status': 'returned',
            })
            
            # Recalculate fine and trigger auto-reservation for next in queue
            history._compute_late_days_and_fine()
            history.book_id._check_and_reserve_next_request()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Books Returned'),
                'message': _('Successfully processed return for %s book(s).') % len(self.history_ids),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
