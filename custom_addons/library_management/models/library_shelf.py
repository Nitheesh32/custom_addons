# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryShelf(models.Model):
    _name = 'library.shelf'
    _description = 'Library Shelf'
    _order = 'name'

    name = fields.Char(string='Shelf Name', required=True, help='Identifier for the shelf (e.g. Shelf A1, Section B)')
    location = fields.Char(string='Location / Room', required=True, help='Physical location of the shelf (e.g. Ground Floor, East Wing, Room 102)')
    category_id = fields.Many2one('library.book.category', string='Category', help='Primary category of books on this shelf')
    capacity = fields.Integer(string='Capacity (Max Titles)', required=True, default=10, help='Maximum number of distinct book titles that can be stored on this shelf')
    book_ids = fields.Many2many(
        'library.book',
        'library_book_shelf_rel',
        'shelf_id',
        'book_id',
        string='Assigned Books'
    )
    book_count = fields.Integer(string='Book Count', compute='_compute_book_count', store=True)
    color = fields.Integer(string='Color Index')
    @api.depends('book_ids')
    def _compute_book_count(self):
        for rec in self:
            rec.book_count = len(rec.book_ids)

    @api.constrains('capacity')
    def _check_capacity(self):
        for rec in self:
            if rec.capacity <= 0:
                raise ValidationError(_("Shelf capacity must be greater than zero."))

    @api.constrains('book_ids', 'capacity')
    def _check_shelf_capacity_limit(self):
        for rec in self:
            if len(rec.book_ids) > rec.capacity:
                raise ValidationError(
                    _("This shelf has reached its maximum capacity. Limit is %s, currently assigned: %s.")
                    % (rec.capacity, len(rec.book_ids))
                )

    def action_view_books(self):
        self.ensure_one()
        return {
            'name': _('Books in %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'library.book',
            'view_mode': 'list,form,kanban',
            'domain': [('shelf_ids', 'in', [self.id])],
            'context': {'default_shelf_ids': [(4, self.id)]},
        }
