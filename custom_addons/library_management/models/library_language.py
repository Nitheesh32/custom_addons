# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryLanguage(models.Model):
    _name = 'library.language'
    _description = 'Library Language'
    _order = 'name'

    name = fields.Char(string='Language', required=True, help='Language of the book (e.g. English, Spanish, French)')
    book_ids = fields.One2many('library.book', 'language_id', string='Books')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Language must be unique!')
    ]

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if not rec.name or not rec.name.strip():
                raise ValidationError(_("Language Name cannot be empty or whitespace."))
