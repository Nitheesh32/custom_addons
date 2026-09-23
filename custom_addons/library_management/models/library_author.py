# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryAuthor(models.Model):
    _name = 'library.author'
    _description = 'Library Author'
    _order = 'name'

    name = fields.Char(string='Author Name', required=True, help='Full name of the author')
    book_ids = fields.One2many('library.book', 'author_id', string='Books')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Author name must be unique!')
    ]

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if not rec.name or not rec.name.strip():
                raise ValidationError(_("Author Name cannot be empty or whitespace."))
