# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryBookType(models.Model):
    _name = 'library.book.type'
    _description = 'Library Book Type'
    _order = 'name'

    name = fields.Char(string='Type Name', required=True, help='Book classification type (e.g. Textbook, Reference, Novel, Journal, Magazine)')
    book_ids = fields.One2many('library.book', 'book_type_id', string='Books')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Book Type must be unique!')
    ]

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if not rec.name or not rec.name.strip():
                raise ValidationError(_("Book Type Name cannot be empty or whitespace."))
